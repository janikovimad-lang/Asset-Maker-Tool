"""General indexed mesh intake and static terrain. No runtime deformation."""
import numpy as np
from PIL import Image
from .common import Recipe, fields, require, number, integer, vec, json_read, sha
from .geometry import Mesh
from .glb import Writer, inspect
from .models import material

def mesh_from_arrays(p, f, uv, n=None):
    p = np.asarray(p, dtype=float)
    f = np.asarray(f)
    uv = np.asarray(uv, dtype=float)
    require(p.ndim == 2 and p.shape[1] == 3 and (3 <= len(p) <= 1000000), 'Invalid positions')
    require(f.ndim == 2 and f.shape[1] == 3 and (f.dtype.kind in 'iu') and (len(f) <= 2000000) and (len(f) > 0) and (f.min() >= 0) and (f.max() < len(p)), 'Invalid triangle indices')
    if n is None:
        cross = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        n = np.zeros_like(p)
        for i in range(3):
            np.add.at(n, f[:, i], cross)
        length = np.linalg.norm(n, axis=1)
        require((length > 1e-12).all(), 'Unreferenced or zero-normal vertices; provide normals or clean mesh')
        n /= length[:, None]
    return Mesh(p, np.asarray(n, dtype=float), uv, f).validate()

def publish(ctx, p, mesh, extra=None):
    origin = p.get('origin', 'ground')
    require(origin in ('authored', 'center', 'ground'), 'Invalid origin')
    lo = mesh.positions.min(axis=0)
    hi = mesh.positions.max(axis=0)
    shift = np.zeros(3) if origin == 'authored' else -(hi + lo) / 2
    if origin == 'ground':
        shift[1] = -lo[1]
    w = Writer()
    w.add('mesh', mesh, material(ctx, p.get('material', 'steel')), shift)
    w.write(ctx.output / 'model.glb')
    m = inspect(ctx.output / 'model.glb')
    return {'type': 'model', 'file': 'model.glb', 'units': 'm', 'up': '+Y', 'front': '+Z', 'origin': origin, 'bounds': m['bounds'], 'metrics': m, 'rest_pose_only': True, **(extra or {})}

def custom(ctx, p):
    fields(p, ('source', 'license', 'material', 'origin'), ('source', 'license'))
    path = ctx.input(p['source'])
    require(isinstance(p['license'], str) and p['license'].strip(), 'Source license required')
    data = json_read(path)
    fields(data, ('positions', 'triangles', 'uv', 'normals'), ('positions', 'triangles', 'uv'))
    mesh = mesh_from_arrays(data['positions'], data['triangles'], data['uv'], data.get('normals'))
    return publish(ctx, p, mesh, {'provenance': {'source': p['source'], 'sha256': sha(path), 'license': p['license']}})

def terrain(ctx, p):
    fields(p, ('source', 'license', 'size', 'height', 'resolution', 'material', 'origin'), ('source', 'license', 'size', 'height'))
    require(isinstance(p['license'], str) and p['license'].strip(), 'Source license required')
    path = ctx.input(p['source'])
    x, z = vec(p['size'], 2, 'size', 0.01, 100000)
    height = number(p['height'], 'height', 0.001, 10000)
    r = integer(p.get('resolution', 129), 'resolution', 3, 513)
    with Image.open(path) as im:
        if im.mode in ('I', 'I;16', 'I;16B'):
            h = np.array(im, dtype=np.float32)
            require(h.min() >= 0 and h.max() <= 65535, 'Height PNG expected unsigned 16-bit')
            h /= 65535
        else:
            h = np.array(im.convert('L'), dtype=np.float32) / 255
    h = np.array(Image.fromarray(h).resize((r, r), Image.Resampling.BILINEAR)) * height
    zz, xx = np.meshgrid(np.linspace(-z / 2, z / 2, r), np.linspace(-x / 2, x / 2, r), indexing='ij')
    v = np.column_stack([xx.ravel(), h.ravel(), zz.ravel()])
    uv = np.column_stack([xx.ravel() / x + 0.5, zz.ravel() / z + 0.5])
    a = np.arange(r * r).reshape(r, r)[:-1, :-1].ravel()
    f = np.vstack([np.column_stack([a, a + r, a + 1]), np.column_stack([a + 1, a + r, a + r + 1])])
    # Area-weighted vertex normals are usually smooth, but steep alternating slopes
    # can point a smoothed face normal behind the actual triangle. Keep smooth
    # normals elsewhere and split only such faces, without changing topology in
    # position space, winding, UVs or heights.
    cross = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, f[:, i], cross)
    n /= np.linalg.norm(n, axis=1)[:, None]
    bad = np.sum(cross * n[f].mean(axis=1), axis=1) < -1e-8
    split_count = int(np.count_nonzero(bad))
    if split_count:
        indices = f[bad].ravel()
        flat = cross[bad] / np.linalg.norm(cross[bad], axis=1)[:, None]
        start = len(v)
        v = np.concatenate((v, v[indices]))
        uv = np.concatenate((uv, uv[indices]))
        n = np.concatenate((n, np.repeat(flat, 3, axis=0)))
        f[bad] = np.arange(start, len(v)).reshape(-1, 3)
        used, inverse = np.unique(f, return_inverse=True)
        v, uv, n, f = v[used], uv[used], n[used], inverse.reshape(f.shape)
    mesh = mesh_from_arrays(v, f, uv, n)
    return publish(ctx, {**p, 'origin': p.get('origin', 'authored')}, mesh, {'provenance': {'source': p['source'], 'sha256': sha(path), 'license': p['license']}, 'grid': {'resolution': [r, r], 'x_z_metres': [x, z], 'height_scale_m': height, 'flat_normal_fallback_triangles': split_count}, 'limitations': ['Open terrain surface, no thickness, erosion, vegetation or runtime LOD.']})
RECIPES = [Recipe('model.mesh', 'Build arbitrary indexed mesh from local JSON (positions/triangles/UV/normals).', {'source': 'local JSON', 'license': 'required', 'material': 'preset or dependency', 'origin': 'ground/center/authored'}, custom), Recipe('model.terrain', 'Static Y-up terrain mesh from local 8/16-bit height image.', {'source': 'height image', 'license': 'required', 'size': 'XZ metres', 'height': 'vertical scale in metres', 'resolution': '3..513', 'material': 'preset or dependency', 'origin': 'authored/ground/center'}, terrain)]
