"""Common-scale, non-destructive image/audio comparison previews."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from .common import require


def images(before,after,out):
    with Image.open(before) as a, Image.open(after) as b:
        a.load(); b.load(); same=a.mode==b.mode and a.size==b.size
        exact=bool(np.array_equal(np.asarray(a),np.asarray(b))) if same else None
        sheet=Image.new('RGB',(800,442),'#101820');d=ImageDraw.Draw(sheet)
        for i,im in enumerate((a,b)):
            x=i*400;d.text((x+12,10),f'{"Before" if i==0 else "After"} | {im.width} x {im.height} | {im.mode}',fill='white')
            if im.mode in ('I;16','I'):q=Image.fromarray(np.uint8(np.clip(np.asarray(im,dtype=float)/65535,0,1)*255)).convert('RGBA')
            else:q=im.convert('RGBA')
            q.thumbnail((376,376),Image.Resampling.LANCZOS);bg=Image.new('RGB',(376,376),'#57616a');draw=ImageDraw.Draw(bg)
            for yy in range(0,376,16):
                for xx in range(0,376,16):
                    if (xx//16+yy//16)%2:draw.rectangle((xx,yy,xx+15,yy+15),fill='#929ba4')
            bg.paste(q,((376-q.width)//2,(376-q.height)//2),q);sheet.paste(bg,(x+12,36))
        d.text((12,423),'Native-pixel equality: '+('yes' if exact else 'no' if exact is False else 'not comparable (dimensions or mode differ)'),fill='white');sheet.save(out)
        return {'same_dimensions_and_mode':same,'pixel_exact':exact,'limitations':['Display thumbnails not calibrated PBR or native pixel inspection.']}


def audio_data(path):
    if Path(path).suffix.lower()=='.wav':
        from scipy.io import wavfile
        rate,a=wavfile.read(path);scale=2**(a.dtype.itemsize*8-1) if a.dtype.kind=='i' else 1
        a=(a.astype(float)-128)/128 if a.dtype==np.uint8 else a.astype(float)/scale
    else:
        import soundfile as sf
        a,rate=sf.read(path,dtype='float64')
    require(len(a)>0 and np.isfinite(a).all(),'Invalid samples');return rate,a[:,None] if a.ndim==1 else a


def audio(before,after,out):
    ar,a=audio_data(before);br,b=audio_data(after);duration=max(len(a)/ar,len(b)/br);require(duration>0,'Empty audio');sheet=Image.new('RGB',(900,376),'#101820');d=ImageDraw.Draw(sheet);left=60;right=874;width=right-left
    for n,(rate,x) in enumerate(((ar,a),(br,b))):
        y=n*170+12;d.text((12,y),f'{"Before" if n==0 else "After"}: {len(x)/rate:.3f}s | {rate} Hz | {x.shape[1]} channels',fill='white');end=max(1,round(width*(len(x)/rate)/duration));edges=np.linspace(0,len(x),end+1,dtype=int)
        for ch in range(x.shape[1]):
            center=y+38+110*(ch+.5)/x.shape[1];amp=50/x.shape[1];d.line((left,center,right,center),fill='#64748b')
            for i in range(end):
                v=x[edges[i]:max(edges[i]+1,edges[i+1]),ch];d.line((left+i,center-np.clip(v.max(),-1,1)*amp,left+i,center-np.clip(v.min(),-1,1)*amp),fill='#64b9d1')
    d.text((left,355),f'0 s | Common time span {duration:.3f}s | Common amplitude +/-1 FS',fill='white');sheet.save(out)
    same=ar==br and a.shape==b.shape;return {'before_decoded_frames':len(a),'after_decoded_frames':len(b),'same_sample_grid':same,'decoded_sample_exact':bool(np.array_equal(a,b)) if same else None,'unaligned_rms_error':float(np.sqrt(np.mean((a-b)**2))) if same else None,'limitations':['No automatic time alignment or listening test. Decoder for compressed input is libsndfile.']}
