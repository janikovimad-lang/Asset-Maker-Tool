"""General effect controls and actual atlas/metadata checks."""
import json
from copy import deepcopy
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from amt.common import AssetError, json_write
from amt.effect_layers import PlanarLayer,VolumeLayer,curve,over,empty
from amt.effect_composition import audit_effect
from amt.project import build,package,verify
from amt.quality import audit
from amt.delivery import deliver


def planar(**p):return {'type':'planar','shape':'ellipse',**p}
def volume(**p):return {'type':'volume','grid':24,**p}
def request(tmp,kind,params):
    p=tmp/'request.json';json_write(p,{'schema':1,'assets':[{'id':'sample','kind':kind,'params':params}]});return p

def params(layers,**p):return {'layers':layers,'size':48,'frames':8,'columns':4,'duration':.8,'substeps':2,**p}

def crops(base,m,key='file'):
    fn=m['file'] if key=='file' else m['views']['front']['emission']
    with Image.open(base/fn) as im:return [np.asarray(im.crop((x,y,x+w,y+h))) for x,y,w,h in [r['xywh'] for r in m.get('frames',m.get('sprites'))]]


def test_over_analytic():
    a=empty(2);r=np.zeros((2,2,3));r[...,0]=.6;b=np.zeros_like(r);b[...,2]=.5
    c,alpha,e=over((r,np.full((2,2),.6),r),(b,np.full((2,2),.5),b));assert np.allclose(c,[.3,0,.5]);assert np.allclose(alpha,.8);assert np.allclose(e,c)
    assert np.allclose(over(a,(r,np.full((2,2),.6),r))[0],r)

@pytest.mark.parametrize('shape',['ellipse','streak','ring','plume','cloud'])
def test_shapes(shape):
    p=PlanarLayer(planar(shape=shape,noise=0,warp=0,emission=2),64,4);c,a,e=p.render(.5)
    assert np.isfinite(c).all() and np.isfinite(e).all();assert a.max()>.6 and (a>=0).all() and (a<=1).all();assert np.max(c-a[...,None])<=1e-6
    if shape=='ring':assert a[32,32]<.1


def test_envelope_motion_and_scale():
    p=PlanarLayer(planar(center=[-.35,0],end_center=[.35,0],scale=[.15,.2],end_scale=[.3,.4],noise=0,warp=0,envelope=[[0,0],[.2,1],[.8,1],[1,0]]),80,2)
    assert not p.render(0)[1].any() and not p.render(1)[1].any();a=p.render(.2)[1];b=p.render(.8)[1];assert b.sum()>a.sum();assert np.sum(a*p.x)/a.sum()<0<np.sum(b*p.x)/b.sum()


def test_temporal_field_repeatable():
    p=PlanarLayer(planar(flow=[.2,-.8]),64,5);q=PlanarLayer(planar(flow=[.2,-.8]),64,5)
    a=p.render(.4)[1];b=p.render(.401)[1];assert np.array_equal(a,q.render(.4)[1]);assert 0<np.mean(abs(a-b))<.015;assert np.mean(abs(a-p.render(.8)[1]))>.001


def test_volume_controls():
    a=VolumeLayer(volume(density=4,temperature=8,emission=3),8);b=VolumeLayer(volume(density=0,temperature=0),8)
    for i in range(8):a.step(.05,i/8);b.step(.05,i/8)
    assert a.grid.density.sum()>0 and a.grid.heat.sum()>0 and np.isfinite(a.grid.velocity).all();assert not b.grid.density.any()
    r,alpha,e=a.render(.5,48);assert alpha.max()>0 and e.max()>0;assert not b.render(.5,48)[1].any()
    a.ext*=2;assert a.render(.5,48)[1].sum()>alpha.sum()


def test_hybrid_export_and_audit(tmp_path):
    p=request(tmp_path,'vfx.compose',params([volume(emission=2,envelope=[[0,0],[.2,1],[.8,1],[1,0]]),planar(shape='ring',envelope=[[0,0],[.3,1],[1,0]])],emission=True));r=build(p,tmp_path/'build');base=tmp_path/'build/assets/sample';m=r['assets'][0]['metadata'];ims=crops(base,m);ems=crops(base,m,'emission')
    assert len(ims)==len(ems)==8;assert not ims[0][...,3].any() and not ims[-1][...,3].any();assert not ems[0].any() and not ems[-1].any();assert max(e.max() for e in ems)>0
    assert all(not a[0,:,3].any() and not a[-1,:,3].any() and not a[:,0,3].any() and not a[:,-1,3].any() for a in ims)
    assert audit(tmp_path/'build')['summary']['error']==0;assert m['effect_authoring']['playback_duration_s']==8/24
    bad=deepcopy(m);bad['effect_authoring']['frame_metrics'][2]['alpha_peak']+=1
    with pytest.raises(AssetError,match='metric mismatch'):audit_effect(base,bad)


def test_particle_variants(tmp_path):
    p=request(tmp_path,'particle.compose',{'size':48,'variants':6,'layers':[planar(shading=.8,emission=2)],'emission':True});r=build(p,tmp_path/'a');q=build(p,tmp_path/'b');assert r==q
    m=r['assets'][0]['metadata'];ims=crops(tmp_path/'a/assets/sample',m);assert len({a.tobytes() for a in ims})==6 and all(a[...,3].max()>50 for a in ims);assert len(m['effect_authoring']['variations'])==6
    assert audit(tmp_path/'a')['summary']['error']==0;package(tmp_path/'a',tmp_path/'a.zip',['sample']);package(tmp_path/'b',tmp_path/'b.zip',['sample']);assert (tmp_path/'a.zip').read_bytes()==(tmp_path/'b.zip').read_bytes()


def test_edge_end_review(tmp_path):
    f=request(tmp_path,'vfx.compose',params([planar(scale=[1.4,1.4],noise=0,warp=0)]));build(f,tmp_path/'a');r=audit(tmp_path/'a')['assets'][0];assert r['status']=='review';assert any('border' in w for w in r['warnings']);assert any('final frame' in w for w in r['warnings'])

@pytest.mark.parametrize('layer',[{},planar(shape='bad'),planar(scale=[0,.2]),planar(envelope=[[0,1],[.4,1],[.3,0],[1,0]]),planar(envelope=[[.1,1],[1,0]]),planar(color=[1,0,2]),planar(noise=-1),planar(emission=9),planar(foo=1),volume(grid=100),volume(source_radius=[0,.3,.3]),volume(extinction=0)])
def test_invalid_layers(tmp_path,layer):
    f=request(tmp_path,'vfx.compose',params([layer]));out=tmp_path/'out'
    with pytest.raises(AssetError):build(f,out)
    assert not out.exists()

@pytest.mark.parametrize('p',[{'layers':[]},{'layers':[planar()]*13},{'layers':[volume()]*3},{'layers':[volume()], 'duration':5,'frames':4,'substeps':1},{'layers':[planar()], 'emission':'yes'},{'layers':[planar(opacity=0)]},{'layers':[planar()],'size':512,'frames':64,'columns':32}])
def test_invalid_build(tmp_path,p):
    f=request(tmp_path,'vfx.compose',params([planar()],**{k:v for k,v in p.items() if k!='layers'})|{'layers':p['layers']});out=tmp_path/'out'
    with pytest.raises(AssetError):build(f,out)
    assert not out.exists()


def test_particle_volume_rejected(tmp_path):
    f=request(tmp_path,'particle.compose',{'layers':[volume()]});
    with pytest.raises(AssetError):build(f,tmp_path/'out')
