"""Orthographic emission/absorption integration of offline density volumes."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom, distance_transform_edt


def linear_to_srgb(x):
    x=np.clip(x,0,1)
    return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)


def srgb_to_linear(x):
    x=np.clip(x,0,1)
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)


def resize_float(a, size):
    if a.shape[:2]==(size,size): return a
    return zoom(a,(size/a.shape[0],size/a.shape[1])+((1,) if a.ndim==3 else ()),order=1,prefilter=False)


def dilate_rgb(rgb,alpha,radius=8):
    valid=alpha>1/255
    if valid.any() and not valid.all():
        dist,idx=distance_transform_edt(~valid,return_indices=True)
        mask=(~valid)&(dist<=radius)
        rgb=rgb.copy(); rgb[mask]=rgb[idx[0][mask],idx[1][mask]]
    return rgb


def rgba_image(premult,alpha,size,bleed=8):
    a=np.clip(resize_float(alpha,size),0,1)
    c=resize_float(premult,size)
    c=np.divide(c,a[...,None],out=np.zeros_like(c),where=a[...,None]>1e-6)
    c=dilate_rgb(linear_to_srgb(c),a,bleed)
    return Image.fromarray(np.uint8(np.clip(np.dstack((c,a)),0,1)*255+.5),'RGBA')


def render_volume(density,heat,kind,size,extinction=7.,fade=1.,view='front',emission_gain=1.,detail=None):
    """Return straight RGBA beauty, RGB emission (premultiplied linear energy encoded sRGB)."""
    from .common import require
    density=np.asarray(density,dtype=np.float32);heat=np.asarray(heat,dtype=np.float32)
    require(density.ndim==3 and min(density.shape)>=2 and heat.shape==density.shape and np.isfinite(density).all() and np.isfinite(heat).all() and density.min()>=0 and heat.min()>=0,'Invalid volume fields')
    require(np.isfinite([extinction,fade,emission_gain]).all() and min(extinction,fade,emission_gain)>=0 and view in ('front','side','back'),'Invalid volume render parameters')
    d=gaussian_filter(density,.28); h=gaussian_filter(heat,.28)
    if detail is not None:
        detail=np.asarray(detail,dtype=np.float32);require(detail.shape==d.shape and np.isfinite(detail).all(),"Invalid volume detail field")
        d *= np.clip(1+.95*detail,.10,2.25)
        h *= np.clip(1+.65*detail,.15,1.8)
    # Soft spherical authoring window prevents visible cubic domain boundaries.
    z,y,x=np.ogrid[-1:1:complex(d.shape[0]),-1:1:complex(d.shape[1]),-1:1:complex(d.shape[2])]
    r=np.sqrt(x*x+y*y+z*z);window=np.clip((1.04-r)/.32,0,1);window=window*window*(3-2*window)
    d*=window; h*=window
    if view=='side': d=d.transpose(2,1,0); h=h.transpose(2,1,0)
    if view=='back': d=d[::-1,:,::-1]; h=h[::-1,:,::-1]
    step=2/d.shape[0];light_step=2/d.shape[1]
    # Approximate single scattering: overhead optical depth and a soft frontal fill.
    shadow=np.exp(-np.cumsum(d,axis=1)*light_step*5.5)
    front=np.exp(-np.cumsum(d,axis=0)*step*1.6)
    light=.065+.73*shadow+.18*front
    tint={'smoke':[.56,.55,.53],'plume':[.53,.55,.58],'steam':[.92,.96,1.], 'dust':[.68,.46,.26], 'fire':[.38,.29,.22], 'explosion':[.37,.32,.28]}[kind]
    tau=d*step*extinction*fade
    opacity=-np.expm1(-tau)
    # Exclusive optical depth avoids subtraction of two large nearly equal values.
    depth=np.cumsum(tau,axis=0,dtype=np.float64);trans=np.exp(-np.concatenate((np.zeros_like(depth[:1]),depth[:-1]),axis=0))
    weight=opacity*trans
    alpha=weight.sum(axis=0).clip(0,1)
    scatter=(weight*light).sum(axis=0)[...,None]*np.asarray(tint,dtype=np.float32)
    emit=np.zeros_like(scatter)
    if kind in ('fire','explosion'):
        hot=np.clip((h-.14)/1.65,0,1)
        intensity=np.clip(h*.75,0,2.8)*emission_gain
        color=np.stack([np.ones_like(hot),.065+.70*hot**1.7,.003+.42*hot**5],axis=-1)
        emit=np.sum((weight*intensity)[...,None]*color,axis=0)
    # Compress highlights for LDR beauty; separate emission preserves an independent layer (LDR).
    radiance=np.divide(scatter+emit,alpha[...,None],out=np.zeros_like(scatter),where=alpha[...,None]>1e-6)
    beauty=alpha[...,None]*(1-np.exp(-radiance)) if kind in ('fire','explosion') else np.minimum(scatter,alpha[...,None])
    im=rgba_image(beauty,alpha,size)
    em=linear_to_srgb(resize_float(1-np.exp(-emit),size))
    return im,Image.fromarray(np.uint8(em*255+.5),'RGB')
