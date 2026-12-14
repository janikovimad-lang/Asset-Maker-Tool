"""Generate the review MP4 from the saved example atlas passes."""
from pathlib import Path
import math
import shutil
import subprocess
import sys

from PIL import Image,ImageDraw,ImageFont

from amt.common import json_read,require
from amt.vfx_preview import _background,_frames

W,H,FPS=1040,940,24


def _font(size,bold=False):
    try:
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
    except OSError:
        return ImageFont.load_default(size=size)


def _track(build,name,channel='beauty',bg='dark'):
    base=build/'assets'/name
    m=json_read(base/'asset.json')
    return _frames(base,m,bg,channel=channel),m['fps'],m['atlas_contract']['timeline']['mode'],bg


def _at(track,t):
    images,fps,mode,bg=track
    i=math.floor(t*fps)
    if i<0 or (i>=len(images) and mode=='one_shot'):
        return _background(images[0].size,bg)
    return images[i%len(images) if mode=='periodic' else min(i,len(images)-1)]


def _canvas(title,subtitle):
    im=Image.new('RGB',(W,H),'#131b26')
    d=ImageDraw.Draw(im)
    d.text((25,18),title,font=_font(34,True),fill='#f0f3f6')
    d.text((26,67),subtitle,font=_font(17),fill='#b5c5d3')
    return im,d


def _panels(entries,t,title,subtitle):
    im,d=_canvas(title,subtitle)
    for i,(track,label,caption,offset) in enumerate(entries):
        x=24+i%2*506
        y=105+i//2*411
        now=_at(track,t-offset).resize((352,352),Image.Resampling.LANCZOS)
        d.rounded_rectangle((x,y,x+486,y+395),radius=12,fill='#1a2531')
        im.paste(now,(x+67,y+6))
        d.text((x+12,y+362),label,font=_font(18,True),fill='#f0f3f6')
        d.text((x+12,y+382),caption,font=_font(12),fill='#acbccd')
    return im


def _variants(build):
    base=build/'assets/matter_chips'
    meta=json_read(base/'asset.json')
    im,d=_canvas('Solid particles','Eight sprite atlas variants · each frame has its own silhouette')
    with Image.open(base/meta['file']) as image:
        for i,r in enumerate(meta['sprites']):
            x,y,w,h=r['xywh']
            tile=image.crop((x,y,x+w,y+h)).convert('RGBA')
            bg=_background((w,h),'checker')
            bg.paste(tile,(0,0),tile)
            a=31+i%4*248
            b=170+i//4*330
            im.paste(bg.resize((220,220),Image.Resampling.LANCZOS),(a,b))
            d.text((a,b+233),'Variant '+str(i+1),font=_font(16,True),fill='#f0f3f6')
    return im


def _render(build,target):
    ffmpeg=shutil.which('ffmpeg')
    require(ffmpeg,'FFmpeg is required for this review video')
    require(not target.exists(),'Choose a fresh MP4 path')
    entrances=[
        (_track(build,'veil_loop',bg='checker'),'Ethereal strands','Looping motion and translucent edges',0),
        (_track(build,'lumen_burst'),'Light pulse','Single flash · white core and soft halo',.13),
        (_track(build,'mist_cache',bg='light'),'Mist','Finite cache · last frame held',0),
        (_track(build,'charged_volume'),'Dense volume','Internal glow and separate strands · one-shot',.31)]
    layers=[
        (_track(build,'veil_loop'),'Composite','Standard alpha blending',0),
        (_track(build,'veil_loop','alpha'),'Alpha','Decoded grayscale coverage',0),
        (_track(build,'veil_loop','emission'),'Emission only','Separate RGB map without alpha',0),
        (_track(build,'veil_compact'),'Reduced atlas','Same timeline · 112 px frames',0)]
    with subprocess.Popen([ffmpeg,'-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24',
            '-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0','-an','-c:v','libx264',
            '-preset','medium','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],
            stdin=subprocess.PIPE) as pipe:
        variants=_variants(build)
        for i in range(10*FPS):
            t=i/FPS
            if t<5:
                shot=_panels(entrances,t%2.5,'AMT / VFX appearance',
                             'Four distinct effects. Each one-shot plays twice in this demo.')
            elif t<8.25:
                shot=_panels(layers,t-5,'Layers of the same atlas',
                             'Decoded PNG frames · no warping, tint or Lab shader')
            else:
                shot=variants
            pipe.stdin.write(shot.tobytes())
        pipe.stdin.close()
        require(pipe.wait()==0,'FFmpeg could not encode the video')


if __name__=='__main__':
    build,target=map(Path,sys.argv[1:])
    _render(build,target)
