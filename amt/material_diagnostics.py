"""Lightweight CPU visual checks for PBR maps."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates
from .common import safe_relative
from .material_fields import srgb_to_linear, linear_to_srgb, normalized, as_image


def load_maps(base, meta):
    maps={}
    for key in ('basecolor','orm','normal','emission'):
        if key in meta['maps']:
            with Image.open(safe_relative(base,meta['maps'][key])) as im:
                maps[key]=np.asarray(im.convert('RGB'),np.float32)/255
                if key=='basecolor' and meta['alpha_mode']!='OPAQUE':
                    alpha=np.asarray(im.convert('RGBA').getchannel('A'),np.float32)/255
                    maps['opacity']=alpha[...,None]
    for key in ('basecolor','emission'):
        if key in maps:maps[key]=srgb_to_linear(maps[key])
    return maps


def seam_metrics(maps):
    """Mean opposite-edge step relative to adjacent interior steps, not a seam proof."""
    result={}
    for name,a in maps.items():
        axes=[]
        for ax in (1,0):
            wrap=float(np.mean(np.abs(np.take(a,0,axis=ax)-np.take(a,-1,axis=ax))))
            interior=float(np.mean(np.abs(np.diff(a,axis=ax)))) if a.shape[ax]>1 else 0.
            axes.append({'wrap_step':wrap,'interior_step':interior,'ratio':wrap/interior if interior>1e-8 else None})
        result[name]={'u':axes[0],'v':axes[1]}
    return result


def sample(a,u,v):
    h,w=a.shape[:2];coords=np.array([v*h-.5,u*w-.5]);return np.stack([map_coordinates(a[:,:,i],coords,order=1,mode='grid-wrap',prefilter=False) for i in range(a.shape[-1])],axis=-1)


def shade(rgb,orm,n):
    # Fixed directional light pair + heuristic neutral environment; GGX direct term.
    ao,rough,metal=np.moveaxis(orm,-1,0);rough=np.clip(rough,.05,1);metal=metal[...,None];ao=ao[...,None]
    view=np.array([0,0,1],np.float32);nv=np.clip(n[...,2],.001,1);f0=.04*(1-metal)+rgb*metal
    result=rgb*(1-metal)*(.22+.12*np.clip(n[...,1:2],0,1))*ao + f0*.17*ao
    for vector,intensity in [((-.48,.55,.68),2.6),((.65,-.18,.74),.9)]:
        l=normalized(np.array(vector,np.float32));half=normalized(l+view);nl=np.clip(n@l,0,1);nh=np.clip(n@half,0,1);vh=float(view@half);alpha2=rough**4
        d=alpha2/(np.pi*np.maximum((nh*nh*(alpha2-1)+1)**2,1e-8));k=(rough+1)**2/8;g=(nv/(nv*(1-k)+k))*(nl/(nl*(1-k)+k));f=f0+(1-f0)*(1-vh)**5
        spec=(d*g/np.maximum(4*nv*nl,1e-6))[...,None]*f;diff=(1-f)*(1-metal)*rgb/np.pi
        result+=(diff+spec)*nl[...,None]*intensity
    return linear_to_srgb(np.clip(result,0,1))


def surface_preview(base,meta,out,size=288):
    maps=load_maps(base,meta);x=(np.arange(size,dtype=np.float32)+.5)/size;y=x.copy();u,v=np.meshgrid(x,y);xx=(u-.5)*2.12;yy=(.5-v)*2.12;inside=xx*xx+yy*yy<=1;z=np.sqrt(np.maximum(0,1-xx*xx-yy*yy));phi=np.arctan2(xx,z);lat=np.arcsin(np.clip(yy,-1,1));su=phi/np.pi+1;sv=1-2*lat/np.pi
    n=normalized(np.stack((xx,yy,z),axis=-1));t=np.stack((np.cos(phi),np.zeros_like(phi),-np.sin(phi)),axis=-1);b=normalized(np.cross(n,t))
    def surface(u,v,n,t=None,b=None):
        rgb=sample(maps['basecolor'],u,v);orm=sample(maps['orm'],u,v)
        if 'normal' in maps:
            normal=normalized(sample(maps['normal'],u,v)*2-1)
            n=normal if t is None else normalized(t*normal[...,0:1]+b*normal[...,1:2]+n*normal[...,2:3])
        lit=shade(rgb,orm,n)
        if 'emission' in maps:
            lit=linear_to_srgb(srgb_to_linear(lit)+sample(maps['emission'],u,v))
        if 'opacity' in maps:
            alpha=sample(maps['opacity'],u,v)
            if meta['alpha_mode']=='MASK':
                alpha=alpha>=meta.get('alpha_cutoff',.5)
            bg=srgb_to_linear(np.array([.095,.11,.13],np.float32))
            lit=linear_to_srgb(srgb_to_linear(lit)*alpha+bg*(1-alpha))
        return lit
    sphere=surface(su,sv,n,t,b);sphere=np.where(inside[...,None],sphere,np.array([.095,.11,.13],np.float32));flat=surface(u*2,v*2,np.broadcast_to([0,0,1],(size,size,3)))
    sheet=Image.new('RGB',(size*2+30,size+52),'#181c21');sheet.paste(as_image(sphere),(10,32));sheet.paste(as_image(flat),(20+size,32));d=ImageDraw.Draw(sheet);d.text((10,10),'CPU shaded sphere',fill='white');d.text((20+size,10),'CPU shaded 2 x 2 repeat',fill='white');d.text((10,size+36),'Fixed lights | no displacement / IBL / engine shading',fill='#acbac6');sheet.save(out)
    return {'renderer':'CPU direct GGX + approximate ambient','seam_steps':seam_metrics(maps),'limitations':['Visual diagnostic, not engine PBR certification. No environment reflections or displacement.','Opposite edge steps are adjacent texel differences; small ratio does not prove seamlessness.']}


def comparison_preview(source,source_meta,target,target_meta,out,size=224):
    """Side-by-side fixed-light material swatches from actual source and target maps."""
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as td:
        a=Path(td)/'before.png';b=Path(td)/'after.png';first=surface_preview(source,source_meta,a,size);second=surface_preview(target,target_meta,b,size)
        with Image.open(a) as before,Image.open(b) as after:
            w,h=before.size;sheet=Image.new('RGB',(w,h*2+46),'#10151b');d=ImageDraw.Draw(sheet);d.text((10,5),f'BEFORE | {source_meta["size"][0]} x {source_meta["size"][1]}',fill='white');sheet.paste(before,(0,20));d.text((10,h+25),f'AFTER | {target_meta["size"][0]} x {target_meta["size"][1]}',fill='white');sheet.paste(after,(0,h+46));sheet.save(out)
    return {'before':first,'after':second,'limitations':['Same preview scale and lighting, no target engine or artistic approval.']}
