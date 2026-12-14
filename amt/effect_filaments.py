"""Coherent tapered paths sampled onto the same planar field as other VFX."""
import numpy as np
from scipy.interpolate import PchipInterpolator

from .common import fields, integer, number, require, vec


class _Filaments:
    def __init__(self, spec, seed):
        fields(spec, ('paths','width','halo','flutter','cycles','taper'), ('paths',))
        paths=spec['paths']
        require(isinstance(paths,list) and 1<=len(paths)<=8,'Filaments need 1..8 paths')
        self.paths=[]
        rng=np.random.default_rng(seed)
        for points in paths:
            require(isinstance(points,list) and 2<=len(points)<=16,'Filament path needs 2..16 points')
            q=np.array([vec(p,2,'path point',-1.6,1.6) for p in points])
            d=np.linalg.norm(np.diff(q,axis=0),axis=1)
            require(np.all(d>=.01),'Adjacent filament path points need distinct positions')
            t=np.r_[0,np.cumsum(d)];t/=t[-1]
            u=np.unique(np.round(np.r_[np.linspace(0,1,25),t],10))
            path=PchipInterpolator(t,q,axis=0)(u)
            tangent=np.gradient(path,axis=0)
            length=np.linalg.norm(tangent,axis=1)
            require(np.min(length)>1e-8,'Filament path reverses direction; separate the paths')
            side=tangent[:,::-1]*[1,-1]/length[:,None]
            self.paths.append((u,path,side,rng.uniform(0,2*np.pi)))
        self.width=number(spec.get('width',.03),'filament width',.005,.24)
        self.halo=number(spec.get('halo',.07),'filament halo',0,.28)
        self.flutter=number(spec.get('flutter',.07),'filament flutter',0,.4)
        self.cycles=integer(spec.get('cycles',2),'filament cycles',0,8)
        self.taper=number(spec.get('taper',.65),'filament taper',0,.9)

    def render(self,u,v,t,aa):
        core=np.zeros_like(u)
        halo=np.zeros_like(u)
        for s,path,side,phase in self.paths:
            end=np.sin(np.pi*s)
            q=path+side*(end*self.flutter*np.sin(2*np.pi*(s*1.7-t*self.cycles)+phase))[:,None]
            widths=self.width*(1-self.taper*(1-end))
            for a,b,w0,w1 in zip(q[:-1],q[1:],widths[:-1],widths[1:]):
                dx,dy=b-a
                x,y=u-a[0],v-a[1]
                k=np.clip((x*dx+y*dy)/max(dx*dx+dy*dy,1e-12),0,1)
                distance=np.hypot(x-k*dx,y-k*dy)
                width=w0+(w1-w0)*k
                c=np.clip((width+aa-distance)/(2*aa),0,1)
                np.maximum(core,c,core)
                if self.halo:
                    aura=np.exp(-((np.maximum(distance-width,0))/self.halo)**2)
                    np.maximum(halo,aura,halo)
        return core,halo
