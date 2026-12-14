"""Blender-side voxel union for closed AMT sweeps."""
from pathlib import Path
import sys

import bpy
import numpy as np


def _remesh(source, target, voxel, iterations):
    with np.load(source, allow_pickle=False) as data:
        vertices=data['positions']
        faces=data['triangles']
    mesh=bpy.data.meshes.new('AMT closed sweeps')
    mesh.from_pydata(vertices.tolist(),[],faces.tolist())
    mesh.update()
    obj=bpy.data.objects.new('AMT fusion',mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    modifier=obj.modifiers.new('Voxel union','REMESH')
    modifier.mode='VOXEL'
    modifier.voxel_size=voxel
    modifier.use_smooth_shade=True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    if iterations:
        modifier=obj.modifiers.new('Relax junctions','SMOOTH')
        modifier.factor=.65
        modifier.iterations=iterations
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh=obj.data
    if not mesh.vertices or len(mesh.polygons)>450_000:
        raise ValueError('Voxel output empty or above face limit')
    vertices=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',vertices)
    mesh.calc_loop_triangles()
    faces=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',faces)
    np.savez(target,positions=vertices.reshape(-1,3),triangles=faces.reshape(-1,3))


if __name__=='__main__':
    source,target,voxel,iterations=sys.argv[sys.argv.index('--')+1:]
    _remesh(Path(source),Path(target),float(voxel),int(iterations))
