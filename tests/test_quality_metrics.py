import json
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from scipy.io import wavfile
from amt.common import AssetError, json_write, sha
from amt.glb import Writer
from amt.geometry import box
from amt.quality_metrics import file_metrics
from amt.target_optimization import assess, optimize_target, compare_assets, record_selection
from amt.production_review import quality_report
from amt.project import build, verify
from amt.delivery import deliver
from amt.registry import available


def model(path, animated=False):
    w=Writer();i=w.add('part',box([1,2,3]),{})
    if animated:w.translation_clip('slide',i,[0,.25,.5,.75,1],[[0,0,0],[.25,0,0],[.5,0,0],[.75,0,0],[1,0,0]])
    w.write(path);return path


def manifest(tmp_path,assets):
    p=tmp_path/'request.json';json_write(p,{'schema':1,'assets':assets});return p


@pytest.mark.parametrize('goal,met,regression',[('bytes',False,'bytes'),('triangles',True,'bytes'),('texture_edge',True,'bytes'),('animation_keys',True,'bytes')])
def test_goal_not_one_size_fits_all(goal,met,regression):
    a={'bytes':100,'triangles':100,'texture_edge':512,'animation_keys':100};b={'bytes':120,'triangles':50,'texture_edge':256,'animation_keys':20}
    r=assess(a,b,goal);assert r['meets_constraints']==met and regression in r['regressions'];assert not assess(a,b,goal,constraints={'bytes':100})['meets_constraints']


def test_unknown_metric_cannot_pass():
    assert not assess({'bytes':100,'texture_edge':128},{'bytes':50,'texture_edge':None},'bytes',constraints={'texture_edge':128})['meets_constraints']


def test_compaction_selection_and_no_overwrite(tmp_path):
    p=model(tmp_path/'a.glb');h=sha(p);out=tmp_path/'candidates';r=optimize_target(p,out,goal='bytes',license='test',previews=True)
    assert r['suggested'] in ('compact','original') and r['selection'] is None
    assert sha(p)==h and len(r['candidates'])==2
    for a in r['candidates']:
        assert a['metrics']['triangles']==12 and all(v['iou']==1 for v in a['comparison']['silhouette']['views'])
        assert (out/a['comparison']['preview']).is_file()
    choice=record_selection(out,r['suggested'],'Preserve geometry',tmp_path/'choice.json');assert choice['sha256']==sha(out/choice['file'])
    with pytest.raises(AssetError):record_selection(out,r['suggested'],'again',tmp_path/'choice.json')
    with pytest.raises(AssetError):optimize_target(p,out,goal='bytes',license='test')
    (out/choice['file']).write_bytes(b'changed')
    with pytest.raises(AssetError,match='changed'):record_selection(out,r['suggested'],'test',tmp_path/'new.json')


def test_unmet_budget(tmp_path):
    p=model(tmp_path/'a.glb');r=optimize_target(p,tmp_path/'results',goal='triangles',maximum=1,license='test');assert r['suggested'] is None and r['status']=='goal_unmet'


def test_png_policy_and_comparison(tmp_path):
    p=tmp_path/'a.png';Image.fromarray(np.random.default_rng(42).integers(0,256,(64,128,3),dtype=np.uint8)).save(p)
    with pytest.raises(AssetError,match='role'):optimize_target(p,tmp_path/'bad',goal='texture_edge',texture_size=32,license='test')
    r=optimize_target(p,tmp_path/'out',goal='texture_edge',maximum=32,texture_size=32,role='color',license='test',previews=True)
    assert r['suggested']=='textures'; byid={a['id']:a for a in r['candidates']};assert byid['compact']['comparison']['media_review']['pixel_exact'];assert byid['textures']['metrics']['size']==[32,16]


def test_animation_comparison(tmp_path):
    p=model(tmp_path/'a.glb',True);r=optimize_target(p,tmp_path/'out',goal='animation_keys',translation_tolerance=1e-6,license='test',previews=True)
    assert r['suggested']=='animation';a=next(x for x in r['candidates'] if x['id']=='animation');assert a['metrics']['animation_keys']==2
    assert all(p['silhouette_iou']==1 for c in a['comparison']['animation_review']['clips'] for p in c['phases']);assert (tmp_path/'out'/a['comparison']['animation_preview']).is_file()


@pytest.mark.skipif(not available('ffmpeg_executable') or not available('soundfile'),reason='FFmpeg and libsndfile optional')
def test_audio_exact_preview(tmp_path):
    p=tmp_path/'a.wav';wavfile.write(p,48000,np.int16(np.sin(np.arange(4800)*.05)*10000));r=optimize_target(p,tmp_path/'out',goal='bytes',license='test',previews=True)
    a=next(x for x in r['candidates'] if x['id']=='flac');assert a['comparison']['media_review']['decoded_sample_exact'];assert a['metrics']['frames']==4800


def test_compare_distinguishes_geometry_and_bytes(tmp_path):
    a=model(tmp_path/'a.glb');b=model(tmp_path/'b.glb');r=compare_assets(a,b,tmp_path/'out');assert r['changes']['triangles']['delta']==0;assert r['silhouette']['views'][0]['iou']==1
    assert (tmp_path/'out/comparison.json').is_file()


def test_quality_report_integrity_and_preview_links(tmp_path):
    p=manifest(tmp_path,[{'id':'part','kind':'model.prop','params':{'style':'crate'}},{'id':'optimized','kind':'model.optimize','depends':['part'],'params':{'asset':'part'}},{'id':'surface','kind':'material.procedural','params':{'size':32,'color':[.3,.4,.5]}}]);build(p,tmp_path/'build');h=sha(tmp_path/'build/manifest.json')
    r=quality_report(tmp_path/'build',tmp_path/'report',ids=['optimized','surface']);assert r['qa_summary']['error']==0 and len(r['assets'])==2
    a=r['assets'][0];assert a['details']['before_after']['changes']['triangles']['delta']==0;assert a['previews']['geometry']!=a['previews']['before_after']
    assert all((tmp_path/'report'/f).is_file() for a in r['assets'] for f in a['previews'].values());assert sha(tmp_path/'build/manifest.json')==h and verify(tmp_path/'build')['assets']==3
    with pytest.raises(AssetError):quality_report(tmp_path/'build',tmp_path/'build'/'report')


def test_quality_report_no_previews_and_delivery(tmp_path):
    p=manifest(tmp_path,[{'id':'part','kind':'model.prop','params':{'style':'crate'}}]);r=deliver(p,tmp_path/'delivery',quality_report_enabled=True);assert r['quality_report']=='quality/quality-report.json'
    import zipfile
    with zipfile.ZipFile(tmp_path/'delivery/assets.zip') as z:assert not any('quality/' in f or 'preview' in f for f in z.namelist())
    r=quality_report(tmp_path/'delivery/build',tmp_path/'only_metrics',previews=False);assert r['review_summary']['preview_files']==0


def test_failed_lod_is_visible(tmp_path,monkeypatch):
    from amt import modeling_backend
    def fail(*a):raise AssetError('backend unavailable')
    monkeypatch.setattr(modeling_backend,'lod',fail);p=model(tmp_path/'a.glb');r=optimize_target(p,tmp_path/'out',goal='triangles',maximum=6,lod_ratio=.5,license='test')
    assert r['status']=='goal_unmet';assert next(x for x in r['candidates'] if x['id']=='lod')['status']=='failed';assert not (tmp_path/'out/lod').exists()


def test_lod_chain_uses_measured_candidate(tmp_path,monkeypatch):
    from amt import modeling_backend
    def fake(ctx,params):
        # Controlled fixture stands in for Blender; this tests orchestration only.
        w=Writer();w.add('part',box([1,2,3]),{});w.write(ctx.output/'lod1.glb');return {'lods':[{}, {'file':'lod1.glb'}]}
    monkeypatch.setattr(modeling_backend,'lod',fake);p=model(tmp_path/'a.glb');r=optimize_target(p,tmp_path/'out',goal='bytes',lod_ratio=.5,license='test')
    assert [a['id'] for a in r['candidates']]==['original','compact','lod','lod-compact'];assert r['candidates'][-1]['operations']==['model.lod','model.optimize']


def test_silhouette_constraint_fails_closed(tmp_path,monkeypatch):
    from amt import target_optimization
    monkeypatch.setattr(target_optimization,'load_model',lambda p: (_ for _ in ()).throw(AssetError('Unsupported geometry')))
    p=model(tmp_path/'a.glb');r=optimize_target(p,tmp_path/'out',goal='bytes',min_silhouette_iou=.99,license='test');assert r['status']=='goal_unmet' and all(not a['assessment']['silhouette_constraint']['met'] for a in r['candidates'])


def test_silhouette_constraint_uses_measured_values(tmp_path):
    p=model(tmp_path/'a.glb');r=optimize_target(p,tmp_path/'out',goal='bytes',min_silhouette_iou=1,license='test');assert r['suggested'] and all(a['assessment']['silhouette_constraint']['actual_minimum']==1 for a in r['candidates'])


def test_single_sample_metrics_retained(tmp_path):
    p=tmp_path/'one.wav';wavfile.write(p,48000,np.array([123],dtype=np.int16));m=file_metrics(p)
    assert m['frames']==1 and m['sample_rate']==48000 and m['bytes']==p.stat().st_size
    assert 'analysis' not in m and 'metric_warning' in m
