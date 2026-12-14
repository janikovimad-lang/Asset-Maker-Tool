from copy import deepcopy
from pathlib import Path
import hashlib, json, zipfile
import numpy as np
import pytest
from amt.common import AssetError, json_read, json_write, number, sha
from amt.glb import Writer, inspect, read
from amt.geometry import box
from amt.character_assets import _write_doc, accessory
from amt.project import build, verify, package, ProjectDocument
from amt.delivery import deliver
from amt.quality import audit
from amt.catalog import catalog, parameter_issues


def prop(id='body'):
    return {'id':id,'kind':'model.prop','params':{'style':'crate'}}


def project(tmp,assets=None):
    p=tmp/'p.json';json_write(p,{'schema':1,'assets':assets or [prop()]});return p


@pytest.mark.parametrize('raw',['{"x":1e999}','{"x":-1e999}','{"x":NaN}','{"x":1,"x":2}','{"x":{"y":1,"y":2}}'])
def test_invalid_json(tmp_path,raw):
    p=tmp_path/'bad.json';p.write_text(raw)
    with pytest.raises(AssetError):json_read(p)


def test_large_int_number():
    with pytest.raises(AssetError,match='finite'):number(10**400,'large')


def animation_fixture(tmp):
    w=Writer();i=w.add('part',box([1,1,1]),{});w.translation_clip('move',i,[0,1],[[0,0,0],[1,0,0]]);p=tmp/'source.glb';w.write(p);return read(p)


@pytest.mark.parametrize('case',['duplicate_time','negative_time','descending_time','bad_input_type','bad_interpolation','duplicate_target','bad_target','bad_count','matrix_trs','nonaffine','matrix_animation','short_buffer','bool_count','zero_view','bad_view_offset'])
def test_invalid_glb(tmp_path,case):
    d,b=animation_fixture(tmp_path);a=d['animations'][0];s=a['samplers'][0];t=d['accessors'][s['input']];v=d['bufferViews'][t['bufferView']];o=v.get('byteOffset',0)+t.get('byteOffset',0)
    if case in ('duplicate_time','negative_time','descending_time'):
        raw=bytearray(b);raw[o:o+8]=np.array({'duplicate_time':[0,0],'negative_time':[-1,1],'descending_time':[1,0]}[case],dtype='<f4').tobytes();b=raw
    elif case=='bad_input_type':t['type']='VEC2';t['count']=1
    elif case=='bad_interpolation':s['interpolation']='UNKNOWN'
    elif case=='duplicate_target':a['channels'].append(deepcopy(a['channels'][0]))
    elif case=='bad_target':a['channels'][0]['target']['path']='other'
    elif case=='bad_count':d['accessors'][s['output']]['count']=1
    elif case in ('matrix_trs','nonaffine','matrix_animation'):
        n=d['nodes'][0];n.pop('translation',None);n['matrix']=np.eye(4).ravel().tolist()
        if case=='matrix_trs':n['translation']=[0,0,0];d.pop('animations')
        elif case=='nonaffine':n['matrix'][3]=.1;d.pop('animations')
    elif case=='short_buffer':d['buffers'][0]['byteLength']=1
    elif case=='bool_count':t['count']=True
    elif case=='zero_view':v['byteLength']=0
    elif case=='bad_view_offset':v['byteOffset']=.5
    p=tmp_path/'bad.glb';_write_doc(p,d,b)
    with pytest.raises(AssetError):inspect(p)


def test_valid_cubic_animation(tmp_path):
    w=Writer();i=w.add('part',box([1,1,1]),{});t=w.accessor(np.array([0,1]),'time');v=w.accessor(np.zeros((6,3)),'translation');w.doc['animations']=[{'samplers':[{'input':t,'output':v,'interpolation':'CUBICSPLINE'}],'channels':[{'sampler':0,'target':{'node':i,'path':'translation'}}]}];p=tmp_path/'valid.glb';w.write(p);assert inspect(p)['scene_triangles']==12


def test_selected_cycle_and_reversed_order(tmp_path):
    a,b=prop('a'),prop('b');b['depends']=['a'];root=tmp_path/'out';build(project(tmp_path,[a,b]),root);package(root,tmp_path/'s.zip',['b','a']);
    with zipfile.ZipFile(tmp_path/'s.zip') as z:z.extractall(tmp_path/'selected')
    assert verify(tmp_path/'selected')['assets']==2
    p=tmp_path/'selected/manifest.json';m=json_read(p);m['assets'][1]['depends']=['b'];json_write(p,m)
    with pytest.raises(AssetError,match='cycle'):verify(p.parent)


def test_build_snapshot_matches_exact_bytes(tmp_path,monkeypatch):
    import amt.project as module
    p=project(tmp_path);raw=p.read_bytes();real=module.plan
    def mutate(doc):
        result=real(doc);p.write_text('{}');return result
    monkeypatch.setattr(module,'plan',mutate)
    result=build(p,tmp_path/'out');assert result['project_sha256']==hashlib.sha256(raw).hexdigest()


def test_delivery_snapshot_preflight(tmp_path,monkeypatch):
    import amt.delivery as module
    p=project(tmp_path);raw=p.read_bytes();real=module.preflight
    def mutate(doc,ids):
        r=real(doc,ids);p.write_text('{}');return r
    monkeypatch.setattr(module,'preflight',mutate)
    result=deliver(p,tmp_path/'out');assert result['project_sha256']==hashlib.sha256(raw).hexdigest();assert 'compiled_project' not in result


def test_pack_changed_file_rejected(tmp_path,monkeypatch):
    import amt.project as module
    root=tmp_path/'out';build(project(tmp_path),root);real=module.verify
    def mutate(p):
        result=real(p);f=root/'assets/body/model.glb';data=bytearray(f.read_bytes());data[-1]^=1;f.write_bytes(data);return result
    monkeypatch.setattr(module,'verify',mutate)
    with pytest.raises(AssetError,match='changed during packaging'):package(root,tmp_path/'bad.zip',['body'])
    assert not (tmp_path/'bad.zip').exists();assert not list(tmp_path.glob('.amt-pack-*'))


def test_accessory_multiple_scenes_rejected(tmp_path):
    w=Writer();a=w.add('original',box([1,1,1]),{});b=w.add('active',box([1,1,1]),{});w.doc['scenes']=[{'nodes':[a]},{'nodes':[b]}];w.doc['scene']=1;w.write(tmp_path/'src.glb')
    p={'source':'src.glb','license':'fixture','source_points':[[0,0,0],[1,0,0],[0,1,0]],'target_points':[[2,0,0],[3,0,0],[2,1,0]]}
    with pytest.raises(AssetError,match='one scene'):build(project(tmp_path,[{'id':'fit','kind':'model.accessory_fit','params':p}]),tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_compressed_audio_reaudit(tmp_path):
    sf=pytest.importorskip('soundfile');from amt.registry import available
    if not available('ffmpeg_executable'):pytest.skip('FFmpeg unavailable')
    from scipy.io import wavfile
    wavfile.write(tmp_path/'x.wav',48000,np.int16(10000*np.sin(np.arange(4800)*.1)))
    root=tmp_path/'out';build(project(tmp_path,[{'id':'sound','kind':'audio.compress','params':{'source':'x.wav','license':'fixture'}}]),root);r=audit(root);assert r['summary']['pass']==1;assert r['assets'][0]['checks'][0]['frames']==4800
    m=json_read(root/'manifest.json');a=m['assets'][0];f=root/'assets/sound/audio.flac';sf.write(f,np.zeros(1200),48000,format='FLAC',subtype='PCM_16');entry=next(x for x in a['files'] if x['path']==f.name);entry.update(bytes=f.stat().st_size,sha256=sha(f));a['bytes']=sum(x['bytes'] for x in a['files']);json_write(root/'manifest.json',m);assert verify(root)['assets']==1;assert audit(root)['summary']['error']==1


@pytest.mark.parametrize('kind',sorted(catalog()))
def test_each_recipe_unknown_field(kind):
    assert any('Unknown parameter: __audit_unknown__'==x for x in parameter_issues(kind,{'__audit_unknown__':True}))
