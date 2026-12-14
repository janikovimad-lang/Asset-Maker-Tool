"""Independent numerical and file-level checks for the new material pipeline."""
import json, shutil
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from amt.project import build, verify, package
from amt.common import AssetError
from amt.material_fields import srgb_to_linear,linear_to_srgb,height_normal
from amt.material_composite import seamless
from amt.registry import available
from amt.blender_backend import executable,run
from amt.glb import read

ROOT=Path(__file__).resolve().parents[1]
STYLES=['rusted_steel','plaster','asphalt','cobblestone','ceramic_tiles','wood_planks','slate','painted_metal']

@pytest.fixture(scope='module')
def output(tmp_path_factory):
    parent=tmp_path_factory.mktemp('materials'); p=parent/'out'
    import runpy
    runpy.run_path(str(ROOT/'examples/material_fixture.py'))['make'](parent)
    spec=parent/'materials.json';shutil.copyfile(ROOT/'examples/materials.json',spec)
    m=build(spec,p);return p,{a['id']:a for a in m['assets']}


def test_manifest(output):
    p,a=output;assert len(a)==12 and verify(p)['assets']==12

@pytest.mark.parametrize('name',STYLES)
def test_material_maps(output,name):
    p,a=output;root=p/'assets'/name;m=a[name]['metadata']; h=np.asarray(Image.open(root/'height.png')); normal=np.asarray(Image.open(root/'normal.png'))/127.5-1; orm=np.asarray(Image.open(root/'orm.png'));rgb=np.asarray(Image.open(root/'basecolor.png'))
    assert h.dtype==np.uint16 and h.min()==0 and h.max()==65535
    assert m['height']['max_m']-m['height']['min_m']==pytest.approx(m['relief_mm']/1000,abs=1e-8)
    reconstructed=h.astype(float)/65535*(m['height']['max_m']-m['height']['min_m'])+m['height']['min_m']
    assert np.max(abs(normal-height_normal(reconstructed,m['tile_m'])))<.009
    assert np.max(abs(np.linalg.norm(normal,axis=-1)-1))<.015 and normal[:,:,2].min()>0
    assert rgb.shape==orm.shape==(512,512,3) and np.std(rgb.astype(float),axis=(0,1)).mean()>1
    if name in ('rusted_steel','painted_metal'): assert orm[:,:,2].min()==0 and orm[:,:,2].max()==255
    else: assert not orm[:,:,2].any()


def test_composite_linear_math():
    v=np.linspace(0,1,100);assert np.allclose(linear_to_srgb(srgb_to_linear(v)),v);assert linear_to_srgb(.5)==pytest.approx(.73535698)


def test_height_metric_gradient():
    n=256;y,x=np.mgrid[0:n,0:n]/n;h=.001*np.sin(2*np.pi*x);a=height_normal(h,1);b=height_normal(h,2);assert abs(a[0,0,0]/a[0,0,2])==pytest.approx(2*abs(b[0,0,0]/b[0,0,2]));assert a[0,0,0]<0

@pytest.mark.parametrize('n',[64,65,257])
def test_seam_crossfade(n):
    y,x=np.mgrid[0:n,0:n]/n;raw=x+y
    a=seamless(raw,.22)
    assert np.max(abs(a[:,0]-a[:,-1]))<2/n
    assert np.max(abs(a[0,:]-a[-1,:]))<2/n
    assert np.max(abs(a[:,n//2]-a[:,n//2-1]))<.04


def test_photo_provenance(output):
    p,a=output;m=a['photo_intake']['metadata'];assert m['provenance']['method']=='local photo-based approximation';assert len(m['provenance']['sources']['height']['sha256'])==64;assert m['height']['encoding']=='uint16 linear';assert 'normal' in m['maps']; assert m['height']['max_m']<=.00200001


def test_layer_mask(output):
    p,a=output;m=a['weathered_panels']['metadata'];root=p/'assets'; mask=np.asarray(Image.open(root/'weathered_panels/mask_1.png'))/255; a0=np.asarray(Image.open(root/'painted_metal/basecolor.png'))/255;b=np.asarray(Image.open(root/'rusted_steel/basecolor.png'))/255;out=np.asarray(Image.open(root/'weathered_panels/basecolor.png'))/255;expected=linear_to_srgb(srgb_to_linear(a0)*(1-mask[:,:,None])+srgb_to_linear(b)*mask[:,:,None]);assert np.max(abs(out-expected))<.007;assert .20<mask.mean()<.37;assert 'height' in m


def test_channel_pack(output):
    p,_=output;root=p/'assets';a=np.asarray(Image.open(root/'weathered_panels/orm.png'));b=np.asarray(Image.open(root/'custom_channels/packed.png'));assert np.array_equal(a[:,:,2],b[:,:,0]);assert np.array_equal(a[:,:,0],b[:,:,1]);assert not b[:,:,2].any();assert np.array_equal(255-a[:,:,1],b[:,:,3])


def test_glb_embedded_maps(output):
    p,_=output;doc,bin=read(p/'assets/panel_model/model.glb');m=doc['materials'][0];assert m['pbrMetallicRoughness']['baseColorTexture'];assert m['normalTexture'];assert m['occlusionTexture']['index']==m['pbrMetallicRoughness']['metallicRoughnessTexture']['index'];assert len(doc['images'])==3


def write_spec(tmp,assets):
    path=tmp/'p.json';path.write_text(json.dumps({'schema':1,'assets':assets}));return path

@pytest.mark.parametrize('style', ['rusted_steel','cobblestone','wood_planks'])
def test_determinism(tmp_path,style):
    f=write_spec(tmp_path,[{'id':'a','kind':'material.detail','params':{'style':style,'size':96,'seed':2}}]);a=build(f,tmp_path/'a');b=build(f,tmp_path/'b');assert a==b

@pytest.mark.parametrize('params',[{'style':'bad'},{'style':'slate','relief_mm':-1},{'style':'wood_planks','cells':3}])
def test_invalid_detail(tmp_path,params):
    f=write_spec(tmp_path,[{'id':'a','kind':'material.detail','params':params}]);
    with pytest.raises(AssetError): build(f,tmp_path/'a')
    assert not (tmp_path/'a').exists()


def test_layer_mismatched_scale(tmp_path):
    assets=[{'id':k,'kind':'material.detail','params':{'style':'plaster','size':64,'tile_m':s}} for k,s in [('a',1),('b',2)]];assets.append({'id':'c','kind':'material.layered','depends':['a','b'],'params':{'base':'a','layers':[{'material':'b','mask':{'kind':'uniform'}}],'size':64}})
    with pytest.raises(AssetError,match='tile_m'): build(write_spec(tmp_path,assets),tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_photo_without_inferred_height(tmp_path):
    Image.new('RGB',(64,64),(200,140,80)).save(tmp_path/'p.png');a={'id':'photo','kind':'material.photo','params':{'source':'p.png','license':'fixture','size':64}};m=build(write_spec(tmp_path,[a]),tmp_path/'out')['assets'][0]['metadata'];assert 'height' not in m and 'normal' not in m['maps']


def test_layer_normal_fallback(tmp_path):
    a={'id':'a','kind':'material.surface','params':{'style':'concrete','size':64,'tile_m':1}}; b={'id':'b','kind':'material.detail','params':{'style':'slate','size':64,'tile_m':1}};c={'id':'c','kind':'material.layered','depends':['a','b'],'params':{'base':'a','layers':[{'material':'b','mask':{'kind':'uniform','coverage':.5}}],'size':64}}
    m=build(write_spec(tmp_path,[a,b,c]),tmp_path/'out')['assets'][-1]['metadata'];assert 'normal' in m['maps'] and 'height' not in m


def test_package_selected(output,tmp_path):
    import zipfile
    p,_=output;package(p,tmp_path/'a.zip',['panel_model']);
    with zipfile.ZipFile(tmp_path/'a.zip') as z:assert z.testzip() is None;assert not any('weathered_panels/' in n for n in z.namelist());assert 'assets/panel_model/model.glb' in z.namelist()


@pytest.mark.skipif(not available('blender_executable'),reason='optional Blender')
def test_ao_bake_and_preview(tmp_path,output):
    # Concave corner, with non-overlapping UVs generated by Blender.
    run([executable(),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',ROOT/'examples/ao_source.py','--',tmp_path/'corner.glb'])
    f=write_spec(tmp_path,[{'id':'ao','kind':'texture.bake_ao','params':{'source':'corner.glb','license':'AMT fixture','size':128,'samples':8}}]);m=build(f,tmp_path/'out');a=np.asarray(Image.open(tmp_path/'out/assets/ao/ao.png'));assert a.shape==(128,128) and a.max()>220 and (a[(a>20)&(a<220)]).size>30;assert m['assets'][0]['metadata']['semantic']=='ambient_occlusion'
    from amt.material_preview import render_material
    p,_=output;render_material(p/'assets/rusted_steel',tmp_path/'preview.png',resolution=128,samples=2);assert Image.open(tmp_path/'preview.png').size==(128,128)


def test_channel_texture_dependency(tmp_path):
    Image.new('L',(64,64),100).save(tmp_path/'input.png')
    a={'id':'first','kind':'texture.channels','params':{'size':64,'license':'fixture','channels':{'R':{'file':'input.png','channel':'L'},'G':.5,'B':1}}}
    b={'id':'second','kind':'texture.channels','depends':['first'],'params':{'size':64,'channels':{'R':{'asset':'first','channel':'R','invert':True},'G':0,'B':1}}}
    out=tmp_path/'out';build(write_spec(tmp_path,[a,b]),out);assert Image.open(out/'assets/second/packed.png').getpixel((0,0))==(155,0,255)


def test_reject_16bit_channel_without_conversion(tmp_path):
    Image.fromarray(np.full((64,64),32768,dtype=np.uint16)).save(tmp_path/'input.png')
    a={'id':'a','kind':'texture.channels','params':{'size':64,'license':'fixture','channels':{'R':{'file':'input.png','channel':'L'},'G':0,'B':1}}}
    with pytest.raises(AssetError,match='8-bit'):build(write_spec(tmp_path,[a]),tmp_path/'out')
