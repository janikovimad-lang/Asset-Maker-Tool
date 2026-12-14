"""Deterministic organic geometry; no vegetation simulation or runtime LOD."""
import numpy as np
from scipy.spatial import ConvexHull
from .common import Recipe, fields, require, integer, number, vec
from .geometry import Mesh, lathe
from .custom_mesh import mesh_from_arrays
from .model_output import publish_parts


def icosphere(level):
    g=(1+np.sqrt(5))/2
    p=np.array([(0,a,b*g) for a in (-1,1) for b in (-1,1)]+[(a,b*g,0) for a in (-1,1) for b in (-1,1)]+[(b*g,0,a) for a in (-1,1) for b in (-1,1)],float)
    p/=np.linalg.norm(p,axis=1)[:,None]
    f=ConvexHull(p).simplices.copy()
    bad=np.einsum('ij,ij->i',np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),p[f[:,0]])<0
    f[bad]=f[bad][:,::-1]
    p=list(p)
    for _ in range(level):
        cache={}; new=[]
        def mid(a,b):
            k=tuple(sorted((a,b)))
            if k not in cache:
                q=p[a]+p[b]; cache[k]=len(p);p.append(q/np.linalg.norm(q))
            return cache[k]
        for a,b,c in f:
            ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
            new.extend([(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)])
        f=np.array(new)
    return np.array(p),f


def rock_mesh(level,size,seed,roughness,faceted,normalization=None):
    q,f=icosphere(level); rng=np.random.default_rng(seed)
    directions=rng.normal(size=(8,3)); directions/=np.linalg.norm(directions,axis=1)[:,None]
    phase=rng.uniform(0,2*np.pi,8); freq=np.array([2,3,4,5,7,9,13,17]); weights=np.array([.30,.22,.15,.12,.08,.06,.04,.03])
    waves=np.sin((q@directions.T)*freq+phase)
    # Broad masses plus sharper ridges, sampled at the same direction at every LOD.
    ridge=(np.abs(waves[:,3:])-.64)@np.array([.12,.10,.08,.07,.05])
    r=1+roughness*(waves@weights + ridge)
    p=q*r[:,None]
    # Affine normalization preserves a closed surface and exact LOD0 dimensions.
    if normalization is None: normalization=(p.min(axis=0),p.max(axis=0))
    lo,hi=normalization;p=(p-lo)/(hi-lo)*np.asarray(size)-np.asarray(size)/2
    normals=mesh_from_arrays(p,f,np.zeros((len(p),2))).normals
    v=p[f].reshape(-1,3); n=normals[f].reshape(-1,3)
    if faceted:
        cross=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]); cross/=np.linalg.norm(cross,axis=1)[:,None]; n=np.repeat(cross,3,axis=0)
    uv=np.column_stack([np.arctan2(q[:,2],q[:,0])/(2*np.pi)+.5,np.arcsin(q[:,1])/np.pi+.5])[f].copy()
    seams=np.ptp(uv[:,:,0],axis=1)>.5; uv[seams,:,0]+= (uv[seams,:,0]<.5)
    # Weld identical position/normal/UV tuples; retain true UV seams and flat normal splits.
    a,inv=np.unique(np.column_stack([v,n,uv.reshape(-1,2)]),axis=0,return_inverse=True)
    return Mesh(a[:,:3],a[:,3:6],a[:,6:],inv.reshape(-1,3)).validate(),normalization


def rock(ctx,p):
    fields(p,('size','seed','roughness','subdivisions','faceted','lod_count','material','origin'))
    size=vec(p.get('size',[1.2,.7,1]),3,'size',.02,100);seed=integer(p.get('seed',0),'seed',0,2**32-1)
    level=integer(p.get('subdivisions',3),'subdivisions',1,5); count=integer(p.get('lod_count',2),'lod_count',0,level)
    rough=number(p.get('roughness',.48),'roughness',0,.85);flat=p.get('faceted',False);require(type(flat)==bool,'faceted must be bool')
    levels=[]; norm=None
    for i in range(count+1):
        mesh,norm=rock_mesh(level-i,size,seed,rough,flat,norm)
        levels.append([('rock',mesh,p.get('material',{'name':'stone','color':[.29,.27,.24,1],'roughness':.9}),[0,0,0])])
    return publish_parts(ctx,p,levels,extra={'seed':seed,'style':'rock','limitations':['Procedural rock, not scanned geology. LODs are separate static meshes with a shared origin; bounds may shrink.']})


def stem(a,b,r0,r1,segments):
    a,b=np.array(a),np.array(b); d=b-a; length=np.linalg.norm(d); y=d/length
    x=np.cross(y,np.eye(3)[np.argmin(np.abs(y))]);x/=np.linalg.norm(x);z=np.cross(x,y)
    m=lathe([(0,0),(r0,0),(r1,length),(0,length)],segments)
    return m.rotated(np.column_stack([x,y,z])).moved(a)


def leaf(a,d,width,length):
    a=np.asarray(a);d=np.asarray(d);d=d/np.linalg.norm(d)
    side=np.cross(d,[0,1,0]);side/=np.linalg.norm(side);up=np.cross(side,d)
    # Tapered, folded leaf with three curved cross-sections, rather than a diamond card.
    v=[a];uv=[[.5,0]];f=[]
    for t in (.23,.49,.75):
        w=width*.5*np.sin(np.pi*t)**.8
        c=a+d*length*t+up*width*.09*np.sin(np.pi*t)
        v.extend([c-side*w,c+up*width*.10*np.sin(np.pi*t),c+side*w]);uv.extend([[0,t],[.5,t],[1,t]])
    v.append(a+d*length-up*width*.08);uv.append([.5,1]);f.extend([[0,1,2],[0,2,3]])
    for k in (1,4):
        f.extend([[k,k+3,k+4],[k,k+4,k+1],[k+1,k+4,k+5],[k+1,k+5,k+2]])
    f.extend([[7,10,8],[8,10,9]])
    v=np.asarray(v);uv=np.asarray(uv);f=np.asarray(f)
    m=mesh_from_arrays(v,f,uv)
    # Two explicitly sided surfaces, no engine-specific shader required.
    return Mesh(np.vstack([v,v]),np.vstack([m.normals,-m.normals]),np.vstack([uv,uv]),np.vstack([f,f[:,::-1]+len(v)])).validate()


def combine(meshes):
    offsets=np.cumsum([0]+[len(m.positions) for m in meshes[:-1]])
    return Mesh(np.concatenate([m.positions for m in meshes]),np.concatenate([m.normals for m in meshes]),np.concatenate([m.uv for m in meshes]),np.concatenate([m.triangles+o for m,o in zip(meshes,offsets)])).validate()

def vegetation(ctx,p):
    fields(p,('height','spread','seed','branches','leaves','material','bark','origin','lod_count'))
    h=number(p.get('height',1.2),'height',.15,20);s=number(p.get('spread',.8),'spread',.1,20)
    branches=integer(p.get('branches',10),'branches',4,24);leaves=integer(p.get('leaves',8),'leaves',4,16);count=integer(p.get('lod_count',1),'lod_count',0,2)
    rng=np.random.default_rng(integer(p.get('seed',0),'seed',0,2**32-1))
    bark=p.get('bark',{'name':'bark','color':[.16,.085,.035,1],'roughness':.95}); green=p.get('material',{'name':'leaf','color':[.10,.28,.045,1],'roughness':.75})
    branches_data=[]
    for i in range(branches):
        theta=i*2.399963+rng.uniform(-.25,.25); y=h*(.22+.65*i/branches); a=np.array([0,y,0]);d=np.array([np.cos(theta),rng.uniform(.22,.55),np.sin(theta)])
        b=a+d*s*.48*(1-.5*i/branches); ll=[]
        for j in range(leaves):
            t=(j+1)/(leaves+1); base=a+(b-a)*t; angle=theta+(-1)**j*rng.uniform(.45,1.3); ld=[np.cos(angle),rng.uniform(.08,.5),np.sin(angle)]
            ll.append((base,ld,s*rng.uniform(.08,.15),s*rng.uniform(.18,.30)))
        branches_data.append((a,b,ll))
    levels=[]
    for i in range(count+1):
        parts=[('trunk',stem([0,0,0],[0,h,0],h*.022,h*.004,max(6,12//(i+1))),bark,[0,0,0])]
        for j,(a,b,ll) in enumerate(branches_data):
            parts.append((f'branch_{j}',stem(a,b,h*.009,h*.0015,max(5,10//(i+1))),bark,[0,0,0]))
            for k,(base,d,w,l) in enumerate(ll):
                if k%(2**i)==0:parts.append((f'leaf_{j}_{k}',leaf(base,d,w,l),green,[0,0,0]))
        # Batch by material rather than one GLB node per leaf.
        levels.append([('wood',combine([m for name,m,_,_ in parts if not name.startswith('leaf_')]),bark,[0,0,0]),('foliage',combine([m for name,m,_,_ in parts if name.startswith('leaf_')]),green,[0,0,0])])
    return publish_parts(ctx,p,levels,extra={'style':'leafy_shrub','limitations':['Static stylized shrub; leaf surfaces have zero thickness. No wind, growth or runtime logic.']})

RECIPES=[Recipe('model.rock','Seeded irregular rock with static LOD meshes and spherical UVs.',{'size':'XYZ metres','seed':'uint32','roughness':'0..0.85','subdivisions':'1..5','faceted':'bool','lod_count':'0..subdivisions','material':'preset or dependency','origin':'ground/center/authored'},rock),Recipe('model.vegetation','Stylized branching shrub with double-sided geometric leaves and static LODs.',{'height':'metres','spread':'nominal metres','seed':'uint32','branches':'4..24','leaves':'4..16 per branch','material':'leaf material','bark':'bark material','lod_count':'0..2','origin':'ground/center/authored'},vegetation)]
