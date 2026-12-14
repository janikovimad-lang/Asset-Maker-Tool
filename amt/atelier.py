"""Metre-scale topology and local editing on AMT Mesh. Public functions return new values."""

from dataclasses import dataclass
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from .common import require, integer, number
from .geometry import Mesh, box
from .mesh_tools import prism, triangulate
from .assembly_surface import _Surface
from .data_core import Field


def _unit(x):
    x = np.asarray(x, float)
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    require(np.all(n > 1e-12), "Zero direction or degenerate face")
    return x / n


def _faces(m):
    t = m.positions[m.triangles]
    return _unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))


def _top(m):
    p, ix = np.unique(m.positions.round(9), axis=0, return_inverse=True)
    ix = ix.ravel()
    f = ix[m.triangles]
    e = np.stack((f, np.roll(f, -1, axis=1)), axis=-1).reshape(-1, 2)
    edges, rev, count = np.unique(
        np.sort(e, axis=1), axis=0, return_counts=True, return_inverse=True
    )
    order = np.argsort(rev.ravel())
    last = count.cumsum() - 1
    left, right = order[last - count + 1], order[last]
    normals = _faces(m)
    angles = np.degrees(
        np.arccos(
            np.clip(np.sum(normals[left // 3] * normals[right // 3], axis=1), -1, 1)
        )
    )
    a, b = p[e[left]].transpose(1, 0, 2)
    sign = np.sign(
        np.sum(np.cross(normals[left // 3], normals[right // 3]) * (b - a), axis=1)
    )
    return p, ix, f, edges, np.where(count == 2, angles * sign, 180.0), count


def _graph(p, edges):
    a, b = edges.T
    mat = csr_matrix((np.linalg.norm(p[a] - p[b], axis=1), (a, b)), shape=(len(p),) * 2)
    return mat + mat.T


def _weld(m, values, mode="mean"):
    p, ix, *_ = _top(m)
    out = np.zeros((len(p),) + values.shape[1:])
    if mode == "max":
        np.maximum.at(out, ix, values)
    else:
        np.add.at(out, ix, values)
        out /= np.bincount(ix).reshape((-1,) + (1,) * (values.ndim - 1))
    return out[ix]


@dataclass(frozen=True)
class Selection:
    mesh: Mesh
    faces: np.ndarray
    vertices: np.ndarray
    edges: np.ndarray

    def boundary(self):
        """Ordered perimeter loops, with no duplicated closing vertex."""
        p, ix, f, *_ = _top(self.mesh)
        t = f[self.faces]
        pairs = np.stack((t, np.roll(t, -1, axis=1)), axis=-1).reshape(-1, 2)
        _, idx, c = np.unique(
            np.sort(pairs, axis=1), axis=0, return_index=True, return_counts=True
        )
        require(np.all(c <= 2), "Nonmanifold region")
        pairs = pairs[idx[c == 1]]
        nxt = dict(pairs)
        require(
            len(nxt) == len(pairs) and set(nxt) == set(nxt.values()),
            "Branching or inconsistent boundary",
        )
        loops = []
        while nxt:
            i = next(iter(nxt))
            loop = [i]
            j = nxt.pop(i)
            while j != i:
                loop.append(j)
                j = nxt.pop(j)
            loops.append(p[loop])
        return loops

    def combine(self, other=None, op="union"):
        """Boolean operations on face and vertex masks."""
        if op == "invert":
            return _selection(self.mesh, ~self.faces, ~self.vertices)
        require(other.mesh is self.mesh, "Selections on different meshes")
        fn = {
            "union": np.logical_or,
            "intersect": np.logical_and,
            "subtract": lambda a, b: a & ~b,
        }[op]
        return _selection(
            self.mesh, fn(self.faces, other.faces), fn(self.vertices, other.vertices)
        )

    def grow(self, distance):
        """Positive expands, negative erodes on the welded edge graph."""
        d = field(
            self.mesh,
            "geodesic",
            selection=self if distance >= 0 else self.combine(op="invert"),
        )
        mask = d <= abs(distance)
        if distance < 0:
            mask = ~mask
        return _selection(self.mesh, mask[self.mesh.triangles].all(1), mask)

    def weights(self, radius=0):
        """Soft geodesic falloff in metres, suitable for masks and protected edits."""
        if not radius:
            return self.vertices.astype(float)
        t = np.clip(
            1
            - field(self.mesh, "geodesic", selection=self)
            / number(radius, "radius", 1e-10),
            0,
            1,
        )
        return t * t * (3 - 2 * t)


def _selection(m, faces, vertices=None, edges=None):
    if vertices is None:
        vertices = np.zeros(len(m.positions), bool)
        vertices[m.triangles[faces]] = True
    if edges is None:
        t = m.triangles[faces]
        edges = np.stack((t, np.roll(t, -1, axis=1)), axis=-1).reshape(-1, 2)
    return Selection(m, faces, vertices, edges)


def select(
    mesh,
    normal=None,
    tolerance=10,
    near=None,
    radius=None,
    axis=None,
    interval=None,
    angle=None,
    mask=None,
    slots=None,
    slot=None,
):
    """Choose faces, vertex neighbourhoods or signed dihedral edges. Face filters intersect."""
    m = mesh
    t = m.triangles
    v = m.positions
    centers = v[t].mean(axis=1)
    keep = np.ones(len(t), bool)
    if normal is not None:
        keep &= _faces(m) @ _unit(normal) >= np.cos(np.deg2rad(tolerance)) - 1e-9
    if axis is not None:
        h = centers @ _unit(axis)
        keep &= (h >= interval[0]) & (h <= interval[1])
    if slot is not None:
        keep &= np.asarray(slots) == slot
    if mask is not None:
        w = np.asarray(mask)
        if w.shape == (len(v),):
            w = w[t].mean(1)
        require(w.shape == keep.shape, "Mask length mismatch")
        keep &= w > 0.5
    if near is not None:
        q = np.linalg.norm(v - np.asarray(near), axis=1) <= number(radius, "radius", 0)
        return _selection(m, keep & q[t].any(1), q & _selection(m, keep).vertices)
    if angle is not None:
        p, ix, f, edges, a, c = _top(m)
        lo, hi = (angle, 180) if np.isscalar(angle) else angle
        valid = np.isin(edges, np.unique(f[keep])).all(1)
        edges = edges[valid & (a >= lo - 1e-7) & (a <= hi + 1e-7)]
        ids = np.unique(ix, return_index=True)[1][edges]
        verts = np.isin(ix, edges)
        return _selection(m, keep & (verts[t].sum(1) >= 2), verts, ids)
    return _selection(m, keep)


def field(mesh, kind, axis=(0, 1, 0), target=None, selection=None):
    """Per-vertex scalar samples. Distances use metres and curvature uses signed degrees."""
    m = mesh
    v = m.positions
    if kind == "height":
        return v @ _unit(axis)
    if kind in ("slope", "exposure"):
        cos = m.normals @ _unit(axis)
        return (
            np.degrees(np.arccos(cos.clip(-1, 1)))
            if kind == "slope"
            else cos.clip(0, 1)
        )
    if kind in ("proximity", "contact_distance", "thickness", "visibility"):
        surf = _Surface(
            (target if target is not None else m).positions[
                (target if target is not None else m).triangles
            ]
        )
        require(len(v) * len(surf.a) <= 30000000, "Use a smaller field target")
        if kind in ("proximity", "contact_distance"):
            require(target is not None, "Missing target mesh")
            return np.array([surf.distance(x) for x in v])
        from .common import AssetError

        out = []
        for x, n in zip(v, m.normals):
            d = -n if kind == "thickness" else _unit(axis)
            try:
                r = surf.project(x + d * 1e-6, d, 1e5, "both")[2] + 1e-6
            except AssetError:
                r = np.inf
            out.append(r if kind == "thickness" else float(not np.isfinite(r)))
        return np.array(out)
    p, ix, f, e, a, c = _top(m)
    if kind in ("curvature", "convexity", "concavity"):
        k = np.zeros(len(p))
        a = np.where(c == 2, a, 0)
        if kind == "concavity":
            a = np.maximum(-a, 0)
        if kind == "convexity":
            a = np.maximum(a, 0)
        for i in np.argsort(abs(a)):
            k[e[i]] = a[i]
        return k[ix]
    if kind == "geodesic":
        require(selection.mesh is m, "Selection mismatch")
        start = np.unique(ix[selection.vertices])
        if not len(start):
            return np.full(len(v), np.inf)
        return dijkstra(_graph(p, e), indices=start, min_only=True)[ix]
    if kind == "edge_distance":
        return distance(v, v[selection.edges])
    raise ValueError("Unknown scalar field " + kind)


def distance(points, segments):
    """Exact Euclidean distance to a nonempty collection of 3D segments."""
    x = np.asarray(points, float)
    s = np.asarray(segments, float)
    require(s.ndim == 3 and s.shape[1:] == (2, 3) and len(s) > 0, "Need segments")
    best = np.full(x.shape[:-1], np.inf)
    for a, b in s:
        u = b - a
        t = np.clip(((x - a) @ u) / max(u @ u, 1e-20), 0, 1)
        best = np.minimum(best, np.linalg.norm(x - a - t[..., None] * u, axis=-1))
    return best


def path(mesh, start, end):
    """Shortest edge path between two nearest vertices, crossing duplicated UV seams."""
    p, ix, f, e, *_ = _top(mesh)
    a, b = cKDTree(p).query([start, end])[1]
    d, prev = dijkstra(_graph(p, e), indices=a, return_predecessors=True)
    require(np.isfinite(d[b]), "Disconnected vertices")
    ids = [b]
    while ids[-1] != a:
        ids.append(prev[ids[-1]])
    return p[ids[::-1]]


def section(mesh, point, normal):
    """Slice triangles with a plane. Return segment pairs, skipping coplanar faces."""
    n = _unit(normal)
    out = []
    for tri in mesh.positions[mesh.triangles]:
        h = (tri - point) @ n
        if np.max(abs(h)) < 1e-10:
            continue
        pts = [tri[i] for i in range(3) if abs(h[i]) < 1e-10]
        for i in range(3):
            j = (i + 1) % 3
            if h[i] * h[j] < -1e-20:
                pts.append(tri[i] + (tri[j] - tri[i]) * h[i] / (h[i] - h[j]))
        if len(pts) == 2:
            out.append(pts)
    return np.asarray(out).reshape(-1, 2, 3)


def _flat(tri, uv=None):
    tri = np.asarray(tri, float)
    p = tri.reshape(-1, 3)
    f = np.arange(len(p)).reshape(-1, 3)
    n = _unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    if uv is None:
        u = _unit(tri[:, 1] - tri[:, 0])
        w = np.cross(n, u)
        uv = np.stack([np.einsum("ijk,ik->ij", tri, v) for v in (u, w)], axis=-1)
    return Mesh(p, np.repeat(n, 3, axis=0), np.asarray(uv).reshape(-1, 2), f).validate()


def merge(meshes):
    """Combine buffers retaining authored normals, topology and UV seams."""
    m = list(meshes)
    require(m, "Nothing to merge")
    offsets = np.cumsum([0] + [len(x.positions) for x in m])
    return Mesh(
        *(
            np.concatenate([getattr(x, k) for x in m])
            for k in ("positions", "normals", "uv")
        ),
        np.concatenate([x.triangles + o for x, o in zip(m, offsets)])
    ).validate()


def split(selection):
    """Extract a compact independent mesh of selected triangles."""
    m = selection.mesh
    ids, rev = np.unique(m.triangles[selection.faces], return_inverse=True)
    return Mesh(
        m.positions[ids], m.normals[ids], m.uv[ids], rev.reshape(-1, 3)
    ).validate()


def deform(
    mesh,
    mode,
    amount,
    weights=None,
    protect=None,
    axis=(0, 1, 0),
    origin=None,
    seed=0,
    scale=0.1,
):
    """Local non-destructive edit. Welding preserves seams. Protected points stay fixed."""
    m = mesh
    v = m.positions
    u = _unit(axis)
    center = np.mean(v, 0) if origin is None else np.asarray(origin)
    x = v - center
    h = x @ u
    rad = x - h[:, None] * u
    w = (
        np.ones(len(v))
        if weights is None or isinstance(weights, Field)
        else (
            weights.weights()
            if isinstance(weights, Selection)
            else np.asarray(weights, float)
        )
    )
    if isinstance(weights, Selection):
        require(weights.mesh is m, "Selection mismatch")
    if isinstance(weights, Field):
        w = weights.sample(v, points_axes=("x", "y", "z"))
    require(w.shape == (len(v),) and np.isfinite(w).all(), "Invalid weights")
    w = _weld(m, w)
    if protect is not None:
        require(protect.mesh is m, "Protection mismatch")
        w[_weld(m, protect.vertices.astype(float), "max") > 0] = 0
    if mode in ("displace", "inflate", "noise"):
        norm = _unit(_weld(m, m.normals))
        if mode == "noise":
            rng = np.random.default_rng(seed)
            w *= np.sin(
                v @ rng.normal(size=(3, 8)) / number(scale, "scale", 1e-7)
                + rng.uniform(0, 6.28, 8)
            ).mean(1)
        delta = norm * amount
    elif mode == "offset":
        delta = np.asarray(amount, float)
    elif mode == "flatten":
        delta = -h[:, None] * u * amount
    elif mode == "taper":
        delta = rad * h[:, None] * amount
    elif mode == "twist":
        delta = Rotation.from_rotvec(h[:, None] * u * amount).apply(x) - x
    elif mode == "bend":
        side = _unit(np.cross(u, np.eye(3)[np.argmin(abs(u))]))
        theta = h * amount
        require(abs(amount) > 1e-8, "Zero curvature")
        r = 1 / amount - rad @ side
        delta = (r * (1 - np.cos(theta)))[:, None] * side + (r * np.sin(theta) - h)[
            :, None
        ] * u
    elif mode == "relax":
        p, ix, _, edges, *_ = _top(m)
        g = _graph(p, edges)
        g.data[:] = 1
        delta = (g @ p / np.maximum(np.asarray(g.sum(1)), 1))[ix] - v
        delta *= amount
    else:
        raise ValueError("Unknown edit " + mode)
    new = v + w[:, None] * delta
    return _edited(m, new)


def _edited(m, new):
    t = new[m.triangles]
    cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n = np.zeros_like(new, dtype=float)
    for i in range(3):
        np.add.at(n, m.triangles[:, i], cross)
    n[np.linalg.norm(n, axis=1) < 1e-14] = m.normals[np.linalg.norm(n, axis=1) < 1e-14]
    # Preserve authored smooth/hard seams by rotating normals with local area normals.
    original = m.positions[m.triangles]
    prev = np.zeros_like(n)
    c = np.cross(original[:, 1] - original[:, 0], original[:, 2] - original[:, 0])
    for i in range(3):
        np.add.at(prev, m.triangles[:, i], c)
    empty = np.linalg.norm(prev, axis=1) < 1e-14
    prev[empty] = m.normals[empty]
    before, after = _unit(prev), _unit(n)
    axis = np.cross(before, after)
    length = np.linalg.norm(axis, axis=1)
    angles = np.arctan2(length, (before * after).sum(1))
    normal = Rotation.from_rotvec(
        axis * (angles / np.maximum(length, 1e-12))[:, None]
    ).apply(m.normals)
    return Mesh(new, normal, m.uv.copy(), m.triangles.copy()).validate()


def bridge(first, second):
    """Join matching ordered rings by a strip, preserving the first ring direction."""
    a, b = np.asarray(first), np.asarray(second)
    require(a.shape == b.shape and len(a) >= 3, "Need matching rings")
    c, d = np.roll(a, -1, axis=0), np.roll(b, -1, axis=0)
    return _flat(np.concatenate([np.stack([a, c, d], 1), np.stack([a, d, b], 1)]))


def _offset(loop, normal, width):
    e = _unit(np.roll(loop, -1, axis=0) - loop)
    n = np.cross(normal, e)
    prev = np.roll(n, 1, axis=0)
    require(
        np.all(np.cross(e, np.roll(e, -1, axis=0)) @ normal >= -1e-8),
        "Expected convex boundary",
    )
    result = loop + width * (prev + n) / (1 + (prev * n).sum(1))[:, None]
    require(
        np.all(((np.roll(result, -1, axis=0) - result) * e).sum(1) > 1e-9),
        "Offset collapses region",
    )
    return result


def panel(selection, inset=0, depth=0, bevel=0, segments=3):
    """Extrude planar regions with holes. Inset and bevel require one convex loop."""
    m = selection.mesh
    loops = selection.boundary()
    require(
        (len(loops) == 1 or (loops and not inset and not bevel))
        and (inset or depth)
        and inset >= 0
        and 0 <= bevel <= abs(depth),
        "Invalid panel",
    )
    ring = loops[0]
    n = _faces(m)[selection.faces][0]
    require(np.all(_faces(m)[selection.faces] @ n > 1 - 1e-7), "Select planar faces")
    parts = [split(selection.combine(op="invert"))] if not selection.faces.all() else []
    if not inset and not bevel:
        from .planar import triangulate

        parts.extend(bridge(loop, loop + n * depth) for loop in loops)
        parts.append(triangulate([loop + n * depth for loop in loops], n))
        return merge(parts)
    if inset:
        nxt = _offset(ring, n, inset)
        parts.append(bridge(ring, nxt))
        ring = nxt
    if abs(depth) > bevel:
        nxt = ring + n * (depth - np.sign(depth) * bevel)
        parts.append(bridge(ring, nxt))
        ring = nxt
    if bevel:
        base = ring
        for angle in np.linspace(
            0, np.pi / 2, integer(segments, "segments", 1, 32) + 1
        )[1:]:
            nxt = _offset(base, n, bevel * (1 - np.cos(angle))) + n * np.sign(
                depth
            ) * bevel * np.sin(angle)
            parts.append(bridge(ring, nxt))
            ring = nxt
    center = ring.mean(0)
    parts.append(
        _flat(
            np.stack(
                [ring, np.roll(ring, -1, axis=0), np.broadcast_to(center, ring.shape)],
                1,
            )
        )
    )
    return merge(parts)


def shell(mesh, thickness):
    """Thicken an open oriented mesh inward and close its boundary loops."""
    inner = deform(mesh, "displace", -number(thickness, "thickness", 1e-8))
    rev = Mesh(inner.positions, -inner.normals, inner.uv, inner.triangles[:, ::-1])
    parts = [mesh, rev]
    for loop in select(mesh).boundary():
        ids = cKDTree(mesh.positions).query(loop)[1]
        parts.append(bridge(inner.positions[ids], loop))
    return merge(parts)


def intersection(mesh, target):
    """Return noncoplanar triangle intersection segments between two meshes."""
    t = target.positions[target.triangles]
    lo = t.min(1)
    hi = t.max(1)
    out = []
    require(len(t) * len(mesh.triangles) <= 12000000, "Use a smaller patch")

    def cut(a, b):
        normal = _unit(np.cross(b[1] - b[0], b[2] - b[0]))
        h = (a - b[0]) @ normal
        if np.max(abs(h)) < 1e-10:
            return []
        pts = [a[i] for i in range(3) if abs(h[i]) < 1e-10]
        for i in range(3):
            j = (i + 1) % 3
            if h[i] * h[j] < -1e-20:
                pts.append(a[i] + (a[j] - a[i]) * h[i] / (h[i] - h[j]))
        return [
            x
            for x in pts
            if np.min(np.cross(np.roll(b, -1, 0) - b, x - b) @ normal) >= -1e-10
        ]

    for a in mesh.positions[mesh.triangles]:
        for b in t[((hi >= a.min(0)) & (lo <= a.max(0))).all(1)]:
            pts = np.unique(np.round(cut(a, b) + cut(b, a), 9), axis=0)
            if len(pts) >= 2:
                out.append([pts[0], pts[-1]])
    return np.unique(np.asarray(out).reshape(-1, 2, 3), axis=0)


def trim(mesh, point, normal):
    """Clip to positive half-space, interpolating UVs. Cut ends stay open."""
    n = _unit(normal)
    tris = []
    uv = []
    for f in mesh.triangles:
        p = mesh.positions[f]
        h = (p - point) @ n
        x = np.column_stack([p, mesh.uv[f]])
        poly = []
        for i in range(3):
            j = (i + 1) % 3
            if h[i] >= 0:
                poly.append(x[i])
            if (h[i] < 0) != (h[j] < 0):
                poly.append(x[i] + (x[j] - x[i]) * h[i] / (h[i] - h[j]))
        for i in range(1, len(poly) - 1):
            q = np.array([poly[0], poly[i], poly[i + 1]])
            if (
                np.linalg.norm(np.cross(q[1, :3] - q[0, :3], q[2, :3] - q[0, :3]))
                > 1e-12
            ):
                tris.append(q[:, :3])
                uv.append(q[:, 3:])
    require(tris, "Empty clip")
    return _flat(tris, uv)


def chains(segments):
    """Stitch unordered segments into open or closed polylines, splitting at junctions."""
    graph = {}
    for a, b in np.round(segments, 8):
        a, b = tuple(a), tuple(b)
        if a == b:
            continue
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    paths = []
    junctions = {p for p, adj in graph.items() if len(adj) != 2}
    for start in sorted(junctions) + sorted(graph):
        while graph[start]:
            row = [start]
            a = start
            while graph[a]:
                b = min(graph[a])
                graph[a].remove(b)
                graph[b].remove(a)
                row.append(b)
                a = b
                if a == start or a in junctions:
                    break
            paths.append(np.array(row))
    return paths


def transition(first, second, count=32):
    """Resample two closed profiles by length and align cyclic starts before bridging."""

    def resample(x):
        x = np.array(x, float)
        p = np.vstack([x, x[0]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        return np.stack(
            [
                np.interp(np.linspace(0, s[-1], count, endpoint=False), s, v)
                for v in p.T
            ],
            axis=1,
        )

    integer(count, "count", 3, 512)
    a, b = map(resample, [first, second])
    b = min(
        (np.roll(v, i, axis=0) for v in (b, b[::-1]) for i in range(count)),
        key=lambda v: np.sum((v - a) ** 2),
    )
    return bridge(a, b)


def geometry_spec(mesh, slots=None):
    """Encode mesh as an inline model.compose geometry including optional face slot names."""
    mesh.validate()
    data = {
        k: getattr(mesh, k).tolist()
        for k in ("positions", "normals", "uv", "triangles")
    }
    if slots is not None:
        from .common import ident

        require(len(slots) == len(mesh.triangles), "One slot per triangle required")
        data["face_slots"] = [ident(x) for x in slots]
    return dict(shape="mesh", **data)


def add_to(writer, name, mesh, material):
    """Append one named mesh to a GLB Writer with automatic tangent splitting for normals."""
    from .surface_layout import _tangent

    if "normal" in material:
        mesh, t = _tangent(mesh)
        return writer.add(name, mesh, material, tangents=t)
    return writer.add(name, mesh, material)
