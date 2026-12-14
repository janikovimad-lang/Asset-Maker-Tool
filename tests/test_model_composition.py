"""Independent numerical and export checks of general modeling, not product presets."""
from copy import deepcopy
import json, math
from pathlib import Path
import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from amt.common import AssetError, json_write, sha
from amt.composition import pose, expand_parts, local_transforms, sockets, spatial_checks, audit_composition
from amt.composition_geometry import primitive, StaticAsset
from amt.project import build, verify
from amt.delivery import preflight, deliver
from amt.quality import audit
from amt.glb import Writer, read, inspect
from amt.character_assets import accessor
from amt.animation_review import world
from amt.registry import available


def request(tmp,assets,name='request.json'):
    p=tmp/name;json_write(p,{'schema':1,'assets':assets});return p


def compose(params,id='assembly',**extra):return {'id':id,'kind':'model.compose','params':params,**extra}
def defbox():return {'geometry':{'shape':'box','size':[.2,.1,.3]},'sockets':{'top':{'position':[0,.05,0]},'bottom':{'position':[0,-.05,0]}}}
def simple():return {'definitions':{'box':defbox()},'parts':[{'name':'one','definition':'box'}]}
def cad(params,id='cad'):return {'id':id,'kind':'model.solid','params':params}
CAD=pytest.mark.skipif(not available('cadquery'),reason='CadQuery optional')
TRI=pytest.mark.skipif(not available('trimesh'),reason='Trimesh optional')

@pytest.mark.parametrize('spec,slots',[
 ({'shape':'box','size':[1,2,3],'bevel':.1},{'surface','x_pos','x_neg','y_pos','y_neg','z_pos','z_neg'}),
 ({'shape':'cylinder','radius':.2,'height':.3},{'top','bottom','side'}),
 ({'shape':'lathe','profile':[[0,.3],[.2,.3],[.2,0],[0,0]]},{'top','bottom','side'}),
 ({'shape':'pipe','points':[[0,0,0],[0,0,.4],[0,.4,.4]],'radius':.03,'wall':.004,'bend_radius':.08},{'surface'}),
 ({'shape':'extrude','polygon':[[0,0],[.2,0],[.2,.1],[.1,.1],[.1,.2],[0,.2]],'height':.04},{'top','bottom','side'}),
 ({'shape':'ring','outer_radius':.2,'inner_radius':.1,'height':.04},{'top','bottom','side'}),
 ({'shape':'sphere','radius':.2,'segments':32,'rings':16},{'surface'}),
 ({'shape':'mesh','positions':[[0,0,0],[1,0,0],[1,1,0],[0,1,0]],'triangles':[[0,1,2],[0,2,3]],'uv':[[0,0],[1,0],[1,1],[0,1]],'face_slots':['a','b']},{'a','b'}),
])
def test_primitive_contracts(spec,slots):
    g=primitive(spec);assert set(g.slots)==slots and len(g.slots)==len(g.mesh.triangles);g.mesh.validate()

@pytest.mark.parametrize('spec',[
 {'shape':'box','size':[1,1,1],'radius':1},
 {'shape':'ring','outer_radius':.1,'inner_radius':.2,'height':.1},
 {'shape':'extrude','polygon':[[0,0],[1,1],[0,1],[1,0]],'height':.1},
 {'shape':'lathe','profile':[[0,0],[1,1],[0,1],[1,0]]},
 {'shape':'mesh','positions':[[0,0,0],[1,0,0],[0,1,0]],'triangles':[[0,1,2]],'uv':[[0,0],[1,0],[0,1]],'face_slots':[]},
])
def test_reject_invalid_geometry(spec):
    with pytest.raises(AssetError):primitive(spec)

@TRI
def test_ring_and_sphere_closed_and_outward():
    import trimesh
    for spec,expected in [({'shape':'ring','outer_radius':.2,'inner_radius':.1,'height':.07,'segments':96},math.pi*(.2**2-.1**2)*.07),({'shape':'sphere','radius':.2,'segments':64,'rings':32},4/3*math.pi*.2**3)]:
        q=primitive(spec).mesh;m=trimesh.Trimesh(q.positions,q.triangles,process=True);assert m.is_watertight and m.is_winding_consistent and m.volume>0;assert m.volume==pytest.approx(expected,rel=.007)


def test_oriented_attachment_and_hierarchy(tmp_path):
    a={'geometry':{'shape':'box','size':[.2,.1,.3]},'sockets':{'dock':{'position':[0,.05,.01],'rotation':[20,30,40]}}};b={'geometry':{'shape':'cylinder','radius':.02,'height':.1},'sockets':{'plug':{'position':[.01,-.05,.004],'rotation':[10,-30,45]}}}
    p={'definitions':{'a':a,'b':b},'parts':[{'name':'child','definition':'b','attach':{'part':'base','socket':'dock','own_socket':'plug'},'rotation':[0,180,0]},{'name':'base','definition':'a','parent':'root','position':[.2,0,.3],'rotation':[0,60,0]},{'name':'root','position':[.2,.1,.4],'rotation':[0,20,0]}],'origin':'ground','checks':[{'kind':'socket_distance','a':['base','dock'],'b':['child','plug'],'maximum':0}]}
    f=request(tmp_path,[compose(p)]);m=build(f,tmp_path/'out')['assets'][0]['metadata'];path=tmp_path/'out/assets/assembly/model.glb';d,blob=read(path);w=world(d);c=m['composition'];a1=c['socket_frames']['base']['dock'];b1=c['socket_frames']['child']['plug'];assert np.allclose(a1['position'],b1['position'],atol=1e-10)
    expected=w[a1['node']]@pose(rotation=[0,180,0]);assert np.allclose(w[b1['node']],expected,atol=1e-10);assert m['bounds']['min'][1]==pytest.approx(0,abs=1e-7)
    assert audit(tmp_path/'out')['summary']=={'pass':1,'review':0,'error':0};assert audit_composition(path,c)['socket_markers']==2


def test_linear_radial_pattern_parent_frame(tmp_path):
    p=simple();p['origin']='authored';p['parts']=[{'name':'root','position':[1,2,3],'rotation':[0,0,90]},{'name':'pin','definition':'box','parent':'root','position':[.4,0,0],'repeat':{'mode':'radial','count':4,'center':[0,0,0],'axis':[0,1,0]}},{'name':'rail','definition':'box','parent':'root','position':[0,.5,0],'repeat':{'mode':'linear','count':3,'step':[.2,0,0]}}]
    f=request(tmp_path,[compose(p)]);meta=build(f,tmp_path/'out')['assets'][0]['metadata'];c=meta['composition'];assert len(c['parts'])==8;assert c['unique_meshes']==1;assert meta['metrics']['triangles']==12;assert meta['metrics']['scene_triangles']==84
    root=pose([1,2,3],[0,0,90]);expected=root@np.array([0,0,-.4,1]);assert np.allclose(c['parts']['pin_1']['world_translation'],expected[:3]);assert np.allclose(c['parts']['rail_2']['world_translation'],(root@np.array([.4,.5,0,1]))[:3])
    d,_=read(tmp_path/'out/assets/assembly/model.glb');assert len(d['meshes'])==1


def test_material_slots_and_shared_buffers(tmp_path):
    p=simple();p['materials']={'red':{'name':'red','color':[.6,.02,.02,1],'metallic':.8},'brass':{'name':'brass','color':[.6,.4,.06,1],'metallic':.9}};p['definitions']['box']['slots']={'y_pos':'brass'};p['parts']=[{'name':'one','definition':'box','material':'red'},{'name':'two','definition':'box','material':'steel','position':[.4,0,0]},{'name':'three','definition':'box','material':'red','position':[.8,0,0]}];m=build(request(tmp_path,[compose(p)]),tmp_path/'out')['assets'][0]['metadata'];d,b=read(tmp_path/'out/assets/assembly/model.glb');a,c=d['meshes'];assert len(d['meshes'])==2
    assert {q['attributes']['POSITION'] for q in a['primitives']+c['primitives']}=={0};assert {q['indices'] for q in a['primitives']}=={q['indices'] for q in c['primitives']};assert len(d['accessors'])==5;assert len(d['materials'])==3
    for name in ('one','two'):
        part=m['composition']['parts'][name];assert len(set(part['material_slots'].values()))==2
        for q in d['meshes'][d['nodes'][part['node']]['mesh']]['primitives']:
            if q['material']==part['material_slots']['y_pos']:assert accessor(d,b,q['indices']).size==6
    assert audit(tmp_path/'out')['summary']['error']==0


def test_static_dependency_preserves_embedded_textures_and_instancing(tmp_path):
    mat={'id':'surface','kind':'material.detail','params':{'style':'painted_metal','size':64}}
    source={'id':'source','kind':'model.assembly','depends':['surface'],'params':{'parts':[{'name':'shell','shape':'box','size':[.2,.1,.3],'material':'surface'},{'name':'pin','shape':'cylinder','radius':.02,'height':.1,'position':[0,.1,0],'material':'steel'}],'origin':'authored'}}
    p={'definitions':{'a':{'geometry':{'shape':'asset','asset':'source'}}},'parts':[{'name':'one','definition':'a','repeat':{'mode':'linear','count':3,'step':[.4,0,0]}}]}
    out=tmp_path/'out';r=deliver(request(tmp_path,[mat,source,compose(p,depends=['source'])]),out,['assembly']);assert r['package']['ids']==['assembly']
    a,ab=read(out/'build/assets/source/model.glb');b,bb=read(out/'build/assets/assembly/model.glb');assert len(a['meshes'])==len(b['meshes']);assert a['materials']==b['materials'];assert a['textures']==b['textures'];assert len(b['images'])==len(a['images'])
    for i,j in zip(a['images'],b['images']):
        def raw(d,blob,im):v=d['bufferViews'][im['bufferView']];return blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
        assert raw(a,ab,i)==raw(b,bb,j)
    assert inspect(out/'build/assets/assembly/model.glb')['scene_triangles']==3*inspect(out/'build/assets/source/model.glb')['scene_triangles'];assert audit(out/'build')['summary']['error']==0
    import zipfile
    with zipfile.ZipFile(out/'assets.zip') as z:assert not any('assets/source/' in n or 'assets/surface/' in n for n in z.namelist());z.extractall(tmp_path/'packed')
    assert verify(tmp_path/'packed')['assets']==1


@pytest.mark.parametrize('mutation,match',[
 ('duplicate','Duplicate part'),('cycle','cycle'),('unknown','Unknown parent'),('bad_socket','Unknown target attachment socket'),('bad_slot','Unknown material slot'),('repeat_attach','repeat mode requires a geometry part without attach'),('spatial','Spatial check'),('unknown_def','Unknown or missing'),('budget','triangle budget'),('aabb_overlap','Spatial check'),('bad_radial','Radial pattern'),
])
def test_invalid_compositions_are_atomic(tmp_path,mutation,match):
    p=simple();p['parts'].append({'name':'two','definition':'box'});extra={}
    if mutation=='duplicate':p['parts'][1]['name']='ONE'
    elif mutation=='cycle':p['parts'][0]['parent']='two';p['parts'][1]['parent']='one'
    elif mutation=='unknown':p['parts'][0]['parent']='ghost'
    elif mutation=='bad_socket':p['parts'][1]['attach']={'part':'one','socket':'ghost','own_socket':'bottom'}
    elif mutation=='bad_slot':p['parts'][1]['slots']={'ghost':'steel'}
    elif mutation=='repeat_attach':p['parts'][1].update(attach={'part':'one','socket':'top','own_socket':'bottom'},repeat={'mode':'linear','count':2,'step':[1,0,0]})
    elif mutation=='spatial':p['checks']=[{'kind':'aabb_clearance','a':'one','b':'two','minimum':.1}]
    elif mutation=='unknown_def':p['parts'][1]['definition']='ghost'
    elif mutation=='budget':extra={'budget':{'max_triangles':1}}
    elif mutation=='aabb_overlap':p['checks']=[{'kind':'aabb_overlap','a':'one','b':'two','maximum':0}]
    else:p['parts'][1]['repeat']={'mode':'radial','count':3,'center':[0,0,0],'axis':[0,1,0],'step_degrees':180}
    with pytest.raises(AssetError,match=match):build(request(tmp_path,[compose(p,**extra)]),tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_preflight_nested_references(tmp_path):
    p=simple();p['definitions']['box']['material']='not_declared';p['definitions']['source']={'geometry':{'shape':'asset','asset':'ghost'}};p['parts'].append({'name':'two','definition':'source'});r=preflight(request(tmp_path,[compose(p)]));assert not r['ready']
    issues=r['build_order'][0]['issues']
    assert 'definitions.box.material must name a declared dependency' in issues
    assert 'definitions.source.geometry.asset must name a declared dependency' in issues


def test_source_rejects_animation_and_extensions(tmp_path):
    from amt.geometry import box
    w=Writer();i=w.add('part',box([1,1,1]),{});w.translation_clip('x',i,[0,1],[[0,0,0],[1,0,0]]);p=tmp_path/'animated.glb';w.write(p)
    with pytest.raises(AssetError,match='Static asset only'):StaticAsset(p)
    w=Writer();w.add('part',box([1,1,1]),{});w.doc['extensionsUsed']=['KHR_materials_unlit'];p=tmp_path/'extensions.glb';w.write(p)
    with pytest.raises(AssetError,match='extensions'):StaticAsset(p)


def test_optimization_keeps_composition_frames(tmp_path):
    p=simple();p['parts'].append({'name':'two','definition':'box','attach':{'part':'one','socket':'top','own_socket':'bottom'}});opt={'id':'compact','kind':'model.optimize','depends':['assembly'],'params':{'asset':'assembly'}};m=build(request(tmp_path,[compose(p),opt]),tmp_path/'out');a,b=m['assets'];assert a['metadata']['composition']['socket_frames']==b['metadata']['composition']['socket_frames'];assert a['metadata']['metrics']['scene_triangles']==b['metadata']['metrics']['scene_triangles'];assert audit(tmp_path/'out')['summary']['error']==0
    c=deepcopy(b['metadata']['composition']);c['socket_frames']['one']['top']['position'][0]+=1
    with pytest.raises(AssetError,match='Socket position mismatch'):audit_composition(tmp_path/'out/assets/compact/model.glb',c)


def test_reproducibility_and_quality_report(tmp_path):
    f=request(tmp_path,[compose(simple())]);a=deliver(f,tmp_path/'one',quality_report_enabled=True);b=deliver(f,tmp_path/'two',quality_report_enabled=True);assert a['package']['sha256']==b['package']['sha256'];q=json.loads((tmp_path/'one/quality/quality-report.json').read_text());assert q['assets'][0]['metadata']['composition']['parts']['one'];assert q['assets'][0]['qa']['checks'][-1]['composition']['socket_markers']==2;assert q['assets'][0]['previews']['geometry']


@CAD
@TRI
def test_cad_real_bore_and_volume(tmp_path):
    import trimesh
    p={'base':{'shape':'box','size':[.3,.04,.2]},'operations':[{'operation':'difference','tool':{'shape':'cylinder','radius':.04,'height':.08}}],'origin':'authored'};r=build(request(tmp_path,[cad(p)]),tmp_path/'out')['assets'][0]['metadata'];expected=.3*.04*.2-math.pi*.04**2*.04
    assert r['solid_authoring']['volume_m3']==pytest.approx(expected,rel=1e-7);assert r['solid_authoring']['solid_count']==1
    d,b=read(tmp_path/'out/assets/cad/model.glb');q=d['meshes'][0]['primitives'][0];xyz=accessor(d,b,q['attributes']['POSITION']);f=accessor(d,b,q['indices']).reshape(-1,3);m=trimesh.Trimesh(xyz,f,process=True);assert m.is_watertight and m.is_winding_consistent;assert m.volume==pytest.approx(expected,rel=.001)
    section=m.section(plane_origin=[0,0,0],plane_normal=[0,1,0]);assert len(section.discrete)==2;assert min(np.linalg.norm(x[:,[0,2]],axis=1).min() for x in section.discrete)==pytest.approx(.04,rel=.001)
    assert audit(tmp_path/'out')['summary']['error']==0

@CAD
@pytest.mark.parametrize('kind',['fillet','chamfer'])
def test_real_cad_edge_finishing(tmp_path,kind):
    p={'base':{'shape':'box','size':[.2,.1,.15]},'edge_finish':{'kind':kind,'radius':.005,'edges':'linear'}};m=build(request(tmp_path,[cad(p)]),tmp_path/'out')['assets'][0]['metadata'];assert m['solid_authoring']['edge_finish']['edges']==12;assert m['solid_authoring']['volume_m3']<.2*.1*.15;assert m['metrics']['scene_triangles']>12

@CAD
@pytest.mark.parametrize('op,expected',[('union',.0015),('intersection',.0005),('difference',.0005)])
def test_boolean_modes(tmp_path,op,expected):
    box={'shape':'box','size':[.1,.1,.1]};p={'base':box,'operations':[{'operation':op,'tool':{**box,'position':[.05,0,0]}}]};m=build(request(tmp_path,[cad(p)]),tmp_path/'out')['assets'][0]['metadata'];assert m['solid_authoring']['volume_m3']==pytest.approx(expected,rel=1e-7)

@CAD
def test_disconnected_reject_or_preserve_all(tmp_path):
    box={'shape':'box','size':[.1,.1,.1]};p={'base':box,'operations':[{'operation':'union','tool':{**box,'position':[.4,0,0]}}]};f=request(tmp_path,[cad(p)]);
    with pytest.raises(AssetError,match='Disconnected'):build(f,tmp_path/'bad')
    p['allow_disconnected']=True;m=build(request(tmp_path,[cad(p)]),tmp_path/'good')['assets'][0]['metadata'];assert m['solid_authoring']['solid_count']==2;assert m['solid_authoring']['volume_m3']==pytest.approx(.002);assert m['bounds']['size'][0]==pytest.approx(.5)

@CAD
def test_nonchanging_boolean_is_review(tmp_path):
    box={'shape':'box','size':[.1,.1,.1]};p={'base':box,'operations':[{'operation':'difference','tool':{**box,'position':[.4,0,0]}}]};m=build(request(tmp_path,[cad(p)]),tmp_path/'out')['assets'][0]['metadata'];assert not m['solid_authoring']['operations'][0]['volume_changed'];assert audit(tmp_path/'out')['summary']['review']==1

@CAD
def test_empty_intersection_rejected(tmp_path):
    box={'shape':'box','size':[.1,.1,.1]};p={'base':box,'operations':[{'operation':'intersection','tool':{**box,'position':[.4,0,0]}}]};
    with pytest.raises(AssetError,match='invalid or empty'):build(request(tmp_path,[cad(p)]),tmp_path/'out')

@CAD
@pytest.mark.parametrize('base,volume',[
 ({'shape':'sphere','radius':.08},4/3*math.pi*.08**3),
 ({'shape':'extrude','polygon':[[0,0],[.2,0],[.2,.1],[0,.1]],'height':.04},.2*.1*.04),
 ({'shape':'cylinder','radius':.08,'height':.16,'rotation':[90,0,0]},math.pi*.08**2*.16),
])
def test_cad_general_primitives(tmp_path,base,volume):
    m=build(request(tmp_path,[cad({'base':base})]),tmp_path/'out')['assets'][0]['metadata'];assert m['solid_authoring']['volume_m3']==pytest.approx(volume,rel=1e-6);assert audit(tmp_path/'out')['summary']['error']==0
