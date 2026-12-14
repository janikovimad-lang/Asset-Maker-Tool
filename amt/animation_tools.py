"""Offline glTF animation authoring and clip operations. No playback runtime."""
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from .common import Recipe, fields, require, ident, vec, number, integer, json_write, sha
from .rigging import source,editor
from .glb import read,inspect
from .character_assets import accessor


def names(doc):
    out={};duplicates=set()
    for i,n in enumerate(doc['nodes']):
        name=n.get('name')
        if name in out:duplicates.add(name)
        out[name]=i
    return {k:v for k,v in out.items() if k and k not in duplicates}


def rotation(q):
    q=np.asarray(q,float);require(q.shape[-1]==4 and np.isfinite(q).all() and np.max(np.abs(np.linalg.norm(q,axis=-1)-1))<.01,'Invalid quaternion');return Rotation.from_quat(q)


def clip(doc,name):
    animations=doc.get('animations',[])
    if isinstance(name,str) and name.startswith('#') and name[1:].isdigit():
        index=int(name[1:]);require(index<len(animations),'Unknown clip index');return animations[index]
    found=[a for a in animations if a.get('name')==name];require(len(found)==1,'Unknown or ambiguous clip; use #index');return found[0]


def tracks(doc,blob,a):
    used=set()
    for c in a['channels']:
        target=c['target'];node=target['node'];path=target['path'];require(0<=node<len(doc['nodes']) and path in ('rotation','translation','scale'),'Only TRS animation channels supported');require('matrix' not in doc['nodes'][node],'Matrix animation target not supported');key=(node,path);require(key not in used,'Duplicate channel');used.add(key);s=a['samplers'][c['sampler']];method=s.get('interpolation','LINEAR');require(method in ('LINEAR','STEP'),'Only LINEAR/STEP supported; bake cubic externally');t=accessor(doc,blob,s['input']).ravel();v=accessor(doc,blob,s['output']);require(len(t)==len(v) and len(t)>=1 and t[0]>=0 and (np.diff(t)>0).all() and v.shape[1]==(4 if path=='rotation' else 3),'Invalid track keys');require(doc['accessors'][s['input']]['type']=='SCALAR' and doc['accessors'][s['input']]['componentType']==5126 and doc['accessors'][s['output']]['componentType']==5126,'Float animation accessors required');
        if path=='rotation':rotation(v)
        yield node,path,t,v,method


def sample(t,v,method,path,at):
    at=np.clip(np.asarray(at,float),t[0],t[-1]);
    if len(t)==1:return np.repeat(v[:1],len(at),axis=0)
    if method=='STEP':return v[np.searchsorted(t,at,side='right')-1]
    if path=='rotation':return Slerp(t,rotation(v))(at).as_quat()
    return np.stack([np.interp(at,t,v[:,i]) for i in range(v.shape[1])],axis=1)


def continuous(q):
    q=np.asarray(q,float).copy()
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0:q[i]*=-1
    return q


def append(w,name,channels):
    ident(name);require(name not in [x.get('name') for x in w.doc.get('animations',[])],'Clip name already exists');a={'name':name,'samplers':[],'channels':[]};used=set()
    for n,path,t,v,method in channels:
        require((n,path) not in used,'Duplicate authored track');used.add((n,path));require(len(t)>=1 and (np.diff(np.asarray(t,dtype=np.float32))>0).all() and t[0]>=0 and np.isfinite(v).all(),'Invalid keys');v=continuous(rotation(v).as_quat()) if path=='rotation' else v
        a['channels'].append({'sampler':len(a['samplers']),'target':{'node':n,'path':path}});a['samplers'].append({'input':w.accessor(t,'time'),'output':w.accessor(v,path),'interpolation':method})
    require(a['channels'],'No animation channels');w.doc.setdefault('animations',[]).append(a)


def output(ctx,w,prov,extra):
    path=ctx.output/'model.glb';w.write(path);m=inspect(path);return {'type':'model','file':'model.glb','metrics':m,'bounds':m['bounds'],'origin':'preserved','provenance':prov,'rest_pose_only':True,**extra}


def author(ctx,p):
    fields(p,('source','asset','license','credit','clips'),('clips',));src,prov=source(ctx,p);d,b=read(src);w=editor(d,b);lookup=names(d);require(isinstance(p['clips'],list) and 1<=len(p['clips'])<=32,'1..32 clips required')
    for c in p['clips']:
        fields(c,('name','tracks'),('name','tracks'));ch=[]
        for t in c['tracks']:
            fields(t,('node','path','times','values','interpolation'),('node','path','times','values'));require(t['node'] in lookup,'Unknown/ambiguous node');i=lookup[t['node']];node=d['nodes'][i];require('matrix' not in node,'Matrix node not supported');path=t['path'];require(path in ('rotation_deg','translation_delta','scale'),'Unsupported path');ts=np.array([number(x,'time',0,600) for x in t['times']]);require(1<=len(ts)<=10000 and len(ts)==len(t['values']),'Invalid track size');v=np.asarray([vec(x,3,'value',-10000,10000) for x in t['values']]);method=t.get('interpolation','LINEAR');require(method in ('LINEAR','STEP'),'Invalid interpolation')
            if path=='rotation_deg':v=(rotation(node.get('rotation',[0,0,0,1]))*Rotation.from_euler('xyz',v,degrees=True)).as_quat();path='rotation'
            elif path=='translation_delta':v=v+node.get('translation',[0,0,0]);path='translation'
            else:require((v>0).all(),'Positive scale required')
            ch.append((i,path,ts,v,method))
        append(w,c['name'],ch)
    return output(ctx,w,prov,{'animation_authoring':'explicit local keyframes; rotations relative to rest'})


def bake(ctx,p):
    fields(p,('source','asset','license','credit','clip','name','start','end','fps'),('clip','name','start','end'));src,prov=source(ctx,p);d,b=read(src);w=editor(d,b);tr=list(tracks(d,b,clip(d,p['clip'])));end=number(p['end'],'end',0,max(t[-1] for _,_,t,_,_ in tr));start=number(p['start'],'start',0,end);require(end>start,'Empty interval');fps=integer(p.get('fps',30),'fps',1,120);ts=np.linspace(start,end,int(np.ceil((end-start)*fps))+1);require(len(ts)<=10000,'Too many samples');ch=[]
    for n,path,t,v,m in tr:
        if m=='STEP':
            # Keep source discontinuities even when a regular sample is within float32 precision.
            grid=np.unique(np.r_[ts,t[(t>start)&(t<end)]]); rel=(grid-start).astype(np.float32)
            _,rev=np.unique(rel[::-1],return_index=True);keep=np.sort(len(grid)-1-rev);grid=grid[keep]
        else:grid=ts
        ch.append((n,path,grid-start,sample(t,v,m,path,grid),m))
    append(w,p['name'],ch);return output(ctx,w,prov,{'baked_clip':p['name'],'source_interval_s':[start,end],'fps_target':fps})


def retarget(ctx,p):
    fields(p,('source','asset','license','credit','motion_source','motion_asset','motion_license','clip','name','mapping','axis_corrections'),('clip','name','mapping'));src,prov=source(ctx,p);d,b=read(src);w=editor(d,b);motion,motion_prov=source(ctx,{'asset':p['motion_asset']} if 'motion_asset' in p else {'source':p['motion_source'],'license':p.get('motion_license')});require(('motion_asset' in p)!=('motion_source' in p),'Choose one motion source');require('motion_asset' not in p or 'motion_license' not in p,'Dependency provenance is inherited');sd,sb=read(motion);sn=names(sd);tn=names(d);mapping=p['mapping'];require(isinstance(mapping,dict) and mapping and set(mapping)<=set(sn) and set(mapping.values())<=set(tn) and len(set(mapping.values()))==len(mapping),'Invalid mapping');corr=p.get('axis_corrections',{});require(set(corr)<=set(mapping),'Unknown axis correction');reverse={sn[k]:k for k in mapping};ch=[]
    for i,path,t,v,m in tracks(sd,sb,clip(sd,p['clip'])):
        if i not in reverse or path!='rotation':continue
        k=reverse[i];j=tn[mapping[k]];require('matrix' not in d['nodes'][j],'Target matrix node not supported');delta=rotation(sd['nodes'][i].get('rotation',[0,0,0,1])).inv()*rotation(v);axis=Rotation.from_euler('xyz',vec(corr.get(k,[0,0,0]),3,'axis correction'),degrees=True);q=(rotation(d['nodes'][j].get('rotation',[0,0,0,1]))*axis*delta*axis.inv()).as_quat();ch.append((j,'rotation',t,q,m))
    append(w,p['name'],ch);return output(ctx,w,prov,{'motion_provenance':motion_prov,'limitations':['Explicit rotation-only local retarget; user supplies axis corrections. No root motion, IK or automatic humanoid mapping.']})

RECIPES=[Recipe('animation.author','Append authored local TRS clips.',{'source/asset':'GLB','clips':'named tracks with times, values and rotation_deg/translation_delta/scale'},author),Recipe('animation.bake','Trim and resample LINEAR/STEP TRS clip.',{'source/asset':'GLB','clip':'source name','name':'new clip','start/end':'seconds','fps':'target sample rate'},bake),Recipe('animation.retarget','Transfer explicit local rotation deltas between rigs.',{'source/asset':'target GLB','motion_source/motion_asset':'source GLB or dependency','motion_license':'license','clip':'source clip','name':'new clip','mapping':'source -> target node names','axis_corrections':'source local to target local Euler XYZ degrees'},retarget)]
