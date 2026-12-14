"""Small interoperable sampled fields; array axes follow explicitly declared spatial axes."""
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from .common import require

@dataclass(frozen=True)
class Field:
    """Scalar grid or component-last vector grid; origin is first sample center."""
    values: np.ndarray
    origin: tuple
    spacing: tuple
    axes: tuple
    unit: str = '1'

    def __post_init__(self):
        a=np.asarray(self.values,dtype=np.float64)
        n=len(self.axes)
        require(n in (2,3) and all(isinstance(x,str) and x for x in self.axes) and len(set(self.axes))==n and len(self.origin)==len(self.spacing)==n,'Invalid field axes')
        require(a.ndim in (n,n+1) and min(a.shape[:n])>=2 and a.size>0 and a.size<=16_000_000 and np.isfinite(a).all(),'Invalid field samples')
        require(np.isfinite(self.origin).all() and np.isfinite(self.spacing).all() and min(self.spacing)>0,'Invalid grid coordinates')
        require(isinstance(self.unit,str) and bool(self.unit.strip()) and (a.ndim==n or a.shape[-1]>0),'Invalid field unit or components')
        a=np.frombuffer(np.ascontiguousarray(a).tobytes(),dtype=np.float64).reshape(a.shape)
        object.__setattr__(self,'values',a)
        for k in ('origin','spacing'):object.__setattr__(self,k,tuple(float(v) for v in getattr(self,k)))
        object.__setattr__(self,'axes',tuple(self.axes))

    def with_values(self, values, unit=None):
        a=np.asarray(values);require(a.shape[:len(self.axes)]==self.values.shape[:len(self.axes)],'Field grid shape mismatch')
        return Field(a,self.origin,self.spacing,self.axes,self.unit if unit is None else unit)

    def sample(self, points, *, boundary='nearest', points_axes=None, order=1):
        """Sample world positions; optionally reorder named input axes. Component order
        remains that of the source. order=0/1; constant means zero outside the grid.
        Single positions and arbitrary batches are supported, processed in bounded chunks.
        """
        require(boundary in ('nearest','grid-wrap','constant'),'Unsupported boundary')
        require(type(order) is int and order in (0,1),'Choose nearest or linear interpolation')
        p=np.asarray(points,float);n=len(self.axes)
        require(p.ndim>=1 and p.shape[-1]==n and np.isfinite(p).all(),'Invalid points')
        if points_axes is not None:
            axes=tuple(points_axes);require(len(axes)==n and set(axes)==set(self.axes),'Incompatible point axes')
            p=p[..., [axes.index(a) for a in self.axes]]
        scalar=self.values.ndim==n;flat=p.reshape(-1,n)
        out=np.empty((len(flat),) if scalar else (len(flat),self.values.shape[-1]),dtype=float)
        for start in range(0,len(flat),262144):
            stop=min(start+262144,len(flat));q=((flat[start:stop]-self.origin)/self.spacing).T
            def read(a):return map_coordinates(a,q,order=order,mode=boundary,prefilter=False)
            if scalar:out[start:stop]=read(self.values)
            else:
                for i in range(self.values.shape[-1]):out[start:stop,i]=read(self.values[...,i])
        return out.reshape(p.shape[:-1]+(() if scalar else (self.values.shape[-1],)))

    def gradient(self, *, boundary="nearest"):
        require(self.values.ndim==len(self.axes),'Gradient requires a scalar field')
        require(boundary in ('nearest','grid-wrap'),'Unsupported gradient boundary')
        grad=[(np.roll(self.values,-1,i)-np.roll(self.values,1,i))/(2*d) for i,d in enumerate(self.spacing)] if boundary=='grid-wrap' else np.gradient(self.values,*self.spacing,edge_order=1)
        return self.with_values(np.stack(grad,-1),self.unit+'/m')

    def smooth(self, radius, *, boundary="nearest"):
        require(np.isfinite(radius) and radius>=0,'Invalid smoothing radius')
        sig=tuple(radius/s for s in self.spacing)+((0,) if self.values.ndim>len(self.axes) else ())
        require(boundary in ('nearest','grid-wrap','constant'),'Unsupported smoothing boundary')
        return self.with_values(gaussian_filter(self.values,sig,mode=boundary))

    def positions(self):
        return np.moveaxis(np.indices(self.values.shape[:len(self.axes)],dtype=float),0,-1)*self.spacing+self.origin

    def advect(self, velocity, dt, *, boundary='nearest', method='euler'):
        """Semi-Lagrangian transport; no conservation guarantee, velocity in coordinate units/s."""
        require(self.axes==velocity.axes and self.origin==velocity.origin and self.spacing==velocity.spacing and velocity.values.shape==self.values.shape[:len(self.axes)]+(len(self.axes),),'Incompatible velocity grid')
        require(np.isfinite(dt) and dt>=0,'Invalid time step')
        require(method in ('euler','midpoint'),'Unsupported transport method')
        pos=self.positions();v=velocity.values
        if method=='midpoint':v=velocity.sample(pos-.5*dt*v,boundary=boundary)
        return self.with_values(self.sample(pos-dt*v,boundary=boundary))


def surface_mask(field, positions, *, low=0., high=1., points_axes=None, boundary="nearest"):
    """Sample the same scalar mask at mesh vertices or texture sample positions."""
    require(field.values.ndim==len(field.axes) and np.isfinite([low,high]).all() and high>low,'Expected scalar field and increasing range')
    return np.clip((field.sample(positions,points_axes=points_axes,boundary=boundary)-low)/(high-low),0,1)


def displace_vertices(positions, directions, field, *, scale=1., points_axes=None, boundary="nearest"):
    """Apply a scalar field to caller-selected vertex directions, no topology policy."""
    p=np.asarray(positions,float);d=np.asarray(directions,float)
    require(p.shape==d.shape and np.isfinite(d).all() and np.isfinite(scale) and field.values.ndim==len(field.axes),'Invalid displacement inputs')
    return p+d*field.sample(p,points_axes=points_axes,boundary=boundary)[...,None]*scale


def export_field(directory, field, *, dtype='float64'):
    """Export explicit little-endian contiguous data and spatial JSON, no pickle.
    float64 is lossless for Field values; float32 conversion is explicitly requested.
    """
    from pathlib import Path
    from .common import json_write,sha
    require(dtype in ('float64','float32'),'Choose float64 or float32')
    arr=field.values.astype('<f8' if dtype=='float64' else '<f4');require(np.isfinite(arr).all(),'Field conversion overflow')
    root=Path(directory);root.mkdir(parents=True,exist_ok=False);path=root/'field.bin';path.write_bytes(arr.tobytes(order='C'))
    meta={'schema':1,'dtype':dtype,'endianness':'little','order':'C','shape':list(arr.shape),'origin':list(field.origin),'spacing':list(field.spacing),'axes':list(field.axes),'unit':field.unit,'bytes':path.stat().st_size,'sha256':sha(path),'max_abs_conversion_error':float(np.max(abs(arr.astype(np.float64)-field.values)))}
    json_write(root/'field.json',meta);return meta


def load_field(directory):
    """Load and validate a field exchange bundle; explicitly sized data and hash."""
    from pathlib import Path
    from .common import json_read,sha
    import math
    root=Path(directory);m=json_read(root/'field.json');require(m.get('schema')==1 and m.get('dtype') in ('float64','float32') and m.get('endianness')=='little' and m.get('order')=='C','Unsupported field format')
    shape=m['shape'];require(isinstance(shape,list) and 2<=len(shape)<=4 and all(type(x) is int and x>0 for x in shape) and math.prod(shape)<=16_000_000,'Invalid field shape')
    dtype=np.dtype('<f8' if m['dtype']=='float64' else '<f4');path=root/'field.bin';require(path.stat().st_size==m['bytes']==math.prod(shape)*dtype.itemsize and sha(path)==m['sha256'],'Field data integrity mismatch')
    return Field(np.fromfile(path,dtype=dtype).reshape(shape),m['origin'],m['spacing'],m['axes'],m['unit'])


def crossfade_frames(frames, overlap):
    """Shorten a finite sequence with complementary seam blending. Interpolation is
    linear in caller's data space; use linear colors, renormalize normals separately.
    Does not make discontinuous simulated geometry physically periodic.
    """
    a=np.asarray(frames,dtype=np.float64)
    require(a.ndim>=2 and a.size<=32_000_000 and np.isfinite(a).all() and type(overlap) is int and 2<=overlap<len(a)/2,'Invalid frame overlap')
    w=np.sin(np.linspace(0,np.pi/2,overlap))**2;w=w.reshape((overlap,)+(1,)*(a.ndim-1))
    return np.concatenate([a[-overlap:]*(1-w)+a[:overlap]*w,a[overlap:-overlap]],axis=0)
