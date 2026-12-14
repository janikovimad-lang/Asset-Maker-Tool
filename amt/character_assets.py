"""Authoring and inspection of existing character assets; no retargeting or runtime."""
import json, struct, shutil
import numpy as np
from .common import Recipe, fields, require, number, sha, json_write, vec
from .glb import read, inspect

DT={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}
COL={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

def accessor(doc,blob,i):
    require(type(i) is int and 0 <= i < len(doc['accessors']), 'Invalid accessor reference')
    a=doc['accessors'][i]; require('bufferView' in a and 'sparse' not in a,'Explicit uncompressed accessor required')
    require(type(a['bufferView']) is int and 0 <= a['bufferView'] < len(doc['bufferViews']), 'Invalid bufferView reference')
    v=doc['bufferViews'][a['bufferView']]; dt=np.dtype(DT[a['componentType']]); cols=COL[a['type']]
    result=np.ndarray((a['count'],cols),dtype=dt,buffer=blob,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',cols*dt.itemsize),dt.itemsize))
    require(np.isfinite(result).all(),'Nonfinite skin or morph data'); return result

def audit(path,required_joints=(),required_clips=()):
    metrics=inspect(path);doc,blob=read(path);nodes=doc.get('nodes',[]); skins=doc.get('skins',[]); require(skins and metrics['skinned'],'Skinned character required')
    names=set(); skin_report=[]; used=set(); primitive_count=0; max_error=0.; min_influences=99;max_influences=0
    for k,s in enumerate(skins):
        joints=s['joints'];require(joints and len(set(joints))==len(joints) and all(type(x)==int and 0<=x<len(nodes) for x in joints),'Invalid skin joints')
        joint_names=[nodes[j].get('name','') for j in joints];names.update(joint_names)
        if 'inverseBindMatrices' in s:
            a=doc['accessors'][s['inverseBindMatrices']];require(a['type']=='MAT4' and a['componentType']==5126 and a['count']==len(joints),'Invalid inverse bind matrices')
            mat=accessor(doc,blob,s['inverseBindMatrices']).reshape(-1,4,4);require((np.abs(np.linalg.det(mat))>1e-12).all(),'Singular inverse bind matrix')
        skin_report.append({'index':k,'joints':joint_names,'joint_count':len(joints),'duplicate_names':sorted({x for x in joint_names if joint_names.count(x)>1})})
    for node in nodes:
        if 'skin' not in node: continue
        require('mesh' in node and 0<=node['skin']<len(skins),'Invalid skinned node');used.add(node['skin']);joint_count=len(skins[node['skin']]['joints'])
        for p in doc['meshes'][node['mesh']]['primitives']:
            attrs=p['attributes']; sets={k.split('_')[-1] for k in attrs if k.startswith('JOINTS_')}; weights={k.split('_')[-1] for k in attrs if k.startswith('WEIGHTS_')};require(sets==weights and '0' in sets,'Unpaired skin attributes')
            all_w=[]
            for k in sorted(sets):
                ji=attrs['JOINTS_'+k];wi=attrs['WEIGHTS_'+k]; ja=doc['accessors'][ji];wa=doc['accessors'][wi]
                require(ja['componentType'] in (5121,5123) and not ja.get('normalized') and ja['type']=='VEC4','Invalid JOINTS accessor');require(wa['type']=='VEC4' and wa['componentType'] in (5121,5123,5126),'Invalid WEIGHTS accessor')
                j=accessor(doc,blob,ji);w=accessor(doc,blob,wi).astype(float); require(j.max()<joint_count,'Joint index out of skin range')
                if wa['componentType']!=5126:
                    require(wa.get('normalized') is True,'Integer weights must be normalized');w/=255 if wa['componentType']==5121 else 65535
                require((w>=0).all() and (w<=1).all(),'Invalid skin weight');all_w.append(w)
            w=np.concatenate(all_w,axis=1); err=float(np.abs(w.sum(axis=1)-1).max());require(err<=.02,'Skin weight sum outside tolerance');max_error=max(max_error,err);counts=(w>1e-6).sum(axis=1);min_influences=min(min_influences,int(counts.min()));max_influences=max(max_influences,int(counts.max()));primitive_count+=1
    require(primitive_count>0,'No attached skinned primitives');require(set(required_joints)<=names,'Required joints missing');require(set(required_clips)<=set(metrics['clips']),'Required clips missing')
    morphs=[]
    for i,m in enumerate(doc.get('meshes',[])):
        counts=[len(p.get('targets',[])) for p in m['primitives']];require(len(set(counts))==1,'Inconsistent morph target counts');n=counts[0]
        if n:
            labels=m.get('extras',{}).get('targetNames',[]);require(not labels or len(labels)==n,'Morph target names mismatch');require(len(m.get('weights',[0]*n))==n,'Morph default count mismatch')
            for p in m['primitives']:
                for target in p['targets']:
                    for key,a in target.items():
                        require(key in ('POSITION','NORMAL','TANGENT') and doc['accessors'][a]['type']=='VEC3' and doc['accessors'][a]['count']==doc['accessors'][p['attributes']['POSITION']]['count'],'Invalid morph accessor');accessor(doc,blob,a)
            morphs.append({'mesh':i,'name':m.get('name',''),'targets':labels or [str(j) for j in range(n)],'default_weights':m.get('weights',[0]*n)})
    return {'metrics':metrics,'skins':skin_report,'used_skins':sorted(used),'skinned_primitives':primitive_count,'max_weight_sum_error':max_error,'min_influences':min_influences,'max_influences':max_influences,'morphs':morphs,'limitations':['Checks structure, not anatomical accuracy, deformation, animation quality or morph-deformed bounds.']}

def _source(ctx,p):
    source=ctx.input(p['source']);require(source.suffix.lower()=='.glb','Self-contained GLB required');require(isinstance(p['license'],str) and p['license'].strip(),'Source license required')
    for key in ('required_joints','required_clips'):
        v=p.get(key,[]);require(isinstance(v,list) and all(isinstance(s,str) and s for s in v),f'{key} must be a list of strings')
    return source,{'file':p['source'],'license':p['license'],'credit':p.get('credit',''),'sha256':sha(source)}

def intake(ctx,p):
    fields(p,('source','license','credit','required_joints','required_clips'),('source','license'));source,provenance=_source(ctx,p); report=audit(source,p.get('required_joints',[]),p.get('required_clips',[]));shutil.copyfile(source,ctx.output/'model.glb');json_write(ctx.output/'character_report.json',report)
    return {'type':'model','file':'model.glb','units':'m (authored scale retained)','origin':'preserved','metrics':report['metrics'],'bounds':report['metrics']['bounds'],'provenance':provenance,'report':'character_report.json','rest_pose_only':True,'limitations':report['limitations']}

def _write_doc(path,doc,blob):
    raw=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();raw+=b' '*(-len(raw)%4)
    path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(raw)+len(blob))+struct.pack('<I4s',len(raw),b'JSON')+raw+struct.pack('<I4s',len(blob),b'BIN\0')+blob)

def morph(ctx,p):
    fields(p,('source','license','credit','required_joints','required_clips','mesh','weights'),('source','license','mesh','weights')); source,provenance=_source(ctx,p);report=audit(source,p.get('required_joints',[]),p.get('required_clips',[]));doc,blob=read(source)
    require(type(p['mesh'])==int,'mesh index required');matches=[x for x in report['morphs'] if x['mesh']==p['mesh']];require(len(matches)==1,'Mesh has no morph targets');m=matches[0];labels=m['targets'];require(len(set(labels))==len(labels),'Ambiguous morph names');require(isinstance(p['weights'],dict) and p['weights'] and set(p['weights'])<=set(labels),'Unknown morph names');w=list(m['default_weights'])
    for key,value in p['weights'].items():w[labels.index(key)]=number(value,key,0,1)
    doc['meshes'][p['mesh']]['weights']=w
    for node in doc['nodes']:
        if node.get('mesh')==p['mesh'] and 'weights' in node:
            nw=node['weights'];require(len(nw)==len(w),'Invalid node morph weights');node['weights']=[w[i] if label in p['weights'] else nw[i] for i,label in enumerate(labels)]
    out=ctx.output/'model.glb';_write_doc(out,doc,blob)
    result=audit(out,p.get('required_joints',[]),p.get('required_clips',[]));require(read(out)[1]==blob,'Morph edit changed binary payload');json_write(ctx.output/'character_report.json',result)
    return {'type':'model','file':'model.glb','metrics':result['metrics'],'bounds':result['metrics']['bounds'],'origin':'preserved','units':'m (authored scale retained)','provenance':provenance,'report':'character_report.json','morph_defaults':dict(zip(labels,w)),'rest_pose_only':True,'limitations':result['limitations']+['Changes only default weights of authored targets. Animation channels may override defaults; bounds exclude morph deformation. No new anatomy is generated.']}

def similarity(source,target,allow_scale=True):
    """Proper rotation (not reflection) + optional uniform scale, using matched landmarks."""
    x=np.asarray(source,float);y=np.asarray(target,float)
    require(x.shape==y.shape and x.ndim==2 and x.shape[1]==3 and 3<=len(x)<=32 and np.isfinite(x).all() and np.isfinite(y).all(),'3..32 paired XYZ landmarks required')
    a=x-x.mean(0);b=y-y.mean(0);require(np.linalg.matrix_rank(a,tol=1e-8)>=2 and np.linalg.matrix_rank(b,tol=1e-8)>=2,'Noncollinear landmarks required')
    u,s,vt=np.linalg.svd(a.T@b);fix=np.eye(3);fix[-1,-1]=np.sign(np.linalg.det(vt.T@u.T));rot=vt.T@fix@u.T
    scale=float((s*np.diag(fix)).sum()/np.sum(a*a)) if allow_scale else 1.;require(.01<=scale<=100,'Fit scale outside 0.01..100')
    offset=y.mean(0)-scale*(rot@x.mean(0));mapped=x@(scale*rot).T+offset;errors=np.linalg.norm(mapped-y,axis=1);matrix=np.eye(4);matrix[:3,:3]=scale*rot;matrix[:3,3]=offset
    return matrix,scale,errors

def accessory(ctx,p):
    fields(p,('source','license','credit','source_points','target_points','allow_scale','max_error_m'),('source','license','source_points','target_points'))
    source,provenance=_source(ctx,p);metrics=inspect(source);doc,blob=read(source)
    require(not doc.get('skins') and not doc.get('animations') and not any(q.get('targets') for m in doc.get('meshes',[]) for q in m['primitives']),'Rigid static accessory required; skinned/animated/morph assets are not supported')
    require(len(doc['scenes'])==1,'Accessory must contain one scene');allow=p.get('allow_scale',True);require(type(allow)==bool,'allow_scale must be boolean')
    require(isinstance(p['source_points'],list) and isinstance(p['target_points'],list),'Landmark arrays required')
    x=[vec(v,3,'source point') for v in p['source_points']];y=[vec(v,3,'target point') for v in p['target_points']];matrix,scale,errors=similarity(x,y,allow)
    tol=number(p.get('max_error_m',.01),'max_error_m',0,10);require(float(errors.max())<=tol,'Landmark fit residual exceeds tolerance')
    scene=doc['scenes'][0];doc['nodes'].append({'name':'AMT_accessory_alignment','matrix':matrix.T.ravel().tolist(),'children':scene['nodes']});scene['nodes']=[len(doc['nodes'])-1]
    out=ctx.output/'model.glb';_write_doc(out,doc,blob);metrics=inspect(out)
    return {'type':'model','file':'model.glb','units':'m','origin':'target landmark frame','metrics':metrics,'bounds':metrics['bounds'],'provenance':provenance,'fit':{'scale':scale,'matrix_column_major':matrix.T.ravel().tolist(),'rms_error_m':float(np.sqrt(np.mean(errors**2))),'max_error_m':float(errors.max()),'landmarks':len(x)},'rest_pose_only':True,'limitations':['Rigid similarity transform only, not garment draping, rigging, collision fitting or automatic landmark recognition. Source and target points must use their respective GLB world coordinates.']}

RECIPES=[Recipe('character.audit','Preserve licensed skinned GLB and validate joint indices, weight sums, bind matrices, morph targets and required clips.',{'source':'local GLB','license':'required','credit':'optional','required_joints':'names','required_clips':'names'},intake),Recipe('character.morph','Set defaults of existing authored morph targets without changing binary geometry or animation.',{'source':'local GLB','license':'required','credit':'optional','mesh':'mesh index','weights':'target names to 0..1','required_joints':'names','required_clips':'names'},morph),Recipe('model.accessory_fit','Rigid offline alignment of a static accessory using matched 3D landmarks.',{'source':'local static GLB','license':'required','credit':'optional','source_points':'3..32 XYZ m','target_points':'3..32 XYZ m','allow_scale':'bool','max_error_m':'m'},accessory)]
