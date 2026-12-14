"""Example trusted AI-authored script: a bevelled, multi-part custom valve."""
import bpy, sys, math
from pathlib import Path
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, c, rough, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value = (*c, 1)
    n.inputs['Roughness'].default_value = rough
    n.inputs['Metallic'].default_value = metal
    return m
steel = mat('Steel', (0.32, 0.35, 0.4), 0.35, 0.8)
red = mat('Paint', (0.48, 0.025, 0.02), 0.38, 0.35)

def cylinder(name, r, depth, pos, rotation=(0, 0, 0), material=steel):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=depth, location=pos, rotation=rotation)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(material)
    mod = ob.modifiers.new('Edge bevel', 'BEVEL')
    mod.width = 0.006
    mod.segments = 3
    ob.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    return ob
cylinder('Body', 0.16, 0.5, (0, 0, 0.2), (0, math.pi / 2, 0))
cylinder('Flange L', 0.23, 0.055, (-0.26, 0, 0.2), (0, math.pi / 2, 0))
cylinder('Flange R', 0.23, 0.055, (0.26, 0, 0.2), (0, math.pi / 2, 0))
cylinder('Stem', 0.055, 0.3, (0, 0, 0.42))
bpy.ops.mesh.primitive_torus_add(major_radius=0.23, minor_radius=0.025, location=(0, 0, 0.59))
bpy.context.object.name = 'Handwheel'
bpy.context.object.data.materials.append(red)
for i in range(4):
    a = i * math.pi / 2
    cylinder('Spoke' + str(i), 0.019, 0.42, (0, 0, 0.59), (math.pi / 2, 0, a), red)
path = Path(sys.argv[sys.argv.index('--') + 1])
bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_yup=True, export_tangents=True)
