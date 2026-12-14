import json
from pathlib import Path
import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from amt.common import AssetError
from amt.glb import Writer,read,inspect
from amt.geometry import box
from amt.rigging import skeleton,segment_weights,bind
from amt.animation_tools import sample,continuous,tracks,clip
from amt.animation_review import world,poses,deformed,inspect_animation
from amt.animation_ik import solve
from amt.character_assets import audit,accessor
from amt.project import build,verify

ROOT=Path(__file__).resolve().parents[1]

def item(id,kind,params,depends=()):return dict(id=id,kind=kind,params=params,depends=list(depends))
def spec(tmp,assets,name='result'):
    p=tmp/(name+'.json');p.write_text(json.dumps({'schema':1,'assets':assets}));return build(p,tmp/name)

@pytest.fixture(scope='module')
def demo(tmp_path_factory):
    p=tmp_path_factory.mktemp('anim')/'out';build(ROOT/'examples/animation.json',p);return p

def model(demo,name):return demo/'assets'/name/'model.glb'

def test_robot_skin(demo):
    p=model(demo,'rigged');r=audit(p);assert r['skins'][0]['joint_count']==15 and r['min_influences']==r['max_influences']==1;assert r['max_weight_sum_error']==0

def test_bind_pose(demo):
    d,b=read(model(demo,'robot'));e,f=read(model(demo,'rigged'));a=list(deformed(d,b,world(d)));z=list(deformed(e,f,world(e)));assert len(a)==len(z)
    for (_,_,x),(_,_,y) in zip(a,z):assert np.allclose(x,y,atol=2e-7)

def test_rigged_bounds(demo):assert np.allclose(inspect(model(demo,'robot'))['bounds']['size'],inspect(model(demo,'rigged'))['bounds']['size'],atol=1e-6)

def test_animation_movement(demo):
    r=inspect_animation(model(demo,'animated'),'wave',9)['clips'][0];assert r['max_vertex_displacement_m']>.5 and r['loop_position_error_m']<1e-6;assert r['max_triangle_area_ratio']==pytest.approx(1,abs=1e-6);assert r['collapsed_triangle_samples']==0

def test_animation_bake(demo):
    d,b=read(model(demo,'baked'));t=list(tracks(d,b,clip(d,'wave_30fps')));assert all(len(a[2])==61 for a in t);assert all(a[2][-1]==2 for a in t)
    times=np.linspace(0,2,61);a=list(poses(d,b,'wave',times));z=list(poses(d,b,'wave_30fps',times));assert max(np.max(abs(x[i]-y[i])) for x,y in zip(a,z) for i in x)<1e-6

def test_ik_exact_keys(demo):
    d,b=read(model(demo,'reach'));tr=list(tracks(d,b,clip(d,'reach')));times=tr[0][2];j=next(i for i,n in enumerate(d['nodes']) if n['name']=='rig_right_wrist');targets=np.array([[.46,.95,.12],[.65,1.12,.25],[.69,1.35,.2],[.65,1.12,.25],[.46,.95,.12]]);actual=np.array([p[j][:3,3] for p in poses(d,b,'reach',times)]);assert np.max(np.linalg.norm(actual-targets,axis=1))<2e-6

def test_dag_integrity(demo):assert verify(demo)['assets']==6

@pytest.mark.parametrize('bad',[[{'name':'a','position':[0,0,0]},{'name':'b','parent':'missing','position':[0,1,0]}],[{'name':'a','position':[0,0,0]},{'name':'a','parent':'a','position':[0,1,0]}],[{'name':'a','parent':'a','position':[0,0,0]}]])
def test_invalid_skeleton(bad):
    with pytest.raises(AssetError):skeleton(bad)

def test_smooth_weights():
    p=np.array([[0,.1,0],[0,.8,0],[0,1.8,0]]);j,w=segment_weights(p,np.array([[0,0,0],[0,1,0],[0,2,0]]),[-1,0,1],.2);assert j.shape==w.shape==(3,4);assert np.allclose(w.sum(1),1);assert (w>=0).all();assert j[0,0]==0 and j[-1,0]==1

def test_smooth_bind(tmp_path):
    w=Writer();w.add('panel',box([.25,1,.25],.01,2),{'name':'panel'},[0,.5,0]);src=tmp_path/'source.glb';w.write(src);out=tmp_path/'skin.glb';j=[{'name':'base','position':[0,0,0]},{'name':'tip','parent':'base','position':[0,.5,0]}];report=bind(src,out,j,'smooth',radius=.3);assert report['max_influences']==2;d,b=read(out);e,f=read(src);assert np.allclose(next(deformed(d,b,world(d)))[2],next(deformed(e,f,world(e)))[2],atol=1e-6)
    with pytest.raises(AssetError):bind(src,tmp_path/'bad.glb',j,'rigid',{})

@pytest.mark.parametrize('method,expected',[('STEP',[0,0,4]),('LINEAR',[0,2,4])])
def test_sample(method,expected):assert np.allclose(sample(np.array([0,2]),np.array([[0],[4]]),method,'translation',[0,1,2]).ravel(),expected)

def test_quaternion_continuity():
    q=continuous([[0,0,0,1],[0,0,0,-1]]);assert np.allclose(q[0],q[1]);r=sample(np.array([0,1]),Rotation.from_euler('z',[[0],[90]],degrees=True).as_quat(),'LINEAR','rotation',[.5]);assert Rotation.from_quat(r).as_euler('xyz',degrees=True)[0,2]==pytest.approx(45)

@pytest.mark.parametrize('target,pole',[([0,3,0],[1,0,0]),([0,0,0],[1,0,0]),([0,1,0],[0,2,0])])
def test_bad_ik(target,pole):
    with pytest.raises(AssetError):solve([0,0,0],[0,1,0],[0,2,0],target,pole)

def test_retarget(tmp_path,demo):
    import shutil
    shutil.copyfile(model(demo,'animated'),tmp_path/'motion.glb');shutil.copyfile(model(demo,'rigged'),tmp_path/'target.glb');p={'source':'target.glb','license':'fixture','motion_source':'motion.glb','motion_license':'fixture','clip':'wave','name':'transferred','mapping':{'rig_right_shoulder':'rig_left_shoulder'},'axis_corrections':{'rig_right_shoulder':[0,180,0]}};spec(tmp_path,[item('rt','animation.retarget',p)]);d,b=read(tmp_path/'result/assets/rt/model.glb');tr=list(tracks(d,b,clip(d,'transferred')));assert len(tr)==1 and d['nodes'][tr[0][0]]['name']=='rig_left_shoulder';angles=Rotation.from_quat(tr[0][3]).as_euler('xyz',degrees=True);assert angles[1,2]==pytest.approx(-135)

@pytest.mark.parametrize('times,vals', [([0,0],[[0,0,0],[0,0,0]]),([0,1],[[0,0,0]]),([1,0],[[0,0,0],[0,0,0]])])
def test_invalid_animation(tmp_path,demo,times,vals):
    import shutil
    shutil.copyfile(model(demo,'rigged'),tmp_path/'rig.glb');p={'source':'rig.glb','license':'fixture','clips':[{'name':'bad','tracks':[{'node':'rig_root','path':'rotation_deg','times':times,'values':vals}]}]}
    with pytest.raises(AssetError):spec(tmp_path,[item('bad','animation.author',p)])
    assert not (tmp_path/'result').exists()

def test_retarget_dependency(demo):
    p=model(demo,'retargeted');d,b=read(p);a=list(tracks(d,b,clip(d,'left_wave')));assert len(a)==2;assert all(d['nodes'][n]['name'].startswith('rig_left_') for n,*_ in a)

def test_smooth_deformation(tmp_path):
    import sys,shutil
    sys.path.insert(0,str(ROOT/'examples'));from animation_fixture import create
    create(tmp_path/'hose.glb');shutil.copyfile(ROOT/'examples/animation_smooth.json',tmp_path/'manifest.json');build(tmp_path/'manifest.json',tmp_path/'out');r=inspect_animation(tmp_path/'out/assets/bend/model.glb','bend',9)['clips'][0];assert r['max_vertex_displacement_m']>.3 and r['loop_position_error_m']<1e-6 and r['collapsed_triangle_samples']==0;assert 1<r['max_triangle_area_ratio']<2

def test_step_bake_preserves_jump(tmp_path):
    w=Writer();w.add('part',box([.2,.2,.2]),{'name':'m'});w.write(tmp_path/'source.glb');assets=[item('motion','animation.author',{'source':'source.glb','license':'fixture','clips':[{'name':'jump','tracks':[{'node':'part','path':'translation_delta','times':[0,.1,.25,.5],'values':[[0,0,0],[1,0,0],[2,0,0],[3,0,0]],'interpolation':'STEP'}]}]}),item('bake','animation.bake',{'asset':'motion','clip':'jump','name':'baked_jump','start':0,'end':.5,'fps':10},['motion'])];spec(tmp_path,assets);d,b=read(tmp_path/'result/assets/bake/model.glb');a=list(tracks(d,b,clip(d,'baked_jump')))[0];assert np.all(np.diff(a[2])>0) and a[-1]=='STEP';assert np.allclose(sample(a[2],a[3],a[4],a[1],[.05,.11,.26,.5])[:,0],[0,1,2,3])
