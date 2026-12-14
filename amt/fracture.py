"""Offline geometry edits and explicit support relationships. XYZ metres and seconds."""

from dataclasses import dataclass
import numpy as np
from .geometry import Mesh
from .common import require, number, integer
from .atelier import _unit, _top, _edited, Selection, select
from .data_core import Field
from .events import Event, EventStream


def influence(points, path, radius, falloff=None):
    """Evaluate a radial point or swept polyline weight at arbitrary world samples."""
    from .atelier import distance

    x = np.asarray(points, float)
    p = np.asarray(path, float).reshape(-1, 3)
    require(len(p) and x.shape[-1] == 3 and np.isfinite(p).all(), "Expected XYZ path")
    d = (
        np.linalg.norm(x - p[0], axis=-1)
        if len(p) == 1
        else distance(x, np.stack([p[:-1], p[1:]], 1))
    )
    u = np.clip(d / number(radius, "radius", 1e-10), 0, 1)
    if falloff is None:
        return (1 - u) ** 2 * (1 + 2 * u)
    return np.where(u >= 1, 0, falloff(u))


def accumulate(previous, load, resistance=1, protect=0):
    """Accumulate normalized damage. Return new state and a mask of first threshold crossings."""
    old = (
        previous.values if isinstance(previous, Field) else np.asarray(previous, float)
    )

    def values(v):
        if isinstance(v, Field):
            require(
                isinstance(previous, Field)
                and (v.axes, v.origin, v.spacing, v.values.shape)
                == (
                    previous.axes,
                    previous.origin,
                    previous.spacing,
                    previous.values.shape,
                ),
                "Fields must share a grid",
            )
            return v.values
        return np.asarray(v, float)

    w, r, k = map(values, (load, resistance, protect))
    require(
        all(np.isfinite(v).all() for v in (old, w, r, k))
        and np.all((old >= 0) & (old <= 1))
        and np.all(w >= 0)
        and np.all(r > 0)
        and np.all((k >= 0) & (k <= 1)),
        "Invalid damage inputs",
    )
    new = np.minimum(1, old + w * (1 - k) / r)
    require(new.shape == old.shape, "Grid shape changed")
    broken = (old < 1) & (new >= 1)
    if isinstance(previous, Field):
        return previous.with_values(new), previous.with_values(broken, "threshold")
    return new, broken


def deform(mesh, weights, displacement, protect=None):
    """Apply scalar normal displacement or XYZ vectors with optional protected vertices."""
    from .atelier import _weld

    v = mesh.positions

    def sample(x):
        if isinstance(x, Selection):
            require(x.mesh is mesh, "Wrong mesh")
            return x.vertices.astype(float)
        if isinstance(x, Field):
            return x.sample(v, points_axes=("x", "y", "z"))
        return np.asarray(x, float)

    w = np.broadcast_to(sample(weights), (len(v),))
    d = sample(displacement)
    if d.ndim == 0:
        d = mesh.normals * d
    delta = _weld(mesh, w[:, None] * np.broadcast_to(d, v.shape))
    if protect is not None:
        z = np.broadcast_to(sample(protect), (len(v),))
        require(np.all((z >= 0) & (z <= 1)), "Protection outside 0..1")
        delta *= 1 - _weld(mesh, z, "max")[:, None]
    out = _edited(mesh, v + delta)
    return out, np.linalg.norm(delta, axis=1)


def _volume(mesh):
    t = mesh.positions[mesh.triangles] - mesh.positions.mean(0)
    return float(np.sum(np.cross(t[:, 0], t[:, 1]) * t[:, 2]) / 6)


@dataclass
class Piece:
    """Closed geometry with per-face material labels and provenance for every cut."""

    mesh: Mesh
    slots: np.ndarray
    cuts: np.ndarray

    def region(self, cut=None):
        """Select all inner faces or one numbered cut for emission and material authoring."""
        keep = self.cuts >= 0 if cut is None else self.cuts == cut
        from .atelier import _selection

        return _selection(self.mesh, keep)

    def measure(self, density=1):
        """Return signed-volume-based volume, mass and centroid for an oriented closed part."""
        m = self.mesh
        c = m.positions.mean(0)
        t = m.positions[m.triangles] - c
        vols = (np.cross(t[:, 0], t[:, 1]) * t[:, 2]).sum(1) / 6
        v = float(vols.sum())
        require(v > 0, "Need positive closed volume")
        center = c + (vols[:, None] * t.sum(1)).sum(0) / (4 * v)
        return dict(
            volume_m3=v, mass=v * number(density, "density", 0), center=center.tolist()
        )

    def spec(self):
        """Produce model.compose geometry including original and newly exposed slots."""
        from .atelier import geometry_spec

        return geometry_spec(self.mesh, self.slots.tolist())


def piece(mesh, slots=None):
    """Validate watertight oriented input after welding UV seams and preserve exterior slots."""
    mesh.validate()
    p, ix, t, e, a, count = _top(mesh)
    require(
        np.all(count == 2) and _volume(mesh) > 1e-15, "Expected closed outward mesh"
    )
    pairs = np.stack([t, np.roll(t, -1, axis=1)], -1).reshape(-1, 2)
    require(len(np.unique(pairs, axis=0)) == len(pairs), "Inconsistent face winding")
    labels = np.broadcast_to(
        np.array("outside" if slots is None else slots, dtype=object), (len(t),)
    ).copy()
    return Piece(mesh, labels, np.full(len(t), -1, int))


def _clip(part, point, n, label, tag, tile):
    m = part.mesh
    dist = (m.positions - point) @ n
    eps = 1e-10
    if dist.max() <= eps:
        return None
    if dist.min() >= -eps:
        return part
    dist[abs(dist) <= eps] = 0
    data = np.column_stack([m.positions, m.normals, m.uv])
    vertices = []
    labels = []
    tags = []
    for face, material, cut in zip(m.triangles, part.slots, part.cuts):
        h = dist[face]
        q = data[face]
        poly = []
        for i in range(3):
            j = (i + 1) % 3
            if h[i] >= 0:
                poly.append(q[i])
            if h[i] * h[j] < 0:
                l, r = (i, j) if h[i] > 0 else (j, i)
                t = h[l] / (h[l] - h[r])
                s = q[l] + (q[r] - q[l]) * t
                s[3:6] = _unit(s[3:6])
                poly.append(s)
        for i in range(1, len(poly) - 1):
            vertices.extend([poly[0], poly[i], poly[i + 1]])
            labels.append(material)
            tags.append(cut)

    def build():
        a = np.asarray(vertices)
        return Mesh(a[:, :3], a[:, 3:6], a[:, 6:], np.arange(len(a)).reshape(-1, 3))

    open_mesh = build()
    loops = select(open_mesh).boundary()
    from .planar import _domain

    require(loops, "Expected a plane crossing")
    exact = {tuple(x.round(9)): x for x in open_mesh.positions}
    rings = [np.array([exact[tuple(x)] for x in loop[::-1]]) for loop in loops]
    require(
        np.max(abs((np.concatenate(rings) - point) @ n)) < 1e-7,
        "Unexpected boundary outside cutting plane",
    )
    ring = rings[0]
    center = ring.mean(0)
    u = _unit(np.cross(n, np.eye(3)[np.argmin(abs(n))]))
    v = np.cross(-n, u)
    nxt = np.roll(ring, -1, axis=0)
    if len(rings) == 1 and np.all(np.cross(ring - center, nxt - center) @ (-n) > 1e-12):
        triangles = zip(ring, nxt, np.broadcast_to(center, ring.shape))
    else:
        triangles = _domain(rings, -n)
    for triangle in triangles:
        for x in triangle:
            vertices.append(
                np.r_[x, -n, ((x - point) @ u) / tile, ((x - point) @ v) / tile]
            )
        labels.append(label)
        tags.append(tag)
    built = build().validate()
    require(np.all(_top(built)[-1] == 2), "Unclosed cut")
    return Piece(built, np.array(labels, object), np.array(tags))


def split(source, point, normal, inside="inside", tile=0.2, time=0, intensity=1):
    """Split a closed part by a plane. Return positive part, negative part and a fracture stream."""
    obj = source if isinstance(source, Piece) else piece(source)
    n = _unit(normal)
    point = np.asarray(point, float)
    require(
        n.shape == point.shape == (3,) and np.isfinite(point).all(),
        "Expected XYZ plane",
    )
    number(tile, "tile", 1e-7)
    tag = int(obj.cuts.max()) + 1
    a, b = (_clip(obj, point, d, inside, tag, tile) for d in (n, -n))
    require(a is not None and b is not None, "Plane does not cross the interior")
    require(
        np.isclose(
            _volume(a.mesh) + _volume(b.mesh), _volume(obj.mesh), rtol=2e-6, atol=1e-13
        ),
        "Volume drift",
    )
    q = a.mesh.positions[a.mesh.triangles[a.cuts == tag]]
    areas = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2
    center = np.average(q.mean(1), axis=0, weights=areas)
    return (
        a,
        b,
        EventStream(
            [
                Event(
                    time,
                    "fracture",
                    center,
                    intensity,
                    normal=n.tolist(),
                    area_m2=float(areas.sum()),
                    cut_id=tag,
                    slot=inside,
                )
            ]
        ),
    )


def partition(source, seeds, inside="inside", tile=0.2):
    """Voronoi partition of a convex solid by supplied XYZ sites. Empty cells omitted."""
    obj = source if isinstance(source, Piece) else piece(source)
    x = np.asarray(seeds, float)
    number(tile, "tile", 1e-7)
    require(
        x.ndim == 2
        and x.shape[1] == 3
        and 2 <= len(x) <= 64
        and np.isfinite(x).all()
        and len(np.unique(x, axis=0)) == len(x),
        "Need 2..64 distinct sites",
    )
    out = {}
    offset = int(obj.cuts.max()) + 1
    for i, a in enumerate(x):
        cell = obj
        for j in np.argsort(np.linalg.norm(x - a, axis=1)):
            if j == i:
                continue
            b = x[j]
            tag = offset + min(i, int(j)) * len(x) + max(i, int(j))
            cell = _clip(cell, (a + b) * 0.5, _unit(a - b), inside, tag, tile)
            if cell is None:
                break
        if cell is not None:
            out[i] = cell
    require(
        np.isclose(
            sum(_volume(c.mesh) for c in out.values()),
            _volume(obj.mesh),
            rtol=2e-5,
            atol=1e-12,
        ),
        "Partition volume drift",
    )
    return out


def bonds(parts, strength=1):
    """Infer shared cut interfaces from one partition. Capacity equals shared area times strength."""
    seen = {}
    edges = []
    for key, obj in parts.items():
        for tag in np.unique(obj.cuts[obj.cuts >= 0]):
            tri = obj.mesh.positions[obj.mesh.triangles[obj.cuts == tag]]
            area = float(
                np.linalg.norm(
                    np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
                ).sum()
                * 0.5
            )
            normal = obj.mesh.normals[obj.mesh.triangles[obj.cuts == tag][0, 0]]
            if tag in seen:
                other, size, other_normal = seen[tag]
                # A cut inherited from the parent is exterior to this partition.
                if normal @ other_normal > 0:
                    continue
                require(
                    np.isclose(size, area, rtol=1e-4, atol=1e-10),
                    "Mismatched fracture area",
                )
                edges.append(
                    (other, key, min(size, area) * number(strength, "strength", 1e-10))
                )
            else:
                seen[tag] = key, area, normal
    return edges


class Support:
    """Weighted connectivity for arbitrary authored parts. No implicit dynamics."""

    def __init__(self, centers, links, anchors):
        self.centers = {k: np.asarray(p, float) for k, p in centers.items()}
        self.anchors = set(anchors)
        require(
            self.anchors <= self.centers.keys()
            and all(
                v.shape == (3,) and np.isfinite(v).all() for v in self.centers.values()
            ),
            "Unknown anchor or invalid center",
        )
        self.pairs = []
        caps = []
        seen = set()
        for a, b, w in links:
            key = frozenset((a, b))
            require(
                a != b and key <= self.centers.keys() and key not in seen,
                "Invalid bond",
            )
            seen.add(key)
            self.pairs.append((a, b))
            caps.append(number(w, "capacity", 1e-15))
        self.capacity = np.asarray(caps, float)
        self.damage = np.zeros(len(caps))

    def groups(self):
        """Return connected components and their current anchor status, including isolated nodes."""
        adj = {k: [] for k in self.centers}
        for (a, b), d in zip(self.pairs, self.damage):
            if d < 1:
                adj[a].append(b)
                adj[b].append(a)
        seen = set()
        groups = []
        for start in adj:
            if start in seen:
                continue
            todo = [start]
            nodes = []
            while todo:
                k = todo.pop()
                if k in seen:
                    continue
                nodes.append(k)
                seen.add(k)
                todo.extend(adj[k])
            groups.append(
                dict(parts=nodes, supported=bool(self.anchors.intersection(nodes)))
            )
        return groups

    def load(self, values, time=0):
        """Apply scalar, per-bond or callback loads. Emit only new breaks and losses of support."""
        number(time, "time", 0)
        before = {
            k for group in self.groups() if group["supported"] for k in group["parts"]
        }
        mid = np.asarray(
            [(self.centers[a] + self.centers[b]) / 2 for a, b in self.pairs]
        ).reshape(-1, 3)
        w = values(mid) if callable(values) else values
        self.damage, failed = accumulate(self.damage, w, self.capacity)
        events = [
            Event(
                time,
                "break",
                mid[i],
                float(self.capacity[i]),
                parts=list(self.pairs[i]),
            )
            for i in np.flatnonzero(failed)
        ]
        for group in self.groups():
            nodes = group["parts"]
            if not group["supported"] and before.intersection(nodes):
                events.append(
                    Event(
                        time,
                        "detach",
                        np.mean([self.centers[k] for k in nodes], axis=0),
                        parts=nodes,
                    )
                )
        return EventStream(events)


def combine(points, fields, weights=None):
    """Sum weighted XYZ vectors from grids, point callbacks or arrays in a shared frame."""
    p = np.asarray(points, float)
    require(
        p.ndim == 2 and p.shape[1] == 3 and np.isfinite(p).all() and len(fields) > 0,
        "Expected finite Nx3 and fields",
    )
    w = np.ones(len(fields)) if weights is None else np.asarray(weights, float)
    require(
        w.shape == (len(fields),) and np.isfinite(w).all(),
        "One finite weight per field",
    )
    require(
        len({x.unit for x in fields if isinstance(x, Field)}) <= 1,
        "Mismatched grid units",
    )
    out = np.zeros_like(p)
    for factor, field in zip(w, fields):
        v = (
            field.sample(p, points_axes=("x", "y", "z"))
            if isinstance(field, Field)
            else field(p) if callable(field) else field
        )
        v = np.asarray(v, float)
        require(
            v.shape in ((3,), p.shape) and np.isfinite(v).all(),
            "Expected XYZ vector samples",
        )
        out += factor * v
    return out


def transfer(rest, deformed, parts, *, attributes=None, interior=None):
    """Map rest-space pieces through a vertex deformation. Return new Pieces and parallel face attribute dictionaries."""
    from scipy.spatial import cKDTree
    from scipy.interpolate import LinearNDInterpolator

    require(
        len(parts) > 0
        and rest.positions.shape == deformed.positions.shape
        and np.array_equal(rest.triangles, deformed.triangles),
        "Source topology must match",
    )
    rest.validate()
    deformed.validate()
    fields = attributes or {}
    require(
        all(len(x) == len(rest.triangles) for x in fields.values()),
        "One attribute per source face",
    )
    tri = rest.positions[rest.triangles]
    mid = tri.mean(axis=1)
    tree = cKDTree(mid)
    radius = np.linalg.norm(tri - mid[:, None], axis=-1).max() + 1e-7
    delta = deformed.positions - rest.positions
    unique, ids, inv = np.unique(
        rest.positions, axis=0, return_index=True, return_inverse=True
    )
    require(
        np.allclose(delta, delta[ids][inv.reshape(-1)], atol=1e-7),
        "Seam displacement differs",
    )

    def locate(p):
        for j in sorted(tree.query_ball_point(p, radius)):
            a, b, c = tri[j]
            basis = np.stack([b - a, c - a], axis=1)
            u, v = np.linalg.lstsq(basis, p - a, rcond=None)[0]
            if (
                min(u, v, 1 - u - v) >= -1e-6
                and np.linalg.norm(a + basis @ [u, v] - p) <= 1e-6
            ):
                return j, np.array([1 - u - v, u, v])
        return None, None

    points, index = np.unique(
        np.vstack([x.mesh.positions for x in parts]), axis=0, return_inverse=True
    )
    moved = points.copy()
    missing = []
    for i, p in enumerate(points):
        j, b = locate(p)
        if j is None:
            missing.append(i)
        else:
            moved[i] += b @ delta[rest.triangles[j]]
    if missing:
        sampler = (
            LinearNDInterpolator(unique, delta[ids]) if interior is None else interior
        )
        moved[missing] += combine(points[missing], [sampler])
    result = []
    cursor = 0
    for part in parts:
        m = part.mesh
        pos = moved[index.reshape(-1)[cursor : cursor + len(m.positions)]]
        cursor += len(pos)
        mapped = _edited(m, pos)
        piece(mapped)
        values = {}
        if fields:
            centers = m.positions[m.triangles].mean(axis=1)
            faces = []
            for p in centers:
                j, _ = locate(p)
                faces.append(int(tree.query(p)[1]) if j is None else j)
            values = {k: np.asarray(v)[faces].copy() for k, v in fields.items()}
        result.append((Piece(mapped, part.slots.copy(), part.cuts.copy()), values))
    return result


def balance(
    source, parts, density=1, *, densities=None, removed=(0, 0), tolerance=1e-5
):
    """Check volume and mass balance of closed pieces, allowing explicit removed m³ and kg."""
    base = (source if isinstance(source, Piece) else piece(source)).measure(density)
    ds = [density] * len(parts) if densities is None else densities
    require(
        len(ds) == len(parts)
        and np.shape(removed) == (2,)
        and np.isfinite(removed).all()
        and np.min(removed) >= 0,
        "Invalid densities or losses",
    )
    tolerance = number(tolerance, "tolerance", 0)
    actual = [part.measure(d) for part, d in zip(parts, ds)]
    error = {
        key: sum(a[key] for a in actual) + float(loss) - base[key]
        for key, loss in zip(("volume_m3", "mass"), removed)
    }
    return dict(
        ok=all(abs(v) <= tolerance * max(base[k], 1e-12) for k, v in error.items()),
        error=error,
        original=base,
        parts=actual,
    )


def stress(support, loads):
    """Solve an anchored vector spring graph. Report bond forces, utilization and unsupported components without mutation."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve

    keys = list(support.centers)
    idx = {k: i for i, k in enumerate(keys)}
    require(set(loads) <= idx.keys(), "Unknown loaded part")
    active = {
        k for group in support.groups() if group["supported"] for k in group["parts"]
    }
    free = [idx[k] for k in keys if k in active and k not in support.anchors]
    forces = np.array([loads.get(k, (0, 0, 0)) for k in keys], float).reshape(-1, 3)
    require(
        forces.shape == (len(keys), 3) and np.isfinite(forces).all(),
        "Expected finite XYZ loads",
    )
    pairs = np.array([(idx[a], idx[b]) for a, b in support.pairs], int).reshape(-1, 2)
    B = coo_matrix(
        (
            np.tile([1.0, -1.0], len(pairs)),
            (np.repeat(np.arange(len(pairs)), 2), pairs.ravel()),
        ),
        shape=(len(pairs), len(keys)),
    ).tocsr()
    stiffness = support.capacity * (1 - support.damage)
    shift = np.zeros_like(forces)
    if free:
        A = B[:, free]
        shift[free] = spsolve(
            (A.T @ A.multiply(stiffness[:, None])).tocsc(), forces[free]
        )
    flow = np.linalg.norm(B @ shift, axis=1) * stiffness
    ratio = np.divide(flow, stiffness, out=np.zeros_like(flow), where=stiffness > 0)
    return dict(
        load=flow,
        utilization=ratio,
        critical=[
            support.pairs[i] for i in np.argsort(-ratio) if ratio[i] >= 1 - 1e-10
        ],
        unsupported=[k for k in keys if k not in active],
    )


def propagate(support, loads, *, exposure=1, time=0):
    """Apply one exposure to Support then redistribute forces after breaks, charging only increases in demand."""
    exposure = number(exposure, "exposure", 0)
    previous = np.zeros_like(support.damage)
    events = []
    for _ in range(len(previous) + 1):
        demand = stress(support, loads)["load"] * exposure
        before = support.damage >= 1
        events.extend(support.load(np.maximum(demand - previous, 0), time))
        previous = np.maximum(demand, previous)
        if np.array_equal(before, support.damage >= 1):
            break
    return EventStream(events)
