import ast, inspect, json, textwrap, zipfile
from pathlib import Path
import pytest
from amt.catalog import catalog, guide, parameter_issues
from amt.common import AssetError, json_write
from amt.registry import recipes
from amt.project import plan, build, verify, selected_order
from amt.delivery import preflight, deliver
from amt.cli import main
from amt import importers, asset_optimize, detail_surfaces, __version__

ROOT=Path(__file__).resolve().parents[1]

def spec(path, assets):
    p=path/'request.json'; json_write(p,{'schema':1,'assets':assets});return p

def prop(id='crate',**extra):
    return {'id':id,'kind':'model.prop','params':{'style':'crate'},**extra}


def source_fields(r):
    validators = {
        'character.prepare': importers.prepare,
        'animation.reduce': asset_optimize.glb_recipe,
        'material.detail': detail_surfaces._generate_detail,
    }
    fn = validators.get(r.name, r.build)
    t = ast.parse(textwrap.dedent(inspect.getsource(fn)))
    p = next(arg.arg for arg in t.body[0].args.args if arg.arg in ('p', 'params'))
    c=next(c for c in ast.walk(t) if isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id=='fields' and isinstance(c.args[0],ast.Name) and c.args[0].id==p)
    a=c.args[1]; a=(a.body if r.name=='animation.reduce' else a.orelse) if isinstance(a,ast.IfExp) else a
    keys=set(ast.literal_eval(a));req=set(ast.literal_eval(c.args[2])) if len(c.args)>2 else set()
    if r.name=='character.prepare':keys.remove('require_skin')
    return keys,req

@pytest.mark.parametrize('kind',list(recipes()))
def test_catalog_contract(kind,tmp_path):
    r=recipes()[kind]; g=guide(kind);keys,req=source_fields(r)
    assert set(g['parameters'])==keys
    assert {k for k,v in g['parameters'].items() if v['required']}==req
    assert g['optional_backends']==list(r.optional)
    assert all(g[x] for x in ('summary','role','when_to_use','limitations','outputs','review'))
    assert (ROOT/g['reference']).is_file() and (ROOT/g['source_file']).is_file()
    assert (ROOT/g['best_practices']['documentation']).is_file()
    data=g['example']['manifest'];p=tmp_path/'request.json';json_write(p,data);_,order,_=plan(p)
    assert any(a['id']==g['example']['target'] and a['kind']==kind for a in order)
    assert all(not parameter_issues(a['kind'],a['params']) for a in order)
    if g['example']['source']:
        raw=json.loads((ROOT/g['example']['source']).read_text())
        _,selected=selected_order(raw['assets'],[g['example']['target']])
        assert data['assets']==selected


def test_catalog_filter_and_copy():
    assert set(catalog())==set(recipes())
    assert all(k.startswith('audio.') for k in catalog('audio.'))
    g=guide('model.gear');g['parameters'].clear();assert guide('model.gear')['parameters']
    with pytest.raises(AssetError): guide('none')

@pytest.mark.parametrize('kind,params',[
    ('model.prop',{}),('model.prop',{'style':'crate','surprise':1}),('model.optimize',{}),('model.optimize',{'source':'a.glb'}),('model.optimize',{'asset':'a','license':'x'}),('animation.retarget',{'asset':'a','motion_asset':'b','motion_license':'x','clip':'walk','name':'new','mapping':{}}),('material.pbr',{'basecolor':'a.png','roughness':.5,'metallic':0,'license':'x','normal':'n.png','height':'h.png'}),('material.photo',{'source':'a.png','license':'x','height_source':'h.png','height_from_luminance':True}),('vfx.flipbook',{'sources':['a','b']}),('audio.compress',{'source':'x.wav','license':'x','format':'flac','quality':5})])
def test_preflight_invalid_fields(kind,params):
    assert parameter_issues(kind,params)


def test_preflight_skips_unselected_backend(tmp_path,monkeypatch):
    import amt.delivery
    monkeypatch.setattr(amt.delivery,'available',lambda x:False)
    f=spec(tmp_path,[prop(),{'id':'other','kind':'model.step','params':{'source':'a.step','license':'test','units':'mm'}}]);assert not preflight(f)['ready'];assert preflight(f,['crate'])['ready']


def test_selected_delivery(tmp_path):
    a={'id':'surface','kind':'material.detail','params':{'style':'asphalt','size':64}}
    b=prop('crate',depends=['surface']);b['params']['material']='surface'
    f=spec(tmp_path,[a,b,{'id':'unrelated','kind':'model.step','params':{'source':'absent.step','license':'fixture','units':'mm'}}])
    assert [x['id'] for x in preflight(f,['crate'])['build_order']]==['surface','crate']
    out=tmp_path/'result';r=deliver(f,out,['crate']);assert r['package']['ids']==['crate'];assert r['audit']['error']==0
    assert verify(out/'build')['assets']==2
    with zipfile.ZipFile(out/'assets.zip') as z:
        assert z.testzip() is None;z.extractall(tmp_path/'unpacked');assert all('surface/' not in n for n in z.namelist())
    assert verify(tmp_path/'unpacked')['assets']==1
    assert json.loads((out/'delivery.json').read_text())['artistic_approval']=='not assessed'
    with pytest.raises(AssetError,match='exists'):deliver(f,out,['crate'])
    assert deliver(f,tmp_path/'with_dep',['crate'],include_dependencies=True)['package']['ids']==['surface','crate']


def test_selected_build_hash_and_order(tmp_path):
    f=spec(tmp_path,[prop('a'),prop('b',depends=['a']),prop('c')]);m=build(f,tmp_path/'build',selected_ids=['b']);assert [x['id'] for x in m['assets']]==['a','b'];assert m['amt_version']==__version__
    for ids in ([],['none'],['a','a'],'a',[1]):
        with pytest.raises(AssetError):preflight(f,ids)


def test_delivery_failed_budget_atomic(tmp_path):
    f=spec(tmp_path,[prop(budget={'max_bytes':1})]);out=tmp_path/'bad'
    with pytest.raises(AssetError,match='budget'):deliver(f,out)
    assert not out.exists() and not list(tmp_path.glob('.amt-deliver-*'))


def test_delivery_failed_preflight_atomic(tmp_path):
    f=spec(tmp_path,[{'id':'bad','kind':'model.prop','params':{}}]);out=tmp_path/'bad'
    with pytest.raises(AssetError,match='Preflight'):deliver(f,out)
    assert not out.exists()


def test_audit_error_and_strict_warning(tmp_path,monkeypatch):
    import amt.delivery as d
    f=spec(tmp_path,[prop()]);out=tmp_path/'bad'
    monkeypatch.setattr(d,'audit',lambda _: {'summary':{'error':1,'pass':0,'review':0},'assets':[{'id':'crate','status':'error'}]})
    with pytest.raises(AssetError,match='audit failed'):deliver(f,out)
    assert not out.exists()
    monkeypatch.setattr(d,'audit',lambda _: {'summary':{'error':0,'pass':0,'review':1},'assets':[{'id':'crate','status':'review'}]})
    with pytest.raises(AssetError,match='Strict'):deliver(f,out,strict=True)
    assert not out.exists()
    assert deliver(f,out)['audit']['review']==1


def test_declared_asset_dependency(tmp_path):
    f=spec(tmp_path,[prop(),{'id':'x','kind':'model.optimize','params':{'asset':'crate'}}]);assert not preflight(f)['ready']


def test_cli_describe_catalog_and_preflight(tmp_path,capsys):
    assert main(['describe','model.prop'])==0;d=json.loads(capsys.readouterr().out);assert d['parameters']['style']['required'] and d['example']
    assert main(['describe','model.prop','--brief'])==0;assert 'parameters' not in json.loads(capsys.readouterr().out)
    assert main(['catalog','--prefix','rig.'])==0;assert set(json.loads(capsys.readouterr().out))=={'rig.bind','rig.robot','rig.hierarchy'}
    f=spec(tmp_path,[prop()]);assert main(['preflight',str(f)])==0;assert json.loads(capsys.readouterr().out)['ready']
    assert main(['deliver',str(f),'--out',str(tmp_path/'out')])==0;assert json.loads(capsys.readouterr().out)['package']['ids']==['crate']


def test_rough_terrain_normals(tmp_path):
    from examples.material_fixture import make
    from amt.glb import read
    from amt.character_assets import accessor
    import numpy as np
    make(tmp_path)
    f=spec(tmp_path,[{'id':'terrain','kind':'model.terrain','params':{'source':'synthetic_height.png','license':'fixture','size':[10,10],'height':2}}])
    m=build(f,tmp_path/'terrain')['assets'][0]['metadata'];assert m['grid']['flat_normal_fallback_triangles']>0
    assert m['metrics']['triangles']==128*128*2
    doc,blob=read(tmp_path/'terrain/assets/terrain/model.glb');q=doc['meshes'][0]['primitives'][0];p=accessor(doc,blob,q['attributes']['POSITION']);n=accessor(doc,blob,q['attributes']['NORMAL']);f=accessor(doc,blob,q['indices']).reshape(-1,3)
    cross=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
    assert (cross[:,1]>0).all() and (np.sum(cross*n[f].mean(axis=1),axis=1)>=-1e-6).all()
    assert np.allclose(m['bounds']['size'][::2],[10,10])
