"""Advanced modeling contracts and independent mesh checks."""
import json, shutil
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from amt.project import build, verify, package
from amt.common import AssetError
from amt.mesh_tools import prism, triangulate
from amt.glb import read
from amt.registry import available
from amt.blender_backend import executable, run
ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def models(tmp_path_factory):
    p=tmp_path_factory.mktemp('modeling')/'out'; m=build(ROOT/'examples/modeling.json',p)
    return p,{a['id']:a for a in m['assets']}

def test_modeling_build(models):
    root,a=models;assert len(a)==13 and verify(root)['assets']==13
    assert all(x['metadata']['metrics']['scene_triangles']>0 for x in a.values() if x['metadata']['type']=='model')

@pytest.mark.parametrize('name',['rock','rock_faceted','shrub','beam','channel','angle','gear','doorway','stairs','arch'])
def test_model_bounds(models,name):
    trimesh=pytest.importorskip('trimesh'); root,a=models;m=a[name]['metadata'];p=root/'assets'/name
    for lod in m['lods']:
        q=trimesh.load(p/lod['file'],force='scene',process=False)
        assert np.allclose(q.bounds,[lod['bounds']['min'],lod['bounds']['max']],atol=2e-6)
        assert sum(len(g.faces) for g in q.dump())==lod['triangles']
    assert m['bounds']['min'][1]==pytest.approx(0,abs=2e-6)
    assert all(a['triangles']>b['triangles'] for a,b in zip(m['lods'],m['lods'][1:]))
    assert m['lod_total_triangles']==sum(q['triangles'] for q in m['lods'])

@pytest.mark.parametrize('name',['rock','rock_faceted','beam','channel','angle','gear','doorway','stairs','arch'])
def test_closed_solids(models,name):
    trimesh=pytest.importorskip('trimesh');root,a=models
    for level in a[name]['metadata']['lods']:
        s=trimesh.load(root/'assets'/name/level['file'],force='scene')
        for g in s.geometry.values():
            g.merge_vertices(merge_tex=True,merge_norm=True);assert g.is_watertight and g.is_winding_consistent and g.volume>0
            if name=='gear':assert g.euler_number==0

def test_dimensions_and_sockets(models):
    _,a=models; m=a['rock']['metadata'];assert np.allclose(m['bounds']['size'],[1.4,.85,1.1],atol=1e-6)
    assert [l['triangles'] for l in m['lods']]==[5120,1280,320]
    m=a['beam']['metadata'];assert np.allclose(m['bounds']['size'],[.24,2.4,.36]);assert np.allclose(m['sockets']['end_a'],[0,0,0]);assert np.allclose(m['sockets']['end_b'],[0,2.4,0]);
    m=a['stairs']['metadata'];assert np.allclose(m['bounds']['size'],[1.4,1.2,2.4]);assert np.allclose(m['sockets']['top'],[0,1.2,1.2]);assert a['shrub']['metadata']['metrics']['nodes']==2

def test_rock_shared_origin(models):
    root,a=models; name='rock';m=a[name]['metadata'];nodes=[read(root/'assets'/name/q['file'])[0]['nodes'][0]['translation'] for q in m['lods']];assert all(n==nodes[0] for n in nodes)

def test_determinism(models,tmp_path):
    _,a=models; assert build(ROOT/'examples/modeling.json',tmp_path/'again')['assets']==list(a.values())

def test_pack_lods(models,tmp_path):
    import zipfile
    root,_=models;package(root,tmp_path/'selected.zip',['rock']);
    with zipfile.ZipFile(tmp_path/'selected.zip') as z:
        assert z.testzip() is None;assert {'assets/rock/model.glb','assets/rock/lod1.glb','assets/rock/lod2.glb'}<=set(z.namelist());assert not any('assets/beam/' in f for f in z.namelist())

@pytest.mark.parametrize('polygon',[[[0,0],[1,1],[0,1],[1,0]],[[0,0],[1,0],[1,0],[0,1]],[[0,0],[1,0],[2,0]]])
def test_bad_polygon(polygon):
    with pytest.raises(AssetError):triangulate(polygon)

def test_prism_clockwise():
    m=prism([[0,0],[0,1],[1,1],[1,0]],.5,.25);assert m.uv.max()>=4;m.validate()

@pytest.mark.parametrize('kind,params',[('model.rock',{'subdivisions':1,'lod_count':2}),('model.gear',{'radius':.2,'bore_radius':.19}),('model.architecture',{'style':'doorway','opening':[5,2]}),('model.vegetation',{'branches':2})])
def test_invalid_atomic(tmp_path,kind,params):
    p=tmp_path/'p.json';p.write_text(json.dumps({'schema':1,'assets':[{'id':'x','kind':kind,'params':params}]}));
    with pytest.raises(AssetError):build(p,tmp_path/'out')
    assert not (tmp_path/'out').exists()

@pytest.mark.skipif(not available('blender_executable'),reason='optional Blender')
def test_blender_modeling(models,tmp_path):
    root,_=models;shutil.copyfile(root/'assets/rock/model.glb',tmp_path/'rock.glb')
    run([executable(),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',ROOT/'examples/bake_source.py','--',tmp_path])
    p=json.loads((ROOT/'examples/modeling_blender.json').read_text());p['assets'][1]['params']['source']='rock.glb';p['assets'][2]['params']['size']=128
    f=tmp_path/'project.json';f.write_text(json.dumps(p));out=tmp_path/'out';m=build(f,out);a={x['id']:x for x in m['assets']};assert verify(out)['assets']==3
    plate=a['plate']['metadata'];assert plate['bounds']['min'][1]==pytest.approx(0,abs=1e-5);assert not plate['metrics']['warnings']
    trimesh=pytest.importorskip('trimesh');s=trimesh.load(out/'assets/plate/model.glb',force='scene');g=s.to_geometry();g.merge_vertices(merge_tex=True,merge_norm=True);assert g.is_watertight and g.is_winding_consistent and g.euler_number==-8
    levels=a['rock_decimated']['metadata']['lods'];assert levels[0]['triangles']>levels[1]['triangles']>levels[2]['triangles'];assert (out/'assets/rock_decimated/model.glb').read_bytes()==(tmp_path/'rock.glb').read_bytes()
    im=np.asarray(Image.open(out/'assets/baked_normal/normal.png').convert('RGB'));assert im.shape==(128,128,3) and np.std(im[:,:,0])>5
