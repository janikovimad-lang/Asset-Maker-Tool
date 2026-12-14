"""Offline composable artwork layers. All coordinates are normalized, not world units."""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from .common import fields, number, integer, vec, require
from .volume_fields import GasGrid
from .volume_render import srgb_to_linear, resize_float
from .effect_filaments import _Filaments


def smooth(x):
    x=np.clip(x,0,1); return x*x*(3-2*x)


def curve(keys, name):
    require(isinstance(keys,list) and 2<=len(keys)<=32,name+': 2..32 keys required')
    a=np.asarray([vec(k,2,name,0,1) for k in keys]); require(a[0,0]==0 and a[-1,0]==1 and np.all(np.diff(a[:,0])>0),name+': ordered keys from 0 to 1')
    return a


def value(keys,t):
    return float(np.interp(t,keys[:,0],keys[:,1]))


def over(back, front):
    """Premultiplied linear radiance, alpha and isolated emission; front occludes back."""
    b,ba,be=back; f,fa,fe=front; trans=1-fa
    return f+b*trans[...,None],fa+ba*trans,fe+be*trans[...,None]


def empty(n):
    a=np.zeros((n,n),np.float32); return np.zeros((n,n,3),np.float32),a,np.zeros((n,n,3),np.float32)


COMMON=('type','color','hot_color','opacity','emission','envelope')
PLANAR=('shape','center','end_center','scale','end_scale','angle','spin','softness','noise','frequency','flow','warp','core','ring_width','shading','filament','emission_profile')
VOLUME=('grid','source_center','source_radius','velocity','density','temperature','buoyancy','turbulence','dissipation','cooling','extinction','detail','injection','light')


class PlanarLayer:
    def __init__(self,p,n,seed):
        fields(p,COMMON+PLANAR,('type','shape')); self.n=n; self.shape=p['shape']; require(self.shape in ('ellipse','ring','streak','plume','cloud','filament'),'Unknown planar shape')
        require(('filament' in p)==(self.shape=='filament'),'filament settings apply only to filament shape')
        self.filament=_Filaments(p['filament'],seed) if self.shape=='filament' else None
        self.emit_profile=p.get('emission_profile','core')
        require(self.emit_profile in ('core','edge','layer'),'Unknown emission_profile')
        self.center=np.array(vec(p.get('center',[0,0]),2,'center',-2,2)); self.end=np.array(vec(p.get('end_center',self.center.tolist()),2,'end_center',-2,2))
        self.scale=np.array(vec(p.get('scale',[.5,.5]),2,'scale',.015,2)); self.end_scale=np.array(vec(p.get('end_scale',self.scale.tolist()),2,'end_scale',.015,2))
        self.angle=number(p.get('angle',0),'angle',-360,360);self.spin=number(p.get('spin',0),'spin',-720,720)
        self.soft=number(p.get('softness',.2),'softness',.01,1);self.noise=number(p.get('noise',.25),'noise',0,1);self.freq=number(p.get('frequency',5),'frequency',1,32)
        self.flow=np.array(vec(p.get('flow',[0,-.4]),2,'flow',-4,4));self.warp=number(p.get('warp',.12),'warp',0,.75);self.core=number(p.get('core',.4),'core',.05,.95)
        self.ring=number(p.get('ring_width',.15),'ring_width',.015,.8);self.shading=number(p.get('shading',0),'shading',0,1)
        self.color=srgb_to_linear(np.asarray(vec(p.get('color',[.55,.55,.55]),3,'color',0,1),np.float32)); self.hot=srgb_to_linear(np.asarray(vec(p.get('hot_color',p.get('color',[.55,.55,.55])),3,'hot_color',0,1),np.float32))
        self.opacity=number(p.get('opacity',1),'opacity',0,1);self.emit=number(p.get('emission',0),'emission',0,8); self.env=curve(p.get('envelope',[[0,1],[1,1]]),'envelope')
        rng=np.random.default_rng(seed);self.maps=[]
        # Seeded multiscale fields; continuously sampled in moving local coordinates.
        for _ in range(3):
            a=np.zeros((128,128),np.float32)
            for i,amp in enumerate([.58,.28,.14]):
                b=gaussian_filter(rng.standard_normal(a.shape,dtype=np.float32),max(.85,32/self.freq/2**i),mode='wrap');a+=amp*b/max(float(b.std()),1e-6)
            self.maps.append(a)
        self.y,self.x=np.mgrid[-1:1:complex(n),-1:1:complex(n)].astype(np.float32)
    def render(self,t,variation=(1.,0.),*,periodic=False):
        phase=t%1 if periodic else t
        mix=(1-np.cos(2*np.pi*phase))*.5 if periodic else phase
        scale=(self.scale*(1-mix)+self.end_scale*mix)*variation[0]; center=self.center*(1-mix)+self.end*mix
        if periodic:
            # Closed drift in the texture domain; no reset at the seam.
            drift=self.flow*np.sin(2*np.pi*phase)/(2*np.pi)
            drift+=self.flow[::-1]*[-1,1]*(1-np.cos(2*np.pi*phase))/(2*np.pi)
        else:
            drift=self.flow*phase
        a=np.deg2rad(self.angle+self.spin*phase+variation[1]);x=self.x-center[0];y=self.y-center[1]
        u=(x*np.cos(a)+y*np.sin(a))/scale[0];v=(-x*np.sin(a)+y*np.cos(a))/scale[1]
        def sample(i,uu,vv):
            return map_coordinates(self.maps[i],[(vv-drift[1])*32+64,(uu-drift[0])*32+64],order=1,mode='grid-wrap',prefilter=False)
        if self.filament is not None:
            if self.warp:
                du,dv=sample(0,u,v),sample(1,u,v)
                u=u+self.warp*du;v=v+self.warp*dv
            aa=max(.001,1/(self.n*float(min(scale))))
            core,halo=self.filament.render(u,v,phase,aa)
            alpha=np.maximum(core,.28*halo)*self.opacity*value(self.env,phase)
            rgb=self.color+(self.hot-self.color)*core[...,None]
            profile={'core':core,'edge':np.maximum(halo-core,0),'layer':1}[self.emit_profile]
            return rgb*alpha[...,None],alpha,rgb*(alpha*profile*self.emit)[...,None]
        du,dv=sample(0,u,v),sample(1,u,v);u=u+self.warp*du;v=v+self.warp*dv;f=sample(2,u,v)
        r=np.hypot(u,v)
        if self.shape=='plume':
            # Taper toward the tip (negative local Y), with turbulence and a soft base.
            width=.12+.88*smooth((v+1)/2);r=np.maximum(abs(u)/width,abs(v))
        elif self.shape=='ring':r=abs(r-(1-self.ring))/self.ring
        elif self.shape=='streak':r=np.sqrt(u*u+v*v)*.85
        if self.shape=='cloud':r=r+.2*np.sin(4*u+2*v)+.12*np.cos(5*v-3*u)
        d=1-r+self.noise*.22*f*smooth((1.5-r)/.55)
        alpha=smooth(d/self.soft)*self.opacity*value(self.env,phase)
        core=smooth((d-self.core)/(1-self.core))*np.clip(.85+.15*f,0,1)
        rgb=self.color+(self.hot-self.color)*core[...,None]
        if self.shading:
            h=np.sqrt(np.clip(1-r*r,0,1))+.018*f;dy,dx=np.gradient(h,2/self.n);light=np.clip((.65-.45*dx-.5*dy)/np.sqrt(1+dx*dx+dy*dy),0,1)
            rgb*=((1-self.shading)+self.shading*(.18+.82*light))[...,None]
        profile={'core':core,'edge':1-core,'layer':1}[self.emit_profile]
        emission=rgb*(alpha*profile*self.emit)[...,None]
        return rgb*alpha[...,None],alpha,emission


class VolumeLayer:
    def __init__(self,p,seed):
        fields(p,COMMON+VOLUME,('type',));n=integer(p.get('grid',40),'grid',24,80)
        self.grid=GasGrid(n,seed,'plume'); self.n=n
        # Public XYZ is horizontal, vertical-down, depth; internal grid is Z,Y,X.
        self.center=np.array(vec(p.get('source_center',[0,.55,0]),3,'source_center',-.85,.85))[::-1].copy()
        self.radius=np.array(vec(p.get('source_radius',[.22,.16,.22]),3,'source_radius',.04,.8))[::-1].copy()
        self.vel=np.array(vec(p.get('velocity',[0,-.9,0]),3,'velocity',-3,3))[::-1].copy()
        self.density=number(p.get('density',5),'density',0,15);self.temp=number(p.get('temperature',4),'temperature',0,15)
        self.buoy=number(p.get('buoyancy',.7),'buoyancy',-2,3);self.turb=number(p.get('turbulence',1),'turbulence',0,3)
        self.decay=number(p.get('dissipation',.8),'dissipation',0,8);self.cool=number(p.get('cooling',2),'cooling',0,8)
        self.ext=number(p.get('extinction',4),'extinction',.1,20);self.detail=number(p.get('detail',.65),'detail',0,1.5)
        self.light=number(p.get('light',5),'light',0,12);self.opacity=number(p.get('opacity',1),'opacity',0,1);self.emit=number(p.get('emission',0),'emission',0,8)
        self.color=srgb_to_linear(np.asarray(vec(p.get('color',[.65,.65,.65]),3,'color',0,1),np.float32));self.hot=srgb_to_linear(np.asarray(vec(p.get('hot_color',[1,.75,.22]),3,'hot_color',0,1),np.float32))
        self.env=curve(p.get('envelope',[[0,1],[1,1]]),'envelope');self.injection=curve(p.get('injection',[[0,1],[.6,1],[1,0]]),'injection')
        r2=sum(((a-c)/r)**2 for a,c,r in zip(self.grid.pos,self.center,self.radius));self.source=np.maximum(0,np.exp(-1.5*r2)*np.clip(1+.5*self.grid.noise,.1,2)-.035).astype(np.float32)
    def step(self,dt,t, *, force=None, density_source=None, heat_source=None, transport='midpoint'):
        g=self.grid
        require(np.isfinite(dt) and dt>0 and np.isfinite(t),'Invalid volume layer step')
        force=g._external(force,True);density_source=g._external(density_source);heat_source=g._external(heat_source)
        q=g._departure(dt,transport)
        def adv(a):return map_coordinates(a,q,order=1,mode='constant',cval=0,prefilter=False)
        source=self.source*value(self.injection,t)*dt
        g.density=adv(g.density)*np.exp(-dt*self.decay)+source*self.density
        g.heat=adv(g.heat)*np.exp(-dt*self.cool)+source*self.temp
        v=np.stack([adv(a) for a in g.velocity])*np.exp(-dt*.5)
        v+=self.vel[:,None,None,None]*source[None,...]*3
        v[1]-=dt*self.buoy*(.4*g.heat+.15*g.density)
        v+=g.curl*(dt*self.turb*np.minimum(.15+g.density,2))[None,...]
        if force is not None:v+=force*dt
        if density_source is not None:g.density+=density_source*dt
        if heat_source is not None:g.heat+=heat_source*dt
        g.velocity=g.project(np.clip(v,-3,3)*g.sponge).astype(np.float32)
        g.detail=adv(g.detail)*.99+.01*g.noise
        g.density=np.clip(g.density,0,8)*g.sponge;g.heat=np.clip(g.heat,0,8)*g.sponge;g.t+=dt
    def render(self,t,n):
        g=self.grid; step=2/g.n
        d=g.density*np.clip(1+self.detail*g.detail,.03,2.7)
        h=g.heat*np.clip(1+.5*self.detail*g.detail,.05,2)
        fade=value(self.env,t)*self.opacity
        tau=d*step*self.ext*fade;trans=np.exp(-(np.cumsum(tau,axis=0)-tau));w=-np.expm1(-tau)*trans
        alpha=w.sum(axis=0).clip(0,1)
        shadow=np.exp(-np.cumsum(d,axis=1)*step*self.light);fill=np.exp(-np.cumsum(d,axis=0)*step*1.5)
        scatter=(w*(.07+.75*shadow+.18*fill)).sum(axis=0)[...,None]*self.color
        # Heat controls both color and intensity, but emission is attenuated by density.
        heat=np.clip(h/1.5,0,1);color=self.color+(self.hot-self.color)*heat[...,None]
        emit=np.sum((w*heat*heat*self.emit)[...,None]*color,axis=0)
        return resize_float(scatter,n),resize_float(alpha,n),resize_float(emit,n)
