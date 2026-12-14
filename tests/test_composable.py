import json
from pathlib import Path
import subprocess
import shutil
import numpy as np
import pytest
from PIL import Image
from amt.common import AssetError
from amt.data_core import Field, surface_mask, displace_vertices, export_field, load_field, crossfade_frames
from amt.audio_graph import render_graph, export_stems
from amt.audio_dsp import read_source
from amt.fluid_motion import properties, simulate_pool, pool_config
from amt.liquid_fields import path_velocity, particle_step, deposit_particles
from amt.volume_fields import GasGrid
from amt.bridge_data import pack_scalar16, shader_parameters
from amt.integration import export_bridge, verify_bridge
from amt.project import ProjectDocument, build
from amt.quality import audit
from amt.discovery import search_operations, describe_operation
from amt.cli import main


def test_data_field_coordinates_and_material_geometry(tmp_path):
    z,y,x=np.indices((4,5,6));v=z+2*y+3*x
    f=Field(v,(0.,0.,0.),(.5,1.,2.),('z','y','x'),'m')
    p=np.array([[.25,1.5,4.],[.5,2.,2.]])
    np.testing.assert_allclose(f.sample(p),[9.5,8])
    np.testing.assert_allclose(f.gradient().values,np.broadcast_to([2.,2.,1.5],v.shape+(3,)))
    np.testing.assert_allclose(surface_mask(f,p,high=10),[.95,.8])
    np.testing.assert_allclose(displace_vertices(p,np.tile([0,1,0],(2,1)),f),p+np.array([[0,9.5,0],[0,8,0]]))
    meta=export_field(tmp_path/'f',f);g=load_field(tmp_path/'f');np.testing.assert_array_equal(g.values,f.values);assert g.axes==f.axes and meta['max_abs_conversion_error']==0
    path=tmp_path/'f'/'field.bin';a=bytearray(path.read_bytes());a[0]^=1;path.write_bytes(a)
    with pytest.raises(AssetError):load_field(tmp_path/'f')


def test_field_transport_and_seam():
    y,x=np.indices((4,6));f=Field(x,(0,0),(1,1),('y','x'));v=f.with_values(np.broadcast_to([0,1],(4,6,2)),unit='m/s')
    np.testing.assert_allclose(f.advect(v,1).values[:,1:],f.values[:,:-1])
    a=np.arange(20).reshape(10,2);b=crossfade_frames(a,3);assert b.shape==(7,2);np.testing.assert_array_equal(b[0],a[-3]);np.testing.assert_array_equal(b[2],a[2]);np.testing.assert_array_equal(b[-1],a[-4])


def test_graph_am_fm_filter_stems_and_cycles(tmp_path):
    nodes={'mod':{'op':'oscillator','params':{'hz':5}},'carrier':{'op':'oscillator','inputs':['mod'],'params':{'hz':440,'fm_hz':100}},'noise':{'op':'synth','params':{'type':'noise','design':{'band_hz':[100,1000]}}},'low':{'op':'filter','inputs':['noise'],'params':{'type':'lowpass','hz':400}},'echo':{'op':'delay','inputs':['carrier'],'params':{'seconds':.02,'wet':.3}},'mix':{'op':'mix','inputs':['echo','low']}}
    out=render_graph(nodes,['echo','low','mix'],duration=.5,seed=12)
    np.testing.assert_allclose(out['echo']+out['low'],out['mix']);np.testing.assert_array_equal(render_graph(nodes,['mix'],duration=.5,seed=12)['mix'],out['mix'])
    report=export_stems(tmp_path/'stems',{'echo':out['echo'],'low':out['low']})
    recovered=read_source(tmp_path/'stems'/'echo.wav')+read_source(tmp_path/'stems'/'low.wav')
    np.testing.assert_allclose(recovered,out['mix']*report['gain'],atol=2e-7)
    with pytest.raises(AssetError):render_graph({'a':{'op':'mix','inputs':['b']},'b':{'op':'mix','inputs':['a']}},['a'],duration=.1)


def test_compose_stems_tracked_and_audited(tmp_path):
    manifest={'schema':1,'assets':[{'id':'tone','kind':'audio.compose','params':{'duration':.6,'variants':2,'export_stems':True,'layers':[{'name':'one','type':'harmonic','design':{'frequency_hz':100}},{'name':'two','type':'noise','duration':.2,'offset_s':.1,'gain_db':-10}]}}]}
    out=tmp_path/'out';m=build(ProjectDocument(tmp_path,manifest),out);assert len(m['assets'][0]['metadata']['stems'])==2
    for group in m['assets'][0]['metadata']['stems']:
        assert len(group['stems'])==2 and all(s['frames']==28800 for s in group['stems'])
    assert audit(out)['summary']['error']==0
    exp=export_bridge(out,tmp_path/'web','javascript',bindings={'tone':{'asset':'tone','roles':['stem_1_one']}})
    assert exp['assets']['tone']['roles']['stem_1_one']['pre_master']


def test_path_field_changes_and_loops():
    a=properties({'viscosity_pa_s':.001,'speed_m_s':2,'turbulence':.9});b=properties({'viscosity_pa_s':100,'speed_m_s':2,'turbulence':.9});x=path_velocity(32,0,a,7);y=path_velocity(32,0,b,7)
    assert np.std(x[...,0])>np.std(y[...,0]);assert not np.array_equal(x,y);assert not np.array_equal(x,path_velocity(32,.25,a,7));np.testing.assert_array_equal(x,path_velocity(32,1,a,7));assert abs(x[...,1].mean()-2)<1e-10


def test_obstacles_and_pool_redistribution():
    p={'extent_m':[1,1],'source_uv':[.22,.5],'source_radius_m':.1,'inflow_m3_s':.006,'capacity_m3':.009,'max_depth_m':.02,'mobility_m2_s':.03,'obstacles_uv':[[[.46,0],[.54,0],[.54,1],[.46,1]]],'bed_m':np.zeros((32,32)).tolist()}
    q=properties({});_,mask,*_=pool_config(p,32)
    a=simulate_pool(p,q,32,8,1.5);b=simulate_pool({**p,'spill_policy':'redistribute'},q,32,8,1.5)
    for h in b[1]:assert np.all(h[~mask]==0) and np.all(h[:,18:]==0) and h.min()>=0 and h.max()<=p['max_depth_m']+1e-12
    assert b[3][-1]['volume_m3']>=a[3][-1]['volume_m3']-1e-12
    for r in b[3]:assert abs(r['injected_m3']-r['drained_m3']-r['overflow_m3']-r['volume_m3'])<1e-12


def test_particles_obstacle_and_deposit():
    field=Field(np.broadcast_to([0.,2.],(16,16,2)),(0,0),(.1,.1),('y','x'),'m/s');mask=np.zeros((16,16),bool);mask[:,8]=True
    p=np.array([[.5,.4],[.6,.4]]);q,v=particle_step(p,np.zeros_like(p),field,.4,obstacles=mask)
    assert np.all(q[:,1]<.8) and np.all(v==0);d=deposit_particles(q,field,weights=[.2,.3]);assert d.values.sum()==pytest.approx(.5)


def test_vfx_external_fields():
    a=GasGrid(16,1,'smoke');b=GasGrid(16,1,'smoke');force=np.zeros_like(b.velocity);force[2,5:9,5:9,5:9]=1;source=np.zeros_like(b.density);source[5:9,5:9,5:9]=1
    a.step(.03,0);b.step(.03,0,force=force,density_source=source)
    assert b.density.sum()>a.density.sum() and np.max(np.abs(b.velocity-a.velocity))>0


def test_bridge_lossless_scalar_and_shader(tmp_path):
    spec={'size_px':[4,8],'rects':[{'xywh':[1,2,2,3]}],'scale':.5,'offset':-.1};assert shader_parameters(spec)['rects_xywh']==[[1,2,2,3]]
    a=np.arange(65536,dtype=np.uint16).reshape(256,256);Image.fromarray(a).save(tmp_path/'a.png');pack_scalar16(tmp_path/'a.png',tmp_path/'b.png');r=np.asarray(Image.open(tmp_path/'b.png')).astype(np.uint16);np.testing.assert_array_equal(r[...,0]*256+r[...,1],a)
    manifest={'schema':1,'assets':[{'id':'water','kind':'fluid.compose','params':{'mode':'channel','path':{'points':[[0,0,0],[0,0,1]],'width_m':.2,'depth_m':.05},'appearance':{'displacement_m':.05},'size':32,'frames':4}}]}
    out=tmp_path/'out';build(ProjectDocument(tmp_path,manifest),out);assert audit(out)['summary']['error']==0
    dest=tmp_path/'bridge';m=export_bridge(out,dest,'godot',portable_scalars=True,bindings={'water':{'asset':'water','roles':['ripple','flow']}});r=m['assets']['water']['roles']['ripple'];assert r['portable_scalar']['original_bits']==16;assert (dest/'amt_bridge.gdshaderinc').exists();assert verify_bridge(dest)['valid']
    (dest/r['portable_scalar']['path']).write_bytes(b'bad')
    with pytest.raises(AssetError):verify_bridge(dest)


def test_discovery_operation_contract(capsys):
    r=search_operations('velocity',limit=2);assert r['total_matches']>=2 and len(r['operations'])==2
    d=describe_operation('amt.audio_graph.render_graph');assert 'amt.audio_graph.export_stems' in d['compatible_next']
    assert main(['overview','--operations','--query','particle','--limit','2'])==0;assert len(json.loads(capsys.readouterr().out)['operations'])==2


def test_js_field_decoder(tmp_path):
    node=shutil.which('node')
    if not node:pytest.skip('Node unavailable')
    field=Field(np.arange(6.).reshape(2,3),(0,0),(1,1),('y','x'));export_field(tmp_path/'f',field)
    helper=Path(__file__).resolve().parents[1]/'amt'/'bridge_helpers'/'amt_bridge.mjs';script=tmp_path/'read.mjs';script.write_text(f'''import assert from 'node:assert/strict';import {{readFileSync}} from 'node:fs';import {{decodeField,decodePacked16,shaderParameters}} from {json.dumps(helper.as_uri())};const m=JSON.parse(readFileSync(new URL('./f/field.json',import.meta.url)));const b=readFileSync(new URL('./f/field.bin',import.meta.url));assert.deepEqual([...decodeField(m,b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)).values],[0,1,2,3,4,5]);for(let v=0;v<65536;v++)assert.ok(Math.abs(decodePacked16((v>>8)/255,(v&255)/255)*65535-v)<1e-8);assert.deepEqual(shaderParameters({{rects:[{{xywh:[0,1,2,3]}}]}}).rects_xywh,[[0,1,2,3]]);''');subprocess.run([node,str(script)],check=True)


def test_actual_fluid_maps_differ_and_pool_audit(tmp_path):
    p={'mode':'channel','path':{'points':[[0,0,0],[0,0,1]],'width_m':.2,'depth_m':.05},'size':32,'frames':4}
    pool={'mode':'pool','size':32,'frames':4,'pool':{'extent_m':[1,1],'source_uv':[.22,.5],'source_radius_m':.12,'inflow_m3_s':.004,'capacity_m3':.009,'max_depth_m':.04,'obstacles_uv':[[[.46,0],[.54,0],[.54,1],[.46,1]]],'spill_policy':'redistribute'}}
    assets=[{'id':k,'kind':'fluid.compose','params':{**p,'physical':{'speed_m_s':s,'viscosity_pa_s':v}}} for k,s,v in [('water',3,.001),('lava',.15,10),('slow_water',.15,.001)]]
    assets.append({'id':'pool','kind':'fluid.compose','params':pool});out=tmp_path/'build';build(ProjectDocument(tmp_path,{'schema':1,'assets':assets}),out)
    files=[(out/'assets'/k/'flow.png').read_bytes() for k in ('water','lava','slow_water')];assert len(set(files))==3
    assert audit(out)['summary']['error']==0


def test_audio_stable_node_seed_and_input_offset():
    noise={'op':'synth','params':{'type':'noise'}};nodes={'noise':noise,'source':{'op':'input','params':{'name':'raw','fit':'pad_trim','offset_s':.01}},'mix':{'op':'mix','inputs':['noise','source']}}
    raw=np.ones(480);a=render_graph(nodes,['noise','source'],duration=.05,inputs={'raw':raw});b=render_graph({'unused':{'op':'oscillator','params':{'hz':200}},**nodes},['noise'],duration=.05)
    np.testing.assert_array_equal(a['noise'],b['noise']);assert a['source'][:480].sum()==0 and a['source'][480:960].sum()==480 and a['source'][960:].sum()==0
