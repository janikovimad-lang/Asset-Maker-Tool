"""AMT authoring path. The original toolkit is imported, not modified."""
import sys, time, json
from pathlib import Path
import numpy as np
from amt import geometry as g, atelier, fracture, patina, foley
from amt.glb import Writer
from amt.material_fields import periodic_noise, smoothstep
from amt.audio_graph import export_stems
from design import *

def mat(c): return dict(color=[*c[:3],1],metallic=c[3],roughness=c[4])
class Adapter:
    def __init__(self): self.w=Writer(); self.i=0
    def add(self,name,m,c): self.i+=1; atelier.add_to(self.w,f'{name}_{self.i}',m,mat(COLORS[c] if isinstance(c,str) else c))
    def box(self,name,size,pos,c,bevel,angle=0): self.add(name,g.box(size,bevel,2).rotated(g.rotation_xyz([0,np.degrees(angle),0])).moved(pos),c)
    def revolve(self,name,profile,pos,c,segments=48,axis='y'):
        rot={'x':[0,0,-90],'y':[0,0,0],'z':[90,0,0]}[axis]
        # AMT lathe expects exterior contours to ascend along +Y.
        p=np.asarray(profile); area=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
        if area<0: p=p[::-1]
        self.add(name,g.lathe(p.tolist(),segments).rotated(g.rotation_xyz(rot)).moved(pos),c)
    def cyl(self,name,r,h,pos,c,segments=48,axis='y'): self.revolve(name,[(0,-h/2),(r,-h/2),(r,h/2),(0,h/2)],pos,c,segments,axis)
    def pipe(self,name,points,r,wall,bend,c): self.add(name,g.pipe(points,r,wall,bend,24),c)

def model(out):
    a=Adapter(); valve(a); a.w.write(out/'valve.glb')

def destroy(out):
    src=g.box([1,1,1]); parts=fracture.partition(src,FRACTURE_SITES,tile=.25)
    report=[]; a=Adapter()
    for k,p in parts.items():
        m=p.measure(); center=np.array(m['center']); report.append(dict(id=k,**m))
        for slot,col in [('outside',OUTSIDE),('inside',INSIDE)]:
            sel=atelier.select(p.mesh,slots=p.slots,slot=slot)
            if sel.faces.any(): a.add(f'fragment_{k}_{slot}',atelier.split(sel).moved(center*.65),col)
    a.w.write(out/'fracture.glb'); (out/'fracture.json').write_text(json.dumps(report,indent=2))

def material(out):
    rng=np.random.default_rng(SEED); cloud=periodic_noise(rng,N,20); fine=periodic_noise(rng,N,1.1); grains=periodic_noise(rng,N,4)
    s=patina.finish(N,[.022,.135,.16],.35,.04)
    s=patina.paint(s,smoothstep(-1.6,1.6,cloud),color=[.04,.25,.27],roughness=.26)
    chip=smoothstep(.72,1.36,cloud+.36*grains)
    s=patina.paint(s,chip,color=[.13,.061,.025],metallic=.24,roughness=.83,ao=.84,height=-.00022)
    bare=chip*smoothstep(.6,1.55,grains)
    s=patina.paint(s,bare,color=[.38,.34,.28],metallic=.76,roughness=.51,height=-.00027)
    s.height+=fine*.000013; s.roughness=np.clip(s.roughness+fine*.022,.08,1)
    from amt.common import Context
    d=out/'material'; d.mkdir()
    meta=s.publish(Context(d.parent,d,{}),TILE,{'method':'AMT layered patina study'})
    (d/'asset.json').write_text(json.dumps(meta,indent=2))

def audio(out):
    d=out/'audio'; d.mkdir()
    for i,(name,aa,bb) in enumerate(AUDIO_CASES):
        src=foley.body(aa,form='solid',size=.23)
        target=foley.body(bb,form='plate' if bb=='steel' else 'block',size=.65,support='fixed')
        sound=foley.contact(src,target,action='impact',force=.8,duration=1.2,seed=SEED+i,secondary=False)
        # Export original floating-point mix for the shared peak-level master.
        np.save(d/(name+'.npy'),sound.mix()); export_stems(d/(name+'_stems'),sound.layers)

if __name__=='__main__':
    out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True); times={}
    for f in [model,destroy,material,audio]:
        t=time.perf_counter(); f(out); times[f.__name__]=time.perf_counter()-t; print(f.__name__,times[f.__name__],flush=True)
    (out/'runtime.json').write_text(json.dumps(times,indent=2))
