"""Numerical and visual audio review, using existing SciPy and Pillow dependencies."""
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
from PIL import Image,ImageDraw
from .audio import RATE
from .audio_dsp import read_source,metrics
from .audio_loudness import loudness
from .common import require
from .publication import fresh_preview, publish_file
import tempfile


def inspect_audio(path,loop=False):
    path=Path(path);a=read_source(path);rate,raw=wavfile.read(path,mmap=False)
    return dict(file=str(path),source_rate=int(rate),source_dtype=str(raw.dtype),analysis_rate=RATE,loop=loop,loudness=loudness(a),**metrics(a,loop))


def preview(path,out,loop=False):
    path=Path(path);out=fresh_preview(out);require(out.suffix.lower()=='.png','Audio preview must be PNG');a=read_source(path);m=metrics(a,loop);channels=a[:,None] if a.ndim==1 else a;w,h=1000,620;im=Image.new('RGB',(w,h),'#121923');draw=ImageDraw.Draw(im);left,right=75,970;top,bottom=95,290;sw=right-left
    draw.text((25,18),path.name,fill='#e8f1fa');draw.text((25,42),f"{m['duration_s']:.3f}s | {m['channels']} ch | RMS {m['rms_dbfs']:.1f} dBFS | peak est. {m['estimated_true_peak_dbtp']:.1f} dBTP",fill='#a8bbc9');draw.text((25,65),'Waveform (peak envelope) | Integrated loudness: '+(f'{lufs:.2f} LUFS' if (lufs:=loudness(a)['integrated_lufs']) is not None else 'not measurable'),fill='#a8bbc9')
    n=len(a);edges=np.linspace(0,n,sw+1,dtype=int)
    for c in range(channels.shape[1]):
        ch=channels[:,c];yy=top+(bottom-top)*(c+.5)/channels.shape[1];amp=(bottom-top)/channels.shape[1]*.45
        draw.line((left,yy,right,yy),fill='#3a4651');draw.text((20,yy-5),'L' if c==0 else 'R',fill='#a8bbc9')
        for i in range(sw):
            v=ch[edges[i]:max(edges[i]+1,edges[i+1])];draw.line((left+i,yy-float(v.max())*amp,left+i,yy-float(v.min())*amp),fill='#55c6c0')
    draw.text((25,310),'Spectrogram (max across channels, relative dB, log Hz)',fill='#a8bbc9');y0,y1=340,570
    nfft=min(2048,n);overlap=min(nfft-1,round(nfft*.75));spect=[]
    for c in range(channels.shape[1]):
        f,t,z=signal.stft(channels[:,c],fs=RATE,nperseg=nfft,noverlap=overlap);spect.append(abs(z))
    z=np.max(spect,axis=0);z=20*np.log10(np.maximum(z,1e-10)/max(z.max(),1e-10));freqs=np.geomspace(20000,40,y1-y0);rows=np.stack([np.interp(freqs,f,z[:,j]) for j in range(z.shape[1])],axis=1);v=np.clip((rows+75)/75,0,1);rgb=np.stack([np.clip(2.1*v-.45,0,1),np.clip(1.7*v-.12,0,1),np.clip(.24+1.6*v-1.5*v*v,0,1)],axis=-1);heat=Image.fromarray(np.uint8(rgb*255)).resize((sw,y1-y0),Image.Resampling.BILINEAR);im.paste(heat,(left,y0))
    for hz in (40,100,500,1000,5000,20000):
        y=y0+(y1-y0-1)*np.log(20000/hz)/np.log(500);draw.text((18,y-5),str(hz),fill='#a8bbc9');draw.line((left-4,y,left,y),fill='#a8bbc9')
    for k in range(6):
        x=left+k*sw/5;draw.text((x-10,y1+12),f'{m["duration_s"]*k/5:.1f}s',fill='#a8bbc9')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.amt-preview-',dir=out.parent) as td:
        staged=Path(td)/'preview.png';im.save(staged);publish_file(staged,out)
    return dict(output=str(out),**m)


def _comparison_features(a, seconds):
    x=a[:,None] if a.ndim==1 else a
    fs,ps=signal.welch(x,fs=RATE,nperseg=min(4096,len(x)),axis=0)
    power=ps.mean(axis=1)
    edges=np.geomspace(30,22000,28)
    distribution=np.array([power[(fs>=a)&(fs<b)].sum() for a,b in zip(edges,edges[1:])])
    samples=np.linspace(0,round(seconds*RATE),65,dtype=int)
    envelope=np.array([np.sum(x[start:end]**2)/max(1,(end-start)*x.shape[1])
                       for start,end in zip(samples,samples[1:])])
    return np.sqrt(distribution),np.sqrt(envelope)


def _cosine(a,b):
    denominator=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.clip(np.dot(a,b)/denominator,0,1)) if denominator>1e-20 else None


def _compare(first,second,loop=False):
    a,b=read_source(Path(first)),read_source(Path(second))
    span=max(len(a),len(b))/RATE
    s1,t1=_comparison_features(a,span)
    s2,t2=_comparison_features(b,span)
    return {'spectral_cosine':_cosine(s1,s2),'time_envelope_cosine':_cosine(t1,t2),
            'files':[{'file':str(name),'loudness':loudness(x),**metrics(x,loop)}
                     for name,x in zip((first,second),(a,b))],
            'interpretation':'Gain-invariant similarity of band energy and coarse time envelope. No offset alignment, listening result or quality threshold.'}
