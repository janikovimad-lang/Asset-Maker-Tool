"""Render independently imported GLB in controlled studio and warm setups."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

def render(source, dest, style, bridge):
    sys.path.insert(0,str(bridge))
    from blender_bridge import render_with_fallback
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(source))
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bpy.context.view_layer.update()
    coords=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
    center=(lo+hi)/2
    length=max(hi.x-lo.x,hi.y-lo.y)
    scene=bpy.context.scene
    bpy.ops.object.camera_add(location=center+Vector((1.28,-2.55,1.56))*length)
    cam=bpy.context.object
    target=center+Vector((0,-.013,.018))
    if style=='detail':
        target=center+Vector((-.093,-.126,.074))
        cam.location=target+Vector((.12,-.93,.77))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=length*(1.34 if style!='detail' else .71)
    scene.camera=cam
    bpy.ops.mesh.primitive_plane_add(size=length*100,location=(center.x,center.y,lo.z-.001))
    floor=bpy.data.materials.new('Studio slate')
    floor.diffuse_color=(.048,.058,.069,1)
    bpy.context.object.data.materials.append(floor)
    warm=style in ('warm','detail')
    lights=[
        ((-2,-3,3.8),(.95,.74,.50) if warm else (.87,.94,1),480,2.1),
        ((2,-1,.89),(.26,.57,1) if warm else (.81,.90,1),150,1.6),
        ((.40,1.7,2.6),(1,.67,.40) if warm else (.82,.91,1),330,1.27),
    ]
    for pos,col,power,size in lights:
        bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*length)
        lamp=bpy.context.object
        lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.color=col
        lamp.data.energy=power*length*length
        lamp.data.shape='DISK'
        lamp.data.size=size*length
    scene.world.color=(.09,.09,.09)
    scene.view_settings.view_transform='AgX'
    scene.view_settings.exposure=-.08
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=32
    scene.cycles.use_denoising=True
    scene.render.resolution_x=scene.render.resolution_y=720
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath=str(dest)
    render_with_fallback(scene)

if __name__=='__main__':
    source,dest,style,bridge=sys.argv[sys.argv.index('--')+1:]
    render(Path(source),Path(dest),style,Path(bridge))
