import json, hashlib, wave, runpy
from pathlib import Path
import numpy as np
import pytest
from scipy.io import wavfile
from scipy import signal
from PIL import Image
from amt.audio import RATE
from amt.audio_dsp import crossfade_loop,process,pitch,stereo,metrics,peak_estimate,read_source,write_take
from amt.audio_synthesis import event,machine,environment,PROFILES
from amt.audio_review import inspect_audio,preview
from amt.common import AssetError,Context
from amt.project import build,verify,package




@pytest.mark.parametrize('mat',list(PROFILES))
def test_materials(mat):
    n=24000;a=event(np.random.default_rng(42),n,'impact',mat,.8,1);b=event(np.random.default_rng(42),n,'impact',mat,.8,1);assert len(a)==n and np.array_equal(a,b) and np.isfinite(a).all();assert np.sqrt(np.mean(a[:4000]**2))>np.sqrt(np.mean(a[-4000:]**2))

@pytest.mark.parametrize('style',['fracture','footstep','explosion','energy'])
def test_event_types(style):
    a=event(np.random.default_rng(6),48000,style,'glass',.7,1);assert np.isfinite(a).all() and np.max(np.abs(a))>.05;assert not np.array_equal(a,event(np.random.default_rng(7),48000,style,'glass',.7,1))

@pytest.mark.parametrize('style',['motor','fan','hydraulic','gearbox','compressor','servo'])
def test_machine(style):
    a=machine(np.random.default_rng(1),48000,style,1200,.7,'loop');assert np.isfinite(a).all();m=metrics(a,True);assert m['seam_jump_vs_p99_step']<3;assert np.std(a)>.02

@pytest.mark.parametrize('mode',['start','stop'])
def test_ramp(mode):
    a=machine(np.random.default_rng(1),96000,'motor',1200,.5,mode);r=lambda x:np.sqrt(np.mean(x*x));assert (r(a[:12000])<r(a[-12000:]))==(mode=='start')

@pytest.mark.parametrize('style',['wind','rain','fire','steam','factory','water'])
def test_environment(style):
    a=environment(np.random.default_rng(9),96000,style);assert np.isfinite(a).all() and np.std(a)>.04;assert metrics(a,True)['seam_jump_vs_p99_step']<3


def test_loop_crossfade():
    t=np.arange(RATE*2)/RATE;a=np.sin(2*np.pi*73.37*t);b=crossfade_loop(a,250);assert len(b)==len(a)-12000;assert np.isclose(b[0],a[-12000]);assert np.isclose(b[-1],a[-12001]);assert abs(b[-1]-b[0])<.02


def test_pitch_and_pan():
    t=np.arange(RATE)/RATE;a=np.sin(2*np.pi*440*t);b=pitch(a,12);f,p=signal.periodogram(b,RATE);assert len(b)==RATE//2 and abs(f[p.argmax()]-880)<2;assert np.max(np.abs(stereo(a,-1)[:,1]))==0;assert np.allclose(np.sum(stereo(a,0)**2,axis=1),a*a)


def test_eq_and_compression():
    t=np.arange(RATE*2)/RATE;a=.5*np.sin(2*np.pi*100*t)+.25*np.sin(2*np.pi*1000*t);b=process(a,{'highpass_hz':0,'eq':[{'hz':100,'db':-12,'q':2}]});f,p=signal.periodogram(b[RATE:],RATE);assert p[np.argmin(abs(f-100))]<p[np.argmin(abs(f-1000))];c=process(a,{'highpass_hz':0,'compressor':{'threshold_db':-20,'ratio':4}});assert np.max(abs(c))<np.max(abs(a))*.65

@pytest.mark.parametrize('bits',[16,24])
def test_pcm(tmp_path,bits):
    a=np.sin(2*np.pi*12000*np.arange(4800)/RATE+.7);m=write_take(Context(tmp_path,tmp_path,{}),'a.wav',a,{'bits':bits,'peak_db':-3});p=tmp_path/'a.wav';
    with wave.open(str(p),'rb') as w:assert w.getsampwidth()==bits//8 and w.getframerate()==RATE and w.getnframes()==len(a)
    x=read_source(p);assert metrics(x)['estimated_true_peak_dbtp']<=-2.99;assert abs(metrics(x)['peak_dbfs']-m['peak_dbfs'])<.001;assert x[0]==x[-1]==0


@pytest.fixture(scope='module')
def demo(tmp_path_factory):
    root=tmp_path_factory.mktemp('audio15');runpy.run_path(str(Path(__file__).parents[1]/'examples/audio_fixture.py'))['make'](root);src={'file':'fixture.wav','license':'CC0-1.0'};assets=[{'id':'hit','kind':'audio.event','params':{'style':'impact','material':'steel','variants':2,'duration':.4,'seed':2}},{'id':'env','kind':'audio.environment','params':{'style':'rain','duration':2,'variants':1,'stereo_width':.6}},{'id':'master','kind':'audio.master','params':{'source':src,'master':{'bits':24,'peak_db':-2,'rms_db':-22},'loop_crossfade_ms':100}},{'id':'var','kind':'audio.variations','params':{'source':src,'variants':3,'seed':9,'pitch_range':[0,0],'gain_range':[-5,0]}},{'id':'mix','kind':'audio.mix','depends':['hit','master'],'params':{'layers':[{'source':{'asset':'hit','take':1},'pan':-1},{'source':{'asset':'master'},'offset_s':.25,'pan':.5,'gain_db':-5}]}}];p=root/'spec.json';p.write_text(json.dumps({'schema':1,'assets':assets}));out=root/'out';m=build(p,out);return root,p,out,{a['id']:a['metadata'] for a in m['assets']}


def test_build(demo):
    root,p,out,meta=demo;assert verify(out)['assets']==5;assert meta['env']['takes'][0]['channels']==2 and meta['env']['loop'];assert len(meta['var']['takes'])==3;assert meta['mix']['takes'][0]['duration_s']==pytest.approx(3.15);assert meta['mix']['provenance']['layers'][1]['source']['provenance']['source']['license']=='CC0-1.0'


def test_export_metrics(demo):
    _,_,out,meta=demo
    for id,m in meta.items():
        for t in m['takes']:
            a=read_source(out/'assets'/id/t['file']);assert np.isfinite(a).all() and t['clipped_samples']==0;assert t['estimated_true_peak_dbtp']<=-1.99;assert t['duration_s']==len(a)/RATE;assert t['channels']==(1 if a.ndim==1 else 2)
    assert meta['master']['takes'][0]['rms_dbfs']<=-21.99


def test_gain_variants(demo):
    _,_,_,meta=demo;takes=meta['var']['takes'];settings=meta['var']['provenance']['settings'];assert np.ptp([t['estimated_true_peak_dbtp'] for t in takes])>.1;assert np.allclose([t['estimated_true_peak_dbtp'] for t in takes],[-2+s['gain_db'] for s in settings],atol=.002)


def test_preview_and_pack(demo):
    root,_,out,_=demo;p=out/'assets'/'env'/'take_01.wav';m=inspect_audio(p,True);assert m['source_rate']==48000 and m['channels']==2;target=root/'preview.png';preview(p,target,True);assert Image.open(target).size==(1000,620);packed=root/'selected.zip';package(out,packed,['mix']);import zipfile
    with zipfile.ZipFile(packed) as z:assert z.testzip() is None and not any('assets/hit/' in x for x in z.namelist())


def test_determinism(demo):
    root,p,out,_=demo;dest=root/'second';build(p,dest);assert (out/'manifest.json').read_bytes()==(dest/'manifest.json').read_bytes()

@pytest.mark.parametrize('params',[{'source':{'file':'fixture.wav'}},{'source':{'file':'fixture.wav','license':'CC0'},'master':{'bits':20}},{'source':{'file':'fixture.wav','license':'CC0'},'master':{'eq':[{'hz':0,'db':3}]}},{'source':{'asset':'unknown'}},{'source':{'file':'fixture.wav','license':'CC0'},'loop_crossfade_ms':2000}])
def test_reject(tmp_path,params):
    runpy.run_path(str(Path(__file__).parents[1]/'examples/audio_fixture.py'))['make'](tmp_path);p=tmp_path/'spec.json';p.write_text(json.dumps({'schema':1,'assets':[{'id':'bad','kind':'audio.master','params':params}]}));out=tmp_path/'out';
    with pytest.raises(AssetError):build(p,out)
    assert not out.exists()
