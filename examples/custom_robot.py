"""Trusted Blender script: simple rigid-skinned robot and one authored action.

This is a rigging example, not an automatic humanoid or animation generator.
"""
import sys
import math
import bpy
from pathlib import Path

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

bpy.ops.object.armature_add(location=(0, 0, 0))
rig = bpy.context.object
rig.name = 'ServiceRig'
bpy.ops.object.mode_set(mode='EDIT')
root = rig.data.edit_bones[0]
root.name = 'Body'
root.head = (0, 0, 0)
root.tail = (0, 0, .8)
arm = rig.data.edit_bones.new('Arm')
arm.head = (.28, 0, .72)
arm.tail = (.28, 0, .28)
arm.parent = root
bpy.ops.object.mode_set(mode='OBJECT')


def material(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Metallic'].default_value = .45
    p.inputs['Roughness'].default_value = .45
    return m


def part(name, location, size, bone, surface):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new('Bevel', 'BEVEL')
    bevel.width = .018
    bevel.segments = 3
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    obj.data.materials.append(surface)
    group = obj.vertex_groups.new(name=bone)
    group.add(list(range(len(obj.data.vertices))), 1, 'REPLACE')
    modifier = obj.modifiers.new('Rig', 'ARMATURE')
    modifier.object = rig
    transform = obj.matrix_world.copy()
    obj.parent = rig
    obj.matrix_world = transform
    return obj

steel = material('Slate steel', (.11, .16, .21))
orange = material('Safety orange', (.75, .22, .025))
part('Torso', (0, 0, .52), (.43, .28, .52), 'Body', steel)
part('Head', (0, 0, .88), (.27, .23, .20), 'Body', orange)
part('ArmShell', (.28, 0, .5), (.14, .16, .42), 'Arm', orange)
part('Base', (0, 0, .14), (.44, .35, .22), 'Body', steel)

pose = rig.pose.bones['Arm']
pose.rotation_mode = 'XYZ'
for frame, angle in ((1, 0), (12, -65), (24, 0)):
    pose.rotation_euler = (0, math.radians(angle), 0)
    pose.keyframe_insert(data_path='rotation_euler', frame=frame)
rig.animation_data.action.name = 'wave'
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 24
bpy.context.scene.frame_set(1)

out = Path(sys.argv[sys.argv.index('--') + 1])
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_yup=True,
                          export_animations=True, export_tangents=True)
