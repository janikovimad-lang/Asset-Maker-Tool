"""Independent numerical and end-to-end checks for composable sound and loudness."""
import json, shutil, subprocess, re, wave
from pathlib import Path
import numpy as np
import pytest
from scipy.signal import periodogram
from scipy.io import wavfile
from amt.audio import RATE
from amt.audio_composition import curve, synthesize, compose, loudness_master
from amt.audio_loudness import loudness,master_buffer
from amt.audio_dsp import read_source,metrics
from amt.common import AssetError,Context
from amt.delivery import deliver,preflight
from amt.project import build,verify
from amt.quality import audit
from amt.audio_review import inspect_audio


def tone(hz=1000,d=1,amp=.1):return amp*np.sin(2*np.pi*hz*np.arange(round(d*RATE))/RATE)
def layer(kind,design,**extra):return {'name':'test','type':kind,'design':design,**extra}
def rng():return np.random.default_rng(42)
def spec(tmp,assets):
    p=tmp/'request.json';p.write_text(json.dumps({'schema':1,'assets':assets}));return p


def test_k_meter_sine():
    a=tone();r=loudness(a);assert -23.2<r['integrated_lufs']<-22.8 and r['blocks']==7 and r['gated_blocks']==7
    assert loudness(a*2)['integrated_lufs']-r['integrated_lufs']==pytest.approx(6.0206,abs=.001)
    assert loudness(np.column_stack([a,a]))['integrated_lufs']-r['integrated_lufs']==pytest.approx(3.0103,abs=.001)


def test_meter_gate_and_short():
    assert loudness(tone(d=.399))['integrated_lufs'] is None
    assert loudness(np.zeros(RATE))['reason']=='below absolute gate'
    a=np.concatenate([tone(d=3),np.zeros(RATE*8)]);r=loudness(a);assert r['gated_blocks']<r['blocks'] and r['integrated_lufs']>r['ungated_lufs']+3

@pytest.mark.parametrize('bits',[16,24])
def test_master_target(bits):
    q,m=master_buffer(tone(),{'target_lufs':-23,'peak_db':-2,'bits':bits,'strict':True});assert m['loudness']['target_reached'];assert m['loudness']['output_loudness']['integrated_lufs']==pytest.approx(-23,abs=.01);assert m['estimated_true_peak_dbtp']<=-2;assert q.dtype==np.dtype('<i4')


def test_peak_priority_and_strict():
    a=np.zeros(RATE);a[10000:10008]=.9;q,m=master_buffer(a,{'target_lufs':-8,'peak_db':-4});assert m['loudness']['peak_limited'] and not m['loudness']['target_reached'] and m['estimated_true_peak_dbtp']<=-4
    with pytest.raises(AssetError,match='not reached'):master_buffer(a,{'target_lufs':-8,'peak_db':-4,'strict':True})


def test_short_peak_only():
    a=tone(d=.12);_,m=master_buffer(a,{'peak_db':-3});assert m['loudness']['output_loudness']['integrated_lufs'] is None and m['estimated_true_peak_dbtp']<=-3
    with pytest.raises(AssetError,match='400 ms'):master_buffer(a,{'target_lufs':-23})

@pytest.mark.parametrize('keys',[[[0,0],[.5,1],[.5,0],[1,0]],[[.1,0],[1,0]],[[0,0],[1,3]],[[0,0]],[[0,0],[1,'a']]])
def test_invalid_curve(keys):
    with pytest.raises(AssetError):curve(keys,100,'test',0,2)


def test_curve():
    assert np.allclose(curve([[0,0],[.5,1],[1,0]],5,'test'),[0,.5,1,.5,0])


def test_modal_frequency_decay():
    a=synthesize(layer('modal',{'modes':[[440,.8,.2]]}),RATE,rng(),1);f,p=periodogram(a,RATE);assert abs(f[p.argmax()]-440)<2;assert np.std(a[:RATE//5])>np.std(a[-RATE//5:])*10
    b=synthesize(layer('modal',{'modes':[[440,.8,.2]]}),RATE,rng(),2);f,p=periodogram(b,RATE);assert abs(f[p.argmax()]-880)<2


def test_material_profiles():
    a=synthesize(layer('modal',{'material':'rubber'}),RATE,rng(),1);b=synthesize(layer('modal',{'material':'steel'}),RATE,rng(),1);assert np.std(a[-RATE//4:])<np.std(b[-RATE//4:])*.1


def test_harmonic_sweep():
    a=synthesize(layer('harmonic',{'frequency_hz':200,'frequency_curve':[[0,1],[1,3]],'partials':[[1,1]]}),RATE,rng(),1)
    f,p=periodogram(a[:4800],RATE);g,q=periodogram(a[-4800:],RATE);assert g[q.argmax()]>f[p.argmax()]*2


def test_noise_shape():
    a=synthesize(layer('noise',{'band_hz':[200,800]}),RATE,rng(),1);f,p=periodogram(a,RATE);assert p[f<1500].sum()>p.sum()*.98


def test_bursts_timing():
    a=synthesize(layer('bursts',{'times_s':[.2,.7],'decay_ms':5}),RATE,rng(),1);assert not a[:9600].any() and not a[12000:33600].any() and np.max(np.abs(a[33600:35000]))>.01

@pytest.mark.parametrize('kind,design',[('modal',{}),('modal',{'material':'steel','modes':[[440,1,.1]]}),('noise',{'band_hz':[3000,100]}),('harmonic',{'frequency_hz':10000,'partials':[[3,1]]}),('bursts',{'times_s':[.1],'rate_hz':3}),('bursts',{'rate_hz':100,'decay_ms':100})])
def test_invalid_design(kind,design):
    n=RATE*6 if kind=='bursts' and 'times_s' not in design else RATE
    with pytest.raises(AssetError):synthesize(layer(kind,design),n,rng(),1)

@pytest.fixture(scope='module')
def demo(tmp_path_factory):
    root=tmp_path_factory.mktemp('compose26');wavfile.write(root/'input.wav',RATE,(tone(d=.7)*32767).astype('<i2'))
    assets=[{'id':'synthetic','kind':'audio.compose','params':{'duration':1.4,'variants':2,'stereo':True,'seed':42,'layers':[layer('modal',{'material':'ceramic'},duration=.5,pan=-.7,pitch_jitter=1),{'name':'source','type':'source','source':{'file':'input.wav','license':'CC0-1.0'},'offset_s':.6,'pan':.7}],'master':{'target_lufs':-26,'bits':16}}}, {'id':'matched','kind':'audio.loudness','depends':['synthetic'],'params':{'source':{'asset':'synthetic','take':2},'master':{'target_lufs':-28,'strict':True}}}]
    p=spec(root,assets);out=root/'delivery';r=deliver(p,out,['matched'],quality_report_enabled=True);return root,p,out,r


def test_integrated_build(demo):
    root,p,out,r=demo;assert verify(out/'build')['assets']==2 and r['audit']=={'pass':2,'review':0,'error':0};m=json.loads((out/'build/manifest.json').read_text());a,b=[x['metadata'] for x in m['assets']];assert len(a['takes'])==2 and b['takes'][0]['loudness']['target_reached'];assert a['provenance']['variants'][0][1]['source']['license']=='CC0-1.0';assert b['provenance']['source']['take']==2
    for t in a['takes']:
        f=out/'build/assets/synthetic'/t['file'];x=read_source(f);assert x.shape==(67200,2) and t['loudness']['target_reached'];assert np.std(x[:24000,0])>np.std(x[:24000,1]);assert inspect_audio(f)['loudness']['integrated_lufs']==pytest.approx(-26,abs=.01)
    assert (out/'quality/previews/synthetic/audio_0.png').is_file()


def test_repeat_and_variant(demo):
    root,p,out,_=demo;dest=root/'second';deliver(p,dest,['matched']);assert (out/'assets.zip').read_bytes()==(dest/'assets.zip').read_bytes();assert (out/'build/manifest.json').read_bytes()==(dest/'build/manifest.json').read_bytes();a=out/'build/assets/synthetic';assert (a/'take_01.wav').read_bytes()!=(a/'take_02.wav').read_bytes()


def test_loop_exact_duration(tmp_path):
    m=compose(Context(tmp_path,tmp_path,{}),{'duration':1,'layers':[layer('harmonic',{'frequency_hz':110})],'loop_crossfade_ms':100});t=m['takes'][0];assert m['loop'] and t['frames']==43200 and t['seam_jump_vs_p99_step']<2


def test_preflight_missing_dependency(tmp_path):
    p=spec(tmp_path,[{'id':'x','kind':'audio.compose','params':{'duration':1,'layers':[{'name':'src','type':'source','source':{'asset':'unknown'}}]}}]);assert not preflight(p)['ready']

@pytest.mark.parametrize('patch',[{'duration':0},{'stereo':False,'layers':[layer('noise',{},pan=.2)]},{'layers':[layer('noise',{}),layer('noise',{})]},{'duration':30,'variants':16,'layers':[layer('noise',{})]},{'layers':[layer('noise',{},duration=2)]},{'layers':[layer('noise',{},offset_s=1)]}])
def test_invalid_composition(tmp_path,patch):
    p={'duration':1,'layers':[layer('noise',{})],**patch};with_error=spec(tmp_path,[{'id':'x','kind':'audio.compose','params':p}]);out=tmp_path/'bad'
    with pytest.raises(AssetError):build(with_error,out)
    assert not out.exists()


def test_review_missed_target(tmp_path):
    p=spec(tmp_path,[{'id':'x','kind':'audio.compose','params':{'duration':1,'layers':[layer('modal',{'modes':[[440,1,.008]]},duration=.1)],'master':{'target_lufs':-8,'peak_db':-3}}}]);out=tmp_path/'out';r=deliver(p,out);assert r['audit']['review']==1 and r['audit']['error']==0
    with pytest.raises(AssetError,match='Strict'):deliver(p,tmp_path/'strict',strict=True)

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg not available')
def test_independent_ffmpeg_meter(demo):
    _,_,out,_=demo;p=out/'build/assets/matched/master.wav';x=subprocess.run(['ffmpeg','-hide_banner','-i',str(p),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True);lufs=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',x.stderr)[-1]);assert lufs==pytest.approx(-28,abs=.15)
