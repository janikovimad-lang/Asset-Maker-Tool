from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import json
import shutil
import numpy as np
import pytest
from PIL import Image
from scipy.io import wavfile
from amt.common import AssetError, json_write
from amt.geometry import box
from amt.glb import Writer, inspect
from amt.project import build, package, verify
from amt.quality import audit
from amt.registry import available
from amt.animation_review import inspect_animation
from amt.audio_review import preview
from amt.publication import publish_directory, publish_file


def manifest(root, kind, params, budget=None):
    p=root/'request.json';a={'id':'item','kind':kind,'params':params}
    if budget: a['budget']=budget
    json_write(p,{'schema':1,'assets':[a]});return p


@pytest.mark.skipif(not available('cadquery'),reason='CAD optional')
def test_two_step_roots(tmp_path):
    import cadquery as cq
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    writer=STEPControl_Writer();p=tmp_path/'two.step'
    for x in (0,100):writer.Transfer(cq.Workplane('XY').box(10,20,30).translate((x,0,0)).val().wrapped,STEPControl_AsIs)
    writer.Write(str(p));assert cq.importers.importStep(str(p)).size()==2
    f=manifest(tmp_path,'model.step',{'source':p.name,'units':'mm','license':'fixture','origin':'authored'})
    m=build(f,tmp_path/'out')['assets'][0]['metadata'];assert m['cad_roots']==2
    assert [m['bounds'][k][0] for k in ('min','max')]==pytest.approx([-.005,.105]);assert audit(tmp_path/'out')['summary']['error']==0


@pytest.mark.parametrize('mode,indices',[(4,[0,1,2,0,2,3]),(5,[0,1,3,2]),(6,[0,1,2,3])])
def test_triangle_budget(tmp_path,mode,indices):
    w=Writer();w.add('board',box([1,1,1]),{});prim=w.doc['meshes'][0]['primitives'][0];prim.update(mode=mode,indices=w.accessor(np.array(indices),'indices',34963));w.write(tmp_path/'board.glb')
    assert inspect(tmp_path/'board.glb')['scene_triangles']==2
    p={'source':'board.glb','license':'fixture'}
    f=manifest(tmp_path,'model.import',p,{'max_triangles':1})
    with pytest.raises(AssetError,match='triangle budget exceeded'):build(f,tmp_path/'bad')
    f=manifest(tmp_path,'model.import',p,{'max_triangles':2});assert build(f,tmp_path/'good')['assets'][0]['metadata']['metrics']['scene_triangles']==2


@pytest.mark.skipif(not available('ffmpeg_executable') or not available('soundfile'),reason='FFmpeg and optional libsndfile required')
@pytest.mark.parametrize('n',[32,800,4800,4801,9600,12345,48000,96000])
def test_vorbis_duration(tmp_path,n):
    import soundfile as sf
    x=np.int16(np.sin(np.arange(n)*440*2*np.pi/48000)*10000);wavfile.write(tmp_path/'a.wav',48000,x)
    f=manifest(tmp_path,'audio.compress',{'source':'a.wav','license':'fixture','format':'ogg'})
    r=build(f,tmp_path/'out')['assets'][0]['metadata'];assert r['decoded_frames']==n and r['snr_db']>15
    y,rate=sf.read(tmp_path/'out/assets/item/audio.ogg',dtype='int16');assert rate==48000 and y.shape==x.shape
    assert np.sqrt(np.mean((x.astype(float)-y)**2))<500
    if r['ffmpeg_decoded_frames']!=n:assert r['decoder_warning'] and audit(tmp_path/'out')['summary']['review']==1


def test_preview_no_overwrite(tmp_path):
    wavfile.write(tmp_path/'a.wav',48000,np.int16(np.sin(np.arange(4800)*.1)*10000));p=tmp_path/'sentinel.png';Image.new('RGB',(3,3),'red').save(p);original=p.read_bytes()
    with pytest.raises(AssetError,match='fresh'):preview(tmp_path/'a.wav',p)
    assert p.read_bytes()==original
    f=manifest(tmp_path,'material.procedural',{'size':32,'color':[.3,.4,.5]});build(f,tmp_path/'out');asset=tmp_path/'out/assets/item/basecolor.png';old=asset.read_bytes()
    with pytest.raises(AssetError):preview(tmp_path/'a.wav',asset)
    with pytest.raises(AssetError,match='outside'):preview(tmp_path/'a.wav',tmp_path/'out/assets/item/new.png')
    assert asset.read_bytes()==old and verify(tmp_path/'out')['assets']==1
    preview(tmp_path/'a.wav',tmp_path/'valid.png');assert (tmp_path/'valid.png').is_file()


def test_unnamed_duplicate_clips(tmp_path):
    w=Writer();i=w.add('board',box([1,1,1]),{});w.translation_clip('x',i,[0,1],[[0,0,0],[1,0,0]]);w.translation_clip('same',i,[0,1],[[0,0,0],[0,1,0]]);w.translation_clip('same',i,[0,1],[[0,0,0],[0,0,1]]);w.doc['animations'][0].pop('name');p=tmp_path/'model.glb';w.write(p)
    r=inspect_animation(p,samples=3)['clips'];assert [c['selector'] for c in r]==['#0','#1','#2'];assert r[0]['name']==''
    assert inspect_animation(p,'#2',samples=3)['clips'][0]['index']==2
    with pytest.raises(AssetError,match='ambiguous'):inspect_animation(p,'same',samples=3)


def test_deterministic_zip(tmp_path):
    f=manifest(tmp_path,'model.prop',{'style':'crate'});build(f,tmp_path/'out');package(tmp_path/'out',tmp_path/'a.zip',['item']);p=tmp_path/'out/assets/item/model.glb';p.touch();package(tmp_path/'out',tmp_path/'b.zip',['item']);assert (tmp_path/'a.zip').read_bytes()==(tmp_path/'b.zip').read_bytes()


def test_tangent_warning(tmp_path):
    w=Writer();im=tmp_path/'normal.png';Image.new('RGB',(4,4),(128,128,255)).save(im);w.add('board',box([1,1,1]),{'normal':im});p=tmp_path/'model.glb';w.write(p);assert any('no tangents' in x for x in inspect(p)['warnings'])
    f=manifest(tmp_path,'model.import',{'source':p.name,'license':'fixture'});build(f,tmp_path/'out');assert audit(tmp_path/'out')['summary']['review']==1


def competitor(source,target,kind):
    try:
        (publish_file if kind=='file' else publish_directory)(source,target);return 'won'
    except AssetError:return 'exists'


@pytest.mark.parametrize('kind',['file','directory'])
def test_concurrent_publication(tmp_path,kind):
    sources=[tmp_path/'a',tmp_path/'b'];target=tmp_path/'target'
    for i,p in enumerate(sources):
        if kind=='directory':p.mkdir();(p/'content').write_text(str(i))
        else:p.write_text(str(i))
    with ProcessPoolExecutor(max_workers=2,mp_context=__import__("multiprocessing").get_context("spawn")) as pool:
        result=list(pool.map(competitor,sources,[target]*2,[kind]*2))
    assert sorted(result)==['exists','won'];assert (target/'content' if kind=='directory' else target).read_text()==str(result.index('won'))


@pytest.mark.parametrize('bridge',['blender_bridge.py','material_blender_bridge.py'])
@pytest.mark.parametrize('missing_oidn',[False,True])
def test_denoising_fallback(bridge,missing_oidn,capsys):
    # Exercise exact standalone Blender function without requiring a second Blender build.
    import ast
    from types import SimpleNamespace
    src=Path(__file__).resolve().parents[1]/'amt'/bridge
    tree=ast.parse(src.read_text());func=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='render_with_fallback')
    scene=SimpleNamespace(cycles=SimpleNamespace(use_denoising=True));calls=[]
    def render(**kwargs):
        calls.append(scene.cycles.use_denoising)
        if missing_oidn and scene.cycles.use_denoising:raise RuntimeError('Failed to denoise, build has no OpenImageDenoise support')
    env={'bpy':SimpleNamespace(ops=SimpleNamespace(render=SimpleNamespace(render=render)))}
    exec(compile(ast.Module(body=[func],type_ignores=[]),str(src),'exec'),env)
    env['render_with_fallback'](scene)
    assert calls==([True,False] if missing_oidn else [True]);assert ('AMT_DENOISE_FALLBACK' in capsys.readouterr().out)==missing_oidn


def package_competitor(root,target,ids):
    try: package(root,target,ids);return 'won'
    except AssetError:return 'exists'


def test_concurrent_pack(tmp_path):
    from multiprocessing import get_context
    f=tmp_path/'request.json';json_write(f,{'schema':1,'assets':[{'id':i,'kind':'model.prop','params':{'style':'crate'}} for i in ('a','b')]});build(f,tmp_path/'out')
    targets=[tmp_path/'a.zip',tmp_path/'b.zip'];root=tmp_path/'out';target=tmp_path/'winner.zip'
    for i,p in zip(('a','b'),targets):package(root,p,[i])
    with ProcessPoolExecutor(max_workers=2,mp_context=get_context('spawn')) as pool:result=list(pool.map(package_competitor,[root]*2,[target]*2,[['a'],['b']]))
    assert sorted(result)==['exists','won'];assert target.read_bytes()==targets[result.index('won')].read_bytes()
