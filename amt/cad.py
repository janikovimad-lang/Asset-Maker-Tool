"""Optional STEP tessellation backend. Import lazily; authoring only."""
import numpy as np
from .common import Recipe, fields, require, number, sha, vec
from .geometry import Mesh
from .glb import Writer, inspect

def build(ctx, p):
    fields(p, ('source', 'license', 'credit', 'units', 'tolerance_mm', 'angular_tolerance', 'color', 'origin'), ('source', 'license', 'units'))
    require(p['units'] == 'mm', 'CadQuery STEP importer normalizes geometry to mm; declare units mm')
    require(isinstance(p['license'], str) and p['license'].strip(), 'Source license required')
    path = ctx.input(p['source'])
    require(path.suffix.lower() in ('.step', '.stp'), 'STEP required')
    tol = number(p.get('tolerance_mm', 0.1), 'tolerance_mm', 0.005, 10)
    angular = number(p.get('angular_tolerance', 0.15), 'angular_tolerance', 0.01, 1)
    import cadquery as cq
    shapes = cq.importers.importStep(str(path)).vals()
    require(shapes, 'Empty STEP')
    vertices, faces_all, source_bounds = [], [], []
    for shape in shapes:
        vs, fs = shape.tessellate(tol, angular)
        require(len(vs) and len(fs), 'STEP root has no tessellatable faces')
        box = shape.BoundingBox()
        source_bounds.append([[box.xmin, box.zmin, -box.ymax], [box.xmax, box.zmax, -box.ymin]])
        faces_all.extend(tuple(i + len(vertices) for i in face) for face in fs)
        vertices.extend(vs)
    vs, fs = vertices, faces_all
    xyz = np.array([(v.x, v.z, -v.y) for v in vs], dtype=float) * 0.001
    faces = np.array(fs)
    xyz = xyz[faces]
    normals = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    keep = lengths > 1e-12
    require(keep.any(), 'Empty CAD tessellation')
    xyz = xyz[keep]
    normals = normals[keep] / lengths[keep, None]
    xyz = xyz.reshape(-1, 3)
    normal = np.repeat(normals, 3, axis=0)
    uv = xyz[:, [0, 2]]
    mesh = Mesh(xyz, normal, uv, np.arange(len(xyz)).reshape(-1, 3))
    lo = xyz.min(axis=0)
    hi = xyz.max(axis=0)
    origin = p.get('origin', 'ground')
    require(origin in ('ground', 'center', 'authored'), 'Invalid origin')
    shift = np.zeros(3) if origin == 'authored' else -(hi + lo) / 2
    if origin == 'ground':
        shift[1] = -lo[1]
    w = Writer()
    w.add('cad', mesh, {'name': 'CAD', 'color': vec(p.get('color', [0.48, 0.5, 0.53, 1]), 4, 'color', 0, 1), 'metallic': 0.65, 'roughness': 0.4}, shift)
    w.write(ctx.output / 'model.glb')
    lo += shift
    hi += shift
    return {'type': 'model', 'file': 'model.glb', 'origin': origin, 'units': 'm', 'up': '+Y', 'front': '+Z', 'bounds': {'min': lo.tolist(), 'max': hi.tolist(), 'size': (hi - lo).tolist(), 'center': ((hi + lo) / 2).tolist()}, 'metrics': inspect(ctx.output / 'model.glb'), 'cad_roots': len(shapes), 'cad_source_bounds': {'min': (np.min(np.array(source_bounds)[:,0], axis=0)*.001+shift).tolist(), 'max': (np.max(np.array(source_bounds)[:,1], axis=0)*.001+shift).tolist(), 'tolerance_m': tol*.001}, 'provenance': {'file': p['source'], 'sha256': sha(path), 'license': p['license'], 'credit': p.get('credit', '')}, 'limitations': ['Faceted CAD preview mesh; no authored UV unwrap, engineering or tolerance certification. Assembly hierarchy and CAD materials are not preserved.']}
RECIPES = [Recipe('model.step', 'Optional CadQuery STEP to metre-scale Y-up GLB tessellation.', {'source': 'STEP path', 'license': 'required', 'units': 'mm', 'tolerance_mm': '0.005..10', 'angular_tolerance': '0.01..1', 'origin': 'ground/center/authored', 'color': 'linear RGBA'}, build, ('cadquery',))]
