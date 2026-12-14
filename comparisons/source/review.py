"""Render exported models with one camera/renderer and measure actual GLBs and source tokens."""
from pathlib import Path
import json, sys, tokenize, io, platform
from PIL import Image, ImageDraw, ImageFont
from amt import lookdev
from amt.glb import inspect

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
preview=root/'previews';preview.mkdir(exist_ok=True)
sides=['without_amt','with_amt']; metrics={s:{} for s in sides}

def font(n,bold=False):
    try:return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',n)
    except OSError:return ImageFont.load_default(size=n)

for name,title,view in [('coral','01 / Branching coral sculpture',(.8,.3,1)),('hoses','02 / Industrial hose assembly',(.35,.25,1))]:
    paths=[root/s/(name+'.glb') for s in sides]
    for s,path in zip(sides,paths):
        a=inspect(path);metrics[s][name]={k:a[k] for k in ('scene_triangles','triangles','vertices','bounds','nodes','warnings','bytes')}
    # Use a common focus point derived from the union of both models' bounds.
    import numpy as np
    lo=np.min([metrics[s][name]['bounds']['min'] for s in sides],axis=0);hi=np.max([metrics[s][name]['bounds']['max'] for s in sides],axis=0)
    
    images=[lookdev.render(p,size=620,views=[view],focus=(lo+hi)/2,zoom=1.08) for p in paths]
    board=Image.new('RGB',(1300,775),'#121922');d=ImageDraw.Draw(board)
    d.text((24,16),title,font=font(30,True),fill='#f4f6fa')
    d.text((24,57),'Same design stations, radii, materials and view direction · actual exported GLBs',font=font(16),fill='#b5c3cf')
    for i,(side,im) in enumerate(zip(sides,images)):
        x=24+i*632; a=metrics[side][name];d.text((x,88),('WITHOUT AMT','WITH AMT')[i],font=font(19,True),fill=('#c4cbd3','#72ddc4')[i]);board.paste(im,(x,119))
        d.text((x,747),f"{a['scene_triangles']:,} triangles   |   {a['bytes']/1024:.1f} KiB",font=font(17),fill='#e2e8ee')
        im.save(preview/(side+'_'+name+'.png'))
    board.save(preview/(name+'.png'))

skip={tokenize.ENCODING,tokenize.COMMENT,tokenize.NL,tokenize.NEWLINE,tokenize.INDENT,tokenize.DEDENT,tokenize.ENDMARKER}
for side in sides:
    source=(Path(__file__).parent/(side+'.py')).read_text(); metrics[side]['source']={'bytes_utf8':len(source.encode()),'python_lexical_tokens':sum(t.type not in skip for t in tokenize.generate_tokens(io.StringIO(source).readline))}
metrics['methodology']={'python':platform.python_version(),'source_count':'Python lexical tokens excluding whitespace, comments and structural markers; shared design/review excluded. Not LLM usage.','usage_tokens':None,'runs':'One assistant authored both paths; no independent model sessions or matched optimization budget.','render':'AMT lookdev for both; fixed direction, common focus and lighting; camera distance auto-fits each model.','baseline':'Independent NumPy/SciPy/trimesh, piecewise-linear centerline with smooth vertex normals and interpolated taper, 32 sides and 5 samples per span.','amt':'Cubic path, transported frame, taper, asset-specific radial and longitudinal sampling, compact GLB. No texture UVs shipped in either path.'}
(root/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
