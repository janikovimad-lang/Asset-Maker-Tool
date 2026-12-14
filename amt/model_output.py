"""Publish named mesh parts and static LOD files with a common spatial origin."""
import numpy as np
from .common import require, ident, vec
from .glb import Writer, inspect
from .models import material


def publish_parts(ctx, params, levels, sockets=None, extra=None, double_sided_parts=(), tangent_parts=(), instances=None):
    """levels: list of lists of (name, Mesh, material spec, local translation)."""
    require(bool(levels) and bool(levels[0]), 'Empty model')
    origin = params.get('origin', 'ground')
    require(origin in ('ground', 'center', 'authored'), 'Invalid origin')
    instances = {} if instances is None else instances
    from scipy.spatial.transform import Rotation
    def points(name, mesh, offset):
        data=instances.get(name)
        if data is None:
            return mesh.positions+np.asarray(offset)
        return mesh.positions@data['rotation'].T*data['scale']+np.asarray(offset)
    p = np.concatenate([points(name,m,t) for name,m,_,t in levels[0]])
    lo, hi = p.min(axis=0), p.max(axis=0)
    shift = np.zeros(3) if origin == 'authored' else -(lo+hi)/2
    if origin == 'ground': shift[1] = -lo[1]
    lods = []
    for i, parts in enumerate(levels):
        writer = Writer(); names = set()
        for name, mesh, mat, pos in parts:
            ident(name); require(name not in names, 'Duplicate part name'); names.add(name)
            spec=material(ctx, mat)
            if name in double_sided_parts: spec={**spec, "double_sided":True}
            tangents=None
            if name in tangent_parts and 'normal' in spec:
                from .surface_layout import _tangent
                mesh,tangents=_tangent(mesh)
            node=writer.add(name, mesh, spec, np.asarray(pos)+shift,tangents=tangents)
            if name in instances:
                transform=instances[name]
                writer.doc['nodes'][node].update(rotation=Rotation.from_matrix(transform['rotation']).as_quat().tolist(),
                                                 scale=[transform['scale']]*3)
        file = 'model.glb' if i == 0 else f'lod{i}.glb'
        writer.write(ctx.output/file)
        metrics = inspect(ctx.output/file)
        if i: require(metrics['scene_triangles'] < lods[-1]['triangles'], 'LOD must reduce triangle count')
        lods.append({'level':i,'file':file,'triangles':metrics['scene_triangles'],'bounds':metrics['bounds']})
    metrics = inspect(ctx.output/'model.glb')
    return {'type':'model','file':'model.glb','units':'m','up':'+Y','front':'+Z','handedness':'right','origin':origin,
            'bounds':metrics['bounds'],'metrics':metrics,'rest_pose_only':True,'lods':lods,
            'lod_total_triangles':sum(x['triangles'] for x in lods),
            'sockets':{ident(k):(np.array(vec(v,3,'socket'))+shift).tolist() for k,v in (sockets or {}).items()},
            **(extra or {})}
