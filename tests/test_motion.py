import copy,json
from pathlib import Path
import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from amt.common import AssetError
from amt.project import build,verify
from amt.quality import audit
from amt.glb import read,Writer
from amt.geometry import box
from amt.animation_review import world,poses,deformed
from amt.animation_tools import names,clip,tracks
from amt.motion_authoring import blend,grid
from amt.motion_quality import review_motion,trajectory_preview
from amt.hierarchical_rig import joint_frames
from amt.production_review import quality_report
from amt.character_assets import accessor
ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def demo(tmp_path_factory):
    p=tmp_path_factory.mktemp('motion27')/'out';build(ROOT/'examples/motion.json',p);return p

def model(demo,id):return demo/'assets'/id/'model.glb'

def make(tmp,assets):
    p=tmp/'request.json';p.write_text(json.dumps({'schema':1,'assets':assets}));return build(p,tmp/'out')

def request(id,kind,params,depends=()):return dict(id=id,kind=kind,params=params,depends=list(depends))

def fixture_source(tmp,demo,id):
    import shutil
    shutil.copyfile(model(demo,id),tmp/'src.glb')
    return {'source':'src.glb','license':'original fixture'}

def test_world_oriented_rig_preserves_geometry(demo):
    d,b=read(model(demo,'assembly'));e,f=read(model(demo,'rigged'));before={d['nodes'][i]['name']:x for i,p,x in deformed(d,b,world(d))};after={e['nodes'][i]['name']:x for i,p,x in deformed(e,f,world(e))};assert before.keys()==after.keys()
    for k in before:assert np.allclose(before[k],after[k],atol=2e-6)
    frames=world(e);lookup=names(e);assert np.allclose(frames[lookup['shoulder']][:3,:3],Rotation.from_euler('z',20,degrees=True).as_matrix());assert len(e['skins'][0]['joints'])==4

def test_rig_uv_materials(demo):
    d,b=read(model(demo,'assembly'));e,f=read(model(demo,'rigged'));assert d['materials']==e['materials'];look=names(e)
    for n in d['nodes']:
        if 'mesh' not in n:continue
        for a,z in zip(d['meshes'][n['mesh']]['primitives'],e['meshes'][e['nodes'][look[n['name']]]['mesh']]['primitives']):
            assert a['material']==z['material'];assert np.array_equal(accessor(d,b,a['attributes']['TEXCOORD_0']),accessor(e,f,z['attributes']['TEXCOORD_0']))

@pytest.mark.parametrize('bad',[[{'name':'root','position':[0,0,0],'parent':'root'}],[{'name':'root','position':[0,0,0]},{'name':'root','parent':'root','position':[0,1,0]}],[{'name':'root','position':[0,0,0]},{'name':'child','parent':'missing','position':[0,1,0]}]])
def test_bad_joints(bad):
    with pytest.raises(AssetError):joint_frames(bad)

def test_positive_nonuniform_transform(tmp_path):
    w=Writer();i=w.add('part',box([.4,.8,.2]),{'name':'material'});w.doc['nodes'][i].update(scale=[2,1,.5],rotation=Rotation.from_euler('z',40,degrees=True).as_quat().tolist());w.write(tmp_path/'src.glb');p={'source':'src.glb','license':'fixture','joints':[{'name':'root','position':[0,0,0],'rotation_deg':[0,45,0]}],'mode':'smooth'};make(tmp_path,[request('rig','rig.hierarchy',p)]);d,b=read(tmp_path/'out/assets/rig/model.glb');a=d['meshes'][0]['primitives'][0]['attributes'];assert np.allclose(np.linalg.norm(accessor(d,b,a['NORMAL']),axis=1),1);assert verify(tmp_path/'out')['assets']==1

@pytest.mark.parametrize('scale',[[-1,1,1],[0,1,1]])
def test_mirror_singular_rejected(tmp_path,scale):
    w=Writer();i=w.add('part',box([1,1,1]),{'name':'m'});w.doc['nodes'][i]['scale']=scale;w.write(tmp_path/'src.glb');p={'source':'src.glb','license':'fixture','joints':[{'name':'root','position':[0,0,0]}],'mode':'rigid','mapping':{'part':'root'}}
    with pytest.raises(AssetError):make(tmp_path,[request('rig','rig.hierarchy',p)])

@pytest.mark.parametrize('mode,expected',[('override',3),('additive',4)])
def test_translation_blend(mode,expected):assert np.allclose(blend(np.array([[2.,0,0]]),np.array([[4.,0,0]]),np.array([0.,0,0]),np.array([.5]),'translation',mode),[[expected,0,0]])

def test_additive_rotation_and_scale():
    c=Rotation.from_euler('z',[30],degrees=True).as_quat();t=Rotation.from_euler('z',[90],degrees=True).as_quat();r=Rotation.from_euler('z',30,degrees=True).as_quat();q=blend(c,t,r,np.array([.5]),'rotation','additive');assert Rotation.from_quat(q).as_euler('xyz',degrees=True)[0,2]==pytest.approx(60);assert np.allclose(blend(np.ones((1,3)),np.full((1,3),4.),np.ones(3),np.array([.5]),'scale','additive'),2)

def test_grid_deduplicates_float_keys():assert len(grid(1,10,[.1,.100000001]))==11

def test_composed_clip_mask_and_time(tmp_path,demo):
    p={**fixture_source(tmp_path,demo,'clips'),'name':'mapped','duration':1,'layers':[{'clip':'travel','nodes':['root'],'weight':.5,'source_start':0,'source_end':2}], 'review_nodes':['root']};make(tmp_path,[request('layer','animation.compose',p)]);d,b=read(tmp_path/'out/assets/layer/model.glb');r=review_motion(tmp_path/'out/assets/layer/model.glb','mapped',nodes=['root']);assert len(list(tracks(d,b,clip(d,'mapped'))))==2;assert max(x[0] for x in r['trajectories']['root']['positions_m'])==pytest.approx(.06,abs=1e-6)

def test_ik_moving_parent_actual_export(demo):
    p=model(demo,'locked');d,b=read(p);lookup=names(d);times=np.linspace(0,2,241);frames=list(poses(d,b,'locked_probe',times));sensor=np.array([f[lookup['sensor']][:3,3] for f in frames]);root=np.array([f[lookup['root']][:3,3] for f in frames]);assert np.max(np.linalg.norm(sensor-[.55,.65,.1],axis=1))<.002;assert np.ptp(root[:,0])>.1

def test_ik_keeps_base_track(demo):
    d,b=read(model(demo,'locked'));lookup=names(d);a=list(poses(d,b,'combined',[0,.4,1,2]));z=list(poses(d,b,'locked_probe',[0,.4,1,2]));assert all(np.allclose(x[lookup['root']],y[lookup['root']],atol=2e-6) for x,y in zip(a,z))

def test_motion_contract_survives_optimization(demo):
    r=audit(demo);assert r['summary']['error']==0;p=model(demo,'compact');q=review_motion(p,'locked_probe',[{'kind':'contact','node':'sensor','target':[.55,.65,.1],'maximum':.002}],nodes=['sensor']);assert q['passed'];meta=json.loads((demo/'assets/compact/asset.json').read_text());assert meta['motion_contract']['strict'] is True

def test_motion_contract_speed_and_failure(demo):
    p=model(demo,'layered');r=review_motion(p,'combined',[{'kind':'speed','node':'root','maximum':.01},{'kind':'loop','node':'root','maximum':1e-5},{'kind':'contact','node':'root','target':[0,.08,0],'maximum':.01,'start':.5,'end':1.5}]);assert [x['passed'] for x in r['checks']]==[False,True,False]

@pytest.mark.parametrize('strict',[True,False])
def test_strict_contract(tmp_path,demo,strict):
    p={**fixture_source(tmp_path,demo,'clips'),'name':'bad_contact','duration':2,'layers':[{'clip':'travel'}],'checks':[{'kind':'contact','node':'root','target':[0,.08,0],'maximum':.001}],'strict':strict}
    if strict:
        with pytest.raises(AssetError,match='Motion contract failed'):make(tmp_path,[request('motion','animation.compose',p)])
        assert not (tmp_path/'out').exists()
    else:
        make(tmp_path,[request('motion','animation.compose',p)]);r=audit(tmp_path/'out');assert r['assets'][0]['status']=='review' and any('motion contract' in x for x in r['assets'][0]['warnings'])

@pytest.mark.parametrize('layer',[{'clip':'missing'},{'clip':'travel','nodes':['missing']},{'clip':'travel','envelope':[[0,1],[.5,0],[.5,1],[1,1]]},{'clip':'travel','start':1,'end':1},{'clip':'travel','weight':1.5}])
def test_invalid_layers(tmp_path,demo,layer):
    p={**fixture_source(tmp_path,demo,'clips'),'name':'invalid','duration':2,'layers':[layer]}
    with pytest.raises(AssetError):make(tmp_path,[request('motion','animation.compose',p)])

@pytest.mark.parametrize('target,pole',[([0,5,0],[0,0,1]),([0,.6,0],[0,2,0])])
def test_unreachable_or_singular_animated_ik(tmp_path,demo,target,pole):
    p={**fixture_source(tmp_path,demo,'layered'),'name':'invalid','clip':'combined','chain':['shoulder','elbow','sensor'],'times':[0,2],'targets':[target,target],'pole':pole}
    with pytest.raises(AssetError):make(tmp_path,[request('motion','animation.constrain',p)])

def test_report_preview(tmp_path,demo):
    r=quality_report(demo,tmp_path/'review',ids=['locked']);a=r['assets'][0];assert a['previews']['trajectory'];assert (tmp_path/'review'/a['previews']['trajectory']).is_file()

def test_smooth_organic_and_reduction(tmp_path):
    p=tmp_path/'flex';build(ROOT/'examples/motion_smooth.json',p);r=audit(p);assert r['summary']['error']==0
    d,b=read(model(p,'flex_rig'));w=accessor(d,b,d['meshes'][0]['primitives'][0]['attributes']['WEIGHTS_0']);assert np.any((w>1e-6).sum(axis=1)>1)
    x=review_motion(model(p,'flex_reduced'),'sway_and_curl',[{'kind':'collapsed_triangles','maximum':0},{'kind':'area_ratio','maximum':2.5}],nodes=['tip']);assert x['passed'] and x['trajectories']['tip']['path_length_m']>.1
    assert json.loads((p/'assets/flex_reduced/asset.json').read_text())['motion_contract']['strict'] is True

def test_acceleration_check(demo):
    r=review_motion(model(demo,'layered'),'combined',[{'kind':'acceleration','node':'root','maximum':100}],samples=41);assert 0<r['checks'][0]['measured']<100


def test_motion_cli(tmp_path,demo,capsys):
    from amt.cli import main
    checks=tmp_path/'limits.json';checks.write_text(json.dumps([{'kind':'speed','node':'root','maximum':.001}]))
    assert main(['motion-inspect',str(model(demo,'layered')),'--clip','combined','--checks',str(checks),'--strict'])==1
    assert json.loads(capsys.readouterr().out)['passed'] is False
    assert main(['motion-inspect',str(model(demo,'locked')),'--clip','locked_probe','--nodes','sensor'])==0
    assert 'sensor' in json.loads(capsys.readouterr().out)['trajectories']


def test_motion_gif(tmp_path,demo):
    from PIL import Image
    from amt.motion_quality import motion_preview
    p=tmp_path/'motion.gif';r=motion_preview(model(demo,'locked'),'locked_probe',p,['sensor'],samples=5)
    with Image.open(p) as im:assert im.n_frames==5 and im.size==(512,298)
    assert r['samples']==5


def test_optimization_rejects_strict_failure(tmp_path):
    data=json.loads((ROOT/'examples/motion.json').read_text());data['assets'][-1]={'id':'reduced','kind':'animation.reduce','depends':['locked'],'params':{'asset':'locked','rotation_tolerance_deg':10,'translation_tolerance_m':1}}
    with pytest.raises(AssetError,match='Optimization violates strict motion contract'):
        make(tmp_path,data['assets'])
    assert not (tmp_path/'out').exists()
