import json
from pathlib import Path
import pytest
from PIL import Image
from amt.common import AssetError, sha
from amt.project import plan, build, verify, package
from amt.quality import audit
from amt.glb import read, inspect
from amt.character_assets import _write_doc
from amt.cli import main


def spec(tmp, assets):
    p=tmp/'project.json';p.write_text(json.dumps({'schema':1,'assets':assets}));return p


def item(name, kind='model.prop', params=None, **kw):
    return dict(id=name,kind=kind,params={'style':'crate'} if params is None else params,**kw)


@pytest.fixture
def model(tmp_path):
    root=tmp_path/'out';build(spec(tmp_path,[item('crate')]),root);return root


def change_meta(root, change):
    p=root/'manifest.json';m=json.loads(p.read_text());a=m['assets'][0];change(a['metadata']);q=root/'assets'/a['id']/'asset.json';q.write_text(json.dumps(a['metadata']));f=next(f for f in a['files'] if f['path']=='asset.json');f.update(bytes=q.stat().st_size,sha256=sha(q));a['bytes']=sum(f['bytes'] for f in a['files']);p.write_text(json.dumps(m))


@pytest.mark.parametrize('name',['CON','nul','COM1','LPT9'])
def test_reserved(tmp_path,name):
    with pytest.raises(AssetError,match='Reserved'): plan(spec(tmp_path,[item(name)]))


def test_casefold(tmp_path):
    with pytest.raises(AssetError,match='Duplicate'): plan(spec(tmp_path,[item('Crate'),item('crate')]))


@pytest.mark.parametrize('budget',[0,True,1.2,-1])
def test_early_budget(tmp_path,budget):
    with pytest.raises(AssetError): plan(spec(tmp_path,[item('crate',budget={'max_bytes':budget})]))


def test_wrong_kind(tmp_path):
    with pytest.raises(AssetError): plan(spec(tmp_path,[item('crate',kind=[])]))


def test_integrity_symlink(model):
    p=model/'assets/crate/model.glb';q=p.with_name('temp.glb');p.rename(q);p.symlink_to(q.name)
    with pytest.raises(AssetError,match='symlinks'): verify(model)


def test_verify_dependencies(model):
    p=model/'manifest.json';d=json.loads(p.read_text());d['assets'][0]['depends']=['missing'];p.write_text(json.dumps(d))
    with pytest.raises(AssetError,match='dependency'):verify(model)


def test_audit_clean(model):
    assert audit(model)['summary']=={'pass':1,'review':0,'error':0}


def test_bounds_corruption(model):
    change_meta(model,lambda m:m['bounds']['max'].__setitem__(1,99))
    assert verify(model)['assets']==1
    assert audit(model)['summary']['error']==1


def test_missing_output_ref(model):
    change_meta(model,lambda m:m.update(file='missing.glb'))
    assert audit(model)['summary']['error']==1


@pytest.mark.parametrize('where',['node','mesh','accessor','material','scene'])
def test_glb_negative_refs(model,tmp_path,where):
    d,b=read(model/'assets/crate/model.glb')
    if where=='node':d['scenes'][0]['nodes'][0]=-1
    elif where=='mesh':d['nodes'][0]['mesh']=-1
    elif where=='accessor':d['meshes'][0]['primitives'][0]['attributes']['POSITION']=-1
    elif where=='material':d['meshes'][0]['primitives'][0]['material']=-1
    else:d['scene']=-1
    p=tmp_path/'bad.glb';_write_doc(p,d,b)
    with pytest.raises(AssetError,match='reference'):inspect(p)


def test_partial_pack(tmp_path):
    import zipfile
    assets=[item('mat','material.procedural',{'color':[.3,.4,.5],'size':32}),item('crate',params={'style':'crate','material':'mat'},depends=['mat'])]
    root=tmp_path/'out';build(spec(tmp_path,assets),root);p=tmp_path/'selected.zip';package(root,p,['crate']);dest=tmp_path/'unpacked';zipfile.ZipFile(p).extractall(dest);qa=audit(dest);assert qa['summary']=={'pass':0,'review':1,'error':0};assert any('no tangents' in w for w in qa['assets'][0]['warnings'])


def test_atlas_overlap(tmp_path):
    root=tmp_path/'out';build(spec(tmp_path,[item('smoke','vfx.flipbook',{'kind':'smoke','size':32,'frames':4})]),root)
    assert audit(root)['summary']['pass']==1
    change_meta(root,lambda m:m['frames'][1].update(xywh=m['frames'][0]['xywh']))
    assert audit(root)['summary']['error']==1


def test_audit_cli(model,capsys):
    assert main(['audit',str(model)])==0;assert json.loads(capsys.readouterr().out)['summary']['pass']==1
    change_meta(model,lambda m:m.update(file='unknown.glb'))
    assert main(['audit',str(model)])==1;assert json.loads(capsys.readouterr().out)['summary']['error']==1


def test_filtered_list(capsys):
    assert main(['list','--prefix','animation.','--available'])==0
    rows=json.loads(capsys.readouterr().out);assert len(rows)==7 and all(r['kind'].startswith('animation.') for r in rows)


def test_atlas_uv(tmp_path):
    root=tmp_path/'out';build(spec(tmp_path,[item('smoke','vfx.flipbook',{'kind':'smoke','size':32,'frames':4})]),root)
    change_meta(root,lambda m:m['frames'][0].update(uv_top_left=[0,0,1,1]))
    assert audit(root)['summary']['error']==1


def test_invalid_texture_reference(model,tmp_path):
    d,b=read(model/'assets/crate/model.glb');d['materials'][0]['normalTexture']={'index':-1};p=tmp_path/'bad.glb';_write_doc(p,d,b)
    with pytest.raises(AssetError,match='reference'):inspect(p)


def test_invalid_animation_reference(model,tmp_path):
    d,b=read(model/'assets/crate/model.glb');d['animations']=[{'samplers':[{'input':-1,'output':0}],'channels':[]}];p=tmp_path/'bad.glb';_write_doc(p,d,b)
    with pytest.raises(AssetError,match='reference'):inspect(p)


def test_machine_recipe_through_project(tmp_path):
    root=tmp_path/'out';build(spec(tmp_path,[item('motor','audio.machine',{'style':'motor','mode':'start','duration':.3})]),root)
    assert audit(root)['summary']['pass']==1


def test_character_prepare_through_project(tmp_path):
    from amt.glb import Writer
    from amt.geometry import box
    from amt.rigging import bind
    w=Writer();w.add('part',box([.2,.3,.2]),{});w.write(tmp_path/'static.glb')
    bind(tmp_path/'static.glb',tmp_path/'rigged.glb',[{'name':'root','position':[0,0,0]}],'rigid',{'part':'root'})
    root=tmp_path/'out';build(spec(tmp_path,[item('person','character.prepare',{'source':'rigged.glb','license':'original synthetic fixture'})]),root)
    assert audit(root)['summary']['review']==1


def test_catalog_field_names(capsys):
    assert main(['describe','animation.retarget'])==0
    params=json.loads(capsys.readouterr().out)['params']
    assert {'source','asset','motion_source','motion_asset','license','credit'}<=set(params)


def test_image_and_audio_audit(tmp_path):
    from amt.review import review
    assets=[item('mat','material.detail',{'style':'asphalt','size':64}),item('fx','vfx.electric',{'size':64,'frames':4}),item('hit','audio.event',{'style':'impact','material':'steel','duration':.3,'variants':1})]
    root=tmp_path/'out';build(spec(tmp_path,assets),root)
    assert audit(root)['summary']['pass']==3
    assert review(root,tmp_path/'sheets')['sheets']==2
