"""Optional Blender modeling recipes; exchange only standard static files."""
import json
from pathlib import Path
from .common import Recipe, fields, require, vec, number, integer, sha
from .blender_backend import executable, run
from .glb import inspect, read


def _call(action, data, dest):
    script=Path(__file__).with_name('modeling_bridge.py')
    run([executable(),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',script,'--',action,dest,json.dumps(data)],timeout=240)


def primitive(p):
    fields(p,('shape','size','radius','height','position','rotation','segments'),('shape',))
    shape=p['shape']; require(shape in ('box','cylinder','sphere'),'Unsupported CSG primitive')
    out={'shape':shape,'position':vec(p.get('position',[0,0,0]),3,'position'),'rotation':vec(p.get('rotation',[0,0,0]),3,'rotation')}
    if shape=='box':out['size']=vec(p['size'],3,'size',.001,100)
    else:
        out['radius']=number(p['radius'],'radius',.001,100);out['segments']=integer(p.get('segments',48),'segments',12,128)
        if shape=='cylinder':out['height']=number(p['height'],'height',.001,100)
    return out


def boolean(ctx,p):
    fields(p,('base','operations','bevel','bevel_segments','color','metallic','roughness','origin'),('base','operations'))
    ops=p['operations'];require(isinstance(ops,list) and 1<=len(ops)<=32,'1..32 CSG operations required')
    out={'base':primitive(p['base']),'operations':[],'bevel':number(p.get('bevel',0),'bevel',0,1),'bevel_segments':integer(p.get('bevel_segments',3),'bevel_segments',1,8),'color':vec(p.get('color',[.28,.32,.36,1]),4,'color',0,1),'metallic':number(p.get('metallic',.65),'metallic',0,1),'roughness':number(p.get('roughness',.36),'roughness',0,1),'origin':p.get('origin','ground')}
    require(out['origin'] in ('ground','center','authored'),'Invalid origin')
    for op in ops:
        fields(op,('operation','tool'),('operation','tool'));require(op['operation'] in ('difference','union','intersection'),'Invalid CSG operation');out['operations'].append({'operation':op['operation'],'tool':primitive(op['tool'])})
    _call('boolean',out,ctx.output/'model.glb');m=inspect(ctx.output/'model.glb')
    return {'type':'model','file':'model.glb','units':'m','up':'+Y','origin':out['origin'],'bounds':m['bounds'],'metrics':m,'rest_pose_only':True,'uv':'Blender smart UV project','limitations':['Exact Boolean on closed primitives; invalid or disconnected output may require author review. No engineering certification.']}


def source(ctx,p,key='source'):
    path=ctx.input(p[key]);require(path.suffix.lower()=='.glb','Static GLB input required');m=inspect(path);doc,_=read(path);require(not m['skins'] and not m['clips'] and not m['skinned'] and not any(q.get('targets') for mesh in doc.get('meshes',[]) for q in mesh.get('primitives',[])),'Static models only (no skin, morphs or animation)');return path,m


def lod(ctx,p):
    fields(p,('source','license','ratios','credit'),('source','license'))
    path,m=source(ctx,p);require(isinstance(p['license'],str) and p['license'].strip(),'Source license required')
    ratios=p.get('ratios',[.5,.25]);require(isinstance(ratios,list) and 1<=len(ratios)<=4,'1..4 ratios required');ratios=[number(r,'ratio',.02,.95) for r in ratios];require(all(a>b for a,b in zip(ratios,ratios[1:])),'Ratios must decrease')
    import shutil
    shutil.copyfile(path,ctx.output/'model.glb');_call('lod',{'source':str(path),'ratios':ratios},ctx.output)
    levels=[{'level':0,'file':'model.glb','triangles':m['scene_triangles'],'bounds':m['bounds']}]
    for i,r in enumerate(ratios,1):
        file=f'lod{i}.glb';q=inspect(ctx.output/file);require(q['scene_triangles']<levels[-1]['triangles'],'LOD did not reduce triangles; use a denser source or different ratios');levels.append({'level':i,'file':file,'triangles':q['scene_triangles'],'bounds':q['bounds'],'requested_ratio':r})
    return {'type':'model','file':'model.glb','units':'m','up':'+Y','origin':'preserved','bounds':m['bounds'],'metrics':m,'lods':levels,'lod_total_triangles':sum(x['triangles'] for x in levels),'provenance':{'source':p['source'],'license':p['license'],'sha256':sha(path),'credit':p.get('credit','')},'limitations':['Static GLB only; decimation is not animation-safe. UV/material appearance and silhouette require visual review; no runtime switching.']}

RECIPES=[Recipe('model.boolean','Blender exact CSG from boxes, cylinders and spheres, optional bevel and automatic UV.',{'base':'primitive','operations':'1..32 {operation,tool}','bevel':'m','bevel_segments':'1..8','color':'RGBA','metallic':'0..1','roughness':'0..1','origin':'ground/center/authored'},boolean,('blender_executable',)),Recipe('model.lod','Decimate a local static GLB into separate LOD files without re-centering.',{'source':'local static GLB','license':'required','ratios':'decreasing 0.02..0.95 list','credit':'optional'},lod,('blender_executable',))]


def normal_bake(ctx,p):
    fields(p,('high','low','license','size','ray_distance','cage_extrusion','margin'),('high','low','license','ray_distance'))
    high,_=source(ctx,p,'high');low,_=source(ctx,p,'low');require(high!=low,'High and low source must differ');require(isinstance(p['license'],str) and p['license'].strip(),'Source license required')
    size=integer(p.get('size',512),'size',64,2048);require(size&(size-1)==0,'Texture size must be power of two')
    data={'high':str(high),'low':str(low),'size':size,'ray_distance':number(p['ray_distance'],'ray_distance',.00001,10),'cage_extrusion':number(p.get('cage_extrusion',.005),'cage_extrusion',0,10),'margin':integer(p.get('margin',8),'margin',1,32)}
    _call('normal_bake',data,ctx.output/'normal.png')
    from PIL import Image
    import numpy as np
    with Image.open(ctx.output/'normal.png') as im:
        a=np.asarray(im.convert('RGB'));require(a.shape==(size,size,3),'Unexpected bake resolution')
        mask=a[:,:,2]>128;require(mask.any(),'Bake contains no front-facing tangent normals');require(np.ptp(a[mask,0])>5 or np.ptp(a[mask,1])>5,'Bake appears flat; check high/low alignment, UVs and rays')
    return {'type':'texture','file':'normal.png','size':[size,size],'semantic':'normal','space':'tangent','color_space':'linear/non-color','normal_y':'+Y (OpenGL/glTF)','provenance':{'high':p['high'],'high_sha256':sha(high),'low':p['low'],'low_sha256':sha(low),'license':p['license']},'parameters':{k:v for k,v in data.items() if k not in ('high','low')},'limitations':['Requires one static mesh per GLB, aligned in world coordinates, low-poly unique UVs in 0..1. No automatic UV overlap or ray-coverage certification. Apply map to the supplied low-poly mesh; inspect seams and missed rays.']}

RECIPES.append(Recipe('texture.bake_normal','Blender Cycles selected-to-active tangent normal bake from aligned static high/low GLB meshes.',{'high':'local high-poly GLB','low':'local UV-mapped low-poly GLB','license':'required','size':'power of two 64..2048','ray_distance':'m','cage_extrusion':'m','margin':'pixels'},normal_bake,('blender_executable',)))
