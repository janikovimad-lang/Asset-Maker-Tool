"""Optional metadata-driven bridge primitives. No renderer or target runtime required."""
from pathlib import Path
import numpy as np
from PIL import Image
from .common import require


def shader_parameters(spec):
    """Uniform-ready arrays for atlas addressing and scalar/velocity decoding."""
    result={}
    if spec.get('size_px'):result['atlas_size_px']=list(spec['size_px'])
    if spec.get('rects'):result['rects_xywh']=[r['xywh'] for r in spec['rects']]
    if spec.get('timeline'):result['timeline']=spec['timeline']
    for key in ('scale','offset','velocity_scale_m_s','magnitude_unorm_divisor_m_s','linear_gain'):
        if key in spec:result[key]=spec[key]
    return result


def pack_scalar16(source, destination):
    """Lossless grayscale uint16 PNG -> linear RGBA8 PNG, high byte R and low G.
    Caller must disable color conversion, lossy compression and mipmaps; decode
    continuous linear RG samples before use. Source is never overwritten."""
    source=Path(source);destination=Path(destination);require(not destination.exists() and source.resolve()!=destination.resolve(),'Destination must be new')
    from .fluid_decode_contract import PNG_HEADER
    with source.open('rb') as f:header=f.read(29)
    require(len(header)==29 and header[:8]==PNG_HEADER and header[24]==16 and header[25]==0,'Expected grayscale 16-bit PNG')
    with Image.open(source) as im:
        a=np.asarray(im,dtype=np.uint16);require(a.ndim==2,'Expected scalar PNG')
    rgba=np.zeros((*a.shape,4),np.uint8);rgba[...,0]=a>>8;rgba[...,1]=a&255;rgba[...,3]=255
    Image.fromarray(rgba).save(destination)
    return {'encoding':'uint16 high R low G','transfer':'linear','size_px':[a.shape[1],a.shape[0]],'bits_per_channel':8,'original_bits':16,'mipmaps':False}
