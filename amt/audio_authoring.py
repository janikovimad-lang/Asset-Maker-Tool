"""Version 1.5: sound recipes, sample layers and batch mastering."""
import numpy as np
from .audio import RATE
from .audio_dsp import read_source,write_take,fade,crossfade_loop,pitch,stereo
from .audio_synthesis import event,machine,environment,PROFILES
from .common import Recipe,fields,number,integer,require,sha


def options(p,default_duration,maximum=30):
    return (number(p.get('duration',default_duration),'duration',.15,maximum),integer(p.get('seed',0),'seed',0,2**32-1),integer(p.get('variants',3),'variants',1,16),p.get('master',{}))


def result(takes,loop,provenance):return dict(type='audio',rate=RATE,loop=loop,takes=takes,provenance=provenance)


def generate_event(ctx,p):
    fields(p,('style','material','intensity','size','duration','seed','variants','master'),('style',)); style=p['style'];material=p.get('material','concrete');require(style in ('impact','fracture','footstep','explosion','energy') and material in PROFILES,'Invalid sound event or material')
    d,seed,count,master=options(p,1.2,8); strength=number(p.get('intensity',.7),'intensity',.1,1);size=number(p.get('size',1),'size',.35,3);takes=[]
    for i in range(count):
        rng=np.random.default_rng(np.random.SeedSequence([seed,i]));a=event(rng,round(d*RATE),style,material,strength,size);takes.append(write_take(ctx,f'take_{i+1:02}.wav',a,master,fade_ms=8))
    return result(takes,False,dict(method='designed modal, filtered noise and transient synthesis; not a recording',style=style,material=material,seed=seed,intensity=strength,size=size))


def generate_machine(ctx,p):
    fields(p,('style','mode','rpm','load','duration','seed','variants','master'),('style',));style=p['style'];mode=p.get('mode','loop');require(style in ('motor','fan','hydraulic','gearbox','compressor','servo') and mode in ('loop','start','stop'),'Invalid machine or mode');d,seed,count,master=options(p,4);rpm=number(p.get('rpm',1200),'rpm',60,12000);load=number(p.get('load',.6),'load',0,1);require(mode!='loop' or d>=1,'Machine loop must be >=1 s');takes=[]
    for i in range(count):
        a=machine(np.random.default_rng(np.random.SeedSequence([seed,i])),round(d*RATE),style,rpm,load,mode);takes.append(write_take(ctx,f'take_{i+1:02}.wav',a,master,mode=='loop',fade_ms=25))
    return result(takes,mode=='loop',dict(method='synthetic mechanical harmonic and noise design',style=style,mode=mode,rpm=rpm,seed=seed,load=load))


def generate_environment(ctx,p):
    fields(p,('style','duration','seed','variants','stereo_width','master'),('style',));style=p['style'];require(style in ('wind','rain','fire','steam','factory','water'),'Invalid environment');d,seed,count,master=options(p,6);require(d>=2,'Environment loop must be >=2 s');width=number(p.get('stereo_width',.5),'stereo_width',0,1);takes=[]
    for i in range(count):
        rng=np.random.default_rng(np.random.SeedSequence([seed,i]));n=round(d*RATE);a=environment(rng,n,style)
        if width:
            b=environment(rng,n,style);c=environment(rng,n,style);a=np.column_stack((a+width*b,a+width*c))/np.sqrt(1+width**2)
        takes.append(write_take(ctx,f'take_{i+1:02}.wav',a,master,True))
    return result(takes,True,dict(method='periodic spectral and stochastic event synthesis',style=style,seed=seed,stereo_width=width))


def source(ctx,p):
    fields(p,('file','asset','take','license','credit','trim_seconds'),())
    require(('file' in p)!=('asset' in p),'Specify file or declared audio asset');
    if 'file' in p:
        require(isinstance(p.get('license'),str) and p['license'].strip(),'Source license required');path=ctx.input(p['file']);prov={'file':p['file'],'license':p['license'],'credit':p.get('credit',''),'sha256':sha(path)}
    else:
        require('license' not in p and 'credit' not in p,'Dependency provenance is inherited');dep=ctx.dependency(p['asset']);m=dep['metadata'];require(m.get('type')=='audio','Dependency is not audio');i=integer(p.get('take',1),'take',1,len(m['takes']));name=m['takes'][i-1]['file'];path=ctx.output.parent/p['asset']/name;prov={'asset':p['asset'],'take':i,'file':name,'sha256':sha(path),'provenance':m.get('provenance',{})}
    a=read_source(path)
    if 'trim_seconds' in p:
        require(isinstance(p['trim_seconds'],list) and len(p['trim_seconds'])==2,'trim_seconds must be [start,end]');lo,hi=p['trim_seconds'];lo=number(lo,'start',0,len(a)/RATE);hi=number(hi,'end',lo+2/RATE,len(a)/RATE);a=a[round(lo*RATE):round(hi*RATE)]
    return a,prov


def mix(ctx,p):
    fields(p,('layers','duration','stereo','loop_crossfade_ms','master'),('layers',));layers=p['layers'];require(isinstance(layers,list) and 1<=len(layers)<=32,'1..32 layers required');require(type(p.get('stereo',True)) is bool,'stereo must be bool');st=p.get('stereo',True);prepared=[]; provenance=[];end=0
    for layer in layers:
        fields(layer,('source','offset_s','gain_db','pitch_semitones','pan','fade_ms'),('source',));a,prov=source(ctx,layer['source']);offset=round(RATE*number(layer.get('offset_s',0),'offset_s',0,60));gain=number(layer.get('gain_db',0),'gain_db',-60,18);semi=number(layer.get('pitch_semitones',0),'pitch_semitones',-12,12);pan=number(layer.get('pan',0),'pan',-1,1)
        if semi:a=pitch(a,semi)
        require(st or pan==0,'Pan requires stereo output');a=stereo(a,pan) if st else (a.mean(axis=1) if a.ndim==2 else a);a=fade(a,number(layer.get('fade_ms',5),'fade_ms',0,1000))*10**(gain/20);prepared.append((offset,a));end=max(end,offset+len(a));provenance.append(dict(source=prov,offset_s=offset/RATE,gain_db=gain,pitch_semitones=semi,pan=pan,fade_ms=layer.get('fade_ms',5)))
    n=round(RATE*number(p['duration'],'duration',.02,120)) if 'duration' in p else end;require(2<=n<=RATE*120 and end<=n,'Mix exceeds duration or 120 s; trim input explicitly');a=np.zeros((n,2) if st else n)
    for offset,b in prepared:a[offset:offset+len(b)]+=b
    cross=number(p.get('loop_crossfade_ms',0),'loop_crossfade_ms',0,5000)
    if cross:a=crossfade_loop(a,cross)
    return result([write_take(ctx,'mix.wav',a,p.get('master'),bool(cross))],bool(cross),dict(method='offline layered mix',layers=provenance,loop_crossfade_ms=cross))


def variations(ctx,p):
    fields(p,('source','variants','seed','pitch_range','gain_range','loop_crossfade_ms','master'),('source',));a,prov=source(ctx,p['source']);count=integer(p.get('variants',4),'variants',1,16);seed=integer(p.get('seed',0),'seed',0,2**32-1);rng=np.random.default_rng(seed);takes=[];settings=[];cross=number(p.get('loop_crossfade_ms',0),'loop_crossfade_ms',0,5000)
    def bounds(name,default,lo,hi):
        x=p.get(name,default);require(isinstance(x,list) and len(x)==2,'Expected two bounds');return number(x[0],name,lo,hi),number(x[1],name,x[0],hi)
    low,high=bounds('pitch_range',[-2,2],-12,12);glo,ghi=bounds('gain_range',[-3,0],-18,0)
    # Gain variation changes the output ceiling (not a pre-normalization gain).
    for i in range(count):
        semi=float(rng.uniform(low,high));gain=float(rng.uniform(glo,ghi));b=pitch(a,semi) if semi else a.copy();m=dict(p.get('master',{}));m['peak_db']=number(m.get('peak_db',-2),'peak_db',-30,-.1)+gain;require(m['peak_db']>=-30,'Combined peak target below -30 dB');
        if 'rms_db' in m:m['rms_db']=number(m['rms_db'],'rms_db',-60,-3)+gain
        if cross:b=crossfade_loop(b,cross)
        takes.append(write_take(ctx,f'take_{i+1:02}.wav',b,m,bool(cross)));settings.append(dict(pitch_semitones=semi,gain_db=gain))
    return result(takes,bool(cross),dict(method='source-based pitch/level variations; duration changes with pitch',source=prov,seed=seed,settings=settings,loop_crossfade_ms=cross))


def master(ctx,p):
    fields(p,('source','master','loop_crossfade_ms','fade_ms'),('source',));a,prov=source(ctx,p['source']);cross=number(p.get('loop_crossfade_ms',0),'loop_crossfade_ms',0,5000);fade_ms=number(p.get('fade_ms',5),'fade_ms',0,1000)
    if cross:a=crossfade_loop(a,cross)
    return result([write_take(ctx,'master.wav',a,p.get('master'),bool(cross),fade_ms)],bool(cross),dict(method='offline EQ and dynamics',source=prov,loop_crossfade_ms=cross,master=p.get('master',{})))

MASTER='object: highpass_hz, lowpass_hz, eq, compressor, peak_db, rms_db, bits (16/24)'
SOURCE='object: file+license or declared audio asset+take; optional trim_seconds'
RECIPES=[Recipe('audio.event','Designed modal material impacts, fractures, footsteps, cinematic explosion and energy.',{'style':'impact/fracture/footstep/explosion/energy','material':'/'.join(PROFILES),'duration':'0.15..8 s','intensity':'0.1..1','size':'0.35..3','seed':'integer','variants':'1..16','master':MASTER},generate_event),Recipe('audio.machine','Mechanical harmonic/noise sound design with loop/start/stop modes.',{'style':'motor/fan/hydraulic/gearbox/compressor/servo','mode':'loop/start/stop','rpm':'60..12000','load':'0..1','duration':'0.15..30 s','seed':'integer','variants':'1..16','master':MASTER},generate_machine),Recipe('audio.environment','Periodic synthetic environmental sound beds, optional stereo.',{'style':'wind/rain/fire/steam/factory/water','duration':'2..30 s','stereo_width':'0..1','seed':'integer','variants':'1..16','master':MASTER},generate_environment),Recipe('audio.mix','Offline source-based sound layering with provenance.',{'layers':'1..32 objects: source, offset_s, gain_db, pitch_semitones, pan, fade_ms','duration':'optional total seconds','stereo':'bool','loop_crossfade_ms':'0..5000','master':MASTER},mix),Recipe('audio.master','Master a selected recording or generated WAV with offline EQ, dynamics and level constraints.',{'source':SOURCE,'master':MASTER,'loop_crossfade_ms':'0..5000','fade_ms':'0..1000'},master),Recipe('audio.variations','Seeded pitch and level variants from a single source.',{'source':SOURCE,'variants':'1..16','seed':'integer','pitch_range':'two semitone bounds -12..12','gain_range':'two dB bounds -18..0','loop_crossfade_ms':'0..5000','master':MASTER},variations)]
