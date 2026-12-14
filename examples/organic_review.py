"""Render independently imported organic GLB, optionally posing the named demo clip."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector


def _render(asset,target,view,bridge):
    sys.path.insert(0,str(bridge))
    from blender_bridge import render_with_fallback
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(asset))
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    meshes=[ob for ob in scene.objects if ob.type=='MESH'
            and (not view.startswith('frame_') or any(m.type=='ARMATURE' for m in ob.modifiers))]
    points=[ob.matrix_world @ Vector(v) for ob in meshes for v in ob.bound_box]
    lo=Vector(tuple(min(v[i] for v in points) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in points) for i in range(3)))
    center=(lo+hi)/2
    scale=(hi-lo).length
    if view.startswith('frame_'):
        arm=next(ob for ob in scene.objects if ob.type=='ARMATURE')
        track=next(t for t in arm.animation_data.nla_tracks if t.name=='controlled_flex')
        arm.animation_data.action=None
        track.mute=False
        scene.frame_set(int(view.removeprefix('frame_')))
        center.x-=.10
        scale=1.30
        deps=bpy.context.evaluated_depsgraph_get()
        for ob in meshes:
            evaluated=ob.evaluated_get(deps)
            mesh=evaluated.to_mesh()
            p=[evaluated.matrix_world @ v.co for v in mesh.vertices]
            print('AMT_POSE',view,ob.name,
                  [min(q[i] for q in p) for i in range(3)],
                  [max(q[i] for q in p) for i in range(3)],flush=True)
            evaluated.to_mesh_clear()
    elif view=='junction':
        center=Vector((.035,-.005,.59))
        scale=.65
    bpy.ops.object.camera_add(location=center+Vector((1.7,-3.3,1.08))*scale)
    cam=bpy.context.object
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=scale*1.35
    scene.camera=cam
    bpy.ops.mesh.primitive_plane_add(size=scale*100,location=(center.x,center.y,lo.z-.014))
    floor=bpy.data.materials.new('Slate backdrop')
    floor.diffuse_color=(.083,.095,.102,1)
    bpy.context.object.data.materials.append(floor)
    for position,col,power in [
        ((-2,-3.1,3.8),(1,.83,.62),600),((2,-1,.89),(.67,.84,1),250),
        ((.40,1.7,2.6),(.87,.98,1),440)]:
        bpy.ops.object.light_add(type='AREA',location=center+Vector(position)*scale)
        lamp=bpy.context.object
        lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.color=col
        lamp.data.energy=power*scale**2
        lamp.data.shape='DISK'
        lamp.data.size=1.5*scale
    scene.world.color=(.16,.16,.16)
    scene.view_settings.view_transform='AgX'
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.resolution_x=scene.render.resolution_y=680
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath=str(target)
    render_with_fallback(scene)


if __name__=='__main__':
    source,dest,view,bridge=sys.argv[sys.argv.index('--')+1:]
    _render(Path(source),Path(dest),view,Path(bridge))
