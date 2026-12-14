"""A concave corner for testing a real static UV-space AO bake."""
import bpy,sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
mesh=bpy.data.meshes.new('corner');mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0),(-1,1,2),(1,1,2)],[],[(0,1,2,3),(3,2,5,4)]);mesh.update();ob=bpy.data.objects.new('corner',mesh);bpy.context.collection.objects.link(ob);ob.select_set(True);bpy.context.view_layer.objects.active=ob
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.04);bpy.ops.object.mode_set(mode='OBJECT');bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_yup=True,export_tangents=True)
