"""Optional Cycles AO baking for static UV mapped assets."""
import json
from pathlib import Path
from PIL import Image
from .common import Recipe, fields, integer, number, require, sha
from .modeling_backend import source
from .blender_backend import executable, run


def bake_ao(ctx,p):
    fields(p,('source','license','size','margin','samples'),('source','license'))
    path,_=source(ctx,p);require(isinstance(p['license'],str) and p['license'].strip(),'Source license required')
    n=integer(p.get('size',512),'size',64,2048);require(n&(n-1)==0,'Texture size must be power of two')
    data={'source':str(path),'size':n,'margin':integer(p.get('margin',8),'margin',1,32),'samples':integer(p.get('samples',16),'samples',1,128)}
    script=Path(__file__).with_name('material_blender_bridge.py')
    dest=ctx.output/'ao.png'
    run([executable(),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',script,'--','ao',dest,json.dumps(data)],timeout=240)
    with Image.open(dest) as im:
        require(im.size==(n,n),'Unexpected AO dimensions'); im.convert('L').save(ctx.output/'ao_gray.png')
    dest.unlink(); (ctx.output/'ao_gray.png').rename(dest)
    return {'type':'texture','file':'ao.png','size':[n,n],'semantic':'ambient_occlusion','color_space':'linear data','provenance':{'source':p['source'],'sha256':sha(path),'license':p['license']},'parameters':{k:v for k,v in data.items() if k!='source'},'limitations':['Exactly one static mesh with unique UVs in 0..1. No automatic UV overlap or ray coverage certification. Uncovered UV texels are not valid surface data.']}


RECIPES=[Recipe('texture.bake_ao','Bake static ambient occlusion to a grayscale map using Blender Cycles.',{'source':'local static GLB (one mesh with unique UVs)','license':'required','size':'power of two 64..2048','margin':'1..32 pixels','samples':'1..128'},bake_ao,('blender_executable',))]
