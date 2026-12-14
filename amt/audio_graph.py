"""Offline modular signal graph, using the existing AMT sound synthesis and DSP."""
from pathlib import Path
import hashlib
import numpy as np
from scipy import signal
import wave
from .audio import RATE
from .audio_dsp import as_audio, stereo, process, crossfade_loop, fade
from .audio_composition import synthesize, curve
from .common import require, ident, fields, number, integer, json_write


def render_graph(nodes, outputs, *, duration, seed=0, inputs=None):
    """Named DAG; mono/stereo float buffers, explicit output and reusable branches.
    Existing five synthetic layer types are accessible via synth;
    supplied audio buffers use input. All nodes have a shared 48 kHz timeline.
    """
    n=round(number(duration,'duration',.02,30)*RATE);seed=integer(seed,'seed',0,2**32-1)
    require(isinstance(nodes,dict) and 1<=len(nodes)<=64 and n*len(nodes)<=RATE*240,'Graph node/sample budget exceeded')
    require(isinstance(outputs,(list,tuple)) and outputs and len(set(outputs))==len(outputs),'Select unique output nodes')
    supplied=inputs or {};memo={};visiting=set()
    def evaluate(name):
        require(name in nodes,'Unknown graph node: '+str(name));ident(name)
        if name in memo:return memo[name]
        require(name not in visiting,'Audio graph cycle at '+name);visiting.add(name)
        spec=nodes[name];fields(spec,('op','inputs','params'),('op',));op=spec['op'];p=spec.get('params',{});refs=spec.get('inputs',[])
        require(isinstance(refs,list) and all(isinstance(r,str) for r in refs),'Node inputs must be names')
        a=[evaluate(r) for r in refs];rng=np.random.default_rng(np.random.SeedSequence([seed,int.from_bytes(hashlib.sha256(name.encode()).digest()[:4],'little')]))
        def arity(k):require(len(a)==k,f'{op} needs {k} inputs')
        def align(buf):return stereo(buf) if buf.ndim==1 and any(x.ndim==2 for x in a) else buf
        if op=='input':
            arity(0);fields(p,('name','fit','offset_s'),('name',));require(p['name'] in supplied,'Missing audio input');buf=as_audio(supplied[p['name']]);fit=p.get('fit','exact');require(fit in ('exact','pad_trim'),'Invalid input fit')
            offset=round(number(p.get('offset_s',0),'offset_s',0,(n-1)/RATE)*RATE)
            if fit=='exact':require(len(buf)==n and offset==0,'Exact input must match graph duration with zero offset');v=buf
            else:
                v=np.zeros((n,)+buf.shape[1:]);length=min(len(buf),n-offset);v[offset:offset+length]=buf[:length]
        elif op=='synth':
            arity(0);fields(p,('type','design'),('type',));v=synthesize(p,n,rng,1.)
        elif op=='oscillator':
            require(len(a)<=1,'Oscillator accepts optional mono FM input');fields(p,('hz','amplitude','fm_hz','phase'),('hz',));f=number(p['hz'],'hz',0,22000);amp=number(p.get('amplitude',1),'amplitude',0,4);phase=number(p.get('phase',0),'phase');fm=number(p.get('fm_hz',0),'fm_hz',0,22000)
            if a:require(a[0].ndim==1,'FM input must be mono')
            freq=f+fm*a[0] if a else np.full(n,f);require(np.max(abs(freq))<RATE/2,'FM exceeds Nyquist');v=amp*np.sin(phase+2*np.pi*np.cumsum(freq)/RATE)
        elif op=='mix':
            require(a,'Mix needs inputs');fields(p,('gains_db',));g=p.get('gains_db',[0]*len(a));require(len(g)==len(a),'Mix gain count');v=sum(align(x)*10**(number(db,'gain',-80,24)/20) for x,db in zip(a,g))
        elif op=='gain':
            arity(1);fields(p,('db',),('db',));v=a[0]*10**(number(p['db'],'gain',-80,24)/20)
        elif op=='multiply':
            arity(2);fields(p,());x,y=a
            if x.ndim!=y.ndim:
                if x.ndim==1:x=x[:,None]
                else:y=y[:,None]
            v=x*y
        elif op=='envelope':
            arity(1);fields(p,('keys',),('keys',));e=curve(p['keys'],n,'envelope',0,4);v=a[0]*e.reshape((-1,)+(1,)*(a[0].ndim-1))
        elif op=='filter':
            arity(1);fields(p,('type','hz','order'),('type','hz'));require(p['type'] in ('lowpass','highpass','bandpass','bandstop'),'Unknown filter type');hz=p['hz'];v=signal.sosfilt(signal.butter(integer(p.get('order',2),'order',1,6),hz,btype=p['type'],fs=RATE,output='sos'),a[0],axis=0)
        elif op=='dsp':
            arity(1);v=process(a[0],p)
        elif op=='delay':
            arity(1);fields(p,('seconds','wet','feedback'),('seconds',));d=round(number(p['seconds'],'seconds',1/RATE,5)*RATE);wet=number(p.get('wet',.5),'wet',0,1);fb=number(p.get('feedback',.3),'feedback',0,.95);v=a[0]*(1-wet)
            for k in range(1,min(64,(n-1)//d)+1):v[k*d:]+=a[0][:-k*d]*wet*fb**(k-1)
        elif op=='distortion':
            arity(1);fields(p,('drive',));v=np.tanh(a[0]*number(p.get('drive',2),'drive',.01,30))
        elif op=='pan':
            arity(1);fields(p,('pan',));v=stereo(a[0],number(p.get('pan',0),'pan',-1,1))
        elif op=='convolve':
            arity(2);fields(p,());x,y=a;require(y.ndim==1,'Impulse response must be mono');v=signal.fftconvolve(x,y if x.ndim==1 else y[:,None],axes=0)[:n]
        else:raise ValueError('Unknown graph operation: '+str(op))
        v=as_audio(v);require(len(v)==n,'Graph length mismatch');memo[name]=v;visiting.remove(name);return v
    return {name:evaluate(name).copy() for name in outputs}


def export_stems(directory, stems, *, loop_crossfade_ms=0, fade_ms=0):
    """Aligned PCM24 WAV stems with one shared peak-safe gain, not per-stem normalization.
    Sum reconstructs the pre-master mix after common linear gain/crossfade/fade.
    """
    require(isinstance(stems,dict) and stems,'No stems');data={ident(k):as_audio(v) for k,v in stems.items()};shape=next(iter(data.values())).shape
    require(all(x.shape==shape for x in data.values()),'Stems must share timeline and channel layout')
    require(len({k.casefold() for k in data})==len(data),'Duplicate stem names')
    data={k:crossfade_loop(v,loop_crossfade_ms) if loop_crossfade_ms else fade(v,fade_ms) for k,v in data.items()}
    gain=min(1.,.98/max(max(float(np.max(abs(v))) for v in data.values()),float(np.max(abs(sum(data.values())))),1e-12))
    root=Path(directory);root.mkdir(parents=True,exist_ok=False)
    report={'rate':RATE,'gain':gain,'pre_master':True,'loop':bool(loop_crossfade_ms),'stems':[]}
    for k,v in data.items():
        name=k+'.wav';channels=1 if v.ndim==1 else 2;q=np.rint(v*gain*2**23).astype('<i4')
        with wave.open(str(root/name),'wb') as w:
            w.setnchannels(channels);w.setsampwidth(3);w.setframerate(RATE);w.writeframes(q.reshape(-1).view(np.uint8).reshape(-1,4)[:,:3].tobytes())
        report['stems'].append({'name':k,'file':name,'frames':len(v),'channels':channels,'bits':24})
    json_write(root/'stems.json',report);return report
