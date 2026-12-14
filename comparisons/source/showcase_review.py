"""Render both flagship paths identically and publish reproducible measurements."""
from pathlib import Path
import io, json, platform, sys, tokenize
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from amt import lookdev
from amt.glb import inspect
from showcase_design import ASSETS

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/"flagship"
preview=root/"previews";preview.mkdir(parents=True,exist_ok=True)
sides=("without_amt","with_amt");metrics={s:{} for s in sides}


def font(size,bold=False):
    try:return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",size)
    except OSError:return ImageFont.load_default(size=size)


for name,title,view in ASSETS:
    paths=[root/side/f"{name}.glb" for side in sides]
    for side,path in zip(sides,paths):
        report=inspect(path);metrics[side][name]={k:report[k] for k in ("scene_triangles","triangles","vertices","bounds","nodes","warnings","bytes")}
    lo=np.min([metrics[s][name]["bounds"]["min"] for s in sides],axis=0);hi=np.max([metrics[s][name]["bounds"]["max"] for s in sides],axis=0)
    images=[lookdev.render(p,size=700,views=[view],focus=(lo+hi)/2,zoom=1.04) for p in paths]
    board=Image.new("RGB",(1460,875),"#0b1018");draw=ImageDraw.Draw(board)
    draw.text((30,22),title,font=font(34,True),fill="#f7f8fb");draw.text((30,67),"Same brief, palette, scale, camera and renderer · production GLB output",font=font(17),fill="#9fb0c2")
    for i,(side,image) in enumerate(zip(sides,images)):
        x=30+i*715;report=metrics[side][name];accent=("#bdc7d2","#63e1bd")[i]
        draw.text((x,104),("WITHOUT AMT","WITH AMT")[i],font=font(21,True),fill=accent);board.paste(image,(x,140))
        draw.text((x,842),f"{report['nodes']} parts   ·   {report['scene_triangles']:,} triangles   ·   {report['bytes']/1024:.1f} KiB",font=font(17),fill="#e3e9ef")
        image.save(preview/f"{side}_{name}.png")
    board.save(preview/f"{name}.png",optimize=True)

hero=Image.new("RGB",(1500,620),"#0b1018");draw=ImageDraw.Draw(hero)
draw.text((34,22),"ONE TOOLKIT. THREE VERY DIFFERENT ASSETS.",font=font(35,True),fill="#f7f8fb")
draw.text((34,68),"Reusable geometry, organic curves, assembly, validation and compact GLB delivery.",font=font(18),fill="#9fb0c2")
for i,(name,title,_) in enumerate(ASSETS):
    image=Image.open(preview/f"with_amt_{name}.png").resize((460,460),Image.Resampling.LANCZOS);x=30+i*490
    hero.paste(image,(x,112));draw.text((x,580),title.split(" / ",1)[1],font=font(18,True),fill="#63e1bd")
hero.save(preview/"hero.png",optimize=True)

skip={tokenize.ENCODING,tokenize.COMMENT,tokenize.NL,tokenize.NEWLINE,tokenize.INDENT,tokenize.DEDENT,tokenize.ENDMARKER}
for side in sides:
    source=(Path(__file__).parent/f"showcase_{side}.py").read_text()
    metrics[side]["source"]={"bytes_utf8":len(source.encode()),"lines":len(source.splitlines()),"python_lexical_tokens":sum(t.type not in skip for t in tokenize.generate_tokens(io.StringIO(source).readline))}
metrics["methodology"]={
    "python":platform.python_version(),
    "render":"AMT lookdev for both paths; common focus, direction and lighting; camera distance auto-fits each asset.",
    "source_count":"Task-specific Python lexical tokens excluding whitespace, comments and structural markers; shared design/review excluded. This is a source-complexity proxy, not LLM usage.",
    "usage_tokens":None,
    "runs":"One assistant authored both paths in one working session; no separate model contexts or matched independent LLM runs.",
    "baseline":"Independent NumPy/SciPy/trimesh modeler with custom rounded boxes, Y-up transforms and piecewise-linear tapered sweeps.",
    "amt":"AMT primitives, cubic curves with transported frames, mesh validation, shared geometry and compact GLB optimization."
}
(root/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
print(json.dumps(metrics,indent=2))
