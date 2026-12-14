"""CPU pose/deformation review for ordinary uncompressed glTF, solely at authoring time."""
import numpy as np
from .common import require,integer
from .glb import read,inspect
from .character_assets import accessor,audit
from .animation_tools import tracks,clip,sample,rotation


def world(doc,overrides=None):
    overrides=overrides or {};out={};active=set()
    def walk(i,parent):
        require(i not in out and i not in active,'Cycle/shared node');active.add(i);n=doc['nodes'][i];o=overrides.get(i,{})
        if 'matrix' in n:m=np.array(n['matrix']).reshape(4,4).T
        else:
            m=np.eye(4);m[:3,:3]=rotation(o.get('rotation',n.get('rotation',[0,0,0,1]))).as_matrix()*np.array(o.get('scale',n.get('scale',[1,1,1])));m[:3,3]=o.get('translation',n.get('translation',[0,0,0]))
        out[i]=parent@m
        for j in n.get('children',[]):walk(j,out[i])
        active.remove(i)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i,np.eye(4))
    return out


def poses(doc,blob,name,times):
    tr=list(tracks(doc,blob,clip(doc,name))) if name is not None else [];values=[(n,p,sample(t,v,m,p,times)) for n,p,t,v,m in tr]
    for f in range(len(times)):
        o={}
        for n,p,v in values:o.setdefault(n,{})[p]=v[f]
        yield world(doc,o)


def deformed(doc,blob,matrices,*,only_nodes=None):
    """Yield world space vertex positions and source primitive; ignore morph targets explicitly."""
    for i,m in matrices.items():
        node=doc['nodes'][i]
        if 'mesh' not in node or only_nodes is not None and i not in only_nodes:continue
        skin=doc.get('skins',[])[node['skin']] if 'skin' in node else None
        if skin:
            joints=skin['joints'];ib=accessor(doc,blob,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1) if 'inverseBindMatrices' in skin else np.tile(np.eye(4),(len(joints),1,1));trans=np.stack([matrices[j]@ib[k] for k,j in enumerate(joints)])
        for p in doc['meshes'][node['mesh']]['primitives']:
            a=p['attributes'];xyz=accessor(doc,blob,a['POSITION']).astype(float);hom=np.c_[xyz,np.ones(len(xyz))]
            if skin:
                x=np.zeros_like(xyz)
                for key in sorted(k for k in a if k.startswith('JOINTS_')):
                    j=accessor(doc,blob,a[key]);wi=a[key.replace('JOINTS','WEIGHTS')];w=accessor(doc,blob,wi).astype(float);typ=doc['accessors'][wi]['componentType'];w/=255 if typ==5121 else 65535 if typ==5123 else 1
                    for k in range(4):x+=np.einsum('nij,nj->ni',trans[j[:,k],:3,:],hom)*w[:,k,None]
            else:x=hom@m[:3,:].T
            require(np.isfinite(x).all(),'Nonfinite deformed positions');yield i,p,x


def inspect_animation(path,clip_name=None,samples=17):
    metrics=inspect(path);d,b=read(path);samples=integer(samples,'samples',2,121)
    if metrics['skinned']:audit(path)
    rest=list(deformed(d,b,world(d)));require(sum(len(x) for _,_,x in rest)<=500000,'Deformation review limited to 500000 vertices');reports=[]
    selected=clip(d,clip_name) if clip_name is not None else None
    for index,a in enumerate(d.get('animations',[])):
        n=a.get('name','');selector=f'#{index}'
        if selected is not None and a is not selected:continue
        tr=list(tracks(d,b,a));require(tr,'Empty clip');duration=max(t[-1] for _,_,t,_,_ in tr);ts=np.linspace(0,duration,samples);lo=np.full(3,np.inf);hi=-lo;maxmove=0.;loop=0.;first=None;maxstretch=1.;collapsed=0
        for pose in poses(d,b,selector,ts):
            parts=list(deformed(d,b,pose));points=np.concatenate([x for _,_,x in parts]);lo=np.minimum(lo,points.min(0));hi=np.maximum(hi,points.max(0));base=np.concatenate([x for _,_,x in rest]);maxmove=max(maxmove,float(np.linalg.norm(points-base,axis=1).max()))
            if first is None:first=points
            loop=float(np.linalg.norm(points-first,axis=1).max())
            for (_,p,x),(_,_,r) in zip(parts,rest):
                if p.get('mode',4)!=4:continue
                f=accessor(d,b,p['indices']).ravel().reshape(-1,3) if 'indices' in p else np.arange(len(x)).reshape(-1,3)
                a0=np.linalg.norm(np.cross(r[f[:,1]]-r[f[:,0]],r[f[:,2]]-r[f[:,0]]),axis=1);a1=np.linalg.norm(np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]]),axis=1);valid=a0>1e-10
                if valid.any():maxstretch=max(maxstretch,float((a1[valid]/a0[valid]).max()));collapsed+=int((a1[valid]/a0[valid]<.05).sum())
        reports.append({'name':n,'index':index,'selector':selector,'duration_s':float(duration),'tracks':len(tr),'samples':samples,'bounds':{'min':lo.tolist(),'max':hi.tolist()},'max_vertex_displacement_m':maxmove,'loop_position_error_m':loop,'max_triangle_area_ratio':maxstretch,'collapsed_triangle_samples':collapsed})
    require(clip_name is None or reports,'Requested clip not found');return {'clips':reports,'limitations':['Sampled CPU linear blend skinning positions; morphs ignored, no collision, visual anatomy or continuous extrema checks. Only LINEAR/STEP TRS.']}
