import json, shutil
from pathlib import Path
import numpy as np
import pytest
from PIL import Image, PngImagePlugin
from scipy.io import wavfile
from scipy.spatial.transform import Rotation
from amt.glb import Writer, read, inspect
from amt.geometry import box
from amt.glb_optimize import optimize, reduce_linear, reduce_rotation
from amt.character_assets import accessor
from amt.animation_tools import tracks, sample, clip
from amt.animation_review import poses, deformed
from amt.project import build,verify
from amt.common import AssetError
from amt.optimization_review import inventory
from amt.registry import available

ROOT=Path(__file__).resolve().parents[1]

def make_model(path):
    w=Writer();w.add('part',box([1,1,1]),{'name':'metal'});w.accessor(np.ones((1000,3)), 'position');w.translation_clip('move',0,np.linspace(0,2,21),np.stack([np.linspace(0,2,21),np.zeros(21),np.zeros(21)],axis=1));w.write(path);return path

def recipe(tmp,kind,params):
    p=tmp/'manifest.json';p.write_text(json.dumps({'schema':1,'assets':[{'id':'result','kind':kind,'params':params}]}));build(p,tmp/'out');return tmp/'out/assets/result'

def test_model_compact(tmp_path):
    src=make_model(tmp_path/'original.glb');dst=tmp_path/'optimized.glb';r=optimize(src,dst);assert r['saved_bytes']>11000 and r['uint16_indices']==1
    d,b=read(src);e,f=read(dst);assert d['nodes']==e['nodes']
    for m,n in zip(d['meshes'],e['meshes']):
        for p,q in zip(m['primitives'],n['primitives']):
            for k in p['attributes']:assert np.array_equal(accessor(d,b,p['attributes'][k]),accessor(e,f,q['attributes'][k]))
            assert np.array_equal(accessor(d,b,p['indices']),accessor(e,f,q['indices']))
    a=list(tracks(d,b,clip(d,'move')))[0];z=list(tracks(e,f,clip(e,'move')))[0];assert np.array_equal(a[2],z[2]) and np.array_equal(a[3],z[3])
    assert inspect(src)['bounds']==inspect(dst)['bounds']

def test_reduce_linear():
    t=np.linspace(0,1,21);v=np.stack([t,t*0,t*0],axis=1);ids,error=reduce_linear(t,v,1e-10);assert len(ids)==2 and error<1e-10
    v[10,1]=1;ids,error=reduce_linear(t,v,.01);assert 10 in ids and error<=.01

def test_reduce_rotation():
    t=np.linspace(0,1,61);q=Rotation.from_euler('z',(90*t)[:,None],degrees=True).as_quat();ids,error=reduce_rotation(t,q,.001);assert len(ids)==2 and error<.001

def test_recipe_reduce(tmp_path):
    make_model(tmp_path/'source.glb');base=recipe(tmp_path,'animation.reduce',{'source':'source.glb','license':'fixture','translation_tolerance_m':1e-6});r=json.loads((base/'optimization.json').read_text());assert r['key_reductions'][0]['after']==2

def test_step(tmp_path):
    w=Writer();w.add('part',box([1,1,1]),{'name':'m'});w.translation_clip('step',0,[0,1,2,3,4],[[0,0,0],[0,0,0],[1,0,0],[1,0,0],[2,0,0]]);w.doc['animations'][0]['samplers'][0]['interpolation']='STEP';w.write(tmp_path/'a.glb');r=optimize(tmp_path/'a.glb',tmp_path/'b.glb',reduce_keys=True);assert r['key_reductions'][0]['after']==3
    d,b=read(tmp_path/'a.glb');e,f=read(tmp_path/'b.glb');a=list(tracks(d,b,clip(d,'step')))[0];z=list(tracks(e,f,clip(e,'step')))[0];ts=np.linspace(0,4,1001);assert np.array_equal(sample(a[2],a[3],a[4],a[1],ts),sample(z[2],z[3],z[4],z[1],ts))

def test_extension_rejected(tmp_path):
    w=Writer();w.add('part',box([1,1,1]),{'name':'m'});w.doc['extensionsUsed']=['UNKNOWN_extension'];w.write(tmp_path/'a.glb');
    with pytest.raises(AssetError,match='extensions'):optimize(tmp_path/'a.glb',tmp_path/'b.glb')
    assert not (tmp_path/'b.glb').exists()

def test_same_path_rejected(tmp_path):
    p=make_model(tmp_path/'a.glb');before=p.read_bytes()
    with pytest.raises(AssetError):optimize(p,p)
    assert p.read_bytes()==before

@pytest.mark.parametrize('mode',['RGB','RGBA','L','I;16'])
def test_lossless_png(tmp_path,mode):
    rng=np.random.default_rng(42);shape=(64,64,3) if mode=='RGB' else (64,64,4) if mode=='RGBA' else (64,64);a=rng.integers(0,65536 if mode=='I;16' else 256,shape,dtype=np.uint16 if mode=='I;16' else np.uint8);Image.fromarray(a).save(tmp_path/'a.png',compress_level=0);base=recipe(tmp_path,'texture.optimize',{'source':'a.png','license':'fixture'});assert np.array_equal(np.asarray(Image.open(base/'texture.png')),a);assert (base/'texture.png').stat().st_size<=(tmp_path/'a.png').stat().st_size

def test_metadata_preserved(tmp_path):
    info=PngImagePlugin.PngInfo();info.add_text('test','keep');Image.new('RGB',(16,16)).save(tmp_path/'a.png',pnginfo=info);base=recipe(tmp_path,'texture.optimize',{'source':'a.png','license':'fixture'});assert (base/'texture.png').read_bytes()==(tmp_path/'a.png').read_bytes()

def test_color_linear(tmp_path):
    a=np.zeros((32,32,3),np.uint8);a[:,::2]=255;Image.fromarray(a).save(tmp_path/'a.png');base=recipe(tmp_path,'texture.optimize',{'source':'a.png','license':'fixture','role':'color','max_size':1});v=np.asarray(Image.open(base/'texture.png'))[0,0];assert np.max(abs(v.astype(int)-188))<=1

def test_alpha_resize(tmp_path):
    a=np.zeros((32,32,4),np.uint8);a[:,::2]=[255,0,0,255];a[:,1::2]=[0,0,255,0];Image.fromarray(a).save(tmp_path/'a.png');base=recipe(tmp_path,'texture.optimize',{'source':'a.png','license':'fixture','role':'color','max_size':1});v=np.asarray(Image.open(base/'texture.png'))[0,0];assert v[0]==255 and v[2]==0 and 126<=v[3]<=129

def test_normal_resize(tmp_path):
    a=np.empty((64,64,3),np.uint8);a[:]=[128,128,255];a[:,::2]=[218,128,218];Image.fromarray(a).save(tmp_path/'a.png');base=recipe(tmp_path,'texture.optimize',{'source':'a.png','license':'fixture','role':'normal','max_size':16});v=np.asarray(Image.open(base/'texture.png')).astype(float)/127.5-1;assert np.max(abs(np.linalg.norm(v,axis=-1)-1))<.008

def test_height_resize_refused(tmp_path):
    Image.fromarray(np.zeros((32,32),np.uint16)).save(tmp_path/'a.png');
    with pytest.raises(AssetError,match='Resizing requires an 8-bit source'):recipe(tmp_path,'texture.optimize',{'source':'a.png','license':'fixture','max_size':16})
    assert not (tmp_path/'out').exists()

@pytest.mark.skipif(not available('ffmpeg_executable'),reason='FFmpeg unavailable')
@pytest.mark.parametrize('kind',['flac','ogg'])
def test_audio(tmp_path,kind):
    t=np.arange(96000)/48000;x=np.int16(np.sin(t*440*2*np.pi)*18000);wavfile.write(tmp_path/'a.wav',48000,x);base=recipe(tmp_path,'audio.compress',{'source':'a.wav','license':'fixture','format':kind});r=json.loads((base/'optimization.json').read_text());assert r['frames']==len(x) and r['after_bytes']<r['before_bytes'];assert r['decoded_pcm_exact'] if kind=='flac' else r['snr_db']>15

@pytest.mark.skipif(not available('ffmpeg_executable'),reason='FFmpeg unavailable')
def test_pcm24(tmp_path):
    import wave
    x=np.arange(-100000,100000,5,dtype=np.int32);raw=x.astype('<i4').view(np.uint8).reshape(-1,4)[:,:3].tobytes();
    with wave.open(str(tmp_path/'a.wav'),'wb') as f:f.setparams((1,3,48000,len(x),'NONE','not compressed'));f.writeframes(raw)
    base=recipe(tmp_path,'audio.compress',{'source':'a.wav','license':'fixture'});r=json.loads((base/'optimization.json').read_text());assert r['bits']==24 and r['decoded_pcm_exact']

@pytest.fixture(scope='module')
def robot(tmp_path_factory):
    p=tmp_path_factory.mktemp('opt_robot');build(ROOT/'examples/animation.json',p/'out');return p/'out/assets/baked/model.glb'

def test_skin_exact(tmp_path,robot):
    dst=tmp_path/'b.glb';r=optimize(robot,dst);assert r['saved_bytes']>200000;d,b=read(robot);e,f=read(dst)
    for x,y in zip(poses(d,b,'wave_30fps',np.linspace(0,2,13)),poses(e,f,'wave_30fps',np.linspace(0,2,13))):
        for (_,_,a),(_,_,z) in zip(deformed(d,b,x),deformed(e,f,y)):assert np.array_equal(a,z)

def test_robot_rotation_reduction(tmp_path,robot):
    dst=tmp_path/'b.glb';r=optimize(robot,dst,reduce_keys=True,rotation_tol=.01);assert sum(x['before']-x['after'] for x in r['key_reductions'])>140;assert max(x['max_local_error'] for x in r['key_reductions'])<.01
    d,b=read(robot);e,f=read(dst)
    for x,y in zip(poses(d,b,'wave_30fps',np.linspace(0,2,83)),poses(e,f,'wave_30fps',np.linspace(0,2,83))):
        for (_,_,a),(_,_,z) in zip(deformed(d,b,x),deformed(e,f,y)):assert np.max(abs(a-z))<1e-4

def test_inventory(tmp_path):
    src=make_model(tmp_path/'a.glb');p=tmp_path/'manifest.json';p.write_text(json.dumps({'schema':1,'assets':[{'id':i,'kind':'model.optimize','params':{'source':'a.glb','license':'fixture'}} for i in ('a','b')]}));build(p,tmp_path/'out');r=inventory(tmp_path/'out');assert r['assets']==2 and r['duplicate_file_bytes']>0

def test_embedded_dedup_and_resize(tmp_path):
    rng=np.random.default_rng(42);im=np.uint8(rng.integers(0,256,(128,128,3)));Image.fromarray(im).save(tmp_path/'texture.png',compress_level=0);w=Writer();w.add('part',box([1,1,1]),{'name':'m','basecolor':str(tmp_path/'texture.png')});v=w.doc['images'][0]['bufferView'];off=w.doc['bufferViews'][v]['byteOffset'];raw=bytes(w.data[off:off+w.doc['bufferViews'][v]['byteLength']]);i=w.view(raw);w.doc['images'].append({'bufferView':i,'mimeType':'image/png'});w.doc['textures'].append({'source':1});w.doc['materials'].append({'name':'other','pbrMetallicRoughness':{'baseColorTexture':{'index':1}}});w.doc['meshes'][0]['primitives'].append(dict(w.doc['meshes'][0]['primitives'][0],material=1));w.write(tmp_path/'a.glb')
    r=optimize(tmp_path/'a.glb',tmp_path/'b.glb');assert r['after_counts']['images']==1 and r['saved_bytes']>=len(raw);d,b=read(tmp_path/'b.glb');v=d['bufferViews'][d['images'][0]['bufferView']];assert b[v['byteOffset']:v['byteOffset']+v['byteLength']]==raw
    r=optimize(tmp_path/'a.glb',tmp_path/'c.glb',max_texture_size=32);assert r['after_bytes']<r['before_bytes']/4;assert all(i['after_size']==[32,32] for i in r['image_changes']);assert r['metrics']['scene_triangles']==inspect(tmp_path/'a.glb')['scene_triangles']

def test_conflicting_image_roles(tmp_path):
    Image.new('RGB',(64,64),(128,128,255)).save(tmp_path/'a.png',compress_level=0);w=Writer();w.add('p',box([1,1,1]),{'name':'m','basecolor':str(tmp_path/'a.png'),'normal':str(tmp_path/'a.png')});w.write(tmp_path/'a.glb');r=optimize(tmp_path/'a.glb',tmp_path/'b.glb',max_texture_size=16);assert r['image_changes'][0]['status']=='skipped' and 'conflicting' in r['image_changes'][0]['reason']
