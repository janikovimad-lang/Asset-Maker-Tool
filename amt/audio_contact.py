"""Stylized contact excitation, independent resonators and friction."""
import numpy as np
from scipy.signal import fftconvolve

from .audio import RATE
from .audio_dsp import band_noise, fade
from .common import fields, number, require, vec


def _band(spec, shift):
    lo,hi=np.asarray(vec(spec,2,'contact band_hz',10,20000))*shift
    require(0<lo<hi<23500,'Contact band out of range after pitch shift')
    return lo,hi


def _contact(design,n,rng,shift):
    fields(design,('contact_ms','bodies','attack','friction','impacts'),('contact_ms',))
    contact=number(design['contact_ms'],'contact_ms',.15,120)
    count=max(5,round(contact*RATE/1000))
    impulse=np.hanning(count)
    impulse/=impulse.sum()
    t=np.arange(n)/RATE
    response=np.zeros(n)
    bodies=design.get('bodies',[])
    require(isinstance(bodies,list) and len(bodies)<=2,'Contact supports up to two independently designed bodies')
    require(bodies or 'attack' in design or 'friction' in design,'Contact layer needs bodies, attack or friction')
    for body in bodies:
        fields(body,('modes','gain','damping'),('modes',))
        gain=number(body.get('gain',1),'body gain',0,2)
        damping=number(body.get('damping',1),'body damping',.1,12)
        modes=body['modes']
        require(isinstance(modes,list) and 1<=len(modes)<=16,'Contact body needs 1..16 modes')
        resonator=np.zeros(n)
        for row in modes:
            require(isinstance(row,list) and len(row)==3,'Contact mode is [Hz,weight,decay_s]')
            hz=number(row[0],'mode Hz',10,20000)*shift
            require(hz<22000,'Contact mode exceeds band')
            weight=number(row[1],'mode weight',0,1)
            decay=number(row[2],'mode decay',.001,8)/damping
            resonator+=weight*np.sin(t*(2*np.pi*hz))*np.exp(-t/decay)
        response+=gain*fftconvolve(resonator,impulse,mode='full')[:n]
    if 'attack' in design:
        attack=design['attack']
        fields(attack,('band_hz','duration_ms','gain'),('band_hz','duration_ms'))
        lo,hi=_band(attack['band_hz'],shift)
        samples=min(n,max(5,round(number(attack['duration_ms'],'attack duration',.15,100)*RATE/1000)))
        weight=number(attack.get('gain',.35),'attack gain',0,2)
        response[:samples]+=band_noise(rng,samples,lo,hi)*np.hanning(samples)*weight
    if 'friction' in design:
        friction=design['friction']
        fields(friction,('band_hz','duration_s','gain','slip_hz','start_s'),('band_hz','duration_s'))
        lo,hi=_band(friction['band_hz'],shift)
        start=round(number(friction.get('start_s',0),'friction start',0,30)*RATE)
        length=round(number(friction['duration_s'],'friction duration',.003,10)*RATE)
        require(start+length<=n,'Friction event exceeds contact layer duration')
        gain=number(friction.get('gain',.24),'friction gain',0,2)
        slip=number(friction.get('slip_hz',24),'slip_hz',0,800)*shift
        grain=band_noise(rng,length,lo,hi)
        x=np.arange(length)/RATE
        modulation=.35+.65*(.5+.5*np.cos(2*np.pi*slip*x))**2 if slip else 1.
        response[start:start+length]+=fade(grain*modulation,2)*np.linspace(1,.25,length)*gain
    impacts=design.get('impacts',[[0,1]])
    require(isinstance(impacts,list) and 1<=len(impacts)<=16,'Contact needs 1..16 impacts')
    mix=np.zeros(n)
    last=-1
    for i,raw in enumerate(impacts):
        require(isinstance(raw,list) and len(raw)==2,'Impact is [start_s,weight]')
        offset=round(number(raw[0],'impact start',0,(n-1)/RATE)*RATE)
        strength=number(raw[1],'impact weight',0,2)
        require(offset>last,'Contact impacts must increase by at least one sample')
        mix[offset:]+=response[:n-offset]*strength
        last=offset
    return mix
