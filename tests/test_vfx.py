"""Independent checks of the offline simulation, render and publishing contracts."""
import json, runpy
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from amt.common import AssetError
from amt.project import build,verify,package
from amt.volume_fields import GasGrid,simulate
from amt.volume_render import render_volume,srgb_to_linear,linear_to_srgb,rgba_image
from amt.vfx_preview import preview
from amt.glb import inspect,read

ROOT=Path(__file__).resolve().parents[1]
KINDS=['smoke','plume','steam','dust','fire','explosion']
PARTICLES=['stone','metal','ember','ash','spark','droplet']
def asset(id,kind,params):return dict(id=id,kind=kind,params=params)
def spec(p,assets):
    f=p/'project.json';f.write_text(json.dumps({'schema':1,'assets':assets}));return f

def test_projection():
    g=GasGrid(24,5,'smoke');v=np.random.default_rng(1).normal(size=(3,24,24,24)).astype(np.float32);p=g.project(v)
    assert np.linalg.norm(g.divergence(p))<np.linalg.norm(g.divergence(v))*1e-5
    assert np.max(abs(g.project(p)-p))<2e-6

@pytest.mark.parametrize('kind',KINDS)
def test_transport(kind):
    mass=[];vel=[]
    for g in simulate(kind,24,3,7,3,1.3,1):
        assert np.isfinite(g.density).all() and np.isfinite(g.heat).all() and np.isfinite(g.velocity).all()
        assert g.density.min()>=0 and g.heat.min()>=0;assert not g.density[0].any();mass.append(g.density.sum());vel.append(np.max(abs(g.velocity)))
    assert mass[0]==0 and max(mass)>1 and max(vel)>0

def test_render_empty_and_opacity():
    n=24;d=np.zeros((n,n,n),np.float32);a,b=render_volume(d,d,'fire',64);assert not np.asarray(a).any() and not np.asarray(b).any()
    d[7:17,7:17,7:17]=1;a,_=render_volume(d,d,'smoke',64,1);b,_=render_volume(d,d,'smoke',64,8);assert np.asarray(b)[32,32,3]>np.asarray(a)[32,32,3];assert np.asarray(b)[0,0,3]==0

def test_linear_alpha():
    x=np.linspace(0,1,100);assert np.max(abs(srgb_to_linear(linear_to_srgb(x))-x))<1e-10
    a=np.zeros((8,8));a[2:6,2:6]=.5;p=np.zeros((8,8,3));p[...,0]=a;out=np.asarray(rgba_image(p,a,32));assert out[16,16,0]==255 and out[16,16,3]==128;assert not out[0,0,3]

@pytest.fixture(scope='module')
def result(tmp_path_factory):
    tmp=tmp_path_factory.mktemp('vfx');out=tmp/'out';a=[asset(k,'vfx.volume',{'kind':k,'size':64,'grid':24,'frames':8,'columns':4,'substeps':2,'duration':1.5,'seed':5,**({'views':['front','side']} if k=='explosion' else {})}) for k in KINDS]
    a += [asset(k,'particle.detail',{'kind':k,'size':64,'variants':5,'columns':3,'seed':6}) for k in PARTICLES]
    a += [asset('arc','vfx.electric',{'size':64,'frames':8,'columns':4}),asset('arc_once','vfx.electric',{'size':64,'frames':8,'columns':4,'loop':False}),asset('ring','vfx.mesh',{'style':'ring'}),asset('ribbon','vfx.mesh',{'style':'ribbon'})]
    sources=runpy.run_path(str(ROOT/'examples/vfx_fixture.py'))['make'](tmp);a.append(asset('imported','vfx.prepare',{'sources':sources,'license':'test fixture','size':64,'columns':4,'loop':True}))
    m=build(spec(tmp,a),out);return out,{a['id']:a['metadata'] for a in m['assets']}

def crops(root,m,file=None):
    with Image.open(root/(file or m['file'])) as im:
        return [np.asarray(im.crop((x,y,x+w,y+h)).convert('RGBA')) for x,y,w,h in [f['xywh'] for f in m.get('frames',m.get('sprites'))]]

@pytest.mark.parametrize('kind',KINDS)
def test_volume_atlas(result,kind):
    out,allm=result;m=allm[kind];root=out/'assets'/kind;f=crops(root,m);assert len(f)==8 and not f[0][...,3].any() and not f[-1][...,3].any();assert max(x[...,3].max() for x in f)>40
    assert all(not x[0,:,3].any() and not x[-1,:,3].any() and not x[:,0,3].any() and not x[:,-1,3].any() for x in f)
    assert not m['loop'] and m['alpha']=='straight';assert m['simulation']['grid']==[24]*3
    if kind in ('fire','explosion'):
        assert Image.open(root/'emission.png').mode=='RGB';assert np.asarray(Image.open(root/'emission.png')).max()>20
    if kind=='explosion':assert not np.array_equal(f[3],crops(root,m,'atlas_side.png')[3])

@pytest.mark.parametrize('kind',PARTICLES)
def test_variants(result,kind):
    out,m=result;f=crops(out/'assets'/kind,m[kind]);assert len(f)==5;assert all(a[...,3].max()>50 for a in f);assert len({a[...,3].tobytes() for a in f})==5

def test_arc(result):
    out,m=result;f=crops(out/'assets/arc',m['arc']);assert m['arc']['loop'] and all(a[...,3].max()>30 for a in f);assert not np.array_equal(f[0],f[1]);g=crops(out/'assets/arc_once',m['arc_once']);assert not g[0][...,3].any() and not g[-1][...,3].any()

def test_import(result):
    out,m=result;meta=m['imported'];f=crops(out/'assets/imported',meta);assert meta['source_size']==[192,112] and len(meta['provenance']['sources'])==12;assert len(meta['provenance']['sources'][0]['sha256'])==64;assert meta['frame_delta']['last_to_first']>0
    assert all(not a[:12,:,3].any() and not a[-12:,:,3].any() for a in f);a=f[0];visible=a[...,3]>100;assert a[...,1][visible].mean()>100  # no magenta halo

@pytest.mark.parametrize('kind',['ring','ribbon'])
def test_mesh(result,kind):
    out,m=result;path=out/'assets'/kind/'model.glb';g=inspect(path);assert g['scene_triangles']>0;doc,_=read(path);assert doc['materials'][0]['doubleSided'] and doc['materials'][0]['alphaMode']=='BLEND';assert 'TEXCOORD_0' in doc['meshes'][0]['primitives'][0]['attributes']

def test_integrity_pack_and_preview(result,tmp_path):
    out,m=result;assert verify(out)['assets']==17;pack=package(out,tmp_path/'subset.zip',['ring','fire']);assert pack['assets']==['ring','fire'];p=preview(out/'assets/explosion',tmp_path/'side.gif','checker','side');assert p['source_frames']==8
    with Image.open(tmp_path/'side.gif') as im:assert im.n_frames>=5
    with pytest.raises(AssetError):preview(out/'assets/explosion',tmp_path/'bad.gif',view='invalid')

def test_determinism(tmp_path):
    f=spec(tmp_path,[asset('a','vfx.volume',{'kind':'smoke','grid':24,'size':48,'frames':6,'substeps':2,'duration':1,'seed':8})]);assert build(f,tmp_path/'a')==build(f,tmp_path/'b')

@pytest.mark.parametrize('kind,p',[('vfx.volume',{'kind':'smoke','grid':128}),('vfx.volume',{'kind':'fire','duration':5,'frames':4,'substeps':1}),('vfx.volume',{'kind':'fire','views':['front','front']}),('vfx.volume',{'kind':'explosion','grid':96,'frames':64,'substeps':12}),('vfx.electric',{'loop':'yes'}),('vfx.mesh',{'style':'ring','radius':.1,'width':.3}),('vfx.mesh',{'style':'ribbon','points':[[0,0],[1,0],[0,0]]}),('vfx.prepare',{'sources':['a','b'],'license':''})])
def test_bad_inputs(tmp_path,kind,p):
    f=spec(tmp_path,[asset('bad',kind,p)]);
    with pytest.raises(AssetError):build(f,tmp_path/'out')
    assert not (tmp_path/'out').exists()
