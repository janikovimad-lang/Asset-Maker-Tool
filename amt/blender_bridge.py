"""Executed only by Blender's own Python; standalone, no AMT host dependency."""
import json, sys, math
from pathlib import Path
import bpy
from mathutils import Vector

def render_with_fallback(scene):
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as exc:
        if 'OpenImageDenoise' not in str(exc) or not scene.cycles.use_denoising:
            raise
        print('AMT: OpenImageDenoise unavailable; retrying without denoising', flush=True)
        scene.cycles.use_denoising = False
        bpy.ops.render.render(write_still=True)
        print('AMT_DENOISE_FALLBACK', flush=True)


def export(target, objects, animations):
    if objects:
        bpy.ops.object.select_all(action='DESELECT')
        for name in objects:
            ob = bpy.data.objects.get(name)
            if ob is None:
                raise ValueError(f'Unknown object {name}')
            ob.select_set(True)
    else:
        bpy.ops.object.select_all(action='DESELECT')
        for ob in bpy.context.scene.objects:
            if ob.type in ('MESH', 'ARMATURE', 'EMPTY') and (not ob.hide_render):
                ob.select_set(True)
    if not any((ob.type == 'MESH' for ob in bpy.context.selected_objects)):
        raise ValueError('No selected mesh')
    bpy.ops.export_scene.gltf(filepath=str(target), export_format='GLB', use_selection=True, export_yup=True, export_tangents=True, export_animations=animations, export_cameras=False, export_lights=False)

def render(source, target, resolution=720, samples=24):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(source))
    meshes = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    if not meshes:
        raise ValueError('No mesh to render')
    bpy.context.view_layer.update()
    coords = [ob.matrix_world @ Vector(c) for ob in meshes for c in ob.bound_box]
    lo = Vector(tuple((min((v[i] for v in coords)) for i in range(3))))
    hi = Vector(tuple((max((v[i] for v in coords)) for i in range(3))))
    center = (lo + hi) / 2
    scale = max((hi - lo).length, 0.01)
    bpy.ops.object.camera_add(location=center + Vector((1.45, -1.85, 1.22)) * scale)
    cam = bpy.context.object
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = scale * 1.35
    cam.data.clip_end = max(1000, scale * 15)
    bpy.context.scene.camera = cam
    bpy.ops.mesh.primitive_plane_add(size=scale * 20, location=(center.x, center.y, lo.z - scale * 0.015))
    floor = bpy.context.object
    m = bpy.data.materials.new('Studio')
    m.diffuse_color = (0.17, 0.18, 0.2, 1)
    floor.data.materials.append(m)
    for pos, power, size in [((2, -3, 4), 950, 3), ((-3, -1, 2), 500, 2.5), ((1, 3, 3), 800, 2)]:
        bpy.ops.object.light_add(type='AREA', location=center + Vector(pos) * scale * 0.65)
        ob = bpy.context.object
        ob.rotation_euler = (center - ob.location).to_track_quat('-Z', 'Y').to_euler()
        ob.data.energy = power * scale ** 2 * .40
        ob.data.shape = 'DISK'
        ob.data.size = size * scale * 0.65
    scene = bpy.context.scene
    scene.world.color = (0.22, 0.22, 0.22)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = resolution
    scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(target)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -.35
    render_with_fallback(scene)
if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    if args[0] == 'export':
        export(Path(args[1]), json.loads(args[2]), json.loads(args[3]))
    elif args[0] == 'render':
        render(Path(args[1]), Path(args[2]), int(args[3]) if len(args)>3 else 720, int(args[4]) if len(args)>4 else 24)
    else:
        raise ValueError('Unknown Blender bridge operation')
