"""Reproject authored socket probes through a Blender-imported static GLB.

Run in Blender with --python-exit-code 1. Arguments after -- are the AMT
asset directory and an optional fresh PNG path for the first probe's detail.
"""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def _check(asset):
    metadata=json.loads((asset/'asset.json').read_text(encoding='utf-8'))['composition']
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(asset/'model.glb'))
    bpy.context.view_layer.update()
    convert=Matrix(((1,0,0),(0,0,-1),(0,1,0)))
    marker_error=0.
    probes=[]
    for part,frames in metadata['socket_frames'].items():
        for name,frame in frames.items():
            current=bpy.data.objects[f'{part}::socket::{name}'].matrix_world.translation
            error=(current-convert@Vector(frame['position'])).length
            marker_error=max(marker_error,error)
    if marker_error>2e-6:
        raise RuntimeError(f'Socket import position error {marker_error:.9f} m')

    surfaces={}
    for check in metadata['checks']:
        if check['kind'] not in ('surface_gap','surface_distance'):
            continue
        target=check['target']
        if target not in surfaces:
            root=bpy.data.objects[target]
            objects=[root]+[obj for obj in root.children_recursive if obj.name.startswith(target+'::')]
            points=[]
            polygons=[]
            for obj in objects:
                if obj.type!='MESH':
                    continue
                polygons.extend(tuple(len(points)+i for i in p.vertices) for p in obj.data.polygons)
                points.extend(obj.matrix_world@v.co for v in obj.data.vertices)
            surfaces[target]=BVHTree.FromPolygons(points,polygons)
        part,socket=check['probe']
        marker=bpy.data.objects[f'{part}::socket::{socket}']
        point=marker.matrix_world.translation
        if check['kind']=='surface_distance':
            _,_,_,measured=surfaces[target].find_nearest(point)
        else:
            # AMT's glTF +Y becomes Blender's local +Z.
            axis=(marker.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
            signs=(1,-1)
            rays=[surfaces[target].ray_cast(point,axis*s,check['search_m']) for s in signs]
            hits=[-sign*r[3] for sign,r in zip(signs,rays) if r[3] is not None]
            if not hits and abs(check['value'])<1e-8:
                nearest=surfaces[target].find_nearest(point)[3]
                if nearest is not None and nearest<2e-6:
                    hits=[0.]
            if not hits:
                raise RuntimeError(f'No import probe hits for {part}.{socket}')
            measured=min(hits,key=abs)
        if measured is None or abs(measured-check['value'])>2e-6:
            raise RuntimeError(f'Imported probe mismatch {part}.{socket}: {measured} vs {check["value"]}')
        probes.append({'probe':check['probe'],'value_m':measured})
    return {'asset':asset.name,'marker_max_error_m':marker_error,'probes':probes}


def _detail(out, metadata):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'amt'))
    from blender_bridge import render_with_fallback
    if out.exists():
        raise ValueError('Choose a fresh detail PNG')
    part,socket=metadata['probes'][0]['probe']
    point=bpy.data.objects[f'{part}::socket::{socket}'].matrix_world.translation
    camera=bpy.data.objects.new('Close-up',bpy.data.cameras.new('Close-up'))
    scene=bpy.context.scene
    scene.collection.objects.link(camera)
    camera.location=point+Vector((.21,-.37,.19))
    camera.rotation_euler=(point-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'
    camera.data.ortho_scale=.32
    scene.camera=camera
    for at,power,size in (((.24,-.36,.63),60,.3),((-.34,-.14,.28),18,.36),((.19,.25,.16),34,.22)):
        data=bpy.data.lights.new('Area','AREA')
        data.energy=power
        data.size=size
        light=bpy.data.objects.new('Area',data)
        scene.collection.objects.link(light)
        light.location=point+Vector(at)
        light.rotation_euler=(point-light.location).to_track_quat('-Z','Y').to_euler()
    scene.world.color=(.15,.15,.15)
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=28
    scene.cycles.use_denoising=True
    scene.render.resolution_x=scene.render.resolution_y=660
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath=str(out)
    render_with_fallback(scene)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    result=_check(Path(args[0]))
    print('AMT_SPATIAL_IMPORT '+json.dumps(result),flush=True)
    if len(args)==2:
        _detail(Path(args[1]),result)
