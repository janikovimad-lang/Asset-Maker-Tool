"""Bind static hierarchical GLB geometry to an explicitly oriented offline skeleton."""
from copy import deepcopy
import numpy as np
from scipy.spatial.transform import Rotation
from .common import Recipe, fields, require, ident, vec, number, json_write
from .rigging import source, editor, raw, segment_weights, result
from .glb import read
from .character_assets import accessor, audit
from .animation_review import world, deformed


def joint_frames(joints):
    require(isinstance(joints,list) and 1<=len(joints)<=128,'1..128 joints required')
    names=[];parents=[];frames=[]
    for i,j in enumerate(joints):
        fields(j,('name','parent','position','rotation_deg'),('name','position'))
        name=ident(j['name']);parent=j.get('parent')
        require(name not in names and ((i==0 and parent is None) or (i>0 and parent in names)),'Unique joints in parent-first order, one root required')
        parents.append(names.index(parent) if parent is not None else -1);names.append(name)
        m=np.eye(4);m[:3,3]=vec(j['position'],3,'world joint position',-1000,1000);m[:3,:3]=Rotation.from_euler('xyz',vec(j.get('rotation_deg',[0,0,0]),3,'world joint rotation'),degrees=True).as_matrix();frames.append(m)
    return names,parents,np.asarray(frames)


def normalize(x):
    n=np.linalg.norm(x,axis=1);require((n>1e-10).all(),'Degenerate transformed vector');return x/n[:,None]


def hierarchy(ctx,p):
    fields(p,('source','asset','license','credit','joints','mode','mapping','blend_radius','smooth_overrides','markers'),('joints','mode'))
    src,prov=source(ctx,p);d,b=read(src);names,parents,frames=joint_frames(p['joints']);require(not d.get('skins') and not d.get('animations') and len(d['scenes'])==1,'Single static scene without skins/animations required')
    require(not d.get('extensionsRequired') and not d.get('extensions') and not any(n.get('extensions') for n in d['nodes']),'Required, scene-level or node extensions not supported by hierarchical binding')
    mats=world(d);nodes=[(i,d['nodes'][i],m) for i,m in mats.items() if 'mesh' in d['nodes'][i]];mesh_names=[n.get('name') for _,n,_ in nodes]
    require(nodes and all(isinstance(n,str) and n for n in mesh_names) and len(set(mesh_names))==len(mesh_names) and not set(names)&set(mesh_names),'Unique nonempty mesh names distinct from joints required')
    mode=p['mode'];mapping=p.get('mapping',{});require(mode in ('rigid','smooth','hybrid') and isinstance(mapping,dict),'Invalid binding mode or mapping')
    if mode=='rigid':require(set(mapping)==set(mesh_names) and set(mapping.values())<=set(names),'Rigid mapping must cover every mesh node')
    elif mode=='smooth':require(not mapping,'Mapping only for rigid or hybrid binding')
    else:
        require(set(mapping)<set(mesh_names) and mapping and set(mapping.values())<=set(names),
                'Hybrid needs a partial rigid mapping and at least one smooth mesh')
    overrides=p.get('smooth_overrides',{})
    require(isinstance(overrides,dict) and set(overrides)<=set(mesh_names)-set(mapping),
            'Smooth overrides must name smooth mesh nodes')
    tuned={}
    for mesh_name,config in overrides.items():
        fields(config,('joints','radius_m'))
        subset=config.get('joints',names)
        require(isinstance(subset,list) and subset and all(isinstance(j,str) and j in names for j in subset)
                and len(set(subset))==len(subset),'Invalid smooth influence joints')
        tuned[mesh_name]=([i for i,j in enumerate(names) if j in subset],
                         number(config.get('radius_m',p.get('blend_radius',.1)),'radius_m',.0001,100))
    markers=p.get('markers',{})
    require(isinstance(markers,dict) and len(markers)<=64,'Maximum 64 rig markers')
    require(not markers.keys() & set(names+mesh_names),'Rig marker names must be distinct')
    radius=number(p.get('blend_radius',.1),'blend_radius',.0001,100)
    w=editor(d,b);w.doc['nodes']=[];w.doc['meshes']=[];w.doc['scenes'][0]['nodes']=[];w.doc.pop('cameras',None)
    total=0;expected=[];bind_info={}
    for _,node,m in nodes:
        linear=m[:3,:3];require(np.isfinite(m).all() and np.linalg.det(linear)>1e-10 and np.linalg.cond(linear)<1e6,'Positive nonsingular mesh transform required (mirrors unsupported)')
        mesh=deepcopy(d['meshes'][node['mesh']]);require('weights' not in mesh and 'weights' not in node,'Morph input unsupported')
        for primitive in mesh['primitives']:
            require(not primitive.get('targets') and not primitive.get('extensions'),'Morph/compressed geometry unsupported')
            a=primitive['attributes'];require(not any(k.startswith(('JOINTS_','WEIGHTS_')) for k in a),'Existing skin attributes unsupported')
            pts=accessor(d,b,a['POSITION']).astype(float);total+=len(pts);require(total<=500000,'Binding limited to 500000 scene vertices')
            pts=pts@linear.T+m[:3,3];expected.append(pts);a['POSITION']=w.accessor(pts,'position',34962)
            if 'NORMAL' in a:
                require(d['accessors'][a['NORMAL']]['componentType']==5126,'Float normals required');n=normalize(accessor(d,b,a['NORMAL']).astype(float)@np.linalg.inv(linear));a['NORMAL']=w.accessor(n,'normal',34962)
            if 'TANGENT' in a:
                require('NORMAL' in a and d['accessors'][a['TANGENT']]['componentType']==5126,'Float tangents require normals');t=accessor(d,b,a['TANGENT']).astype(float);xyz=t[:,:3]@linear.T;xyz=normalize(xyz-n*np.sum(xyz*n,axis=1,keepdims=True));a['TANGENT']=w.accessor(np.c_[xyz,t[:,3]],'tangent',34962)
            mesh_name=node['name']
            if mesh_name in mapping:
                ji=np.zeros((len(pts),4),dtype='<u2');ji[:,0]=names.index(mapping[mesh_name]);we=np.zeros((len(pts),4),dtype='<f4');we[:,0]=1
                bind_info[mesh_name]={'mode':'rigid','joints':[mapping[mesh_name]]}
            else:
                allowed,r=tuned.get(mesh_name,(None,radius))
                ji,we=segment_weights(pts,frames[:,:3,3],parents,r,allowed=allowed)
                bind_info[mesh_name]={'mode':'smooth','joints':names if allowed is None else [names[i] for i in allowed],
                                      'radius_m':r}
            a['JOINTS_0']=raw(w,ji,'VEC4',5123,34962);a['WEIGHTS_0']=w.accessor(we,'weights',34962)
        i=len(w.doc['nodes']);w.doc['nodes'].append({'name':node['name'],'mesh':len(w.doc['meshes']),'skin':0});w.doc['meshes'].append(mesh);w.doc['scenes'][0]['nodes'].append(i)
    start=len(w.doc['nodes'])
    for i,name in enumerate(names):
        local=frames[i] if parents[i]<0 else np.linalg.inv(frames[parents[i]])@frames[i]
        node={'name':name,'translation':local[:3,3].tolist(),'rotation':Rotation.from_matrix(local[:3,:3]).as_quat().tolist()};children=[start+j for j,k in enumerate(parents) if k==i]
        if children:node['children']=children
        w.doc['nodes'].append(node)
    for name,spec in markers.items():
        ident(name)
        fields(spec,('joint','position','rotation_deg'),('joint','position'))
        joint=ident(spec['joint'])
        require(joint in names,'Unknown marker joint')
        jid=names.index(joint)
        frame=np.eye(4)
        frame[:3,3]=vec(spec['position'],3,'marker position',-1000,1000)
        frame[:3,:3]=Rotation.from_euler('xyz',vec(spec.get('rotation_deg',[0,0,0]),3,'marker rotation'),degrees=True).as_matrix()
        local=np.linalg.inv(frames[jid])@frame
        w.doc['nodes'][start+jid].setdefault('children',[]).append(len(w.doc['nodes']))
        w.doc['nodes'].append({'name':name,'translation':local[:3,3].tolist(),
                              'rotation':Rotation.from_matrix(local[:3,:3]).as_quat().tolist(),
                              'extras':{'amt_marker_joint':joint}})
    w.doc['skins']=[{'joints':list(range(start,start+len(names))),'skeleton':start,'inverseBindMatrices':raw(w,np.linalg.inv(frames).transpose(0,2,1).astype('<f4'),'MAT4',5126)}];w.doc['scenes'][0]['nodes'].append(start)
    out=ctx.output/'model.glb';w.write(out);report=audit(out);rd,rb=read(out);actual=[x for _,_,x in deformed(rd,rb,world(rd))];require(len(actual)==len(expected),'Binding lost primitives');error=max(float(np.linalg.norm(x-y,axis=1).max()) for x,y in zip(actual,expected));tolerance=max(2e-6,max(float(np.abs(x).max()) for x in expected)*2e-6);require(error<=tolerance,'Binding changed world rest geometry')
    report['world_rest_max_error_m']=error;report['world_rest_tolerance_m']=tolerance;report['source_mesh_nodes']=mesh_names;report['discarded_nonmesh_nodes']=len(mats)-len(nodes)
    return result(ctx,report,prov,{'binding':mode,'hierarchical_binding':{'joint_names':names,'world_frames':frames.tolist(),'parents':parents,'rest_max_error_m':error,'mesh_bindings':bind_info,'markers':markers},'limitations':['Static mesh transforms baked into vertices, original node hierarchy/sockets/cameras/extras are not preserved. No mirrored, singular, morph or compressed sources. Proximity smooth weights require artistic review.']})

RECIPES=[Recipe('rig.hierarchy','Bind static hierarchical GLB to explicitly oriented joints.',{'source':'local GLB','asset':'model dependency','license':'required for external input','credit':'optional attribution','joints':'parent-first world positions and optional world Euler rotations','mode':'rigid, smooth or hybrid','mapping':'mesh node to joint for rigid binding','blend_radius':'smooth proximity radius in metres','smooth_overrides':'per mesh influence joints and radius','markers':'joint-bound named rest-space frames'},hierarchy)]
