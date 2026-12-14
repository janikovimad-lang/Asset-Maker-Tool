import json, sys
from pathlib import Path
import numpy as np
import pytest
from amt.common import AssetError,sha
from amt.project import build,verify
from amt.glb import read
from amt.character_assets import audit
from amt.nature import curved_tube,foliage_leaf
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'examples'))
from character_fixture import create

def build_spec(tmp,assets,name='build'):
    spec=tmp/(name+'.json');spec.write_text(json.dumps({'schema':1,'assets':assets}));return build(spec,tmp/name)
def item(id,kind,params):return dict(id=id,kind=kind,params=params)

@pytest.fixture(scope='module')
def organic(tmp_path_factory):
    t=tmp_path_factory.mktemp('organic');assets=[item('tree','model.tree',dict(height=3,branches=8,leaves=10,lod_count=2,seed=8)),item('conifer','model.tree',dict(height=3,branches=8,leaves=12,lod_count=2,style='conifer')),item('fern','model.fern',dict(fronds=6,leaflets=6,lod_count=2)),item('fungus','model.fungus',dict(lod_count=2)),item('robot','character.robot',dict(height=1.8))];m=build_spec(t,assets);return t,m

@pytest.mark.parametrize('name',['tree','conifer','fern','fungus','robot'])
def test_organic_model(organic,name):
    t,m=organic;a=next(x for x in m['assets'] if x['id']==name);md=a['metadata'];assert md['bounds']['min'][1]==pytest.approx(0,abs=1e-6);assert md['metrics']['scene_triangles']>0
    lod=[x['triangles'] for x in md['lods']];assert all(x>y for x,y in zip(lod,lod[1:]));assert (t/'build/assets'/name/'model.glb').is_file()

@pytest.mark.parametrize('name',['tree','conifer','fern'])
def test_single_sided_geometry(organic,name):
    t,_=organic;d,_=read(t/'build/assets'/name/'model.glb');assert any(x.get('doubleSided') for x in d['materials']);assert any(not x.get('doubleSided') for x in d['materials'])

def test_robot_sockets(organic):
    _,m=organic;md=next(x['metadata'] for x in m['assets'] if x['id']=='robot');assert len(md['sockets'])==14;assert md['sockets']['left_knee'][0]<md['sockets']['right_knee'][0];assert md['bounds']['size'][1]==pytest.approx(1.8,rel=.02)

def test_sweep_closed():
    trimesh=pytest.importorskip('trimesh');m=curved_tube([[0,0,0],[.15,.6,0],[.35,1,.1]],[.12,.08,.04]);tm=trimesh.Trimesh(vertices=m.positions,faces=m.triangles,process=True);assert tm.is_watertight and tm.is_winding_consistent and tm.volume>0

@pytest.mark.parametrize('detail',[0,1])
def test_leaf_mesh(detail):
    m=foliage_leaf([0,0,0],[1,.3,0],.1,.2,detail);assert len(m.triangles)==(8 if detail==0 else 4);m.validate()

def test_determinism(tmp_path):
    a=[item('tree','model.tree',dict(branches=6,leaves=8,seed=42))];x=build_spec(tmp_path,a,'one');y=build_spec(tmp_path,a,'two');assert x==y

@pytest.mark.parametrize('kind,params',[('model.tree',{'branches':2}),('model.tree',{'style':'bad'}),('model.fern',{'fronds':0}),('model.fungus',{'segments':4}),('character.robot',{'height':0})])
def test_invalid( tmp_path,kind,params):
    with pytest.raises(AssetError):build_spec(tmp_path,[item('invalid',kind,params)])

@pytest.mark.parametrize('integer',[False,True])
def test_character_audit(tmp_path,integer):
    p=tmp_path/'source.glb';create(p,integer_weights=integer);report=audit(p,['root_joint','upper_joint'],['test_motion']);assert report['min_influences']==2;assert report['morphs'][0]['targets']==['width'];assert report['max_weight_sum_error']<.01
    m=build_spec(tmp_path,[item('char','character.audit',{'source':'source.glb','license':'fixture','required_joints':['root_joint']})]);assert sha(p)==sha(tmp_path/'build/assets/char/model.glb');assert verify(tmp_path/'build')['assets']==1

def test_morph_preserves_payload(tmp_path):
    p=tmp_path/'source.glb';create(p);a,b=read(p);m=build_spec(tmp_path,[item('morph','character.morph',{'source':'source.glb','license':'fixture','mesh':0,'weights':{'width':.8}})]);c,d=read(tmp_path/'build/assets/morph/model.glb');assert d==b;assert c['skins']==a['skins'];assert c['animations']==a['animations'];assert c['meshes'][0]['weights']==[.8]

@pytest.mark.parametrize('bad',[{'bad_joint':True},{'bad_weight':True}])
def test_invalid_skin(tmp_path,bad):
    p=tmp_path/'source.glb';create(p,**bad)
    with pytest.raises(AssetError):audit(p)

@pytest.mark.parametrize('params',[{'required_joints':['absent']},{'required_clips':['absent']}])
def test_missing_character_requirements(tmp_path,params):
    p=tmp_path/'source.glb';create(p)
    with pytest.raises(AssetError):audit(p,**params)

def test_invalid_morph(tmp_path):
    create(tmp_path/'source.glb');
    with pytest.raises(AssetError):build_spec(tmp_path,[item('morph','character.morph',{'source':'source.glb','license':'fixture','mesh':0,'weights':{'unknown':.8}})])


def test_similarity():
    from amt.character_assets import similarity
    from scipy.spatial.transform import Rotation
    a=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1.]])
    R=Rotation.from_euler('xyz',[25,45,10],degrees=True).as_matrix();b=2*a@R.T+[.2,.3,.4]
    mat,s,err=similarity(a,b);assert s==pytest.approx(2);assert err.max()<1e-8;assert np.linalg.det(mat[:3,:3])>0

def test_accessory(tmp_path):
    from amt.glb import Writer
    from amt.geometry import box
    w=Writer();w.add('accessory',box([.2,.3,.4]),{'name':'plate'});p=tmp_path/'source.glb';w.write(p)
    a=[[0,0,0],[1,0,0],[0,1,0]];b=[[0,.5,0],[2,.5,0],[0,2.5,0]]
    data={'source':'source.glb','license':'fixture','source_points':a,'target_points':b};m=build_spec(tmp_path,[item('fit','model.accessory_fit',data)]);md=m['assets'][0]['metadata'];assert md['fit']['scale']==pytest.approx(2);assert md['bounds']['size']==pytest.approx([.4,.6,.8]);assert read(p)[1]==read(tmp_path/'build/assets/fit/model.glb')[1]
    with pytest.raises(AssetError):build_spec(tmp_path,[item('bad','model.accessory_fit',{**data,'allow_scale':False})],'bad')

def test_collinear_landmarks():
    from amt.character_assets import similarity
    with pytest.raises(AssetError):similarity([[0,0,0],[1,0,0],[2,0,0]],[[0,0,0],[1,0,0],[2,0,0]])
