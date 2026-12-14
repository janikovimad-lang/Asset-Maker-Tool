"""General material composition and coherent optimization regression contracts."""
import json
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from amt.common import AssetError, Context, json_write, sha
from amt.surface_fields import evaluate_fields, lattice_counts, value_noise, cell_field
from amt.universal_material import compose, verify_material_contract
from amt.material_fields import height_normal, srgb_to_linear
from amt.material_optimize import optimize_material, role_paths
from amt.project import build, verify
from amt.delivery import deliver, preflight
from amt.quality import audit
from amt.production_review import quality_report
from amt.glb import read


def context(tmp_path):
    p=tmp_path/'surface';p.mkdir();return Context(tmp_path,p,{})


def params(**kwargs):return {'tile_m':.4,'size':64,'base':{'surface':{'color':[.2,.3,.4],'roughness':.4,'metallic':.2,'height_mm':0}},**kwargs}


def asset(id,kind,p,depends=()):return {'id':id,'kind':kind,'params':p,'depends':list(depends)}


def request(tmp_path,assets):
    f=tmp_path/'request.json';json_write(f,{'schema':1,'assets':assets});return f


def img(path):
    with Image.open(path) as im:return np.asarray(im).copy()


def test_noise_continuous_across_resolutions(tmp_path):
    ctx=context(tmp_path);spec={'field':{'kind':'noise','scale_m':[.05,.1]}}
    a,d=evaluate_fields(ctx,spec,64,.4,23);b,e=evaluate_fields(ctx,spec,192,.4,23)
    assert np.allclose(a['field'],b['field'][1::3,1::3],atol=2e-6)
    assert d['field']['effective_scale_m']==e['field']['effective_scale_m']==[.05,.1]
    assert d['field']['texels_per_cell']==[8,16]


def test_field_seed_independent_of_order(tmp_path):
    ctx=context(tmp_path);s={'a':{'kind':'noise','scale_m':.1},'b':{'kind':'noise','scale_m':.1}}
    x,_=evaluate_fields(ctx,s,64,.4,1);y,_=evaluate_fields(ctx,dict(reversed(list(s.items()))),64,.4,1);z,_=evaluate_fields(ctx,s,64,.4,2)
    assert np.array_equal(x['a'],y['a']) and not np.array_equal(x['a'],z['a']) and not np.array_equal(x['a'],x['b'])


@pytest.mark.parametrize('kind',['distance','edge','value'])
def test_cells_repeat_and_resolution(kind,tmp_path):
    ctx=context(tmp_path);spec={'cells':{'kind':'cells','scale_m':.1,'output':kind,'jitter':.9}}
    a,_=evaluate_fields(ctx,spec,64,.4,19);b,_=evaluate_fields(ctx,spec,192,.4,19)
    assert np.allclose(a['cells'],b['cells'][1::3,1::3],atol=2e-6)
    assert np.ptp(a['cells'])>.2


def test_cells_distance_matches_independent_periodic_sites():
    n,c,seed=64,4,91;rng=np.random.default_rng(seed);points=.5+(rng.random((c,c,2),dtype=np.float32)-.5)*.9
    yy,xx=np.mgrid[0:c,0:c];sites=points+np.stack([xx,yy],-1);xy=(np.arange(n)+.5)*c/n
    p=np.stack(np.meshgrid(xy,xy),-1);delta=(p[:,:,None,None,:]-sites[None,None,:,:,:]+c/2)%c-c/2
    actual=np.sqrt(np.sum(delta**2,axis=-1)).min(axis=(2,3));a=cell_field(n,c,np.random.default_rng(seed),'distance',.9)
    assert np.allclose(a,np.clip(actual,0,1),atol=2e-6)


def test_dag_forward_references_and_math(tmp_path):
    ctx=context(tmp_path);spec={'mix':{'kind':'combine','a':'a','b':'b','op':'mix','weight':'w'},'a':{'kind':'constant','value':.2},'b':{'kind':'invert','field':'a'},'w':{'kind':'remap','field':'a','input':[0,.4],'curve':'linear'}}
    v,_=evaluate_fields(ctx,spec,64,.4);assert np.allclose(v['mix'],.5)


@pytest.mark.parametrize('op,result',[('add',1.),('subtract',0.),('multiply',.24),('min',.4),('max',.6),('mix',.5)])
def test_field_operations(op,result,tmp_path):
    ctx=context(tmp_path);v,_=evaluate_fields(ctx,{'a':{'kind':'constant','value':.4},'b':{'kind':'constant','value':.6},'result':{'kind':'combine','a':'a','b':'b','op':op}},64,.4);assert np.allclose(v['result'],result)


@pytest.mark.parametrize('spec,pattern',[
    ({'a':{'kind':'invert','field':'b'},'b':{'kind':'invert','field':'a'}},'cycle'),
    ({'a':{'kind':'invert','field':'absent'}},'Unknown field'),
    ({'a':{'kind':'noise','scale_m':.001}},'under-resolved'),
    ({'a':{'kind':'noise','scale_m':1}},'exceeds'),
    ({'a':{'kind':'bands','cycles':[0,0]}},'nonzero'),
    ({'a':{'kind':'bands','cycles':[2,4],'warp':'a'}},'together'),
    ({'a':{'kind':'remap','field':'a','input':[.5,.4]}},'increase'),
    ({'a':{'kind':'cells','scale_m':[.1,.2]}},'isotropic'),
    ({'a':{'kind':'image','file':'missing.png'}},'Missing fields'),
])
def test_invalid_fields_rejected(spec,pattern,tmp_path):
    with pytest.raises(AssetError,match=pattern):evaluate_fields(context(tmp_path),spec,64,.4)


def test_field_memory_limit(tmp_path):
    with pytest.raises(AssetError,match='budget'):evaluate_fields(context(tmp_path),{f'f{i}':{'kind':'constant','value':0} for i in range(9)},2048,.4)


def test_warped_bands_and_grayscale_image(tmp_path):
    a=np.tile(np.linspace(0,65535,64,dtype=np.uint16),(64,1));Image.fromarray(a).save(tmp_path/'mask.png');ctx=context(tmp_path)
    spec={'mask':{'kind':'image','file':'mask.png','license':'fixture'},'wave':{'kind':'bands','cycles':[2,3],'warp':'mask','warp_cycles':.4}}
    v,d=evaluate_fields(ctx,spec,64,.4);assert np.array_equal(v['mask'],a.astype(np.float32)/65535);assert d['mask']['source']['sha256']==sha(tmp_path/'mask.png');assert np.ptp(v['wave'])>.99


def test_linear_color_mask_and_partial_channels(tmp_path):
    ctx=context(tmp_path);m=compose(ctx,params(base={'surface':{'color':[0,0,0],'roughness':.4,'metallic':.2,'height_mm':1}},layers=[{'surface':{'color':[1,1,1]},'mask':.5},{'surface':{'height_mm':2},'height_mode':'add','mask':.25}],outputs=['basecolor','orm','normal','height','roughness','metallic','ao'],save_masks=True))
    assert np.all(img(ctx.output/'basecolor.png')==188);orm=img(ctx.output/'orm.png');assert np.all(orm==[255,102,51]);assert np.isclose(m['height']['min_m'],.0015) and np.isclose(m['height']['max_m'],.0015)
    assert np.all(img(ctx.output/'normal.png')==[128,128,255]);assert np.array_equal(img(ctx.output/'roughness.png'),orm[:,:,1]);assert np.all(img(ctx.output/'mask_1.png')==128);assert verify_material_contract(ctx.output,m)['size']==[64,64]


def test_explicit_map_subset(tmp_path):
    ctx=context(tmp_path);m=compose(ctx,params(outputs=['basecolor','orm','metallic']));assert set(m['maps'])=={'basecolor','orm','metallic'};assert 'height' not in m;assert set(x.name for x in ctx.output.iterdir())=={'basecolor.png','orm.png','metallic.png'}


@pytest.mark.parametrize('outputs',[['normal'],['basecolor','orm','orm'],['basecolor','orm','emission'],'basecolor'])
def test_invalid_output_contract(tmp_path,outputs):
    with pytest.raises(AssetError):compose(context(tmp_path),params(outputs=outputs))


def test_height_normal_uses_physical_scale(tmp_path):
    ctx=context(tmp_path);p=params(fields={'wave':{'kind':'bands','cycles':[2,0]}},base={'surface':{'color':[.3]*3,'height_mm':{'field':'wave','range':[-1,1]}}});m=compose(ctx,p)
    h=img(ctx.output/'height.png')/65535*(m['height']['max_m']-m['height']['min_m'])+m['height']['min_m'];actual=img(ctx.output/'normal.png')/127.5-1
    assert np.max(np.abs(actual-height_normal(h,.4)))<.009
    assert np.max(np.abs(actual[:,:,0]))>.025
    assert np.max(np.abs(actual[:,:,1]))<.005


def test_material_repetition_and_preservation(tmp_path):
    base=asset('source_mat','material.compose',params(fields={'wave':{'kind':'bands','cycles':[3,0]}},base={'surface':{'color':{'field':'wave','low':[.1]*3,'high':[.8]*3},'height_mm':{'field':'wave','range':[-1,1]}}}))
    other=asset('repeated','material.compose',params(tile_m=.8,size=128,base={'material':'source_mat'},layers=[{'mask':1,'surface':{'roughness':.2}}]),['source_mat']);r=build(request(tmp_path,[base,other]),tmp_path/'build');a=tmp_path/'build/assets';m=r['assets'][1]['metadata'];assert m['provenance']['base']['repeats']==2
    assert np.max(np.abs(img(a/'repeated/basecolor.png')[:64,:64].astype(int)-img(a/'source_mat/basecolor.png').astype(int)))<=1
    assert np.array_equal(img(a/'repeated/height.png')[:64,:64],img(a/'source_mat/height.png'));assert audit(tmp_path/'build')['summary']=={'pass':1,'review':1,'error':0}


def test_missing_source_height_explicit_choice(tmp_path):
    a=asset('noheight','material.compose',params(outputs=['basecolor','orm','normal']));b=asset('composite','material.compose',params(base={'material':'noheight'}),['noheight']);f=request(tmp_path,[a,b]);out=tmp_path/'bad'
    with pytest.raises(AssetError,match='no physical height'):build(f,out)
    assert not out.exists();b['params']['base']['missing_height']='flat';r=build(request(tmp_path,[a,b]),tmp_path/'good');assert r['assets'][1]['metadata']['height']['min_m']==0;assert audit(tmp_path/'good')['summary']['review']==1


def test_dependency_preflight(tmp_path):
    p=request(tmp_path,[asset('a','material.compose',params(base={'material':'missing'})),asset('b','material.optimize',{'material':'a'})]);r=preflight(p);assert not r['ready'] and all(x['issues'] for x in r['build_order'])


def test_invalid_repeat_and_layer_height_mode(tmp_path):
    a=asset('src','material.compose',params());b=asset('dest','material.compose',params(tile_m=.6,base={'material':'src'}),['src']);f=request(tmp_path,[a,b]);
    with pytest.raises(AssetError,match='integer'):build(f,tmp_path/'bad')
    with pytest.raises(AssetError,match='height_mode requires'):compose(context(tmp_path),params(layers=[{'mask':.5,'height_mode':'add','surface':{'roughness':.5}}]))


def test_optimize_complete_maps_physical_scale(tmp_path):
    p=params(size=128,fields={'wave':{'kind':'bands','cycles':[4,0]}},base={'surface':{'color':{'field':'wave','low':[.1]*3,'high':[.8]*3},'height_mm':{'field':'wave','range':[-2,2]}}},outputs=['basecolor','orm','normal','height','ao','roughness','metallic']);a=asset('raw','material.compose',p);b=asset('small','material.optimize',{'material':'raw','max_size':64},['raw']);c=asset('exact','material.optimize',{'material':'raw'},['raw']);r=build(request(tmp_path,[a,b,c]),tmp_path/'build');metas=[x['metadata'] for x in r['assets']];base=tmp_path/'build/assets';m=metas[1];assert m['size']==[64,64] and m['height']==metas[0]['height'];assert m['tile_m']==.4
    assert m['material_optimization']['normal_method']=='rebuilt from filtered physical height';assert m['material_optimization']['after_map_bytes']<m['material_optimization']['before_map_bytes']
    h=img(base/'small/height.png')/65535*(m['height']['max_m']-m['height']['min_m'])+m['height']['min_m'];assert np.max(np.abs(img(base/'small/normal.png')/127.5-1-height_normal(h,.4)))<.005
    for k,path in role_paths(metas[0]).items():assert np.array_equal(img(base/'raw'/path),img(base/'exact'/role_paths(metas[2])[k]))
    assert all(x['pixel_exact'] for x in metas[2]['material_optimization']['maps']);assert audit(tmp_path/'build')['summary']['error']==0


def test_optimize_base_missing_map_and_extraction(tmp_path):
    a=asset('base','material.procedural',{'size':64,'color':[.3,.4,.5]});b=asset('opt','material.optimize',{'material':'base','outputs':['basecolor','orm','roughness','normal'],'max_size':32},['base']);r=build(request(tmp_path,[a,b]),tmp_path/'good');m=r['assets'][1]['metadata'];assert m['size']==[32,32] and 'tile_m' not in m and 'height' not in m;assert m['material_optimization']['added_roles']==['roughness']
    b['params']['outputs'].append('height')
    with pytest.raises(AssetError,match='does not exist'):build(request(tmp_path,[a,b]),tmp_path/'bad')


def test_contract_detects_corrupt_split(tmp_path):
    ctx=context(tmp_path);m=compose(ctx,params(outputs=['basecolor','orm','roughness']));Image.new('L',(64,64),0).save(ctx.output/'roughness.png')
    with pytest.raises(AssetError,match='differs'):verify_material_contract(ctx.output,m)


def test_material_to_composed_glb_and_quality_report(tmp_path):
    a=asset('mat','material.compose',params(outputs=['basecolor','orm','normal','height','metallic']));b=asset('part','model.compose',{'definitions':{'part':{'geometry':{'shape':'box','size':[.2,.1,.2],'tile_m':.4},'material':'mat'}},'parts':[{'name':'part','definition':'part'}]},['mat']);f=request(tmp_path,[a,b]);r=deliver(f,tmp_path/'delivery',quality_report_enabled=True);assert r['audit']['error']==0
    d,_=read(tmp_path/'delivery/build/assets/part/model.glb');m=d['materials'][0];assert 'normalTexture' in m and 'metallicRoughnessTexture' in m['pbrMetallicRoughness'] and len(d['images'])==3
    q=json.loads((tmp_path/'delivery/quality/quality-report.json').read_text());m=q['assets'][0];assert (tmp_path/'delivery/quality'/m['previews']['surface']).is_file();assert 'seam_steps' in m['details']['surface_preview']


def test_source_provenance_and_optimization_review(tmp_path):
    Image.new('L',(64,64),100).save(tmp_path/'mask.png')
    a=asset('source_mat','material.compose',params(fields={'mask':{'kind':'image','file':'mask.png','license':'fixture license'}},layers=[{'surface':{'roughness':.8},'mask':'mask'}]));b=asset('next_mat','material.compose',params(base={'material':'source_mat'}),['source_mat']);c=asset('small','material.optimize',{'material':'next_mat','max_size':32},['next_mat']);r=build(request(tmp_path,[a,b,c]),tmp_path/'build');m=r['assets'][1]['metadata'];assert m['provenance']['base']['source_provenance']['method'];assert 'Local scalar image fields: periodicity is not guaranteed' in r['assets'][2]['metadata']['material_optimization']['warnings']
    report=quality_report(tmp_path/'build',tmp_path/'quality',ids=['small']);q=report['assets'][0];assert (tmp_path/'quality'/q['previews']['material_before_after']).is_file()
