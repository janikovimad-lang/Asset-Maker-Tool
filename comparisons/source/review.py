"""Shared review stage. AMT's renderer is used equally, never to generate baseline assets."""
from pathlib import Path
import sys,json,hashlib,platform
import numpy as np
from scipy.io import wavfile
from PIL import Image, ImageDraw, ImageFont
from amt import lookdev, material_diagnostics
from amt.glb import inspect
from design import AUDIO_CASES

ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
P=ROOT/'previews'; P.mkdir(exist_ok=True)
SIDES=['without_amt','with_amt']; TITLES=['WITHOUT AMT','WITH AMT']
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):
    try: return ImageFont.truetype(BOLD if b else FONT,n)
    except OSError: return ImageFont.load_default(size=n)
def pair(name,title,subtitle,files,footers):
    ims=[Image.open(f).convert('RGB') for f in files]; w,h=ims[0].size
    pad=24; gap=18; width=w*2+pad*2+gap; height=h+160
    page=Image.new('RGB',(width,height),'#111820'); d=ImageDraw.Draw(page)
    d.text((pad,15),title,font=font(29,True),fill='#f0f3f5');d.text((pad,53),subtitle,font=font(15),fill='#a8b8c5')
    for i,im in enumerate(ims):
        x=pad+i*(w+gap);d.text((x,85),TITLES[i],font=font(17,True),fill='#c7d1db' if i==0 else '#67dfc4');page.paste(im,(x,112));d.text((x,118+h),footers[i],font=font(14),fill='#b0bec8')
    page.save(P/(name+'.png'))
    return page

def load_json(p): return json.loads(p.read_text())
def db(v): return float(20*np.log10(max(v,1e-12)))
metrics={}
for side in SIDES:
    out=ROOT/side; metrics[side]={}
    for name in ['valve','fracture']:
        f=out/(name+'.glb'); m=inspect(f); metrics[side][name]={'triangles':m['scene_triangles'],'vertices':m['vertices'],'bytes':f.stat().st_size,'bounds_m':m['bounds']['size'],'warnings':m['warnings']}
        lookdev.render(f,P/(side+'_'+name+'.png'),size=640,views=[(0.8,.60,1)] if name=='valve' else [(0.8,.6,1)],zoom=1.19 if name=='valve' else 1.04)
    material_diagnostics.surface_preview(out/'material',load_json(out/'material/asset.json'),P/(side+'_material.png'),size=300)
    metrics[side]['fracture'].update(fragments=len(load_json(out/'fracture.json')),volume_m3=sum(x['volume_m3'] for x in load_json(out/'fracture.json')))
    metrics[side]['material']={'resolution':[512,512],'tile_m':.4,'maps':['basecolor','orm','normal','height'],'total_map_bytes':sum(f.stat().st_size for f in (out/'material').glob('*.png'))}
    metrics[side]['audio']={}
    for name,_,_ in AUDIO_CASES:
        f=out/'audio'/(name+'.npy'); x=np.load(f); assert x.shape==(57600,) and np.isfinite(x).all()
        # Equal sample peak, no limiting or EQ; subjective loudness can still differ.
        gain=10**(-2/20)/max(np.max(abs(x)),1e-12); x=x*gain
        wavfile.write(out/'audio'/(name+'.wav'),48000,np.rint(x*32767).astype('<i2'))
        metrics[side]['audio'][name]={'duration_s':1.2,'sample_rate':48000,'channels':1,'peak_dbfs':db(np.max(abs(x))),'rms_dbfs':db(np.sqrt(np.mean(x*x))),'normalization_gain_db':db(gain)}
for k,title,subtitle in [('valve','01 / Industrial valve','Same dimensions, component layout, palette and camera.'),('fracture','02 / Voronoi fracture','Same 1 m cube, nine sites and fragment separation.')]:
    labels=[f"{metrics[s][k]['triangles']:,} triangles  |  {metrics[s][k]['bytes']/1024:.1f} KiB" for s in SIDES]
    pair(k,title,subtitle,[P/(s+'_'+k+'.png') for s in SIDES],labels)
pair('material','03 / Weathered enamel','512 × 512 PBR maps  |  0.4 m repeat  |  same authored channel targets',[P/(s+'_material.png') for s in SIDES],['NumPy / SciPy / Pillow','AMT patina / Surface.publish'])
# Audio plot: genuine waveform samples and spectrograms, identical display scales.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
fig,ax=plt.subplots(3,2,figsize=(13.2,8.0),facecolor='#111820',layout='constrained')
for i,(name,_,_) in enumerate(AUDIO_CASES):
    for j,s in enumerate(SIDES):
        a=ax[i,j]; sr,y=wavfile.read(ROOT/s/'audio'/(name+'.wav')); y=y.astype(float)/32767
        f,t,z=stft(y,sr,nperseg=256,noverlap=224); keep=f<=14000
        a.pcolormesh(t,f[keep]/1000,20*np.log10(np.maximum(abs(z[keep]),1e-8)),vmin=-85,vmax=-18,cmap='magma',shading='auto');a.set_xlim(0,1.2);a.set_ylim(0,14);a.set_title(name.replace('_',' ').title()+'  |  '+TITLES[j],color='white',fontsize=11);a.tick_params(colors='#b0bec8');a.set_ylabel('kHz',color='#b0bec8');a.set_xlabel('seconds',color='#b0bec8');a.set_facecolor('#111820')
fig.suptitle('04 / Material impact audio • shared spectral display scale',color='white',fontsize=17);fig.savefig(P/'audio.png',dpi=115,facecolor=fig.get_facecolor());plt.close(fig)
# Sequential A/B WAV: 1.2s baseline, 0.35s silence, 1.2s AMT, 0.6s silence per case.
seq=[]
for name,_,_ in AUDIO_CASES:
    for j,s in enumerate(SIDES):
        _,x=wavfile.read(ROOT/s/'audio'/(name+'.wav'));seq += [x,np.zeros(int(48000*(.35 if j==0 else .6)),dtype=np.int16)]
wavfile.write(P/'audio_ab.wav',48000,np.concatenate(seq))
import scipy, PIL, trimesh
src=Path(__file__).resolve().parent
metrics['methodology']={'baseline_authoring_lines':len((src/'without_amt.py').read_text().splitlines()),'amt_authoring_lines':len((src/'with_amt.py').read_text().splitlines()),'shared_design_lines':len((src/'design.py').read_text().splitlines()),'line_count_method':'Physical lines including comments, blank lines, imports and entry point; shared design/review excluded. Not token count.','python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'pillow':PIL.__version__,'trimesh':trimesh.__version__,'matplotlib':matplotlib.__version__,'amt':'1.0.0','runs':'One authoring implementation per condition, not independent LLM runs.'}
(ROOT/'metrics.json').write_text(json.dumps(metrics,indent=2)); print(json.dumps(metrics,indent=2))
