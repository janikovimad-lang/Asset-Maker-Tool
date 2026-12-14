"""External frame preparation using alpha-aware linear-light resampling."""
import numpy as np
from PIL import Image
from .common import Recipe,fields,integer,number,require,sha
from .volume_render import srgb_to_linear,linear_to_srgb,dilate_rgb
from .vfx_artwork import export,check

def prepare(ctx,p):
    fields(p,('sources','license','size','columns','padding','fps','loop','bleed'),('sources','license'));paths=p['sources'];require(isinstance(paths,list) and 2<=len(paths)<=64,'2..64 source frames required');require(isinstance(p['license'],str) and p['license'].strip(),'Source license required')
    n=integer(p.get('size',256),'size',32,512);c=integer(p.get('columns',6),'columns',1,32);pad=integer(p.get('padding',4),'padding',1,16);fps=number(p.get('fps',24),'fps',1,120);bleed=integer(p.get('bleed',8),'bleed',0,32);loop=p.get('loop',False);require(type(loop)==bool,'loop must be boolean');check(n,len(paths),c,pad)
    frames=[];provenance=[];dims=None;previous=None;diffs=[];first=None
    for s in paths:
        f=ctx.input(s);provenance.append({'file':s,'sha256':sha(f)})
        with Image.open(f) as im:
            require(im.width*im.height<=16_777_216,'Source exceeds pixel budget');require('A' in im.getbands() or 'transparency' in im.info,'Source must contain alpha')
            if dims is None:dims=im.size
            require(im.size==dims,'All source dimensions must match to preserve alignment');a=np.asarray(im.convert('RGBA'),dtype=np.float32)/255
        w,h=dims;factor=n/max(w,h);tw,th=max(1,round(w*factor)),max(1,round(h*factor));src=a[...,3];prem=srgb_to_linear(a[...,:3])*src[...,None]
        def res(v):return np.asarray(Image.fromarray(v.astype(np.float32)).resize((tw,th),Image.Resampling.LANCZOS),dtype=np.float32)
        alpha=np.clip(res(src),0,1);rgb=np.stack([res(prem[...,i]) for i in range(3)],-1);rgb=np.divide(rgb,alpha[...,None],out=np.zeros_like(rgb),where=alpha[...,None]>1e-6);rgb=dilate_rgb(linear_to_srgb(rgb),alpha,bleed)
        im=Image.fromarray(np.uint8(np.clip(np.dstack((rgb,alpha)),0,1)*255+.5),'RGBA');out=Image.new('RGBA',(n,n));out.paste(im,((n-tw)//2,(n-th)//2));frames.append(out)
        arr=np.asarray(out,dtype=np.float32)/255;curr=np.dstack((srgb_to_linear(arr[...,:3])*arr[...,3:],arr[...,3]));first=curr.copy() if first is None else first
        if previous is not None:diffs.append(float(np.mean(abs(curr-previous))))
        previous=curr
    return export(ctx,frames,c,pad,fps,loop,{'source_size':list(dims),'frame_delta':{'mean_adjacent':float(np.mean(diffs)),'last_to_first':float(np.mean(abs(previous-first))),'interpretation':'numeric diagnostic, not proof of seamless looping'},'provenance':{'method':'alpha-aware resample in linear light; preserved source aspect and alignment','license':p['license'],'sources':provenance}})
RECIPES=[Recipe('vfx.prepare','Prepare external RGBA frames with linear-light alpha-aware resampling and loop diagnostics.',{'sources':'2..64 local RGBA images','license':'required','size':'32..512','columns':'1..32','padding':'1..16','fps':'1..120','loop':'boolean','bleed':'0..32'},prepare)]
