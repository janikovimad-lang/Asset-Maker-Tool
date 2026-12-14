"""Planar polygon domains with nested holes, plus solid sampling."""

import numpy as np
from scipy.spatial import Delaunay
from .common import require, number
from .atelier import _unit, _flat


def _cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def _inside(q, poly):
    result = np.zeros(len(q), bool)
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        if b[1] == a[1]:
            continue
        result ^= ((a[1] > q[:, 1]) != (b[1] > q[:, 1])) & (
            q[:, 0] < a[0] + (q[:, 1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
        )
    return result


def _domain(rings, normal):
    n = _unit(normal)
    u = _unit(np.cross(n, np.eye(3)[np.argmin(abs(n))]))
    arrays = [np.asarray(r, float) for r in rings]
    require(
        arrays and all(r.ndim == 2 and r.shape[1] == 3 and len(r) >= 3 for r in arrays),
        "Expected open XYZ rings",
    )
    vertices = np.concatenate(arrays)
    x = vertices - vertices[0]
    require(
        np.isfinite(x).all() and np.max(abs(x @ n)) < 1e-7, "Expected coplanar loops"
    )
    p = x @ np.stack([u, np.cross(n, u)], 1)
    require(len(np.unique(p, axis=0)) == len(p), "Touching or duplicate vertices")
    loops = np.split(np.arange(len(p)), np.cumsum(list(map(len, arrays)))[:-1])
    if len(p) == 3:
        tri = [[0, 1, 2]]
    else:
        tri = Delaunay(p).simplices.tolist()

    def crosses(a, b, c, d):
        a, b, c, d = p[[a, b, c, d]]
        return (
            _cross(b - a, c - a) * _cross(b - a, d - a) < 0
            and _cross(d - c, a - c) * _cross(d - c, b - c) < 0
        )

    def edge(i, j):
        return (min(i, j), max(i, j))

    def edges(t):
        for i in range(3):
            yield edge(t[i - 1], t[i]), t[i - 2]

    # Recover missing boundary segments by flipping convex pairs of triangles.
    fixed = set()
    for loop in loops:
        for a, b in zip(loop, np.roll(loop, -1)):
            goal = edge(a, b)
            skip = set()
            for _ in range(4 * len(p)):
                adj = {}
                for i, t in enumerate(tri):
                    for key, k in edges(t):
                        adj.setdefault(key, []).append((i, k))
                if goal in adj:
                    break
                for (c, d), pair in adj.items():
                    if len(pair) != 2 or (c, d) in skip or not crosses(a, b, c, d):
                        continue
                    require((c, d) not in fixed, "Crossing rings")
                    (i, l), (j, h) = pair
                    if not crosses(c, d, l, h):
                        continue
                    tri[i] = [l, h, c]
                    tri[j] = [h, l, d]
                    skip.add(edge(l, h))
                    break
                else:
                    raise ValueError(
                        "Cannot recover polygon edge. Check intersections and tiny gaps."
                    )
            else:
                raise ValueError("Boundary recovery limit")
            fixed.add(goal)
    t = np.asarray(tri)
    centers = p[t].mean(1)
    keep = np.logical_xor.reduce([_inside(centers, p[q]) for q in loops])
    t = t[keep]
    a, b, c = p[t].transpose(1, 0, 2)
    flip = _cross(b - a, c - a) < 0
    t[flip] = t[flip, ::-1]
    from collections import Counter

    counts = Counter(k for face in t for k, _ in edges(face))
    require(
        {k for k, v in counts.items() if v == 1} == fixed, "Invalid polygon topology"
    )
    return vertices[t]


def triangulate(rings, normal):
    """Triangulate disjoint or nested planar XYZ loops using even-odd fill. Do not repeat endpoints."""
    return _flat(_domain(rings, normal)).validate()


def voxelize(mesh, step, padding=2):
    """Sample a watertight mesh on a padded XYZ grid by ray parity. Return an approximate signed distance Field."""
    from .fracture import piece
    from .particles import distance_field
    from .data_core import Field
    from .common import integer

    piece(mesh)
    step = number(step, "step", 1e-5)
    padding = integer(padding, "padding", 1, 32)
    origin = mesh.positions.min(0) - (padding + 0.5) * step
    shape = np.ceil(np.ptp(mesh.positions, axis=0) / step).astype(int) + 2 * padding + 2
    require(shape.astype(float).prod() <= 4000000, "Reduce voxel resolution")
    hits = np.zeros(shape, bool)
    for tri in (mesh.positions[mesh.triangles] - origin) / step:
        a, b, c = tri[:, 1:]
        det = _cross(b - a, c - a)
        if abs(det) < 1e-14:
            continue
        lo = np.floor(tri[:, 1:].min(0)).astype(int)
        hi = np.ceil(tri[:, 1:].max(0)).astype(int)
        yz = np.indices(hi - lo + 1).reshape(2, -1).T + lo
        q = yz + [1.31e-8, 2.77e-8] - a
        u = _cross(q, c - a) / det
        v = _cross(b - a, q) / det
        valid = (u >= 0) & (v >= 0) & (u + v <= 1)
        x = (
            tri[0, 0]
            + u[valid] * (tri[1, 0] - tri[0, 0])
            + v[valid] * (tri[2, 0] - tri[0, 0])
        )
        hits[(np.ceil(x).astype(int),) + tuple(yz[valid].T)] ^= True
    inside = np.cumsum(hits, axis=0, dtype=np.int32) % 2
    require(not inside[-1].any(), "Ambiguous ray parity. Change step.")
    return distance_field(Field(inside, tuple(origin), (step,) * 3, ("x", "y", "z")))


def convex_cells(field):
    """Cover negative XYZ samples by disjoint convex boxes. Approximate at voxel resolution."""
    from .layout import Box

    require(
        field.axes == ("x", "y", "z") and field.values.ndim == 3,
        "Expected scalar XYZ field",
    )
    mask = field.values < 0
    spacing = np.asarray(field.spacing)
    origin = np.asarray(field.origin) - spacing * 0.5
    boxes = []
    for a, b, c in zip(*np.nonzero(mask)):
        if not mask[a, b, c]:
            continue
        hi = np.array([a, b, c]) + 1
        for axis in (2, 1, 0):
            while hi[axis] < mask.shape[axis]:
                k = list(map(slice, (a, b, c), hi))
                k[axis] = hi[axis]
                if not mask[tuple(k)].all():
                    break
                hi[axis] += 1
        mask[a : hi[0], b : hi[1], c : hi[2]] = False
        boxes.append(Box(origin + spacing * [a, b, c], origin + spacing * hi))
    return boxes


def repair(mesh, tolerance=1e-8):
    """Snap nearby seam positions and drop collapsed and duplicate triangles. Return mesh and retained face IDs."""
    from scipy.spatial import cKDTree
    from .geometry import Mesh

    tolerance = number(tolerance, "tolerance", 0)
    p = mesh.positions.copy()
    unique, ids = np.unique(p, axis=0, return_inverse=True)
    tree = cKDTree(unique)
    used = np.zeros(len(unique), bool)
    for i, x in enumerate(unique):
        if used[i]:
            continue
        neighbours = np.asarray(tree.query_ball_point(x, tolerance))
        neighbours = neighbours[~used[neighbours]]
        used[neighbours] = True
        unique[neighbours] = x
    p = unique[ids.ravel()]
    _, rev = np.unique(p, axis=0, return_inverse=True)
    t = mesh.triangles
    a, b, c = p[t].transpose(1, 0, 2)
    kept = np.flatnonzero(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-12)
    _, first = np.unique(
        np.sort(rev.ravel()[t[kept]], axis=1), axis=0, return_index=True
    )
    kept = kept[np.sort(first)]
    ix, remap = np.unique(t[kept], return_inverse=True)
    return (
        Mesh(p[ix], mesh.normals[ix], mesh.uv[ix], remap.reshape(-1, 3)).validate(),
        kept,
    )
