"""CPU-only offline Eulerian gas art solver. No game runtime or physical units.

Grid axes are depth, screen-down, screen-right. Semi-Lagrangian transport,
periodic spectral pressure projection, absorbing border and artistic forcing.
"""
import numpy as np
from scipy import fft
from scipy.ndimage import gaussian_filter, map_coordinates
from .common import require
from .data_core import Field


def smooth_noise(rng, n, scale):
    a = gaussian_filter(rng.standard_normal((n,n,n), dtype=np.float32), scale, mode='wrap')
    return a / max(float(a.std()), 1e-6)


class GasGrid:
    def __init__(self, n, seed, kind, turbulence=1.):
        self.n, self.kind, self.turbulence = n, kind, turbulence
        self.coords = np.indices((n,n,n), dtype=np.float32)
        self.pos = self.coords / (n-1)*2-1
        self.density = np.zeros((n,n,n), np.float32)
        self.heat = self.density.copy()
        self.velocity = np.zeros((3,n,n,n), np.float32)
        # Match the central-difference divergence operator; suppress Nyquist null modes.
        freq = np.sin(2*np.pi*fft.fftfreq(n)).astype(np.float32)
        freq[np.abs(freq)<1e-6] = 0
        self.k = [freq[:,None,None], freq[None,:,None], freq[None,None,:n//2+1]]
        denom = sum(k*k for k in self.k)
        self.inv = np.divide(1, denom, out=np.zeros_like(denom), where=denom>1e-12)
        self.sponge = np.clip((1-np.max(np.abs(self.pos),axis=0))/.19,0,1).astype(np.float32)
        rng = np.random.default_rng(seed)
        self.noise = .55*smooth_noise(rng,n,n*.065)+.30*smooth_noise(rng,n,n*.033)+.15*smooth_noise(rng,n,n*.014)
        self.detail = .58*smooth_noise(rng,n,n*.027)+.29*smooth_noise(rng,n,n*.014)+.13*smooth_noise(rng,n,.55)
        potential = [smooth_noise(rng,n,n*.07) for _ in range(3)]
        def d(a,i): return (np.roll(a,-1,i)-np.roll(a,1,i))*.5
        a,b,c = potential
        self.curl = np.stack([d(c,1)-d(b,2),d(a,2)-d(c,0),d(b,0)-d(a,1)])
        self.curl /= max(float(self.curl.std()),1e-6)
        self.t = 0.

    def project(self, v):
        f = [fft.rfftn(a) for a in v]
        pressure = sum(k*a for k,a in zip(self.k,f))*self.inv
        return np.stack([fft.irfftn(a-k*pressure,s=v.shape[1:]) for a,k in zip(f,self.k)])

    def divergence(self, v):
        return sum((np.roll(a,-1,i)-np.roll(a,1,i))*.5 for i,a in enumerate(v))

    def _external(self, value, vector=False):
        """Accept native arrays or spatial Fields, resampled in the gas art domain."""
        if value is None:return None
        if isinstance(value,Field):
            require(set(value.axes)=={'z','y','x'},'VFX field axes must be z, y, x')
            if vector:require(value.values.ndim==4 and value.values.shape[-1]==3,'Expected axis-ordered 3-vector field')
            else:require(value.values.ndim==3,'Expected scalar VFX field')
            a=value.sample(np.moveaxis(self.pos,0,-1),points_axes=('z','y','x'),boundary='constant')
            if vector:a=np.moveaxis(a[..., [value.axes.index(k) for k in ('z','y','x')]],-1,0)
        else:a=value
        a=np.asarray(a,dtype=np.float32);require(a.shape==((3,self.n,self.n,self.n) if vector else self.density.shape) and np.isfinite(a).all(),'Invalid custom VFX field');return a

    def _departure(self, dt, method):
        require(method in ('euler','midpoint'),'Unsupported gas transport method')
        k=dt*(self.n-1)/2;v=self.velocity
        if method=='midpoint':
            q=self.coords-v*k*.5
            v=np.stack([map_coordinates(a,q,order=1,mode='constant',cval=0,prefilter=False) for a in v])
        return self.coords-v*k

    def step(self, dt, injection, *, force=None, density_source=None, heat_source=None, transport='midpoint'):
        from .common import require
        require(np.isfinite(dt) and dt>0 and np.isfinite(injection) and injection>=0,'Invalid gas step')
        force=self._external(force,True);density_source=self._external(density_source);heat_source=self._external(heat_source)
        n = self.n; z,y,x = self.pos; t = self.t
        v = self.velocity
        q = self._departure(dt,transport)
        def advect(a): return map_coordinates(a,q,order=1,mode='constant',cval=0,prefilter=False)
        self.density = advect(self.density)*np.exp(-dt*(.65 if self.kind=='steam' else .36))
        self.heat = advect(self.heat)*np.exp(-dt*(2.5 if self.kind=='explosion' else 1.65))
        v = np.stack([advect(a) for a in v]) * np.exp(-dt*.55)
        # Coherent noise modulates the actual source, not individual rendered frames.
        plume = self.kind in ('fire','steam','plume')
        cy = .55 if plume else .34 if self.kind=='dust' else .04
        width = .30 if plume else .31 + .34*min(t/.65,1.)
        sway = .045*np.sin(t*7)
        if self.kind=='dust':
            r2 = (z/(.37+.20*min(t/.6,1)))**2+((y-cy)/.16)**2+((x-sway)/(.42+.24*min(t/.6,1)))**2
        else:
            r2 = (z/width)**2+((y-cy)/(width*.88))**2+((x-sway)/width)**2
        src = np.maximum(0, np.exp(-r2*1.1 + .48*self.noise)*np.clip(.85+.68*self.noise,.05,2.4)-.065)*injection
        self.density += src*dt*(8. if plume else 15.)
        if self.kind in ('fire','explosion'):
            self.heat += src*dt*14.
        else:
            self.heat += src*dt*(5 if plume else 2.)
        # Thermal buoyancy and expansion in the evolving density field.
        v[1] -= dt*(.65*self.heat+.19*self.density)
        if self.kind in ('explosion','smoke','dust'):
            expand = src*dt*(10 if self.kind=='explosion' else 5.5)
            v += self.pos*expand[None,...]*3
            if self.kind=='dust':
                v[1] += self.density*dt*.16
        else:
            v[1] -= src*dt*2.7
        v += self.curl*(dt*1.5*self.turbulence*np.minimum(self.density+.22,1.6))[None,...]*(.65+.35*np.cos(t*2.2))
        if force is not None:v+=force*dt
        if density_source is not None:self.density+=density_source*dt
        if heat_source is not None:self.heat+=heat_source*dt
        v = np.clip(v,-3.,3.)*self.sponge
        self.velocity = self.project(v).astype(np.float32)
        self.detail = advect(self.detail)*.97+.03*self.noise
        self.density = np.clip(self.density,0,8)*self.sponge
        self.heat = np.clip(self.heat,0,5)*self.sponge
        self.t += dt


def simulate(kind,n,seed,frames,substeps,duration,turbulence):
    g=GasGrid(n,seed,kind,turbulence)
    dt=duration/((frames-1)*substeps)
    yield g
    for i in range(1,frames):
        for j in range(substeps):
            t=g.t/duration
            if kind in ('fire','steam','plume'):
                injection=min(1.,max(0.,(0.82-t)/.18))*min(1.,.15+t*16)
            else:
                injection=max(0.,1-t/.24)**.6*2.4
            g.step(dt,injection)
        yield g
