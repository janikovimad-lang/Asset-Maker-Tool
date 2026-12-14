"""Offline mono/stereo K-weighted gated loudness at 48 kHz; not a certified meter."""
import wave
import numpy as np
from scipy import signal
from .audio import RATE
from .audio_dsp import as_audio, db, peak_estimate, metrics, process, fade
from .common import fields, number, integer, require

# BS.1770 K-weighting coefficients at 48 kHz: shelf and RLB high-pass.
K_SOS=np.array([[1.53512485958697,-2.69169618940638,1.19839281085285,1,-1.69065929318241,.73248077421585],
                [1,-2,1,1,-1.99004745483398,.99007225036621]])

def loudness(a):
    """400 ms blocks, 100 ms hop, -70 LUFS absolute and -10 LU relative gates.
    No padding of short clips or partial blocks; stereo channels have unit weights.
    """
    a=as_audio(a);block=RATE*4//10;hop=RATE//10
    if len(a)<block:return {'integrated_lufs':None,'ungated_lufs':None,'blocks':0,'gated_blocks':0,'relative_gate_lufs':None,'reason':'shorter than 400 ms'}
    y=signal.sosfilt(K_SOS,a,axis=0);energy=y*y if y.ndim==1 else np.sum(y*y,axis=1)
    sums=np.concatenate(([0.],np.cumsum(energy)));starts=np.arange(0,len(a)-block+1,hop);power=np.maximum(0,(sums[starts+block]-sums[starts])/block)
    levels=-.691+10*np.log10(np.maximum(power,1e-30));absolute=power[levels>=-70]
    result={'integrated_lufs':None,'ungated_lufs':float(-.691+10*np.log10(max(power.mean(),1e-30))),'blocks':int(len(power)),'gated_blocks':0,'relative_gate_lufs':None,'reason':None}
    if not len(absolute):result['reason']='below absolute gate';return result
    relative=float(-.691+10*np.log10(absolute.mean())-10);selected=power[(levels>=-70)&(levels>=relative)]
    result.update(integrated_lufs=float(-.691+10*np.log10(selected.mean())),gated_blocks=int(len(selected)),relative_gate_lufs=relative)
    return result

def mastering_options(p):
    fields(p,('target_lufs','peak_db','bits','strict','tolerance_lu','processing'))
    target=number(p['target_lufs'],'target_lufs',-45,-8) if 'target_lufs' in p else None
    peak=number(p.get('peak_db',-2),'peak_db',-30,-.1);bits=integer(p.get('bits',24),'bits',16,24);require(bits in (16,24),'PCM bits must be 16 or 24')
    strict=p.get('strict',False);require(type(strict) is bool,'strict must be bool');tol=number(p.get('tolerance_lu',.3),'tolerance_lu',.05,3)
    require(not strict or target is not None,'strict requires target_lufs')
    proc=p.get('processing');require(proc is None or isinstance(proc,dict),'processing must be object')
    if proc is not None:fields(proc,('highpass_hz','lowpass_hz','eq','compressor'))
    return target,peak,bits,strict,tol,proc

def master_buffer(a,p,loop=False,fade_ms=5):
    target,ceiling,bits,strict,tolerance,proc=mastering_options(p);a=as_audio(a).copy();before=loudness(a)
    if proc is not None:a=process(a,proc,loop)
    if not loop:a=fade(a,fade_ms)
    peak=peak_estimate(a,loop);require(peak>1e-9,'Silent audio after processing')
    initial=loudness(a);scale=2**(bits-1)
    # Conservative headroom for quantization/oversampling; no clipping or limiter.
    max_gain=(10**(ceiling/20)-8/scale)/peak;require(max_gain>0,'Peak ceiling too low')
    if target is not None:
        require(initial['integrated_lufs'] is not None,'LUFS target requires measurable >=400 ms audio above absolute gate; use peak-only for short sounds')
        desired=10**((target-initial['integrated_lufs'])/20)
    else:desired=max_gain
    gain=min(max_gain,desired);q=np.rint(a*gain*scale).astype('<i4');require(np.max(np.abs(q))<scale,'PCM clipping')
    actual=q.astype(np.float64)/scale;after=loudness(actual);m=metrics(actual,loop)
    reached=None if target is None else after['integrated_lufs'] is not None and abs(after['integrated_lufs']-target)<=tolerance
    require(not strict or reached,'Loudness target not reached within peak ceiling and tolerance')
    require(m['estimated_true_peak_dbtp']<=ceiling+1e-5,'Quantized peak ceiling exceeded')
    report={'method':'K-weighted 400ms/100ms gated mono/stereo at 48kHz; estimated 4x true peak; no certification','input_loudness':before,'pre_gain_loudness':initial,'output_loudness':after,'target_lufs':target,'peak_ceiling_dbtp':ceiling,'tolerance_lu':tolerance,'target_reached':reached,'peak_limited':desired>max_gain*(1+1e-9),'gain_db':db(gain),'processing':proc}
    return q,dict(m,bits=bits,rate=RATE,master_gain_db=db(gain),loudness=report)

def write_master(ctx,name,a,p,loop=False,fade_ms=5):
    q,m=master_buffer(a,p,loop,fade_ms);bits=m['bits']
    with wave.open(str(ctx.output/name),'wb') as w:
        w.setnchannels(m['channels']);w.setsampwidth(bits//8);w.setframerate(RATE)
        w.writeframes(q.astype('<i2').tobytes() if bits==16 else q.reshape(-1).view(np.uint8).reshape(-1,4)[:,:3].tobytes())
    return dict(m,file=name)
