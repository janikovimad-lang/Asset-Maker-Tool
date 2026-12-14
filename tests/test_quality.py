"""Independent checks of the authored media, not claims of artistic approval."""
import json
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from scipy.io import wavfile
from amt.project import build, verify, package
from amt.common import AssetError
from amt.geometry import box
from amt.registry import available
ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def quality(tmp_path_factory):
    root=tmp_path_factory.mktemp('quality')/'build'
    manifest=build(ROOT/'examples/quality.json',root)
    return root, {a['id']:a for a in manifest['assets']}

def test_quality_manifest(quality):
    root,assets=quality; assert len(assets)==31; assert verify(root)['assets']==31
    assert sum(a['bytes'] for a in assets.values())<8_000_000

@pytest.mark.parametrize('name',['concrete','painted_steel','oak','brushed_steel','brick','rubber'])
def test_surface_maps(quality,name):
    root,assets=quality; p=root/'assets'/name
    meta=assets[name]['metadata']; assert meta['tile_m']>0
    base=np.array(Image.open(p/'basecolor.png')); norm=np.array(Image.open(p/'normal.png'))/127.5-1; orm=np.array(Image.open(p/'orm.png'))
    assert base.shape==norm.shape==orm.shape==(256,256,3)
    assert base.std(axis=(0,1)).mean() > max(.4, base.mean()*.01); assert np.max(abs(np.linalg.norm(norm,axis=2)-1))<.015; assert norm[:,:,2].min()>0
    if name=='painted_steel': assert orm[:,:,2].max()>50 and orm[:,:,2].min()==0
    elif name=='brushed_steel': assert np.all(orm[:,:,2]==255)
    else: assert np.all(orm[:,:,2]==0)

def test_metric_uv():
    a=box([2,1,.5],.01,2,.5); assert a.uv.max()==pytest.approx(4); a.validate()
    assert box([2,1,.5],.01,2).uv.max()==1

@pytest.mark.skipif(not available('trimesh'),reason='optional independent import')
@pytest.mark.parametrize('name',['vent_grille','control_box','pipe_flange','tool_cabinet'])
def test_industrial_models(quality,name):
    import trimesh
    root,assets=quality; m=assets[name]['metadata']; scene=trimesh.load(root/'assets'/name/'model.glb',force='scene',process=False)
    assert np.allclose(scene.bounds,[m['bounds']['min'],m['bounds']['max']],atol=1e-6)
    assert len(m['parts'])>=10; assert m['bounds']['min'][1]==pytest.approx(0,abs=1e-6); assert m['sockets']
    assert assets[name]['bytes']<1_500_000

@pytest.mark.parametrize('name',['smoke','dust','steam','fire','flash','shockwave'])
def test_vfx_frames(quality,name):
    root,assets=quality; meta=assets[name]['metadata']; im=np.array(Image.open(root/'assets'/name/'atlas.png'))
    frames=[]
    for r in meta['frames']:
        x,y,w,h=r['xywh']; frames.append(im[y:y+h,x:x+w,3].astype(float)/255)
    assert not frames[0].any() and not frames[-1].any(); assert max(f.max() for f in frames)>.35
    assert all(not f[[0,-1],:].any() and not f[:,[0,-1]].any() for f in frames)
    assert max(np.mean(abs(a-b)) for a,b in zip(frames,frames[1:]))<.23

@pytest.mark.parametrize('name',['spark','ember','debris','dust','smoke'])
def test_particle_variants(quality,name):
    root,assets=quality; name='particle_'+name; m=assets[name]['metadata']; im=np.array(Image.open(root/'assets'/name/'atlas.png'))
    hashes=set()
    for r in m['sprites']:
        x,y,w,h=r['xywh']; a=im[y:y+h,x:x+w]; assert a[:,:,3].max()>60; hashes.add(a.tobytes())
    assert len(hashes)==8

@pytest.mark.parametrize('name',['metal','wood','concrete','glass','rubber','gravel','fan','motor','steam','fire'])
def test_audio(quality,name):
    loop=name in ('fan','motor','steam','fire'); name=('loop_' if loop else 'hit_')+name
    root,assets=quality; m=assets[name]['metadata']; assert m['loop']==loop
    arrays=[]
    for take in m['takes']:
        rate,a=wavfile.read(root/'assets'/name/take['file']); a=a.astype(float)/32768; arrays.append(a)
        assert rate==48000 and np.max(abs(a))<.95 and np.std(a)>0.001
        assert abs(np.mean(a))<.01
        if loop: assert abs(a[-1]-a[0])<max(.01,5*np.sqrt(np.mean(np.diff(a)**2)))
        else: assert max(abs(a[0]),abs(a[-1]))<.01
    if not loop: assert not np.array_equal(*arrays)

@pytest.mark.parametrize('kind,params',[('material.surface',{'style':'bad'}),('model.industrial',{'style':'pipe_flange','size':[.3,.1,.4]}),('vfx.coherent',{'kind':'smoke','size':512,'columns':32}),('particle.atlas',{'kind':'spark','variants':33}),('audio.layered_impact',{'style':'invalid'}),('audio.ambience',{'style':'fan','duration':0})])
def test_invalid_inputs(tmp_path,kind,params):
    p=tmp_path/'p.json'; p.write_text(json.dumps({'schema':1,'assets':[{'id':'x','kind':kind,'params':params}]}))
    with pytest.raises(AssetError): build(p,tmp_path/'out')
    assert not (tmp_path/'out').exists()

def test_quality_determinism(quality,tmp_path):
    root,assets=quality; b=build(ROOT/'examples/quality.json',tmp_path/'again'); assert b['assets']==list(assets.values())
