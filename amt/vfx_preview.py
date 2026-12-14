"""Decode atlas samples for animated review, separate from publishable assets."""
from contextlib import ExitStack
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image,ImageDraw

from .common import require,json_read,safe_relative,number,integer
from .publication import fresh_preview,publish_file
from .volume_render import linear_to_srgb,srgb_to_linear


def _background(size,mode):
    bg=Image.new('RGB',size,(22,26,32) if mode=='dark' else (224,226,228))
    if mode=='checker':
        d=ImageDraw.Draw(bg)
        for y in range(0,size[1],16):
            for x in range(0,size[0],16):
                d.rectangle((x,y,x+15,y+15),fill=(83,88,94) if (x//16+y//16)%2 else (147,152,158))
    return bg


def _frames(base,meta,background='dark',view=None,channel='beauty'):
    require(background in ('dark','light','checker'),'Invalid background')
    require(channel in ('beauty','alpha','emission','surface','split'),'Invalid preview channel')
    views=meta.get('views',{})
    selection=views.get(view or 'front',{})
    roles=meta.get('atlas_contract',{}).get('roles',{})
    require(view is None or 'file' in selection,'Unknown view')
    require(channel not in ('surface','split') or view in (None,'front'),'Split roles use the front view')
    primary=meta['file'] if view is None else selection['file']
    light=selection.get('emission')
    if view is None and not light and 'emission' in roles:
        light=roles['emission']['file']
    base_pass=roles.get('surface',{}).get('file')
    require(channel not in ('emission','split') or light,'No isolated emission for selected view')
    require(channel not in ('surface','split') or base_pass,'No separate surface pass')
    result=[]
    with ExitStack() as stack:
        def opened(file):
            return stack.enter_context(Image.open(safe_relative(base,file)))
        image=opened(base_pass if channel in ('surface','split') else light if channel=='emission' else primary)
        emission=opened(light) if channel=='split' else None
        if emission is not None:
            require(emission.size==image.size,'Unequal split pass dimensions')
        frames=meta['frames']
        require(isinstance(frames,list) and 2<=len(frames)<=128,'Invalid frames')
        for r in frames:
            x,y,w,h=[integer(v,'rect',0,8192) for v in r['xywh']]
            require(w>0 and h>0 and x+w<=image.width and y+h<=image.height,'Invalid frame rectangle')
            bounds=(x,y,x+w,y+h)
            if channel in ('alpha','emission'):
                crop=image.crop(bounds)
                result.append((crop.convert('RGBA').getchannel('A') if channel=='alpha' else crop).convert('RGB'))
                continue
            rgba=np.asarray(image.crop(bounds).convert('RGBA'),dtype=np.float32)/255
            alpha=rgba[...,3:]
            rgb=srgb_to_linear(rgba[...,:3])
            bg=srgb_to_linear(np.asarray(_background((w,h),background),dtype=np.float32)/255)
            composite=rgb*alpha+bg*(1-alpha)
            if emission is not None:
                e=srgb_to_linear(np.asarray(emission.crop(bounds).convert('RGB'),dtype=np.float32)/255)
                composite=composite+e
            result.append(Image.fromarray(np.uint8(linear_to_srgb(np.clip(composite,0,1))*255+.5)))
    return result


def preview(directory,out,background='dark',view=None,*,channel='beauty'):
    base=Path(directory).resolve()
    out=fresh_preview(out)
    require(out.suffix.lower()=='.gif' and not out.exists() and not out.is_relative_to(base),'Choose fresh GIF path outside asset folder')
    m=json_read(base/'asset.json')
    require(m['type']=='flipbook','Expected flipbook asset')
    fps=number(m['fps'],'fps',1,120)
    images=_frames(base,m,background,view,channel)
    for im in images:im.thumbnail((384,384),Image.Resampling.LANCZOS)
    mode=m.get('atlas_contract',{}).get('timeline',{}).get('mode','periodic' if m.get('loop') else 'one_shot')
    # Distribute centisecond rounding rather than accumulating it on every frame.
    duration=[10*max(1,round((i+1)*100/fps)-round(i*100/fps)) for i in range(len(images))]
    source_frames=len(images)
    if mode=='finite_hold':
        duration[-1]+=800
    elif mode=='one_shot':
        size=images[-1].size
        images.append(Image.new('RGB',size) if channel in ('alpha','emission') else _background(size,background))
        duration.append(360)
    out.parent.mkdir(parents=True,exist_ok=True)
    kwargs={'loop':0} if mode=='periodic' else {}
    with tempfile.TemporaryDirectory(prefix='.amt-vfx-preview-',dir=out.parent) as td:
        staged=Path(td)/'preview.gif'
        images[0].save(staged,save_all=True,append_images=images[1:],duration=duration,disposal=2,**kwargs)
        publish_file(staged,out)
    return {'file':str(out),'source_frames':source_frames,'background':background,'channel':channel,
            'playback':mode,'note':'Palette-limited GIF review. Finite hold adds 0.8 s. One-shot previews show the cleared background after playback.'}
