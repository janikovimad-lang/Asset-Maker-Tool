"""Composable offline sound layers: no runtime audio or fixed device presets."""
import numpy as np
from .audio import RATE
from .audio_dsp import periodic_noise, band_noise, stereo, pitch, fade, crossfade_loop, db, as_audio
from .audio_synthesis import PROFILES
from .audio_contact import _contact
from .audio_authoring import source,result
from .audio_loudness import write_master,mastering_options
from .common import Recipe,fields,number,integer,require,ident


def curve(keys,n,name,lo=0,hi=1):
    require(isinstance(keys,list) and 2<=len(keys)<=32,name+': expected 2..32 keys')
    pairs=[]
    for key in keys:
        require(isinstance(key,list) and len(key)==2,name+': expected [time,value]');pairs.append((number(key[0],name,0,1),number(key[1],name,lo,hi)))
    require(pairs[0][0]==0 and pairs[-1][0]==1 and all(b[0]>a[0] for a,b in zip(pairs,pairs[1:])),name+': keys must increase from 0 to 1')
    return np.interp(np.linspace(0,1,n),*[list(x) for x in zip(*pairs)])


def bounds(p,default,shift=1):
    x=p.get('band_hz',default);require(isinstance(x,list) and len(x)==2,'band_hz must be [low,high]');lo=number(x[0],'low Hz',5,20000)*shift;hi=number(x[1],'high Hz',5,20000)*shift
    require(0<lo<hi<23500,'Invalid band after pitch variation');return lo,hi


def synthesize(p,n,rng,shift):
    t=np.arange(n)/RATE;k=p['type'];data=p.get('design',{})
    if k=='contact':
        return _contact(data,n,rng,shift)
    if k=='modal':
        fields(data,('material','modes','size','decay_scale','contact_ms'))
        require(('material' in data)!=('modes' in data),'modal requires material or modes, exclusively')
        if 'material' in data:
            require(data['material'] in PROFILES,'Unknown material');f,d,_=PROFILES[data['material']];modes=[[hz,.34/(1+i*.55),d/(1+i*.24)] for i,hz in enumerate(f)]
        else:modes=data['modes']
        require(isinstance(modes,list) and 1<=len(modes)<=32,'1..32 modal modes required');size=number(data.get('size',1),'size',.35,3);decay=number(data.get('decay_scale',1),'decay_scale',.1,8)*size**.35;contact=number(data.get('contact_ms',2),'contact_ms',.1,100)/1000;a=np.zeros(n)
        for mode in modes:
            require(isinstance(mode,list) and len(mode)==3,'mode [Hz,amplitude,decay_s]');hz=number(mode[0],'Hz',10,20000)*shift/size**.65;require(hz<22000,'Modal frequency exceeds band');amp=number(mode[1],'amplitude',0,1);tau=number(mode[2],'decay_s',.001,10)*decay
            a+=amp*np.sin(2*np.pi*hz*t)*np.exp(-t/tau)
        return a*np.minimum(t/contact,1)
    if k=='noise':
        fields(data,('band_hz','slope'));lo,hi=bounds(data,[100,6000],shift);slope=number(data.get('slope',.5),'slope',-1,2)
        return periodic_noise(rng,n,lo,hi,slope)*.3
    if k=='harmonic':
        fields(data,('frequency_hz','frequency_curve','partials','am_hz','am_depth'),('frequency_hz',));f=number(data['frequency_hz'],'frequency_hz',10,10000)*shift
        freq=curve(data.get('frequency_curve',[[0,1],[1,1]]),n,'frequency_curve',.05,4)*f;phase=2*np.pi*np.cumsum(freq)/RATE;partials=data.get('partials',[[1,1],[2,.3],[3,.12]])
        require(isinstance(partials,list) and 1<=len(partials)<=32,'1..32 partials');a=np.zeros(n)
        for partial in partials:
            require(isinstance(partial,list) and len(partial)==2,'partial [ratio,amplitude]');ratio=number(partial[0],'ratio',.1,64);amp=number(partial[1],'amplitude',0,1);require(ratio*freq.max()<22000,'Partial exceeds band');a+=amp*np.sin(ratio*phase+rng.uniform(0,2*np.pi))
        am=number(data.get('am_hz',0),'am_hz',0,2000);depth=number(data.get('am_depth',0),'am_depth',0,1);require(not depth or am>0,'AM depth requires am_hz')
        return a*(1-depth*.5+depth*.5*np.cos(2*np.pi*am*t))*.35
    if k=='bursts':
        fields(data,('band_hz','times_s','rate_hz','jitter_s','decay_ms','amplitude_variation'));lo,hi=bounds(data,[300,8000],shift);require(('times_s' in data)!=('rate_hz' in data),'bursts requires times_s or rate_hz, exclusively')
        if 'times_s' in data:
            times=data['times_s'];require(isinstance(times,list) and 1<=len(times)<=512,'1..512 burst times');times=np.array([number(x,'burst time',0,(n-1)/RATE) for x in times])
        else:
            rate=number(data['rate_hz'],'rate_hz',.1,100);require(n/RATE*rate<=512,'Too many bursts');times=np.arange(0,n/RATE,1/rate)
        jitter=number(data.get('jitter_s',0),'jitter_s',0,.1);decay=number(data.get('decay_ms',10),'decay_ms',.5,150)/1000;var=number(data.get('amplitude_variation',.3),'amplitude_variation',0,1);a=np.zeros(n)
        for time in times:
            start=int(np.clip(round((time+rng.uniform(-jitter,jitter))*RATE),0,n-1));length=min(n-start,round(6*decay*RATE));
            if length<2:continue
            u=np.arange(length)/RATE;burst=band_noise(rng,length,lo,hi)*np.exp(-u/decay)*np.minimum(u/.0005,1)*np.minimum(u[::-1]/.002,1)*rng.uniform(1-var,1)*.4;a[start:start+length]+=burst
        return a
    raise ValueError('Unknown synthesis layer')


def dependency_issues(p,depends):
    issues=[];sources=[]
    if isinstance(p.get('source'),dict):sources.append(p['source'])
    if isinstance(p.get('layers'),list):
        sources.extend(x['source'] for x in p['layers'] if isinstance(x,dict) and isinstance(x.get('source'),dict))
    for s in sources:
        if 'asset' in s and (not isinstance(s['asset'],str) or s['asset'] not in depends):issues.append('Audio source asset must name a declared dependency')
        if 'file' in s and not (isinstance(s.get('license'),str) and s['license'].strip()):issues.append('Local audio source requires license')
    return issues


def compose(ctx,p):
    fields(p,('duration','layers','stereo','variants','seed','loop_crossfade_ms','master','edge_fade_ms','export_stems'),('duration','layers'))
    duration=number(p['duration'],'duration',.02,30);n=round(duration*RATE);layers=p['layers'];require(isinstance(layers,list) and 1<=len(layers)<=24,'1..24 layers');count=integer(p.get('variants',1),'variants',1,16);seed=integer(p.get('seed',0),'seed',0,2**32-1);st=p.get('stereo',False);require(type(st) is bool,'stereo must be bool');cross=number(p.get('loop_crossfade_ms',0),'loop_crossfade_ms',0,5000);master=p.get('master',{});mastering_options(master)
    edge_fade=number(p.get('edge_fade_ms',5),'edge_fade_ms',0,100)
    require(n*len(layers)*count<=RATE*240,'Layer sample budget exceeded (240 mono seconds equivalent)');prepared=[];names=set()
    for layer in layers:
        fields(layer,('name','type','offset_s','duration','gain_db','pan','envelope','pitch_jitter','gain_jitter_db','design','source'),('name','type'));name=ident(layer['name']);require(name.casefold() not in names,'Duplicate layer name');names.add(name.casefold());kind=layer['type'];require(kind in ('modal','noise','harmonic','bursts','source','contact'),'Unknown layer type')
        offset=round(number(layer.get('offset_s',0),'offset_s',0,duration)*RATE);require(offset<=n-2,'Layer starts outside clip');pan=number(layer.get('pan',0),'pan',-1,1);require(st or pan==0,'Pan requires stereo');gain=number(layer.get('gain_db',0),'gain_db',-60,18);pj=number(layer.get('pitch_jitter',0),'pitch_jitter',0,6);gj=number(layer.get('gain_jitter_db',0),'gain_jitter_db',0,12)
        if kind=='source':
            require('source' in layer and 'design' not in layer and 'duration' not in layer,'Source layer uses source trim_seconds, not duration/design');a,prov=source(ctx,layer['source']);length=len(a);require(offset+int(np.ceil(length*2**(pj/12)))<=n,'Source including pitch variation exceeds clip duration')
        else:
            require('source' not in layer,'Synthesis layer cannot specify source');a=prov=None;length=round(number(layer.get('duration',(n-offset)/RATE),'layer duration',2/RATE,(n-offset)/RATE)*RATE)
        require(offset+length<=n,'Layer exceeds clip duration');prepared.append((layer,offset,length,a,prov,pan,gain,pj,gj))
    takes=[];records=[];stem_records=[]
    stems_enabled=p.get('export_stems',False);require(type(stems_enabled) is bool,'export_stems must be bool')
    for variant in range(count):
        mix=np.zeros((n,2) if st else n);entries=[];stem_buffers={}
        for j,(layer,offset,length,a,prov,pan,gain,pj,gj) in enumerate(prepared):
            rng=np.random.default_rng(np.random.SeedSequence([seed,variant,j]));semi=float(rng.uniform(-pj,pj));g=gain+float(rng.uniform(-gj,gj));shift=2**(semi/12)
            b=(pitch(a,semi) if semi else a.copy()) if a is not None else synthesize(layer,length,rng,shift);require(offset+len(b)<=n,'Layer exceeds clip duration after pitch')
            e=curve(layer.get('envelope',[[0,1],[1,1]]),len(b),'envelope',0,2);b=b*e.reshape((-1,)+(1,)*(b.ndim-1));b=stereo(b,pan) if st else (b.mean(axis=1) if b.ndim==2 else b);b=fade(b,.1 if layer['type']=='contact' else 2)*10**(g/20);mix[offset:offset+len(b)]+=b
            if stems_enabled:
                stem_buffers[layer['name']]=np.zeros_like(mix);stem_buffers[layer['name']][offset:offset+len(b)]=b
            entries.append({'name':layer['name'],'type':layer['type'],'offset_frames':offset,'frames':len(b),'pitch_semitones':semi,'gain_db':g,'pan':pan,'rms_dbfs':db(np.sqrt(np.mean(b*b))),'peak_dbfs':db(np.max(np.abs(b))),'source':prov})
        if stems_enabled:
            from .audio_graph import export_stems
            from tempfile import TemporaryDirectory
            from pathlib import Path
            with TemporaryDirectory() as tmp:
                report=export_stems(Path(tmp)/'stems',stem_buffers,loop_crossfade_ms=cross,fade_ms=edge_fade)
                for stem in report['stems']:
                    filename=f"stem_{variant+1:02}_{stem['file']}"
                    import shutil
                    shutil.copyfile(Path(tmp)/'stems'/stem['file'],ctx.output/filename);stem['file']=filename
                stem_records.append(report)
        if cross:mix=crossfade_loop(mix,cross)
        takes.append(write_master(ctx,f'take_{variant+1:02}.wav',mix,master,bool(cross),edge_fade));records.append(entries)
    output=result(takes,bool(cross),{'method':'offline composed synthetic and/or licensed source audio','seed':seed,'definition':p,'variants':records,'loop_crossfade_ms':cross,'pre_crossfade_frames':n})
    if stems_enabled:output['stems']=stem_records
    return output


def loudness_master(ctx,p):
    fields(p,('source','master','loop_crossfade_ms','fade_ms'),('source','master'));mastering_options(p['master']);a,prov=source(ctx,p['source']);cross=number(p.get('loop_crossfade_ms',0),'loop_crossfade_ms',0,5000);fade_ms=number(p.get('fade_ms',5),'fade_ms',0,1000)
    if cross:a=crossfade_loop(a,cross)
    return result([write_master(ctx,'master.wav',a,p['master'],bool(cross),fade_ms)],bool(cross),{'method':'offline measured loudness mastering','source':prov,'loop_crossfade_ms':cross,'master':p['master']})

MASTER='target_lufs, peak_db, bits, strict, tolerance_lu, optional processing EQ/dynamics'
RECIPES=[Recipe('audio.compose','Compose independent modal, noise, harmonic, burst and licensed source layers with time curves and variants.',{'duration':'.02..30 seconds','layers':'1..24 named layers','stereo':'bool','variants':'1..16','seed':'uint32','loop_crossfade_ms':'0..5000','master':MASTER,'edge_fade_ms':'final non-loop fade in ms, default 5','export_stems':'optional aligned PCM24 WAV layers, shared gain, pre-master'},compose),Recipe('audio.loudness','Master a selected WAV using gated K-weighted loudness and estimated true peak constraints.',{'source':'local WAV + license or declared audio asset + take','master':MASTER,'loop_crossfade_ms':'0..5000','fade_ms':'0..1000'},loudness_master)]
