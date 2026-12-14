"""Offline sound design primitives: resonances, stochastic transients and periodic beds."""
import numpy as np
from .audio import RATE
from .audio_dsp import band_noise,periodic_noise
from .common import require

# frequencies Hz, modal decay seconds, contact noise bandwidth Hz
PROFILES={
 'ice':([336,891,1750,3650,6090,10170],.054,(950,15800)),
 'brass':([448,905,1252,2172,3871,6085],.42,(870,13500)),
 'bronze':([235,468,681,1259,1945,3801],.57,(445,10750)),
 'porcelain':([941,1630,2636,4164,7092],.155,(1650,14900)),
 'stone':([164,316,597,1214,2157],.063,(240,6900)),
 'leather':([83,175,319,604],.031,(90,2800)),
 'fabric':([56,133,224],.014,(140,3600)),
 'paper':([181,423,1107,2367],.018,(850,12800)),
 'sand':([77,172,349,649],.012,(330,8500)),
 'steel':([142,381,619,1097,1733,2789,4901],.32,(450,9500)),
 'aluminum':([224,517,1009,1981,3217,6179],.21,(700,11000)),
 'wood':([94,157,251,409,683,1157],.085,(180,4100)),
 'concrete':([51,103,183,337,673],.045,(120,5300)),
 'glass':([653,1117,1933,3251,5179,7603],.19,(1200,15500)),
 'rubber':([48,93,158,253],.028,(60,1450)),
 'gravel':([75,139,287,493],.035,(550,8700)),
 'ceramic':([307,727,1399,2489,4319],.14,(900,10500)),
 'plastic':([126,285,563,911,1739],.065,(250,5100))}


def modal_hit(rng,n,material,intensity,size):
    f,decay,(lo,hi)=PROFILES[material];t=np.arange(n)/RATE
    shift=rng.uniform(.94,1.06)/size**.65; decay*=size**.35
    a=np.zeros(n); contact=.0015+.003*(1-intensity)
    for i,base in enumerate(f):
        hz=base*shift*rng.uniform(.97,1.03)
        if hz>=21000:continue
        a+=np.sin(2*np.pi*hz*t)*np.exp(-t/(decay/(1+i*.24)))*rng.uniform(.7,1.2)*.34/(1+i*.55)
    a+=band_noise(rng,n,lo,hi)*np.exp(-t/(.005+.012*intensity))*.30
    a+=band_noise(rng,n,28,155)*np.exp(-t/(.045*size**.3))*.22
    return a*np.minimum(t/contact,1)*intensity


def add_burst(a,rng,start,material,strength,size,duration=.24):
    k=int(start*RATE); n=min(len(a)-k,max(2,round(duration*RATE)))
    if n>=2:a[k:k+n]+=modal_hit(rng,n,material,strength,size)*np.minimum(np.arange(n)[::-1]/max(1,RATE*.015),1)


def event(rng,n,style,material,intensity,size):
    t=np.arange(n)/RATE;duration=n/RATE
    if style=='impact':
        a=modal_hit(rng,n,material,intensity,size)
        if material in ('wood','gravel','concrete','glass','ceramic'):
            for _ in range(round(4+intensity*8)):add_burst(a,rng,rng.uniform(.012,min(.22,duration*.8)),material,rng.uniform(.04,.18)*intensity,size*rng.uniform(.4,.8))
    elif style=='fracture':
        a=modal_hit(rng,n,material,intensity*.85,size)
        count=round(14+36*intensity)
        for k in range(count):
            at=min(duration*.92,rng.exponential(duration*.17)+.008);add_burst(a,rng,at,material,rng.uniform(.05,.4)*intensity*np.exp(-at/duration),size*rng.uniform(.28,.8),.16)
        lo,hi=PROFILES[material][2];a+=band_noise(rng,n,lo,hi)*np.exp(-t/(duration*.15))*.10
    elif style=='footstep':
        a=modal_hit(rng,n,material,intensity*.65,size)
        add_burst(a,rng,min(.12,duration*.35),material,.38*intensity,size*.75)
        a+=band_noise(rng,n,150,3100)*np.exp(-((t-min(.09,duration*.3))/(duration*.19))**2)*.11
    elif style=='explosion':
        # Artistic audiovisual effect; no physical/explosive-device model.
        a=band_noise(rng,n,30,160)*np.exp(-t/(duration*.18))*.9
        a+=band_noise(rng,n,160,6500)*np.exp(-t/(duration*.08))*.55
        a+=band_noise(rng,n,65,1250)*np.exp(-t/(duration*.35))*.32
        for _ in range(24):add_burst(a,rng,rng.uniform(.025,duration*.87),material,rng.uniform(.05,.20)*intensity,size*.55,.18)
        a*=np.minimum(t/.003,1)*intensity
    elif style=='energy':
        phase=2*np.pi*(170*t+1900*duration*(1-np.exp(-t/(duration*.22)))*.22);a=(np.sin(phase+.7*np.sin(2*np.pi*43*t))+.3*np.sin(2.011*phase))*np.exp(-t/(duration*.24))*.42
        a+=band_noise(rng,n,1800,12000)*np.exp(-t/(duration*.09))*.24;a*=np.minimum(t/.008,1)*intensity
    else:raise ValueError('Unknown event')
    return a


def machine(rng,n,style,rpm,load,mode):
    t=np.arange(n)/RATE; d=n/RATE;loop=mode=='loop';base=rpm/60
    if loop:
        # All harmonic frequencies use integral DFT bins for phase continuity.
        phase=2*np.pi*round(base*d)*t/d;speed=np.ones(n)
    else:
        u=np.clip(t/(d*.78),0,1);u=u*u*(3-2*u);speed=.12+.88*(u if mode=='start' else 1-u);phase=2*np.pi*np.cumsum(base*speed)/RATE
    profiles={'motor':(2,6,180,2200),'fan':(5,5,100,4600),'hydraulic':(7,7,90,2100),'gearbox':(12,9,180,6500),'compressor':(3,8,90,3000),'servo':(4,6,350,7700)}
    teeth,harm,lo,hi=profiles[style];a=np.zeros(n)
    for k in range(1,harm+1):
        mult=k if k<3 else teeth*k
        if base*mult>=20000:continue
        a+=np.sin(mult*phase+rng.uniform(0,2*np.pi))*.25/(k**.85)
    noise=periodic_noise(rng,n,lo,hi,.55) if loop else band_noise(rng,n,lo,hi)
    pulse=(.55+.45*np.cos(teeth*phase))**2
    a+=noise*(.08+.18*load)*(.65+.35*pulse)
    if style in ('gearbox','compressor','hydraulic'):a+=np.tanh(3*np.sin(teeth*phase))*.08*load
    return a*speed**.65


def environment(rng,n,style):
    t=np.arange(n)/RATE;d=n/RATE
    def noise(lo,hi,slope):return periodic_noise(rng,n,lo,hi,slope)
    mod=np.clip(.75+.19*noise(.25,2.4,.7),.15,1.4)
    if style=='wind':a=noise(65,1800,.9)*mod*.40+noise(24,160,.8)*.25
    elif style=='rain':a=noise(300,10000,.45)*.34+noise(80,700,.5)*.12
    elif style=='fire':a=noise(90,2400,.8)*mod*.22
    elif style=='steam':a=noise(500,9500,.4)*mod*.36
    elif style=='factory':a=noise(80,2200,.65)*.18+np.sin(2*np.pi*round(60*d)*t/d)*.22+np.sin(2*np.pi*round(120*d)*t/d)*.10
    elif style=='water':a=noise(220,6700,.65)*(.6+.4*np.sin(2*np.pi*max(1,round(.6*d))*t/d))*.33+noise(80,330,.7)*.10
    else:raise ValueError('Unknown environment')
    if style in ('fire','rain','water'):
        count=round(d*{'fire':18,'rain':80,'water':30}[style]);lo,hi={'fire':(600,11000),'rain':(1400,13000),'water':(400,4500)}[style]
        for _ in range(count):
            length=round(RATE*rng.uniform(.003,.019));q=np.arange(length)/RATE;burst=band_noise(rng,length,lo,hi)*np.minimum(q/.0008,1)*np.exp(-q/.004)*rng.uniform(.04,.23);idx=(int(rng.integers(n))+np.arange(length))%n;a[idx]+=burst
    return a
