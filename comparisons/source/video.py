"""Build the shareable video from real preview images and mastered WAVs (requires FFmpeg)."""
from pathlib import Path
import sys, tempfile, subprocess
from PIL import Image,ImageDraw,ImageFont
from scipy.io import wavfile
import numpy as np
from design import AUDIO_CASES
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
P=ROOT/'previews'
def font(n):
    try: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
    except OSError: return ImageFont.load_default(size=n)
with tempfile.TemporaryDirectory() as t:
    tmp=Path(t); frames=[]; audio=[]
    def frame(path,duration,caption=None,samples=None):
        im=Image.open(path).convert('RGB'); im.thumbnail((1240,625 if caption else 680),Image.Resampling.LANCZOS)
        canvas=Image.new('RGB',(1280,720),'#111820'); canvas.paste(im,((1280-im.width)//2,(660-im.height)//2 if caption else (720-im.height)//2))
        if caption: ImageDraw.Draw(canvas).text((640,677),caption,font=font(22),anchor='mm',fill='#67dfc4' if 'WITH AMT' in caption else '#e4ebf0')
        f=tmp/f'{len(frames):02}.png';canvas.save(f);frames.append((f,duration)); n=round(duration*48000); a=np.zeros(n,dtype=np.int16)
        if samples is not None: a[:len(samples)]=samples
        audio.append(a)
    for key in ['valve','fracture','material']: frame(P/(key+'.png'),4.)
    for name,_,_ in AUDIO_CASES:
        for side,label in [('without_amt','WITHOUT AMT'),('with_amt','WITH AMT')]:
            _,samples=wavfile.read(ROOT/side/'audio'/(name+'.wav'));frame(P/'audio.png',1.8,f'{name.replace("_"," ").upper()}   /   {label}',samples)
    wavfile.write(tmp/'track.wav',48000,np.concatenate(audio))
    manifest=tmp/'frames.txt';manifest.write_text(''.join(f"file '{p.as_posix()}'\nduration {d}\n" for p,d in frames)+f"file '{frames[-1][0].as_posix()}'\n")
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(manifest),'-i',str(tmp/'track.wav'),'-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-r','25','-c:a','aac','-b:a','160k','-movflags','+faststart','-t',str(len(np.concatenate(audio))/48000),str(P/'demo.mp4')],check=True)
