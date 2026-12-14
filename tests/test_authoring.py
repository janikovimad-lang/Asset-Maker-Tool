"""Unified API regression: ordinary manifests remain the single execution format."""
from copy import deepcopy
from pathlib import Path
import json, zipfile
import pytest
from amt.authoring import AuthoringProject, AssetBundle, capabilities, load_workflow
from amt.project import ProjectDocument, plan, build, verify
from amt.delivery import preflight
from amt.common import AssetError, json_write, sha
from amt.catalog import catalog
from amt.cli import main
from amt.registry import recipes
from amt.contracts import output_family


def prop(id='box',**kw):
    return {'id':id,'kind':'model.prop','params':{'style':'crate',**kw}}


def surface(id='surface'):
    return {'id':id,'kind':'material.detail','params':{'style':'asphalt','size':64}}


def template():
    return {'parameters':{'dimensions':{'type':'array','default':[.2,.3,.4]}},'inputs':{'surface':'material'},'assets':[
        {'id':'compact','kind':'model.optimize','params':{'asset':{'$ref':'body'}}},
        prop('body',material={'$input':'surface'},size={'$param':'dimensions'})]}


def draft(tmp):
    p=AuthoringProject(tmp);p.add(surface());return p


def test_catalog_discovery_complete():
    c=capabilities();assert set(c)==set(recipes())==set(catalog())
    assert all(v['output_family']!='unknown' for v in c.values())
    assert c['fluid.compose']['output_family']=='fluid'
    assert c['vfx.mesh']['output_family']=='model'
    assert c['audio.compress']['output_family']=='audio'
    assert c['audio.compose']['output_family']=='audio_takes'
    c['fluid.compose']['parameters'].clear();assert capabilities('fluid.')['fluid.compose']['parameters']


def test_namespace_forward_refs_and_reuse(tmp_path):
    p=draft(tmp_path);t=template();before=deepcopy(t)
    a=p.instantiate('a',t,inputs={'surface':'surface'});b=p.instantiate('b',t,parameters={'dimensions':[.6,.4,.5]},inputs={'surface':'surface'})
    assert t==before and a=={'compact':'a--compact','body':'a--body'} and b['body']=='b--body'
    doc=p.compile();_,order,_=plan(doc);assert [x['id'] for x in order]==['surface','a--body','a--compact','b--body','b--compact']
    assert order[1]['params']['size']==[.2,.3,.4] and order[3]['params']['size']==[.6,.4,.5]
    assert order[1]['depends']==['surface'] and order[2]['depends']==['a--body']
    assert p.preflight(['b--compact'])['ready']
    assert len(p.preflight(['b--compact'])['build_order'])==3


def test_snapshot_and_disk_equivalence(tmp_path):
    p=draft(tmp_path);p.instantiate('a',template(),inputs={'surface':'surface'});doc=p.compile();old=doc.data;doc.data['assets'].clear();p.add(prop('extra'))
    assert doc.data==old and len(p.compile().data['assets'])==4
    f=doc.write(tmp_path/'compiled.json');assert sha(f)==doc.digest
    a=build(doc,tmp_path/'memory',selected_ids=['a--compact']);b=build(f,tmp_path/'disk',selected_ids=['a--compact']);assert a==b
    assert a['project_sha256']==doc.digest
    with pytest.raises(AssetError,match='exists'):doc.write(f)
    other=tmp_path/'other';other.mkdir()
    with pytest.raises(AssetError,match='source directory'):doc.write(other/'wrong.json')


def test_delivery_bundle_and_provenance(tmp_path):
    p=draft(tmp_path);p.instantiate('a',template(),inputs={'surface':'surface'});r=p.deliver(tmp_path/'out',['a--compact'])
    assert r['package']['ids']==['a--compact'];assert r['compiled_project']=='compiled-project.json'
    assert sha(tmp_path/'out/compiled-project.json')==r['project_sha256']
    b=AssetBundle(tmp_path/'out/build');assert b.file('a--compact').name=='model.glb';assert b.file('surface','orm.png').is_file()
    assert [x['id'] for x in b.inventory()]==['surface','a--body','a--compact']
    with zipfile.ZipFile(tmp_path/'out/assets.zip') as z:z.extractall(tmp_path/'unpacked')
    b2=AssetBundle(tmp_path/'unpacked');assert len(b2.inventory())==1
    with pytest.raises(AssetError,match='tracked'):b.file('surface','../manifest.json')
    with pytest.raises(AssetError,match='Unknown output'):b.file('other')
    b.file('surface','orm.png').write_bytes(b'bad')
    with pytest.raises(AssetError,match='Integrity'):b.file('a--compact')


@pytest.mark.parametrize('case', ['missing_input','wrong_family','unknown_input','unknown_parameter','wrong_parameter_type','unused_parameter','unknown_ref','mixed_marker','cycle','duplicate_id','long_id','duplicate_dep','unused_input','unknown_explicit','bad_budget'])
def test_invalid_template_atomic(tmp_path,case):
    p=draft(tmp_path);t=template();inputs={'surface':'surface'};params={};prefix='a'
    if case=='missing_input':inputs={}
    elif case=='wrong_family':p.add(prop());inputs={'surface':'box'}
    elif case=='unknown_input':inputs={'surface':'absent'}
    elif case=='unknown_parameter':params={'other':1}
    elif case=='wrong_parameter_type':params={'dimensions':True}
    elif case=='unused_parameter':t['parameters']['unused']={'type':'integer','default':1}
    elif case=='unknown_ref':t['assets'][0]['params']['asset']={'$ref':'absent'}
    elif case=='mixed_marker':t['assets'][0]['params']['asset']={'$ref':'body','other':1}
    elif case=='cycle':t['assets'][1]['depends']=['compact']
    elif case=='duplicate_id':t['assets'].append(prop('BODY'))
    elif case=='long_id':prefix='x'*64
    elif case=='duplicate_dep':t['assets'][0]['depends']=['body','body']
    elif case=='unused_input':t['assets'][1]['params']['material']='steel'
    elif case=='unknown_explicit':t['assets'][0]['depends']=['absent']
    elif case=='bad_budget':t['assets'][0]['budget']={'max_bytes':{'$ref':'body'}}
    old=p.compile().data
    with pytest.raises(AssetError):p.instantiate(prefix,t,parameters=params,inputs=inputs)
    assert p.compile().data==old


def test_duplicate_namespace_atomic(tmp_path):
    p=draft(tmp_path);p.instantiate('a',template(),inputs={'surface':'surface'});old=p.compile().data
    with pytest.raises(AssetError,match='Duplicate'):p.instantiate('A',template(),inputs={'surface':'surface'})
    assert p.compile().data==old


def test_literal_strings_not_rewritten(tmp_path):
    p=AuthoringProject(tmp_path);t={'assets':[{'id':'body','kind':'model.compose','params':{'definitions':{'body':{'geometry':{'shape':'box','size':[.2,.2,.2]}}},'parts':[{'name':'body','definition':'body'}]}}]}
    p.instantiate('a',t);a=p.compile().data['assets'][0];assert a['params']['parts'][0]['name']=='body';assert a['depends']==[]


def test_parameter_values_are_data_not_placeholders(tmp_path):
    p=AuthoringProject(tmp_path);t={'parameters':{'p':{'type':'object'}},'assets':[{'id':'body','kind':'model.prop','params':{'$param':'p'}}]}
    p.instantiate('a',t,parameters={'p':{'style':'crate','material':{'$ref':'missing'}}});assert p.compile().data['assets'][0]['params']['material']=={'$ref':'missing'}


@pytest.mark.parametrize('kind,params,expected',[
    ('fluid.compose',{'mode':'channel','path':{},'material_asset':'x'},'material'),
    ('model.optimize',{'asset':'x'},'model'),
    ('model.prop',{'style':'crate','material':'x'},'material'),
    ('audio.loudness',{'source':{'asset':'x'}},'audio_takes'),
    ('texture.channels',{'channels':{'R':{'asset':'x','channel':'R'},'G':0,'B':0}},'material or texture'),
    ('material.layered',{'base':'x','layers':[{'material':'x'}]},'material'),
    ('rig.hierarchy',{'asset':'x','joints':[],'mode':'rigid'},'model'),
])
def test_wrong_dependency_families(tmp_path,kind,params,expected):
    p=AuthoringProject(tmp_path);p.add({'id':'x','kind':'particle.atlas','params':{'kind':'spark'}});p.add({'id':'bad','kind':kind,'params':params,'depends':['x']});r=p.preflight();assert not r['ready'];assert any('expected '+expected in x for x in r['build_order'][-1]['issues'])


def test_compressed_audio_not_take_source(tmp_path):
    p=AuthoringProject(tmp_path);p.add({'id':'x','kind':'audio.compress','params':{'source':'x.wav','license':'fixture'}});p.add({'id':'bad','kind':'audio.master','params':{'source':{'asset':'x'}},'depends':['x']});assert any('expected audio_takes' in x for x in p.preflight()['build_order'][-1]['issues'])


def test_unselected_backend_not_required(tmp_path,monkeypatch):
    import amt.delivery
    monkeypatch.setattr(amt.delivery,'available',lambda x:False)
    p=draft(tmp_path);p.add({'id':'cad','kind':'model.step','params':{'source':'missing.step','license':'fixture','units':'mm'}});assert not p.preflight()['ready'];assert p.preflight(['surface'])['ready']


def test_local_source_resolution(tmp_path,monkeypatch):
    from PIL import Image
    root=tmp_path/'source';root.mkdir();Image.new('RGBA',(8,8),(255,100,10,255)).save(root/'sprite.png')
    p=AuthoringProject(root);p.add({'id':'sprite','kind':'image.sprite','params':{'source':'sprite.png','license':'fixture','size':32}})
    monkeypatch.chdir(tmp_path);p.build(tmp_path/'build');assert AssetBundle(tmp_path/'build').file('sprite').exists()
    p2=AuthoringProject(root);p2.add({'id':'bad','kind':'image.sprite','params':{'source':'../missing.png','license':'fixture','size':32}})
    with pytest.raises(AssetError,match='outside project'):p2.build(tmp_path/'bad')
    assert not (tmp_path/'bad').exists()


def test_cli_and_load(tmp_path,capsys):
    wf=tmp_path/'workflow.json';json_write(wf,{'schema':1,'templates':{'t':template()},'steps':[{'asset':surface()},{'id':'a','use':'t','inputs':{'surface':'surface'}}]})
    p=load_workflow(wf);assert p.preflight()['ready']
    assert main(['workflow-compile',str(wf),'--out',str(tmp_path/'compiled.json')])==0;assert json.loads(capsys.readouterr().out)==p.compile().data
    assert main(['workflow-plan',str(wf),'--ids','a--compact'])==0;assert json.loads(capsys.readouterr().out)['ready']
    assert main(['workflow-deliver',str(wf),'--ids','a--compact','--out',str(tmp_path/'out')])==0;capsys.readouterr()
    assert main(['bundle-inspect',str(tmp_path/'out/build')])==0;assert len(json.loads(capsys.readouterr().out))==3
    assert main(['capabilities','--prefix','fluid.'])==0;assert list(json.loads(capsys.readouterr().out))==['fluid.compose']


def test_build_budget_and_failed_delivery(tmp_path):
    p=draft(tmp_path);t=template();t['assets'][0]['budget']={'max_bytes':1};p.instantiate('a',t,inputs={'surface':'surface'})
    with pytest.raises(AssetError,match='budget'):p.deliver(tmp_path/'bad',['a--compact'])
    assert not (tmp_path/'bad').exists() and not list(tmp_path.glob('.amt-deliver-*'))


def test_from_manifest(tmp_path):
    f=tmp_path/'manifest.json';json_write(f,{'schema':1,'assets':[surface()]});p=AuthoringProject.from_manifest(f);assert p.compile().data==json.loads(f.read_text())


def test_explicit_order_dependency(tmp_path):
    p=draft(tmp_path);t=template();t['assets'][0]['depends']=[{'$input':'surface'},'body'];p.instantiate('a',t,inputs={'surface':'surface'});assert p.compile().data['assets'][1]['depends']==['surface','a--body']


def test_invalid_budget_value_not_added(tmp_path):
    p=draft(tmp_path);t=template();t['assets'][0]['budget']={'max_bytes':0};before=p.compile().data
    with pytest.raises(AssetError,match='max_bytes'):p.instantiate('a',t,inputs={'surface':'surface'})
    assert p.compile().data==before
    with pytest.raises(AssetError,match='Invalid dependencies'):p.add({**prop(),'depends':1})
    assert p.compile().data==before
