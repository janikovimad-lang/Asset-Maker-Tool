"""Exercise the exact catalog example requests with synthetic local inputs.

Run from the AMT root: python -m examples.validate_catalog NEW_DIRECTORY
No downloads; no writes to the source tree. Technical smoke test, not art QA.
"""
from pathlib import Path
import argparse, json, shutil
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw
from amt.catalog import catalog
from amt.common import json_write, require
from amt.delivery import deliver
from amt.project import build
from amt.registry import available
from amt.geometry import box
from examples import audio_fixture, material_fixture, vfx_fixture, animation_fixture, character_fixture

ROOT=Path(__file__).resolve().parents[1]

def validate(out):
    out=Path(out).resolve();require(not out.exists(),'Use a new validation directory');out.mkdir(parents=True)
    exdir=out/'examples';shutil.copytree(ROOT/'examples',exdir,ignore=shutil.ignore_patterns('__pycache__'))
    inputs=out/'inputs';inputs.mkdir()
    material_fixture.make(exdir);vfx_fixture.make(exdir);audio_fixture.make(exdir)
    animation_fixture.create(exdir/'hose.glb');character_fixture.create(exdir/'character_fixture.glb');character_fixture.accessory(exdir/'accessory_fixture.glb')
    # Authored fixture data for the source-template examples, not real scan/recording.
    shutil.copyfile(exdir/'synthetic_source.png',inputs/'basecolor.png');shutil.copyfile(exdir/'synthetic_source.png',inputs/'color.png');shutil.copyfile(exdir/'synthetic_height.png',inputs/'height.png');shutil.copyfile(exdir/'fixture.wav',inputs/'impact.wav');shutil.copyfile(exdir/'fixture.wav',inputs/'ambience.wav')
    Image.new('RGB',(64,64),(128,128,255)).save(inputs/'normal.png')
    for name,color in [('sprite',(240,180,30,255)),('a',(40,180,230,255)),('b',(220,60,150,255))]:
        im=Image.new('RGBA',(64,64));ImageDraw.Draw(im).ellipse((8,8,56,56),fill=color);im.save(inputs/(name+'.png'))
    mesh=box([.4,.5,.3],0);json_write(inputs/'mesh.json',{'positions':mesh.positions.tolist(),'triangles':mesh.triangles.tolist(),'uv':mesh.uv.tolist(),'normals':mesh.normals.tolist()})
    # Use genuine AMT exported static and animated sources.
    build(exdir/'animation.json',out/'fixture_models',selected_ids=['animated'])
    shutil.copyfile(out/'fixture_models/assets/robot/model.glb',inputs/'model.glb')
    for name in ('character.glb','animated.glb'):shutil.copyfile(out/'fixture_models/assets/animated/model.glb',inputs/name)
    if available('cadquery'):
        import cadquery as cq
        cq.exporters.export(cq.Workplane('XY').box(100,50,25),str(inputs/'part.step'))
    if available('blender_executable'):
        from amt.blender_backend import executable, run
        run([executable(),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',exdir/'bake_source.py','--',exdir])
        run([executable(),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',exdir/'ao_source.py','--',inputs/'low.glb'])
        # Save a synthetic factory-startup Blender scene without relying on user defaults.
        fixture_script=out/'save_fixture.py';fixture_script.write_text('import bpy,sys\nbpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--")+1])\n')
        run([executable(),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',fixture_script,'--',inputs/'character.blend'])
        build(exdir/'modeling.json',exdir/'modeling-out',selected_ids=['rock'])
    groups=defaultdict(list);results={};templates=[]
    for n,r in catalog().items():
        unavailable=[x for x in r['optional_backends'] if not available(x)]
        if unavailable:results[n]={'status':'skipped','missing_backends':unavailable};continue
        ex=r['example']
        if ex['source']:groups[Path(ex['source']).name].append((n,ex['target']))
        else:
            a=dict(ex['manifest']['assets'][0]);a['id']=n.replace('.','_');a['params']={**a['params'],'license':'AMT original synthetic validation fixture'};templates.append(a)
    if templates:
        p=out/'templates.json';json_write(p,{'schema':1,'assets':templates});groups[str(p)]=[(a['kind'],a['id']) for a in templates]
    for i,(name,items) in enumerate(groups.items()):
        path=Path(name) if Path(name).is_absolute() else exdir/name
        try:
            target=out/f'group_{i:02}';report=deliver(path,target,[id for _,id in items]);qa=json.loads((target/'audit.json').read_text());byid={a['id']:a for a in qa['assets']}
            for n,id in items:results[n]={'status':'built','asset':id,'technical_status':byid[id]['status'],'warnings':byid[id]['warnings'],'group':target.name}
        except Exception as e:
            for n,id in items:results[n]={'status':'failed','asset':id,'error':str(e),'group':name}
    summary={s:sum(r['status']==s for r in results.values()) for s in ('built','skipped','failed')};result={'summary':summary,'recipes':results,'limitations':['Example smoke tests on synthetic or procedural inputs; no artistic, listening or target-engine approval. Each group is built once, including all selected transitive dependencies.']};json_write(out/'catalog_validation.json',result);print(json.dumps(summary));return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory');a=p.parse_args();r=validate(a.directory);raise SystemExit(1 if r['summary']['failed'] else 0)
