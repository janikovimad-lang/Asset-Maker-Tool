"""Offline GLB rig authoring. Translation-only static input, explicit joints and binding."""
from copy import deepcopy
import numpy as np
from .common import Recipe, fields, require, ident, vec, number, sha, json_write
from .glb import Writer, read, inspect
from .character_assets import accessor, audit


def source(ctx,p):
    require(('source' in p) != ('asset' in p), 'Choose one source or dependency asset')
    if 'asset' in p:
        require('license' not in p and 'credit' not in p,'Dependency provenance is inherited')
        d=ctx.dependency(p['asset'])['metadata'];require(d.get('type')=='model','Model dependency required')
        path=ctx.output.parent/p['asset']/d['file'];prov={'asset':p['asset'],'sha256':sha(path),'provenance':d.get('provenance',{})}
    else:
        path=ctx.input(p['source']);require(isinstance(p.get('license'),str) and p['license'].strip(),'Source license required');prov={'file':p['source'],'license':p['license'],'credit':p.get('credit',''),'sha256':sha(path)}
    require(path.suffix.lower()=='.glb','Self-contained GLB required');inspect(path);return path,prov


def editor(doc,blob):
    w=Writer();w.doc=deepcopy(doc);w.data=bytearray(blob);return w


def raw(w,a,kind,component,target=None):
    a=np.ascontiguousarray(a); v=w.view(a.tobytes(),target);w.doc['accessors'].append({'bufferView':v,'componentType':component,'count':len(a),'type':kind});return len(w.doc['accessors'])-1


def skeleton(joints):
    require(isinstance(joints,list) and 1<=len(joints)<=128,'1..128 joints required'); names=[];positions=[];parents=[]
    for i,j in enumerate(joints):
        fields(j,('name','parent','position'),('name','position'));n=ident(j['name']);require(n not in names,'Duplicate joint');parent=j.get('parent');require((i==0 and parent is None) or (i>0 and parent in names),'One root; parents must precede children');parents.append(names.index(parent) if parent is not None else -1);names.append(n);positions.append(vec(j['position'],3,'joint position',-1000,1000))
    return names,np.asarray(positions),parents


def segment_weights(points,positions,parents,radius,*,allowed=None):
    """Proximity weights to joint-to-child segments; not anatomical auto-skinning."""
    d=[]
    active=np.arange(len(positions)) if allowed is None else np.asarray(allowed,dtype=int)
    require(len(active)>0 and np.all((active>=0)&(active<len(positions))),'Invalid allowed joints')
    for i in active:
        pos=positions[i]
        children=[j for j,p in enumerate(parents) if p==i];dist=np.linalg.norm(points-pos,axis=1)
        for j in children:
            v=positions[j]-pos;den=v@v
            if den>1e-12:
                t=np.clip((points-pos)@v/den,0,1);dist=np.minimum(dist,np.linalg.norm(points-pos-t[:,None]*v,axis=1))
        d.append(dist)
    dist=np.stack(d,axis=1);idx=np.argsort(dist,axis=1,kind='stable')[:,:4];local=np.take_along_axis(dist,idx,axis=1);weights=np.exp(-((local-local[:,0:1])/radius)**2);weights/=weights.sum(1,keepdims=True)
    return np.pad(active[idx],((0,0),(0,4-idx.shape[1]))).astype('<u2'),np.pad(weights,((0,0),(0,4-weights.shape[1]))).astype('<f4')


def bind(path,out,joints,mode,mapping=None,radius=.1):
    doc,blob=read(path);names,pos,parents=skeleton(joints);require(not doc.get('skins') and not doc.get('animations'),'Static source required');require(len(doc['scenes'])==1,'Single scene required');nodes=doc['nodes'];roots=doc['scenes'][0]['nodes'];require(set(roots)==set(range(len(nodes))) and len(roots)==len(nodes),'Flat scene required');require(all('mesh' in n and not set(n)&{'matrix','rotation','scale','children','skin','weights'} for n in nodes),'Translation-only static mesh nodes required');require(mode in ('rigid','smooth'),'Unknown binding mode');mapping=mapping or {};node_names=[n.get('name') for n in nodes];require(len(set(node_names))==len(nodes) and all(node_names),'Unique mesh node names required')
    if mode=='rigid':require(set(mapping)==set(node_names) and set(mapping.values())<=set(names),'Rigid mapping must cover every mesh node')
    else:require(not mapping,'Mapping only for rigid mode');radius=number(radius,'blend radius',.0001,100)
    w=editor(doc,blob);w.doc['meshes']=[];w.doc['nodes']=[];w.doc['scenes'][0]['nodes']=[]
    for node in nodes:
        mesh=deepcopy(doc['meshes'][node['mesh']]);offset=np.array(node.get('translation',[0,0,0]));require(not mesh.get('weights'),'Morph meshes not supported for initial binding')
        for p in mesh['primitives']:
            require(not p.get('targets') and not p.get('extensions'),'Morph/compressed primitives not supported');a=p['attributes'];points=accessor(doc,blob,a['POSITION']).astype(float)+offset;require(len(points)<=500000,'Primitive too large for binding');a['POSITION']=w.accessor(points,'position',34962)
            if mode=='rigid':
                ji=np.zeros((len(points),4),dtype='<u2');ji[:,0]=names.index(mapping[node['name']]);we=np.zeros((len(points),4),dtype='<f4');we[:,0]=1
            else:ji,we=segment_weights(points,pos,parents,radius)
            a['JOINTS_0']=raw(w,ji,'VEC4',5123,34962);a['WEIGHTS_0']=w.accessor(we,'weights',34962)
        index=len(w.doc['nodes']);w.doc['nodes'].append({'name':node['name'],'mesh':len(w.doc['meshes']),'skin':0});w.doc['meshes'].append(mesh);w.doc['scenes'][0]['nodes'].append(index)
    start=len(w.doc['nodes']);require(not set(names)&set(node_names),'Joint names must differ from mesh names')
    for i,n in enumerate(names):
        local=pos[i]-(pos[parents[i]] if parents[i]>=0 else 0);children=[start+j for j,p in enumerate(parents) if p==i];node={'name':n,'translation':local.tolist()};
        if children:node['children']=children
        w.doc['nodes'].append(node)
    mat=np.tile(np.eye(4,dtype='<f4'),(len(names),1,1));mat[:,3,:3]=-pos;w.doc['skins']=[{'joints':list(range(start,start+len(names))),'skeleton':start,'inverseBindMatrices':raw(w,mat,'MAT4',5126)}];w.doc['scenes'][0]['nodes'].append(start);w.write(out);return audit(out)


def result(ctx,report,prov,extra):
    json_write(ctx.output/'rig_report.json',report);return {'type':'model','file':'model.glb','units':'m','origin':'preserved','metrics':report['metrics'],'bounds':report['metrics']['bounds'],'rest_pose_only':True,'provenance':prov,'report':'rig_report.json',**extra}


def rig_bind(ctx,p):
    fields(p,('source','asset','license','credit','joints','mode','mapping','blend_radius'),('joints','mode'));path,prov=source(ctx,p);r=bind(path,ctx.output/'model.glb',p['joints'],p['mode'],p.get('mapping'),p.get('blend_radius',.1));return result(ctx,r,prov,{'binding':p['mode'],'limitations':['Initial binding for flat translation-only static GLB; proximity weights require artistic review.']})


def robot(ctx,p):
    fields(p,('asset',),('asset',));path,prov=source(ctx,p);md=ctx.dependency(p['asset'])['metadata'];require(md.get('style')=='stylized_service_robot','AMT character.robot dependency required');s=md['sockets'];doc,_=read(path);joints=[];mapping={}
    def add(n,parent,position):joints.append({'name':'rig_'+n,'parent':'rig_'+parent if parent else None,'position':position})
    hip=(np.array(s['left_hip'])+s['right_hip'])/2;add('root',None,hip.tolist());add('torso','root',(hip+np.array([0,(s['neck'][1]-hip[1])*.35,0])).tolist());add('head','torso',s['neck'])
    for side in ('left','right'):
        for name,parent in [('hip','root'),('knee',side+'_hip'),('ankle',side+'_knee'),('shoulder','torso'),('elbow',side+'_shoulder'),('wrist',side+'_elbow')]:add(side+'_'+name,parent,s[side+'_'+name])
    for n in doc['nodes']:
        name=n['name'];joint='torso'
        if name=='hip':joint='root'
        elif name in ('head','visor','optics','neck'):joint='head'
        elif name.startswith(('left_','right_')):
            side,part=name.split('_',1)
            joint=side+'_'+('hip' if part in ('hip','thigh') else 'knee' if part in ('knee','knee_plate','shin') else 'ankle' if part in ('foot','toe') else 'shoulder' if part in ('shoulder','shoulder_armor','upper_arm') else 'elbow' if part in ('elbow','forearm') else 'wrist')
        mapping[name]='rig_'+joint
    r=bind(path,ctx.output/'model.glb',joints,'rigid',mapping);return result(ctx,r,prov,{'binding':'rigid','joints':joints,'limitations':['Rigid mechanical parts; no anatomical deformation.']})

RECIPES=[Recipe('rig.bind','Create explicit skeleton and rigid or proximity skin weights from a static GLB.',{'source/asset':'GLB or dependency','license':'required for external input','joints':'ordered name,parent,world position','mode':'rigid/smooth','mapping':'mesh node to joint','blend_radius':'metres'},rig_bind),Recipe('rig.robot','Bind AMT modular robot to its named sockets.',{'asset':'character.robot dependency'},robot)]
