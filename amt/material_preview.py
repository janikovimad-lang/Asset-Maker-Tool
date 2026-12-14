"""Explicit optional visual material review using Cycles."""
import json, tempfile
from pathlib import Path
from .common import json_read, require, integer, number, safe_relative
from .blender_backend import executable, run
from .publication import fresh_preview, publish_file


def render_material(source,target,blender=None,resolution=384,samples=16,*,shape='sphere',repeats=1,light_angle=0):
    source=Path(source).resolve();target=fresh_preview(target);m=json_read(source/'asset.json');require(m['type']=='material','Material directory required');require(target.suffix.lower()=='.png' and not target.exists(),'Choose a fresh PNG output');require(not target.is_relative_to(source),'Preview must be outside asset directory')
    maps={k:str(safe_relative(source,v)) for k,v in m['maps'].items() if k in ('basecolor','orm','normal','emission')};require('basecolor' in maps and 'orm' in maps,'Missing PBR maps')
    require(shape in ('sphere','plane'),'Preview shape must be sphere or plane')
    data={'maps':maps,'resolution':integer(resolution,'resolution',128,2048),
          'samples':integer(samples,'samples',1,128),'shape':shape,
          'repeats':integer(repeats,'repeats',1,8),'light_angle':number(light_angle,'light_angle',-360,360),
          'alpha_mode':m['alpha_mode'],'alpha_cutoff':m.get('alpha_cutoff',.5)}
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.amt-material-preview-',dir=target.parent) as td:
        staged=Path(td)/'preview.png'
        log=run([executable(blender),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',Path(__file__).with_name('material_blender_bridge.py'),'--','swatch',staged,json.dumps(data)],timeout=240)
        require(staged.is_file(),'Blender did not produce render')
        from PIL import Image
        with Image.open(staged) as im: im.verify()
        publish_file(staged,target)
    return {'path':str(target),'renderer':'Cycles CPU material '+shape,'repeats':data['repeats'],'light_angle_deg':data['light_angle'],'denoising_fallback':'AMT_DENOISE_FALLBACK' in log,'limitations':'Normal, roughness, metallic, emission and alpha coverage evaluated. AO and displacement omitted.'}
