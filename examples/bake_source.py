import bpy,sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for name,bevel in [('low',False),('high',True)]:
 bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object
 if bevel:
  mod=o.modifiers.new('bevel','BEVEL');mod.width=.08;mod.segments=5;bpy.ops.object.modifier_apply(modifier=mod.name)
 else:
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.04);bpy.ops.object.mode_set(mode='OBJECT')
 bpy.ops.export_scene.gltf(filepath=str(out/f'{name}.glb'),export_format='GLB',use_selection=True,export_yup=True,export_tangents=True);bpy.data.objects.remove(o,do_unlink=True)
