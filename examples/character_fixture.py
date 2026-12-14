"""Synthetic technical fixture only: a weighted panel with one authored morph and clip."""
from pathlib import Path
import sys
import numpy as np
from amt.glb import Writer
from amt.geometry import box


def create(path, bad_joint=False, bad_weight=False, integer_weights=False):
    w=Writer(); mesh=box([.25,.4,.12],.02,2); node=w.add('test_panel',mesh,{'name':'panel','color':[.20,.34,.50,1]});n=len(mesh.positions)
    def raw(a,component,kind,normalized=False):
        a=np.asarray(a);v=w.view(a.tobytes(),None if kind=='MAT4' else 34962); spec={'bufferView':v,'componentType':component,'count':len(a),'type':kind}
        if normalized:spec['normalized']=True
        w.doc['accessors'].append(spec);return len(w.doc['accessors'])-1
    j=np.zeros((n,4),dtype='u1');j[:,1]=1;j[0,0]=4 if bad_joint else 0
    weight=np.zeros((n,4),dtype=np.float32);weight[:,0]=.75;weight[:,1]=.25
    if bad_weight:weight[0,0]=.1
    attrs=w.doc['meshes'][0]['primitives'][0]['attributes'];attrs['JOINTS_0']=raw(j,5121,'VEC4')
    if integer_weights:attrs['WEIGHTS_0']=raw(np.round(weight*255).astype('u1'),5121,'VEC4',True)
    else:attrs['WEIGHTS_0']=w.accessor(weight,'weights',34962)
    delta=mesh.positions.copy()*0;delta[:,0]=mesh.positions[:,0]*.2
    w.doc['meshes'][0]['primitives'][0]['targets']=[{'POSITION':w.accessor(delta,'position',34962)}];w.doc['meshes'][0]['extras']={'targetNames':['width']};w.doc['meshes'][0]['weights']=[0.0]
    w.doc['nodes'][node]['skin']=0;w.doc['nodes'] += [{'name':'root_joint','children':[2]},{'name':'upper_joint','translation':[0,.15,0]}];w.doc['scenes'][0]['nodes'].append(1)
    mats=np.tile(np.eye(4,dtype='<f4'),(2,1,1));mats[1,3,1]=-.15
    w.doc['skins']=[{'joints':[1,2],'skeleton':1,'inverseBindMatrices':raw(mats,5126,'MAT4')}];w.translation_clip('test_motion',2,[0,1],[[0,.15,0],[0,.18,0]])
    w.write(path)

def accessory(path):
    w=Writer();w.add('visor_plate',box([.25,.09,.055],.012,3),{'name':'plate','color':[.09,.24,.31,1],'metallic':.35,'roughness':.3});w.write(path)

if __name__=='__main__':
    dest=Path(sys.argv[1]);create(dest)
    if len(sys.argv)>2: accessory(Path(sys.argv[2]))
