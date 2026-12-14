"""Render a level-matched sound comparison and actual exported liquid previews."""
import bisect
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageSequence
from scipy.io import wavfile

from amt.common import json_read,require
from amt.audio_dsp import read_source
from amt.audio_review import inspect_audio
from amt.fluid_review import render_preview

W,H,FPS,RATE=940,620,20,48000


def _font(size,bold=False):
    try:
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
    except OSError:
        return ImageFont.load_default(size=size)


def _track(build,asset,temp):
    base=build/'assets'/asset
    meta=json_read(base/'asset.json')
    target=temp/(asset+'.gif')
    render_preview(base,meta,target)
    with Image.open(target) as im:
        frames=[];times=[];elapsed=0.
        for frame in ImageSequence.Iterator(im):
            frames.append(frame.convert('RGB'))
            elapsed+=frame.info.get('duration',50)/1000
            times.append(elapsed)
    return frames,times,meta['loop']


def _frame(track,t):
    frames,times,loop=track
    phase=t%times[-1] if loop else min(t,times[-1])
    return frames[min(bisect.bisect_right(times,phase),len(frames)-1)]


def _shot(title,subtitle):
    im=Image.new('RGB',(W,H),'#131c27')
    d=ImageDraw.Draw(im)
    d.text((25,18),title,font=_font(34,True),fill='#f0f3f6')
    d.text((26,67),subtitle,font=_font(16),fill='#b5c5d3')
    return im,d


def _audio_card(labels,stats,t):
    im,d=_shot('AMT / Contact sound','Matched to −27 LUFS · excerpts played at the same gain')
    for i,((_,start,caption),info) in enumerate(zip(labels,stats)):
        y=114+i*112
        active=start<=t<start+info['duration_s']*(2 if i==3 else 1)
        d.rounded_rectangle((24,y,916,y+89),radius=10,fill='#254555' if active else '#1c2735')
        d.text((42,y+13),caption,font=_font(24,True),fill='#ebf5f9')
        d.text((42,y+51),f"{info['loudness']['integrated_lufs']:.1f} LUFS   ·   centroid {info['spectral_centroid_hz']:.0f} Hz",font=_font(17),fill='#b7d1dc')
    return im


def _liquid_card(tracks,t):
    im,d=_shot('AMT / Fluids','Decoded maps on exported geometry · diagnostic lighting')
    for i,(track,title,sub) in enumerate(zip(tracks,['Lobed stream','Finite pool'],
                        ['Looping surface, intermittent alpha and droplet phase','Depth-based outline, final frame held'])):
        x=24+i*458
        im.paste(_frame(track,t),(x,123))
        d.text((x+4,464),title,font=_font(23,True),fill='#edf5fa')
        d.text((x+4,505),sub,font=_font(14),fill='#aebdcc')
    return im


def render(build,target):
    ffmpeg=shutil.which('ffmpeg')
    require(ffmpeg,'FFmpeg is required for this optional review video')
    require(not target.exists(),'Choose a fresh MP4 path')
    examples=[('metal_contact',.45,'Metal contact and rebounds'),
              ('soft_contact',2.0,'Soft contact'),
              ('rough_slide',3.55,'Impact transitioning to friction'),
              ('contact_loop',5.0,'Two passes of the friction loop')]
    duration=13.0
    mix=np.zeros((round(RATE*duration),2))
    stats=[]
    for i,(id,t,_) in enumerate(examples):
        wav=build/'assets'/id/'take_01.wav'
        x=read_source(wav)
        if x.ndim==1:x=np.column_stack((x,x))/np.sqrt(2)
        if i==3:x=np.concatenate([x,x])
        start=round(t*RATE)
        mix[start:start+len(x)]=x
        stats.append(inspect_audio(wav,loop=i==3))
    with tempfile.TemporaryDirectory() as td:
        temp=Path(td)
        wavfile.write(temp/'comparison.wav',RATE,np.round(np.clip(mix,-1,1)*32767).astype('<i2'))
        tracks=[_track(build,id,temp) for id in ('organic_jet','basin_cache')]
        with subprocess.Popen([ffmpeg,'-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24',
                '-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0','-i',str(temp/'comparison.wav'),
                '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k',
                '-movflags','+faststart',str(target)],stdin=subprocess.PIPE) as pipe:
            for i in range(round(duration*FPS)):
                t=i/FPS
                im=_audio_card(examples,stats,t) if t<8.05 else _liquid_card(tracks,t-8.05)
                pipe.stdin.write(im.tobytes())
            pipe.stdin.close()
            require(pipe.wait()==0,'FFmpeg review encoding failed')


if __name__=='__main__':
    build,target=map(Path,sys.argv[1:])
    render(build,target)
