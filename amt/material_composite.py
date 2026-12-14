"""Offline layer compositing and photo-based surface intake."""
import numpy as np
from PIL import Image, ImageOps
from scipy.ndimage import gaussian_filter
from .common import Recipe, fields, integer, number, require, sha
from .material_fields import Surface, as_image, normalized, read_material, srgb_to_linear, periodic_noise, smoothstep


def size(p):
    return integer(p.get('size',512),'size',64,2048)


def read_square(ctx, file, n, mode):
    with Image.open(ctx.input(file)) as raw:
        im=ImageOps.exif_transpose(raw)
        require(im.width==im.height,'Square source required; crop explicitly before intake')
        return np.asarray(im.convert(mode).resize((n,n),Image.Resampling.LANCZOS),dtype=np.float32)/255


def seamless(a, fraction):
    """Shift seam to center, blend with original in a cross-shaped band.
    Operate on aligned maps with identical weights. No duplicated border texels.
    """
    n=a.shape[0]; t=np.arange(n)
    width=max(2,n*fraction/2); w=1-smoothstep(0,width,np.abs(t-n//2+.5))
    wx=w[None,:]; wy=w[:,None]
    if a.ndim==3: wx=wx[:,:,None]; wy=wy[:,:,None]
    x=np.roll(a,n//2,axis=1)*(1-wx)+a*wx
    return np.roll(x,n//2,axis=0)*(1-wy)+x*wy


def photo(ctx,p):
    fields(p,('source','license','credit','size','tile_m','seam_width','delight','roughness','metallic','height_source','height_from_luminance','relief_mm'),('source','license'))
    require(isinstance(p['license'],str) and p['license'].strip(),'Source license required')
    n=size(p); tile=number(p.get('tile_m',1),'tile_m',.05,20); width=number(p.get('seam_width',.22),'seam_width',.05,.48)
    strength=number(p.get('delight',0),'delight',0,1); depth=number(p.get('relief_mm',2),'relief_mm',0,100)/1000
    rough=number(p.get('roughness',.75),'roughness',0,1); metal=number(p.get('metallic',0),'metallic',0,1)
    derive=p.get('height_from_luminance',False);require(type(derive) is bool,'height_from_luminance must be boolean');require(not(derive and 'height_source' in p),'Choose supplied or inferred height')
    rgb=srgb_to_linear(read_square(ctx,p['source'],n,'RGB')); luminance=rgb@np.array([.2126,.7152,.0722]);
    if strength:
        broad=gaussian_filter(luminance,max(2,n/16),mode='reflect'); gain=np.clip((np.median(broad)+.01)/(broad+.01),.5,2)**strength;rgb=np.clip(rgb*gain[:,:,None],0,1)
    h=None; sources={'source':{'file':p['source'],'sha256':sha(ctx.input(p['source']))}}
    if 'height_source' in p:
        path=ctx.input(p['height_source']);sources['height']={'file':p['height_source'],'sha256':sha(path)}
        with Image.open(path) as raw:
            im=ImageOps.exif_transpose(raw);require(im.width==im.height,'Square height source required');require(im.mode in ('L','I;16','I;16B','I;16L','I'),'Height source must be 8/16-bit grayscale');a=np.asarray(im,dtype=np.float32)/(255 if im.mode=='L' else 65535);require(a.min()>=0 and a.max()<=1,'Height outside 8/16-bit range');h=np.asarray(Image.fromarray(a).resize((n,n),Image.Resampling.BILINEAR))*depth
    elif derive:
        h=(rgb@np.array([.2126,.7152,.0722])); h=(h-h.min())/max(float(np.ptp(h)),1e-8)*depth
    rgb=seamless(rgb,width); h=seamless(h,width) if h is not None else None
    a=np.ones((n,n),dtype=np.float32)
    return Surface(rgb,a*rough,a*metal,a,h).publish(ctx,tile,{'method':'local photo-based approximation','license':p['license'],'credit':p.get('credit',''),'sources':sources},seam_strategy='offset crossfade; may ghost structured content',limitations=['Color correction is heuristic, not recovery of measured albedo. Roughness and metallic are authored constants.','Height from luminance is an optional approximation, not reconstructed geometry.'] if derive else ['Color correction is heuristic, not recovery of measured albedo. Roughness and metallic are authored constants.'])


def mask_field(ctx,p,n):
    fields(p,('kind','file','license','seed','coverage','softness','scale'),('kind',));kind=p['kind'];require(kind in ('noise','uniform','image'),'Invalid mask kind')
    if kind=='image':
        require(isinstance(p.get('license'),str) and p['license'].strip(),'Mask license required');return read_square(ctx,p['file'],n,'L'),{'kind':kind,'file':p['file'],'sha256':sha(ctx.input(p['file'])),'license':p['license']}
    coverage=number(p.get('coverage',.5),'coverage',0,1)
    if kind=='uniform':return np.full((n,n),coverage,dtype=np.float32),{'kind':kind,'coverage':coverage}
    seed=integer(p.get('seed',0),'seed',0,2**32-1); scale=number(p.get('scale',12),'scale',2,128); soft=number(p.get('softness',.2),'softness',.01,2)
    noise=periodic_noise(np.random.default_rng(seed),n,max(.5,n/scale));threshold=float(np.quantile(noise,1-coverage));mask=smoothstep(threshold-soft,threshold+soft,noise) if 0<coverage<1 else np.full((n,n),coverage)
    return mask,{'kind':kind,'seed':seed,'coverage':coverage,'softness':soft,'scale':scale}


def layered(ctx,p):
    fields(p,('base','layers','size','tile_m'),('base','layers')); n=size(p); tile=number(p.get('tile_m',1),'tile_m',.05,20)
    current,meta=read_material(ctx,p['base'],n); require(meta['size'][0]==meta['size'][1],'Square layers required'); layers=p['layers'];require(isinstance(layers,list) and 1<=len(layers)<=8,'1..8 layers required')
    entries=[]; masks=[]; source_provenance={p['base']:meta.get('provenance',{})}
    for layer in layers:
        fields(layer,('material','mask','opacity','height_offset_mm'),('material','mask')); other,om=read_material(ctx,layer['material'],n);require(om['size'][0]==om['size'][1],'Square layers required')
        source_provenance[layer['material']]=om.get('provenance',{})
        for m in (meta,om):require('tile_m' in m and abs(m['tile_m']-tile)<1e-6,'Layer tile_m must match output tile_m')
        mask,desc=mask_field(ctx,layer['mask'],n);mask*=number(layer.get('opacity',1),'opacity',0,1);offset=number(layer.get('height_offset_mm',0),'height_offset_mm',-100,100)/1000
        m3=mask[:,:,None]; both_height=current.height is not None and other.height is not None
        require(not offset or both_height,'Height offset requires height maps on both materials')
        h=current.height*(1-mask)+(other.height+offset)*mask if both_height else None
        # When both physical heights exist, normals are rebuilt, including layer edges.
        norm=None
        if not both_height and (current.normal is not None or other.normal is not None):
            flat=np.broadcast_to([0,0,1],(n,n,3));a=current.normal if current.normal is not None else flat;b=other.normal if other.normal is not None else flat;norm=normalized(a*(1-m3)+b*m3)
        current=Surface(current.color*(1-m3)+other.color*m3,current.roughness*(1-mask)+other.roughness*mask,current.metallic*(1-mask)+other.metallic*mask,current.ao*(1-mask)+other.ao*mask,h,norm)
        if both_height:
            from .material_fields import height_normal
            current.normal=height_normal(h,tile)
        entries.append({'material':layer['material'],'mask':desc,'opacity':layer.get('opacity',1),'height_offset_mm':offset*1000});filename=f'mask_{len(entries)}.png';as_image(mask).save(ctx.output/filename);masks.append(filename)
    return current.publish(ctx,tile,{'method':'linear color material compositing','base':p['base'],'layers':entries,'source_provenance':source_provenance},masks=masks,limitations=['Artistic mixture, not physically measured multilayer BSDF. Missing height on any layer prevents physical composite height.'])


RECIPES=[Recipe('material.photo','Prepare local square photo with optional illumination correction, seam crossfade and authored or inferred relief.',{'source':'square local image','license':'required','credit':'optional','size':'64..2048','tile_m':'metres','seam_width':'0.05..0.48','delight':'0..1','roughness':'0..1','metallic':'0..1','height_source':'optional aligned gray image','height_from_luminance':'bool, optional estimate','relief_mm':'0..100'},photo),Recipe('material.layered','Compose opaque PBR dependencies with noise, image or constant masks in linear color space.',{'base':'material dependency','layers':'1..8 {material,mask,opacity?,height_offset_mm?}','mask':'{kind: noise/uniform/image, coverage?, softness?, scale?, seed?, file?, license?}','size':'64..2048','tile_m':'matching metres per repeat'},layered)]
