"""Independent checks of authored liquid maps, path geometry, volume balance and export."""
import json, zipfile
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from amt.common import AssetError, json_write
from amt.fluid_surface import appearance, surface_frame
from amt.fluid_motion import properties, path_mesh, simulate_pool, droplets
from amt.fluid_authoring import inspect_fluid, audit_fluid
from amt.project import build, verify
from amt.quality import audit
from amt.delivery import deliver, preflight
from amt.cli import main


def physical(**kw):return properties(kw)


def pool(**kw):return {'extent_m':[1.,1.], 'inflow_m3_s':.001, 'capacity_m3':.002, 'max_depth_m':.1,'source_radius_m':.08, **kw}


def spec(mode='channel',**kw):
    p={'mode':mode,'size':32,'frames':8,'columns':4,'duration_s':1.,'seed':11}
    if mode=='pool':p['pool']=pool()
    else:
        p['path']={'width_m':.10,'depth_m':.04,'steps':12,'sides':8}
        if mode=='jet':p['path'].update(origin=[0,1,0],direction=[1,.2,0],flight_s=.3)
        elif mode=='fall':p['path']['points']=[[0,1,0],[.1,.5,.1],[.12,0,.2]]
        else:p['path']['points']=[[0,0,0],[.5,.04,.1],[1,.02,.4]]
    return {**p,**kw}


def manifest(tmp_path,params,assets=None):
    f=tmp_path/'request.json';json_write(f,{'schema':1,'assets':(assets or [])+[{'id':'liquid','kind':'fluid.compose','params':params,**({'depends':['mat']} if assets else {})}]});return f


@pytest.mark.parametrize('mode',['channel','fall','jet','pool'])
def test_modes(tmp_path,mode):
    p=spec(mode,appearance={'emission_strength':2,'crust':.4},splash={'count':6});f=manifest(tmp_path,p);out=tmp_path/'out';m=build(f,out)['assets'][0]['metadata'];a=audit(out);assert a['summary']=={'pass':1,'review':0,'error':0};base=out/'assets/liquid';c=json.loads((base/'integration.json').read_text());assert c['loop']==(mode!='pool');assert c['mesh']['file']=='surface.glb';assert all((base/v).is_file() for v in c['maps'].values());assert c['maps']['emission']=='emission.png';assert (base/'droplets.json').is_file();assert ('height' in c['maps'])==(mode=='pool');assert inspect_fluid(base)['details']['mesh_triangles']==m['metrics']['scene_triangles'];assert verify(out)['assets']==1


@pytest.mark.parametrize('strength',[0,1,12])
def test_exact_phase_loop(strength):
    s=appearance({'emission_strength':strength,'pattern_scale':2,'flow_stretch':2});a=surface_frame(64,0,s,11);b=surface_frame(64,1,s,11);assert all(np.array_equal(a[k],b[k]) for k in a);assert np.any(a['color']!=surface_frame(64,.25,s,11)['color']);assert bool(a['emission'].any())==bool(strength)


def test_normal_unit_and_independent_emission():
    s=appearance({'emission_strength':0});a=surface_frame(64,.2,s,5);b=surface_frame(64,.2,{**s,'emission_strength':4},5);assert np.array_equal(a['color'],b['color']);assert np.array_equal(a['normal'],b['normal']);assert np.max(abs(np.linalg.norm(b['normal']/127.5-1,axis=-1)-1))<.008


def test_ballistic_endpoint():
    prop=physical(speed_m_s=3.,gravity_m_s2=8.);m,curve,info=path_mesh('jet',{'origin':[1,2,3],'direction':[1,0,0],'flight_s':.5,'width_m':.04,'depth_m':.04},prop);assert np.allclose(info['sink_xyz_m'],[2.5,1.,3.]);assert m.validate();assert info['length_m']>1.5


def test_channel_thickness_and_downstream_uv():
    m,curve,info=path_mesh('channel',{'points':[[0,0,0],[2,0,0]],'width_m':.4,'depth_m':.12,'edge_wave':0},physical());assert np.allclose(np.ptp(m.positions,axis=0),[2,.12,.4]);assert (m.normals[:,1]>0).all();assert m.uv[:,1].min()==0 and m.uv[:,1].max()==1


@pytest.mark.parametrize('boundary,extra',[('rectangle',{}),('ellipse',{}),('polygon',{'polygon_uv':[[.05,.05],[.95,.05],[.5,.95]]})])
def test_pool_volume_and_capacity(boundary,extra):
    c,h,f,ledger,sim=simulate_pool(pool(boundary=boundary,**extra),physical(),48,17,5);assert h[0].sum()==0;assert all(a.min()>=0 and a.max()<=c['max_depth_m']+1e-10 for a in h);assert all(abs(a['injected_m3']-a['drained_m3']-a['overflow_m3']-a['volume_m3'])<1e-12 for a in ledger);assert ledger[-1]['volume_m3']<=c['capacity_m3']+1e-12;assert ledger[-1]['overflow_m3']>0;assert ledger[-1]['injected_m3']==pytest.approx(.005)


def test_pool_finite_source_and_drain():
    c,h,f,ledger,sim=simulate_pool(pool(inflow_until_s=1.,drain_m3_s=.0004),physical(),32,13,3);assert ledger[-1]['injected_m3']==pytest.approx(.001);assert ledger[-1]['drained_m3']>0;assert ledger[-1]['volume_m3']<ledger[4]['volume_m3']


def test_pool_viscosity_controls_mobility_not_density_speed():
    a=simulate_pool(pool(),physical(density_kg_m3=1000,viscosity_pa_s=.001,speed_m_s=2),32,8,2);b=simulate_pool(pool(),physical(density_kg_m3=1000,viscosity_pa_s=10,speed_m_s=2),32,8,2);assert a[4]['effective_mobility_m2_s']>b[4]['effective_mobility_m2_s'];assert a[3][-1]['wet_area_m2']>b[3][-1]['wet_area_m2'];assert np.isclose(a[3][-1]['injected_m3'],b[3][-1]['injected_m3'])


def test_compact_source_and_deterministic_droplets():
    a=simulate_pool(pool(mobility_m2_s=.000001),physical(),32,8,1);assert a[3][1]['wet_area_m2']<.1;d=droplets({'count':12,'spread_deg':0,'direction':[1,0,0]},physical(),5,[0,0,0]);assert d==droplets({'count':12,'spread_deg':0,'direction':[1,0,0]},physical(),5,[0,0,0]);assert np.allclose(np.asarray(d['initial_velocities_xyz_m_s'])[:,1:],0)


@pytest.mark.parametrize('bad',[{'mode':'unknown'},{'mode':'pool'},{'mode':'jet','path':{'width_m':.2,'depth_m':.1,'direction':[0,0,0]}},{'mode':'channel','path':{'points':[[0,0,0],[0,0,0]],'width_m':.2,'depth_m':.1}},{'mode':'pool','pool':pool(capacity_m3=1)},{'mode':'pool','pool':pool(inflow_m3_s=0)},{'physical':{'density_kg_m3':-1}},{'appearance':{'pattern_scale':1.2}},{'splash':{'origin':'unknown'}},{'size':512}])
def test_invalid_atomic(tmp_path,bad):
    p=spec('pool' if bad.get('mode')=='pool' and 'pool' in bad else 'channel',**{k:v for k,v in bad.items() if k!='mode'});p.update(bad)
    if bad=={'mode':'pool'}:p.pop('path',None)
    f=manifest(tmp_path,p);out=tmp_path/'bad';
    with pytest.raises(AssetError):deliver(f,out)
    assert not out.exists()


def test_material_dependency_and_self_contained_package(tmp_path):
    mat={'id':'mat','kind':'material.detail','params':{'style':'rusted_steel','size':64}};p=spec(material_asset='mat',appearance={'texture_mix':.8});f=manifest(tmp_path,p,[mat]);assert preflight(f,['liquid'])['ready'];o=tmp_path/'delivery';r=deliver(f,o,['liquid']);assert r['package']['ids']==['liquid'];assert r['audit']['error']==0
    with zipfile.ZipFile(o/'assets.zip') as z:assert not any('assets/mat/' in n for n in z.namelist());z.extractall(tmp_path/'unpacked')
    assert audit(tmp_path/'unpacked')['summary']['error']==0


def test_missing_material_dependency(tmp_path):
    f=manifest(tmp_path,spec(material_asset='missing'));assert not preflight(f)['ready']


def test_deterministic_and_budget(tmp_path):
    f=manifest(tmp_path,spec('pool',splash={'count':3}));a=deliver(f,tmp_path/'a');b=deliver(f,tmp_path/'b');assert a['package']['sha256']==b['package']['sha256'];d=json.loads(f.read_text());d['assets'][0]['budget']={'max_triangles':1};json_write(f,d)
    with pytest.raises(AssetError,match='budget'):deliver(f,tmp_path/'bad')


def test_audit_corrupt_volume_and_flow(tmp_path):
    f=manifest(tmp_path,spec('pool'));out=tmp_path/'out';m=build(f,out)['assets'][0]['metadata'];base=out/'assets/liquid';p=base/'integration.json';d=json.loads(p.read_text());d['motion']['ledger'][-1]['volume_m3']+=.01;json_write(p,d)
    with pytest.raises(AssetError,match='volume mismatch'):inspect_fluid(base)
    d['motion']['ledger'][-1]['volume_m3']-=.01;json_write(p,d);flow=base/'flow.png';im=Image.open(flow);a=np.asarray(im).copy();im.close();x,y,w,h=d['frames'][0]['xywh'];a[y:y+h,x:x+w]=[255,255,0];Image.fromarray(a).save(flow)
    with pytest.raises(AssetError,match='Flow magnitude'):inspect_fluid(base)


def test_quality_preview_and_cli(tmp_path,capsys):
    f=manifest(tmp_path,spec('jet',splash={'count':4}));out=tmp_path/'out';r=deliver(f,out,quality_report_enabled=True);assert r['audit']['error']==0;quality=json.loads((out/'quality/quality-report.json').read_text());a=quality['assets'][0];assert not a['review_warnings'];gif=out/'quality'/a['previews']['liquid'];assert gif.is_file();
    with Image.open(gif) as im:assert im.n_frames>=4
    assert main(['fluid-inspect',str(out/'build/assets/liquid')])==0;assert json.loads(capsys.readouterr().out)['artistic_approval']=='not assessed'


def test_path_ripple_and_breakup(tmp_path):
    p=spec('jet',appearance={'displacement_m':.012,'breakup':.6});f=manifest(tmp_path,p);out=tmp_path/'out';build(f,out);base=out/'assets/liquid';c=json.loads((base/'integration.json').read_text());assert c['ripple_encoding']['amplitude_m']==.012;assert c['maps']['ripple']=='ripple.png';assert audit(out)['summary']['error']==0
    with Image.open(base/'ripple.png') as im:assert im.mode in ('I;16','I');assert np.asarray(im).max()>32768 and np.asarray(im).min()<32768
    with Image.open(base/'atlas.png') as im:x,y,w,h=c['frames'][0]['xywh'];a=np.asarray(im.crop((x,y,x+w,y+h)))[...,3];assert np.count_nonzero(a==0)>0 and np.count_nonzero(a)>0
