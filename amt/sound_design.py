"""Offline layered sound design. Outputs only selected PCM WAV takes."""
import numpy as np
from scipy.signal import butter,sosfilt
from .common import Recipe,fields,require,integer,number
from .audio import RATE,output

PROFILES={
 'metal':([173,412,713,1189,2097,3681],.22,4200), 'wood':([94,177,279,492],.075,1700),
 'concrete':([54,108,243,465],.055,3000),'glass':([690,1233,2173,3767,5619],.12,7800),
 'rubber':([65,122,238],.045,850), 'gravel':([75,154,318],.04,4200)
}

def band(rng,n,lo,hi):
    a=sosfilt(butter(2,[lo,hi],btype='bandpass',fs=RATE,output='sos'),rng.normal(size=n)); return a/max(a.std(),1e-8)

def layered(ctx,p):
    fields(p,('style','duration','variants','seed','intensity','peak_db'),('style',)); style=p['style']; require(style in PROFILES,'Unknown impact style')
    duration=number(p.get('duration',.8),'duration',.1,4); count=integer(p.get('variants',3),'variants',1,16); seed=integer(p.get('seed',0),'seed',0,2**32-1); intensity=number(p.get('intensity',.7),'intensity',.1,1); db=number(p.get('peak_db',-4),'peak_db',-30,-.1)
    rng=np.random.default_rng(seed); t=np.arange(round(RATE*duration))/RATE; freq,decay,cut=PROFILES[style]; out=[]
    for i in range(count):
        a=np.zeros_like(t); pitch=rng.uniform(.91,1.09)*(1.08-.15*intensity)
        for j,f in enumerate(freq):
            a+=np.sin(2*np.pi*f*pitch*t+rng.uniform(-.3,.3))*np.exp(-t/(decay/(1+j*.28)))*(.45/(1+j*.48))
        a+=band(rng,len(t),80,cut)*np.exp(-t/(.008+.017*intensity))*.30
        a+=band(rng,len(t),35,180)*np.exp(-t/.055)*.20*intensity
        if style in ('glass','concrete','gravel','wood'):
            # secondary scattered fragments, individually delayed noise bursts
            for k in range(int(4+intensity*12)):
                start=rng.uniform(.018,min(duration*.65,.35)); st=round(start*RATE); n=len(t)-st; q=np.arange(n)/RATE
                a[st:]+=band(rng,n,300,cut)*np.exp(-q/rng.uniform(.007,.028))*.12*rng.uniform(.3,1)*(1-start/duration)*np.minimum(q/.001,1)
        a*=np.minimum(t/.0015,1)*np.minimum((duration-t)/.03,1); a-=a.mean()*np.sin(np.pi*t/duration)**2
        out.append(output(ctx,f'take_{i+1:02}.wav',a,db))
    return {'type':'audio','rate':RATE,'loop':False,'takes':out,'provenance':{'method':'layered modal and filtered-noise synthesis; not field recordings','style':style,'seed':seed,'intensity':intensity}}

def ambience(ctx,p):
    fields(p,('style','duration','seed','peak_db'),('style',)); style=p['style']; require(style in ('fan','motor','steam','fire'),'Unknown ambience style')
    duration=number(p.get('duration',4),'duration',1,15); seed=integer(p.get('seed',0),'seed',0,2**32-1); db=number(p.get('peak_db',-8),'peak_db',-30,-.1); rng=np.random.default_rng(seed); n=round(duration*RATE); t=np.arange(n)/RATE; length=n/RATE
    # Periodic spectral synthesis: all frequencies are exact DFT bins.
    f=np.fft.rfftfreq(n,1/RATE); profile={'fan':(110,1200,48),'motor':(65,650,60),'steam':(600,6800,0),'fire':(100,3000,0)}[style]; lo,hi,base=profile
    amp=(1-np.exp(-(f/lo)**2))*np.exp(-(f/hi)**1.5)/np.sqrt(np.maximum(f,lo)); amp[0]=0
    spec=amp*np.exp(1j*rng.uniform(0,2*np.pi,len(f))); spec[-1]=spec[-1].real; a=np.fft.irfft(spec,n=n); a/=max(a.std(),1e-8); a*=.24
    if base:
        for k in range(1,7): a+=.25/k*np.sin(2*np.pi*round(base*k*length)*t/length+rng.uniform(0,6.28))
    if style=='fire':
        # periodic crackles: circular placement preserves the wrap boundary
        for _ in range(round(12*length)):
            nn=round(RATE*rng.uniform(.006,.025)); q=np.arange(nn)/RATE; burst=band(rng,nn,700,6000)*np.exp(-q/.006)*np.minimum(q/.001,1)*rng.uniform(.08,.30); idx=(rng.integers(n)+np.arange(nn))%n; a[idx]+=burst
    a*=.85+.15*np.sin(2*np.pi*round(length*.7)*t/length+.6)
    return {'type':'audio','rate':RATE,'loop':True,'takes':[output(ctx,'loop.wav',a,db)],'provenance':{'method':'periodic spectral synthesis; not a recording','style':style,'seed':seed}}

RECIPES=[Recipe('audio.layered_impact','Layered modal resonances, transient, low body and material-dependent secondary debris.',{'style':'metal/wood/concrete/glass/rubber/gravel','duration':'0.1..4 s','variants':'1..16','seed':'integer','intensity':'0.1..1','peak_db':'-30..-.1'},layered),Recipe('audio.ambience','Periodic designed machine and environmental ambience.',{'style':'fan/motor/steam/fire','duration':'1..15 s','seed':'integer','peak_db':'-30..-.1'},ambience)]
