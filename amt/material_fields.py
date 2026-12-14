"""Engine-neutral material fields, physical height scale and periodic sampling.
Color math is linear; only basecolor is encoded as sRGB. Height is auxiliary,
not an implicit GLB displacement texture. Array rows run down the image.
"""
from dataclasses import dataclass
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from .common import require
from .materials import maps


def srgb_to_linear(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def linear_to_srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)


def smoothstep(lo, hi, v):
    t = np.clip((v-lo)/(hi-lo), 0, 1)
    return t*t*(3-2*t)


def periodic_noise(rng, n, sy, sx=None):
    a = gaussian_filter(rng.standard_normal((n,n), dtype=np.float32), (sy, sy if sx is None else sx), mode='wrap')
    return a / max(float(a.std()), 1e-8)


def normalized(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-8)


def height_normal(h, tile, *, boundary='grid-wrap'):
    h=np.asarray(h,dtype=float);require(h.ndim==2 and min(h.shape)>=2 and np.isfinite(h).all(),'Invalid height field')
    require(np.isfinite(tile) and tile>0,'Invalid physical tile size')
    require(boundary in ('grid-wrap','nearest'),'Unsupported normal boundary')
    if boundary=='nearest':
        dy,dx=np.gradient(h,tile/h.shape[0],tile/h.shape[1]);return normalized(np.stack((-dx,dy,np.ones_like(h)),axis=-1))
    dy = (np.roll(h,-1,0)-np.roll(h,1,0)) * (.5*h.shape[0]/tile)
    dx = (np.roll(h,-1,1)-np.roll(h,1,1)) * (.5*h.shape[1]/tile)
    return normalized(np.stack((-dx,dy,np.ones_like(h)),axis=-1))


def as_image(a):
    return Image.fromarray(np.uint8(np.clip(a,0,1)*255+.5))


def save_height(path, h):
    lo, hi = float(h.min()), float(h.max())
    a = (h-lo)/(hi-lo) if hi > lo else np.zeros_like(h)
    Image.fromarray(np.uint16(np.clip(a,0,1)*65535+.5)).save(path)
    return {'file':path.name,'encoding':'uint16 linear','min_m':lo,'max_m':hi}


@dataclass
class Surface:
    color: np.ndarray
    roughness: np.ndarray
    metallic: np.ndarray
    ao: np.ndarray
    height: np.ndarray | None = None
    normal: np.ndarray | None = None

    def publish(self, ctx, tile, provenance, *, include_normal=True, include_height=True, alpha=None, alpha_mode='OPAQUE', alpha_cutoff=.5, **extra):
        n = self.roughness.shape
        require(len(n)==2 and min(n)>=2 and self.color.shape==(*n,3) and self.metallic.shape==n and self.ao.shape==n and (self.height is None or self.height.shape==n) and (self.normal is None or self.normal.shape==(*n,3)), 'Invalid material field shape')
        require(np.isfinite(tile) and tile>0,'Invalid physical tile size')
        for a in (self.color,self.roughness,self.metallic,self.ao,self.height,self.normal):
            if a is not None: require(np.isfinite(a).all(), 'Nonfinite material field')
        norm = (self.normal if self.normal is not None else height_normal(self.height,tile) if self.height is not None else None) if include_normal else None
        if norm is not None:
            require(np.all(np.linalg.norm(norm,axis=-1)>1e-8),'Zero-length material normal');norm=normalized(norm)
        base = as_image(linear_to_srgb(self.color))
        if alpha is not None:
            require(alpha.shape == n and np.isfinite(alpha).all(), 'Invalid opacity field')
            base.putalpha(as_image(alpha))
        result = maps(ctx,base,as_image(self.roughness),as_image(self.metallic),as_image(self.ao),
                      as_image(norm*.5+.5) if norm is not None else None,alpha_mode,alpha_cutoff)
        if include_height and self.height is not None:
            result['height'] = save_height(ctx.output/'height.png',self.height)
        result.update(tile_m=tile,provenance=provenance,**extra)
        return result


def read_material(ctx, name, n):
    entry=ctx.dependency(name); m=entry['metadata']; require(m['type']=='material' and m['alpha_mode']=='OPAQUE','Layering requires opaque material dependencies')
    base=ctx.output.parent/name
    def resize(a):
        if a.shape[:2]==(n,n):return a
        # All scalar, RGB and normal channels share the same center-aligned
        # filter in linear data, with an area low-pass when downsampling.
        mode=Image.Resampling.BOX if n<a.shape[0] or n<a.shape[1] else Image.Resampling.BILINEAR
        def one(v):return np.asarray(Image.fromarray(v.astype(np.float32)).resize((n,n),mode),dtype=np.float32)
        return one(a) if a.ndim==2 else np.stack([one(a[...,i]) for i in range(a.shape[-1])],-1)
    def read(file,mode):
        with Image.open(base/file) as im:
            return resize(np.asarray(im.convert(mode),dtype=np.float32)/255)
    with Image.open(base/m['maps']['basecolor']) as im:
        color=srgb_to_linear(np.asarray(im.convert('RGB'),dtype=np.float32)/255)
    color=resize(color)
    orm=read(m['maps']['orm'],'RGB')
    normal=None
    if 'normal' in m['maps']:
        a=read(m['maps']['normal'],'RGB')*2-1; normal=normalized(a)
        normal=np.where(np.linalg.norm(a,axis=-1,keepdims=True)>1e-8,normal,np.array([0,0,1]))
    h=None
    if 'height' in m:
        info=m['height']
        with Image.open(base/info['file']) as im:
            a=np.asarray(im,dtype=np.float32)/65535
        a=resize(a)
        h=a*(info['max_m']-info['min_m'])+info['min_m']
    return Surface(color,orm[:,:,1],orm[:,:,2],orm[:,:,0],h,normal),m
