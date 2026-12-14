"""Independent NumPy/trimesh implementation: indexed tapered polygonal sweeps."""
from pathlib import Path
import sys
import itertools
import numpy as np
import trimesh as tm
from scipy.interpolate import PchipInterpolator
from design import CORAL, CORAL_COLOR, HOSES, HOSE_COLORS


def material(color,metal=0,rough=.65):
    return tm.visual.material.PBRMaterial(baseColorFactor=color,metallicFactor=metal,roughnessFactor=rough)


def add(scene,name,mesh,mat,position=None):
    mesh.visual=tm.visual.TextureVisuals(material=mat)
    transform=np.eye(4)
    if position is not None:transform[:3,3]=position
    scene.add_geometry(mesh,geom_name=name,transform=transform)


def tapered_path(points,radii,sides=32,subdivisions=5):
    # Subdivide each straight station span; shared rings and smooth vertex normals.
    stations=np.asarray(points); lengths=np.linalg.norm(np.diff(stations,axis=0),axis=1)
    knots=np.r_[0,np.cumsum(lengths)];knots/=knots[-1]
    t=np.concatenate([np.linspace(a,b,subdivisions,endpoint=False) for a,b in zip(knots[:-1],knots[1:])]+[np.array([1.])])
    centers=np.column_stack([np.interp(t,knots,stations[:,i]) for i in range(3)])
    radii=PchipInterpolator(np.linspace(0,1,len(radii)),radii)(t)
    tangent=np.gradient(centers,axis=0); tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
    # Project a reference axis onto each cross section, with a robust fallback.
    axis=np.tile([1.,0,0],(len(t),1)); near=np.abs(tangent[:,0])>.94;axis[near]=[0,0,1.]
    u=axis-(axis*tangent).sum(1)[:,None]*tangent;u/=np.linalg.norm(u,axis=1,keepdims=True)
    v=np.cross(tangent,u); angles=np.arange(sides)*2*np.pi/sides
    rings=centers[:,None]+radii[:,None,None]*(np.cos(angles)[None,:,None]*u[:,None]+np.sin(angles)[None,:,None]*v[:,None])
    vertices=np.vstack([rings.reshape(-1,3),centers[0],centers[-1]])
    faces=[]
    for i in range(len(t)-1):
        for j in range(sides):
            a=i*sides+j;b=i*sides+(j+1)%sides;c=a+sides;d=b+sides
            faces.extend([(a,b,c),(b,d,c)])
    for j in range(sides):
        k=(j+1)%sides; last=(len(t)-1)*sides
        faces.extend([(len(vertices)-2,k,j),(len(vertices)-1,last+j,last+k)])
    mesh=tm.Trimesh(vertices,faces,process=True);mesh.fix_normals()
    return tm.graph.smooth_shade(mesh,angle=np.radians(42),facet_minarea=None)


def cylinder(radius,height,sections):
    m=tm.creation.cylinder(radius=radius,height=height,sections=sections)
    m.apply_transform(tm.geometry.align_vectors([0,0,1],[0,1,0]));return tm.graph.smooth_shade(m,angle=np.radians(40),facet_minarea=None)


def rounded_box(size,r):
    offsets=tm.creation.icosphere(subdivisions=2,radius=r).vertices
    corners=np.array(list(itertools.product([-1,1],repeat=3)))*(np.array(size)/2-r)
    mesh=tm.convex.convex_hull((corners[:,None]+offsets).reshape(-1,3))
    return tm.graph.smooth_shade(mesh,angle=np.radians(40),facet_minarea=None)


def export(scene,out):
    out.write_bytes(tm.exchange.gltf.export_glb(scene,include_normals=True))


def coral(out):
    scene=tm.Scene();add(scene,'plinth',cylinder(.34,.08,40),material([.06,.08,.09,1],rough=.8),[0,-.04,0])
    for name,p,r in CORAL:add(scene,name,tapered_path(p,r),material(CORAL_COLOR))
    export(scene,out/'coral.glb')


def hoses(out):
    scene=tm.Scene();steel=material([.42,.46,.49,1],.8,.3)
    for i,(name,p,r) in enumerate(HOSES):
        add(scene,name,tapered_path(p,r),material(HOSE_COLORS[i]))
        for j,q in enumerate([p[0],p[-1]]):
            add(scene,f'{name}_collar_{j}',cylinder(.059,.09,16),steel,q)
            add(scene,f'{name}_nut_{j}',cylinder(.071,.025,6),steel,np.array(q)+[0,-.03 if j==0 else .03,0])
    for y,x in [(.05,0),(1.04,.20)]:add(scene,f'rail_{y}',rounded_box([.83,.08,.18],.008),steel,[x,y,0])
    export(scene,out/'hoses.glb')

if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);coral(out);hoses(out)
