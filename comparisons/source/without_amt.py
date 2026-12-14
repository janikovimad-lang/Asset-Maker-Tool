"""Independent baseline: NumPy, SciPy, Pillow and trimesh only."""
import sys,time,json,itertools
from pathlib import Path
import numpy as np
from scipy.spatial import HalfspaceIntersection,ConvexHull
from scipy.ndimage import gaussian_filter
from scipy import signal
from PIL import Image
import trimesh as tm
from design import *

def mat(c):
    return tm.visual.material.PBRMaterial(baseColorFactor=[*c[:3],1.],metallicFactor=c[3],roughnessFactor=c[4])
class Adapter:
    def __init__(self): self.scene=tm.Scene(); self.i=0
    def add(self,name,m,c):
        self.i+=1
        if not name.startswith('fragment_'): m=tm.graph.smooth_shade(m,angle=np.radians(35),facet_minarea=None)
        m.visual=tm.visual.TextureVisuals(material=mat(COLORS[c] if isinstance(c,str) else c)); self.scene.add_geometry(m,geom_name=f'{name}_{self.i}')
    def box(self,name,size,pos,c,bevel,angle=0):
        if bevel:
            sphere=tm.creation.icosphere(subdivisions=2,radius=bevel).vertices
            corners=np.array(list(itertools.product([-1,1],repeat=3)))*(np.array(size)/2-bevel)
            m=tm.convex.convex_hull((corners[:,None]+sphere).reshape(-1,3))
        else: m=tm.creation.box(extents=size)
        m.apply_transform(tm.transformations.rotation_matrix(angle,[0,1,0])); m.apply_translation(pos); self.add(name,m,c)
    def revolve(self,name,profile,pos,c,segments=48,axis='y'):
        p=np.array(profile); p=np.vstack([p,p[0]]); m=tm.creation.revolve(p,sections=segments)
        v={'x':[1,0,0],'y':[0,1,0],'z':[0,0,1]}[axis]
        m.apply_transform(tm.geometry.align_vectors([0,0,1],v)); m.apply_translation(pos); self.add(name,m,c)
    def cyl(self,name,r,h,pos,c,segments=48,axis='y'): self.revolve(name,[(0,-h/2),(r,-h/2),(r,h/2),(0,h/2)],pos,c,segments,axis)
    def pipe(self,name,points,r,wall,bend,c):
        # Circular fillets in the common XZ plane, then custom annular sweep.
        pts=np.asarray(points); path=[pts[0]]
        for i in range(1,len(pts)-1):
            b=pts[i]; u=pts[i-1]-b; v=pts[i+1]-b; u/=np.linalg.norm(u); v/=np.linalg.norm(v)
            center=b+(u+v)*bend; start=-v; end=-u
            path.extend(center+bend*(np.cos(t)*start+np.sin(t)*end) for t in np.linspace(0,np.pi/2,13))
        path=np.array(path+[pts[-1]]); tang=np.gradient(path,axis=0); tang/=np.linalg.norm(tang,axis=1)[:,None]
        up=np.broadcast_to([0,1,0],tang.shape); side=np.cross(tang,up); n=24; theta=np.arange(n)*2*np.pi/n
        radial=np.cos(theta)[None,:,None]*up[:,None]+np.sin(theta)[None,:,None]*side[:,None]
        p=np.concatenate([(path[:,None]+radial*rad).reshape(-1,3) for rad in [r,r-wall]])
        count=len(path)*n; faces=[]
        for k in range(2):
            for i in range(len(path)-1):
                for j in range(n):
                    a=k*count+i*n+j; b=k*count+i*n+(j+1)%n; f=[(a,b,a+n),(b,b+n,a+n)]
                    faces.extend(f if k==0 else [tuple(reversed(t)) for t in f])
        for i in [0,len(path)-1]:
            for j in range(n):
                a=i*n+j;b=i*n+(j+1)%n; faces.extend([(a,a+count,b),(b,a+count,b+count)])
        m=tm.Trimesh(p,faces,process=True); m.fix_normals(); self.add(name,m,c)
    def write(self,path): path.write_bytes(tm.exchange.gltf.export_glb(self.scene,include_normals=True))

def model(out):
    a=Adapter(); valve(a); a.write(out/'valve.glb')

def destroy(out):
    bounds=np.vstack([np.eye(3),-np.eye(3)]); base=np.c_[bounds,np.full(6,-.5)]
    a=Adapter(); report=[]
    for i,s in enumerate(FRACTURE_SITES):
        rest=np.delete(FRACTURE_SITES,i,axis=0); hs=np.vstack([base,np.c_[2*(rest-s),np.dot(s,s)-(rest**2).sum(1)]])
        verts=HalfspaceIntersection(hs,s).intersections; hull=ConvexHull(verts); m=tm.Trimesh(verts,hull.simplices,process=True); m.fix_normals()
        center=m.center_mass; report.append(dict(id=i,volume_m3=float(m.volume),center=center.tolist()))
        tri=m.triangles
        # A face is exterior only if all three vertices lie on the same cube plane.
        outside=np.any(np.all(np.isclose(tri,.5,atol=1e-8),axis=1)|np.all(np.isclose(tri,-.5,atol=1e-8),axis=1),axis=1)
        for mask,col,slot in [(outside,OUTSIDE,'outside'),(~outside,INSIDE,'inside')]:
            if mask.any():
                q=tm.Trimesh(vertices=tri[mask].reshape(-1,3),faces=np.arange(mask.sum()*3).reshape(-1,3),process=False); q.apply_translation(center*.65); a.add(f'fragment_{i}_{slot}',q,col)
    a.write(out/'fracture.glb'); (out/'fracture.json').write_text(json.dumps(report,indent=2))

def material(out):
    d=out/'material'; d.mkdir(); rng=np.random.default_rng(SEED)
    def noise(s):
        x=gaussian_filter(rng.normal(size=(N,N)),s,mode='wrap'); return x/max(x.std(),1e-8)
    def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
    def blend(a,b,w): return a*(1-w)+b*w
    cloud,fine,grains=noise(20),noise(1.1),noise(4)
    chip=smooth(.72,1.36,cloud+.36*grains); bare=chip*smooth(.6,1.55,grains)
    rgb=blend(np.array([.022,.135,.16]),np.array([.04,.25,.27]),smooth(-1.6,1.6,cloud)[...,None]); rgb=blend(rgb,np.array([.13,.061,.025]),chip[...,None]); rgb=blend(rgb,np.array([.38,.34,.28]),bare[...,None])
    rough=blend(.35,.26,smooth(-1.6,1.6,cloud)); rough=np.clip(blend(blend(rough,.83,chip),.51,bare)+fine*.022,.08,1)
    metal=blend(blend(.04,.24,chip),.76,bare); ao=blend(1,.84,chip); h=blend(blend(0,-.00022,chip),-.00027,bare)+fine*.000013
    rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)
    dy=(np.roll(h,-1,0)-np.roll(h,1,0))*N/(2*TILE); dx=(np.roll(h,-1,1)-np.roll(h,1,1))*N/(2*TILE); norm=np.stack([-dx,dy,np.ones_like(h)],-1); norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
    for name,x in [('basecolor',rgb),('orm',np.stack([ao,rough,metal],-1)),('normal',norm*.5+.5)]: Image.fromarray(np.uint8(np.clip(x,0,1)*255+.5)).save(d/(name+'.png'))
    lo,hi=float(h.min()),float(h.max()); Image.fromarray(np.uint16((h-lo)/(hi-lo)*65535+.5)).save(d/'height.png')
    (d/'asset.json').write_text(json.dumps(dict(size=[N,N],tile_m=TILE,alpha_mode='OPAQUE',maps={k:k+'.png' for k in ['basecolor','orm','normal','height']},height={'file':'height.png','encoding':'uint16 linear','min_m':lo,'max_m':hi}),indent=2))

def audio(out):
    d=out/'audio';d.mkdir(); sr=48000;t=np.arange(round(1.2*sr))/sr
    modes={'steel':[(390,.35,.21),(870,.6,.28),(1510,.45,.20),(2720,.26,.13),(4900,.13,.075),(8100,.07,.045)],'concrete':[(95,.5,.055),(240,.4,.042),(610,.21,.025),(1290,.1,.02)],'wood':[(135,.62,.09),(270,.39,.07),(510,.19,.05),(910,.1,.035)]}
    for i,(name,aa,bb) in enumerate(AUDIO_CASES):
        rng=np.random.default_rng(SEED+i); white=rng.normal(size=len(t)); contact=signal.sosfilt(signal.butter(2,[280,9500],btype='bandpass',fs=sr,output='sos'),white)*np.exp(-t/.003)*.65
        def ring(material,scale):
            return sum(a*np.sin(2*np.pi*f*scale*t+rng.uniform(-.25,.25))*np.exp(-t/decay) for f,a,decay in modes[material])
        src=.32*ring(aa,1.15); target=.55*ring(bb,.86)
        texture=signal.sosfilt(signal.butter(2,[100,3200],btype='bandpass',fs=sr,output='sos'),white)*np.exp(-t/(.025 if bb=='steel' else .045))*.18
        attack=np.minimum(t/.00045,1); end=np.minimum((1.2-t)/.03,1); x=(src+target+contact+texture)*attack*end*.8
        np.save(d/(name+'.npy'),x)

if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True); times={}
    for f in [model,destroy,material,audio]:
        t=time.perf_counter(); f(out);times[f.__name__]=time.perf_counter()-t;print(f.__name__,times[f.__name__],flush=True)
    (out/'runtime.json').write_text(json.dumps(times,indent=2))
