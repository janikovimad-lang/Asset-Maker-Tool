"""Engine-neutral offline DSP. No playback, mixer service or hidden downloads."""
import math
from fractions import Fraction
import numpy as np
from scipy import signal, ndimage
from scipy.io import wavfile
import wave
from .common import require, number, integer, fields
from .audio import RATE, load


def as_audio(a):
    a=np.asarray(a,dtype=np.float64)
    if a.ndim==2 and a.shape[1]==1: a=a[:,0]
    require(a.ndim==1 or (a.ndim==2 and a.shape[1]==2),'Expected mono or stereo')
    require(2<=len(a)<=RATE*120 and np.isfinite(a).all(),'Invalid audio or duration >120 s')
    return a


def envelope(a,e):
    return a*e.reshape((-1,)+(1,)*(a.ndim-1))


def fade(a,ms=5):
    a=a.copy(); n=min(len(a)//2,round(ms*RATE/1000))
    if n>=2:
        w=np.sin(np.linspace(0,np.pi/2,n))**2
        a[:n]=envelope(a[:n],w); a[-n:]=envelope(a[-n:],w[::-1])
    return a


def crossfade_loop(a,ms):
    n=round(ms*RATE/1000); require(2<=n<len(a)//2,'Loop overlap must be shorter than half the clip')
    # Complementary raised cosine: no +3dB gain on identical signals.
    w=np.sin(np.linspace(0,np.pi/2,n))**2
    return np.concatenate([envelope(a[-n:],1-w)+envelope(a[:n],w),a[n:-n]],axis=0)


def band_noise(rng,n,lo,hi):
    x=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=RATE,output='sos'),rng.standard_normal(n))
    return x/max(np.std(x),1e-10)


def periodic_noise(rng,n,lo,hi,slope=0.):
    f=np.fft.rfftfreq(n,1/RATE); w=(1-np.exp(-(f/lo)**4))*np.exp(-(f/hi)**3)*(np.maximum(f,lo)/lo)**(-slope)
    s=w*(rng.standard_normal(len(f))+1j*rng.standard_normal(len(f))); s[0]=0
    if n%2==0:s[-1]=s[-1].real
    x=np.fft.irfft(s,n=n);return x/max(np.std(x),1e-10)


def pitch(a,semitones):
    q=Fraction(2**(-semitones/12)).limit_denominator(1000)
    return signal.resample_poly(a,q.numerator,q.denominator,axis=0)


def stereo(a,pan=0.):
    # Equal power mono panning; stereo input uses balance, never crossfeeds channels.
    if a.ndim==1:
        angle=(pan+1)*np.pi/4; return np.column_stack((a*np.cos(angle),a*np.sin(angle)))
    return a*np.array([min(1,math.sqrt(1-pan)),min(1,math.sqrt(1+pan))])


def peak_estimate(a,loop=False):
    # 4x oversampling approximation, not a certified BS.1770 meter.
    return float(max(np.max(np.abs(a)),np.max(np.abs(signal.resample_poly(a,4,1,axis=0,padtype='wrap' if loop else 'constant')))))


def db(x): return float(20*np.log10(max(float(x),1e-12)))


def metrics(a,loop=False):
    a=as_audio(a); peak=float(np.max(np.abs(a))); rms=float(np.sqrt(np.mean(a*a))); mono=a if a.ndim==1 else a.mean(axis=1)
    f,p=signal.welch(mono,fs=RATE,nperseg=min(4096,len(mono))); power=float(p.sum()); corr=None
    if a.ndim==2 and np.std(a[:,0])>1e-10 and np.std(a[:,1])>1e-10: corr=float(np.corrcoef(a.T)[0,1])
    jump=float(np.max(np.abs(a[-1]-a[0]))); typical=float(np.percentile(np.max(np.abs(np.diff(a,axis=0)),axis=1) if a.ndim==2 else np.abs(np.diff(a)),99))
    return dict(duration_s=len(a)/RATE,frames=len(a),channels=1 if a.ndim==1 else 2,peak_dbfs=db(peak),rms_dbfs=db(rms),estimated_true_peak_dbtp=db(peak_estimate(a,loop)),crest_db=db(peak)-db(rms),dc_offset=float(np.max(np.abs(a.mean(axis=0)))),clipped_samples=int(np.count_nonzero(np.abs(a)>=1)),spectral_centroid_hz=float((f*p).sum()/max(power,1e-30)),stereo_correlation=corr,seam_jump=jump,seam_jump_vs_p99_step=jump/max(typical,1e-12))


def peaking(freq,gain,q):
    A=10**(gain/40); w=2*np.pi*freq/RATE; alpha=np.sin(w)/(2*q); c=-2*np.cos(w); a0=1+alpha/A
    return np.array([[ (1+alpha*A)/a0,c/a0,(1-alpha*A)/a0,1,c/a0,(1-alpha/A)/a0 ]])


def process(a,p,loop=False):
    """Offline EQ, linked-channel compressor and optional level target. No upward limiting."""
    fields(p,('highpass_hz','lowpass_hz','eq','compressor','peak_db','rms_db','bits'))
    a=as_audio(a).copy(); a-=a.mean(axis=0)
    hi=number(p.get('highpass_hz',20),'highpass_hz',0,2000); lo=number(p.get('lowpass_hz',22000),'lowpass_hz',100,23500); require(hi<lo,'Inverted filter band')
    sos=[]
    if hi:sos.extend(signal.butter(2,hi,btype='highpass',fs=RATE,output='sos'))
    if lo<22000:sos.extend(signal.butter(2,lo,btype='lowpass',fs=RATE,output='sos'))
    eq=p.get('eq',[]);require(isinstance(eq,list) and len(eq)<=8,'0..8 parametric EQ bands')
    for b in eq:
        fields(b,('hz','db','q'),('hz','db'));sos.extend(peaking(number(b['hz'],'hz',20,20000),number(b['db'],'db',-18,18),number(b.get('q',1),'q',.2,12)))
    # Warm up filters on preceding periods to avoid a new seam on loops.
    def filt(x):return signal.sosfilt(np.asarray(sos),x,axis=0) if sos else x
    if loop and sos:
        repeats=max(2,min(8,math.ceil(RATE/max(len(a),1))))
        a=filt(np.concatenate([a]*repeats,axis=0))[-len(a):]
    else:a=filt(a)
    if 'compressor' in p:
        c=p['compressor'];fields(c,('threshold_db','ratio','attack_ms','release_ms'))
        threshold=number(c.get('threshold_db',-18),'threshold_db',-60,-1);ratio=number(c.get('ratio',3),'ratio',1,20);attack=number(c.get('attack_ms',8),'attack_ms',.5,100);release=number(c.get('release_ms',90),'release_ms',5,1000)
        amp=np.abs(a) if a.ndim==1 else np.max(np.abs(a),axis=1)
        # Offline centered peak detector followed by smoothed gain reduction.
        win=max(1,round(RATE*attack/1000));det=ndimage.maximum_filter1d(amp,size=win,mode='wrap' if loop else 'nearest')
        reduction=np.maximum(20*np.log10(np.maximum(det,1e-12))-threshold,0)*(1-1/ratio)
        red=ndimage.uniform_filter1d(reduction,size=max(1,round(RATE*release/2000)),mode='wrap' if loop else 'nearest');red=ndimage.uniform_filter1d(red,size=max(1,round(RATE*release/2000)),mode='wrap' if loop else 'nearest');a=envelope(a,10**(-red/20))
    require(np.max(np.abs(a))>1e-9,'Silent audio after processing')
    return a


def write_take(ctx,name,a,master=None,loop=False,fade_ms=5):
    p=master or {}; a=process(a,p,loop)
    if not loop:a=fade(a,fade_ms)
    ceiling=number(p.get('peak_db',-2),'peak_db',-30,-.1);bits=integer(p.get('bits',16),'bits',16,24);require(bits in (16,24),'PCM bits must be 16 or 24')
    peak=peak_estimate(a,loop);gain=10**(ceiling/20)/peak
    if 'rms_db' in p:gain=min(gain,10**(number(p['rms_db'],'rms_db',-60,-3)/20)/max(np.sqrt(np.mean(a*a)),1e-12))
    a=a*gain;scale=2**(bits-1);q=np.rint(a*scale).clip(-scale,scale-1).astype('<i4')
    path=ctx.output/name
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1 if a.ndim==1 else 2);w.setsampwidth(bits//8);w.setframerate(RATE)
        w.writeframes(q.astype('<i2').tobytes() if bits==16 else q.reshape(-1).view(np.uint8).reshape(-1,4)[:,:3].tobytes())
    # Metrics measured on the quantized output, rather than a pre-export buffer.
    actual=q.astype(np.float64)/scale
    m=metrics(actual,loop);m.update(file=name,bits=bits,rate=RATE,master_gain_db=db(gain));return m


def read_source(path):
    # Inspect header first to bound processing of ordinary PCM WAV; float WAV is
    # supported by scipy via the shared loader, with final duration validation.
    require(path.stat().st_size<=RATE*120*2*4*4+65536,'WAV exceeds input size limit')
    return as_audio(load(path))
