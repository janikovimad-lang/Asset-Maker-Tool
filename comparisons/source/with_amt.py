"""Create the showcase using AMT's continuous sweep and GLB optimization."""
from pathlib import Path
import sys
import numpy as np
from amt.geometry import box, cylinder
from amt.organic_geometry import Curve, Profile, sweep
from amt.glb import Writer
from amt.glb_optimize import optimize
from design import CORAL, CORAL_COLOR, HOSES, HOSE_COLORS


def surface(w,name,points,radii,color,steps,sides):
    path=Curve(points,[1,0,0])
    profile=Profile([[float(t),r,r] for t,r in zip(np.linspace(0,1,len(radii)),radii)],2,'radius')
    w.add(name,sweep(path,profile,steps,sides),dict(color=color,roughness=.65))


def export(w,out):
    # No textures in this showcase: unused UV data need not be shipped.
    for mesh in w.doc['meshes']:
        for p in mesh['primitives']: p['attributes'].pop('TEXCOORD_0',None)
    raw=out.with_suffix('.raw.glb'); w.write(raw); optimize(raw,out); raw.unlink()


def coral(out):
    w=Writer()
    w.add('plinth',cylinder(.34,.08,40),dict(color=[.06,.08,.09,1],roughness=.8),[0,-.04,0])
    for name,p,r in CORAL:
        surface(w,name,p,r,CORAL_COLOR,18 if name=='trunk' else 14,20 if name=='trunk' else 12)
    export(w,out/'coral.glb')


def hoses(out):
    w=Writer(); steel=dict(color=[.42,.46,.49,1],metallic=.8,roughness=.3)
    for name,p,r in HOSES:
        i=int(name[-1]); surface(w,name,p,r,HOSE_COLORS[i],22,14)
        for j,q in enumerate([p[0],p[-1]]):
            w.add(f'{name}_collar_{j}',cylinder(.059,.09,16),steel,q)
            w.add(f'{name}_nut_{j}',cylinder(.071,.025,6),steel,np.array(q)+[0,-.03 if j==0 else .03,0])
    for y,x in [(.05,0),(1.04,.20)]:
        w.add(f'rail_{y}',box([.83,.08,.18],.008,1),steel,[x,y,0])
    export(w,out/'hoses.glb')

if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);coral(out);hoses(out)
