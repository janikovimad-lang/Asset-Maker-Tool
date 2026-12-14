import json
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from amt.data_core import Field, export_field, surface_mask, displace_vertices
from amt.common import AssetError, Context
from amt.discovery import describe_operation, search_operations
from amt.surface_fields import evaluate_fields
from amt.universal_material import compose
from amt.material_fields import Surface, height_normal
from amt.volume_fields import GasGrid
from amt.effect_layers import VolumeLayer
from amt.effect_composition import audit_effect
from amt.project import build, ProjectDocument
from amt.quality import audit
from amt.volume_render import render_volume


def test_complete_semantic_contracts():
    g=json.loads((Path(__file__).parents[1]/'amt'/'authoring_guidance.json').read_text())
    assert len(g['python'])==len(g['operation_contracts'])==g['counts']['python_operations']
    assert set(g['python'])==set(g['operation_contracts'])
    for key,v in g['python'].items():
        c=g['operation_contracts'][key]
        assert set(c['parameter_contracts'])=={p['name'] for p in v['parameters']}
        assert all(len(s)>3 for s in c['parameter_contracts'].values())
        assert c['outputs'] and len(c['return_contract'])>10 and c['purpose'] and c['compatibility']
    d=describe_operation('amt.audio_loudness.master_buffer',brief=True)
    assert 'int32' in d['return_contract'] and 'pcm_samples' in d['outputs']
    r=search_operations('in:scalar_field',limit=30)
    assert r['total_matches']>=4 and all('scalar_field' in x['inputs'] for x in r['operations'])
    assert any(x['operation']=='amt.geometry.box' for x in search_operations('out:mesh box')['operations'])
    assert search_operations('in:nonexistent_family')['total_matches']==0


def test_grid_coordinates_and_immutable_data():
    x,y=np.indices((6,7));f=Field(2*x+3*y,(0,0),(1,1),('x','y'))
    assert f.sample([2.5,1.5],points_axes=('y','x'))==pytest.approx(10.5)
    assert f.sample([2.4,1.4],points_axes=('y','x'),order=0)==8
    assert f.sample([-1.,2.],boundary='constant')==0
    assert f.sample(np.empty((0,2))).shape==(0,)
    with pytest.raises(ValueError):f.values.setflags(write=True)
    with pytest.raises(AssetError):f.sample([0,0],points_axes=('y','z'))
    p=np.array([[2.5,1.5]]);np.testing.assert_allclose(displace_vertices(p,np.array([[0,1.]]),f,points_axes=('y','x')),[[2.5,12.]])
    np.testing.assert_allclose(surface_mask(f,p,high=21,points_axes=('y','x')),[.5])


def test_periodic_gradient_and_midpoint_transport():
    n=64;y,x=np.indices((n,n));origin=(-1.,-1.);spacing=(2/(n-1),)*2
    yy,xx=y*spacing[0]-1,x*spacing[1]-1
    f=Field(xx,origin,spacing,('y','x'),'m')
    velocity=f.with_values(np.stack((xx,-yy),-1),'m/s')
    # Backtrace of rotation: x_old=x*cos(dt)+y*sin(dt).
    dt=.25;expected=xx*np.cos(dt)+yy*np.sin(dt);inside=xx**2+yy**2<.4
    e=f.advect(velocity,dt);m=f.advect(velocity,dt,method='midpoint')
    assert np.mean(abs(m.values[inside]-expected[inside]))<.15*np.mean(abs(e.values[inside]-expected[inside]))
    w=Field(np.tile(np.sin(np.arange(n)*2*np.pi/n),(n,1)),(0,0),(1,1),('y','x'))
    grad=w.gradient(boundary='grid-wrap');assert grad.values[0,0,1]==pytest.approx(np.sin(2*np.pi/n))


def test_shared_material_field_disk_memory_and_geometry(tmp_path):
    y,x=np.indices((16,16));f=Field(x/15,(0,0),(1/15,1/15),('y','x'))
    export_field(tmp_path/'shared',f)
    out=tmp_path/'direct';out.mkdir();ctx=Context(tmp_path,out,{})
    spec={'kind':'shared','name':'damage','axes':['y','x'],'origin':[0,0],'span':[1,1],'range':[0,1]}
    vals,desc=evaluate_fields(ctx,{'d':spec},64,1.,shared_fields={'damage':f})
    t=(np.arange(64)+.5)/64
    np.testing.assert_allclose(vals['d'],np.broadcast_to(t,(64,64)),atol=1e-7)
    p={'size':64,'tile_m':1.,'fields':{'damage':{**{k:v for k,v in spec.items() if k!='name'},'file':'shared/field.json','license':'original test field'}},'base':{'surface':{'color':[.2,.2,.2],'height_mm':{'field':'damage','range':[0,20]}}},'layers':[{'mask':'damage','surface':{'color':[.8,.1,.1],'roughness':.3}}]}
    root=tmp_path/'build';m=build(ProjectDocument(tmp_path,{'schema':1,'assets':[{'id':'sharedmat','kind':'material.compose','params':p}]}),root)['assets'][0]['metadata']
    assert m['normal_boundary']=='nearest' and audit(root)['summary']['error']==0
    base=root/'assets/sharedmat';h=np.asarray(Image.open(base/'height.png'))/65535*(m['height']['max_m']-m['height']['min_m'])+m['height']['min_m']
    q=np.stack(np.meshgrid(t,t,indexing='ij'),axis=-1)
    np.testing.assert_allclose(h,.02*surface_mask(f,q),atol=4e-7)
    normals=np.asarray(Image.open(base/'normal.png'))/127.5-1
    assert np.max(abs(normals-height_normal(h,1,boundary='nearest')))<.008
    (tmp_path/'shared'/'field.bin').write_bytes(b'bad')
    with pytest.raises(AssetError):evaluate_fields(ctx,p['fields'],64,1.)


def test_independent_normal_detail_survives_material_recomposition(tmp_path):
    # Known independent, forward-facing normal on an explicitly flat surface.
    src=tmp_path/'source';src.mkdir();out=tmp_path/'dest';out.mkdir()
    n=64;s=np.ones((n,n));normal=np.broadcast_to([.6,0,.8],(n,n,3)).copy()
    meta=Surface(np.full((n,n,3),.2),s*.6,s*0,s,np.zeros_like(s),normal).publish(Context(tmp_path,src,{}),1.,{'method':'fixture'})
    entry={'metadata':meta,'files':[]}
    m=compose(Context(tmp_path,out,{'source':entry}),{'base':{'material':'source'},'size':64,'tile_m':1.})
    assert m['surface_authoring']['independent_normal_detail'] and not m['normal_from_height']
    got=np.asarray(Image.open(out/'normal.png'))/127.5-1
    np.testing.assert_allclose(got,np.broadcast_to(normal,got.shape),atol=.012)


def test_shared_gas_inputs_resample_axes_and_volume_layer():
    n=16;g=GasGrid(n,12,'smoke');b=GasGrid(n,12,'smoke');a=GasGrid(n,12,'smoke')
    # Field in reversed x/y/z order with x-directed force and nonuniform source.
    values=np.zeros((8,8,8,3));values[...,0]=1
    source=np.ones((8,8,8));sp=(2/7,)*3
    f=Field(values,(-1,)*3,sp,('x','y','z'));d=Field(source,(-1,)*3,sp,('x','y','z'))
    g.step(.03,0,force=f,density_source=d)
    # Explicit native array representation must agree.
    force=g._external(f,True);assert np.max(abs(force[0]))==0 and np.max(force[2])==1
    b.step(.03,0,force=force,density_source=g._external(d))
    np.testing.assert_allclose(b.density,g.density);np.testing.assert_allclose(b.velocity,g.velocity)
    a.step(.03,0);assert g.density.sum()>a.density.sum()
    layer=VolumeLayer({'type':'volume','grid':24,'density':0,'temperature':0},2);layer.step(.03,0,density_source=d);assert layer.grid.density.sum()>0
    a,em=render_volume(g.density,g.heat,'smoke',32);assert a.size==(32,32) and em.size==(32,32)
    with pytest.raises(AssetError):render_volume(-g.density,g.heat,'smoke',32)


def test_periodic_vfx_seam_diagnostics(tmp_path):
    root=tmp_path/'build';p={'layers':[{'type':'planar','shape':'cloud','flow':[.2,.1]}],'size':64,'frames':12,'playback':'periodic'}
    m=build(ProjectDocument(tmp_path,{'schema':1,'assets':[{'id':'effect','kind':'vfx.compose','params':p}]}),root)['assets'][0]['metadata']
    r,_=audit_effect(root/'assets/effect',m);assert r['temporal_delta']['seam']>=0
    assert audit(root)['summary']['error']==0
