"""Re-evaluable assembly constraints and independent solid contact checks in metres."""

from graphlib import TopologicalSorter
import numpy as np
from .common import require, number
from .fracture import piece, split
from .assembly_clearance import _triangle_pair_squared
from .assembly_surface import _Surface
from .joinery import contact


def arrange(parts, rules):
    """Resolve per-axis align, flush, between and distribute constraints from current mesh bounds. Return translated copies."""
    bounds = {
        k: np.stack([v.positions.min(0), v.positions.max(0)]) for k, v in parts.items()
    }
    ops = {}
    for row in rules:
        axis = row["axis"]
        require(axis in ("x", "y", "z"), "Use x, y or z")
        a = "xyz".index(axis)
        kind = row["op"]
        require(kind in ("align", "flush", "between", "distribute"), "Unknown relation")
        many = kind == "distribute"
        ids = list(row["parts"]) if many else [row["part"]]
        refs = (
            [row["left"], row["right"]]
            if kind in ("between", "distribute")
            else [row["target"]]
        )
        require(
            ids and len(set(ids)) == len(ids) and all(k in parts for k in ids + refs),
            "Invalid part names",
        )
        for i, key in enumerate(ids):
            require((key, a) not in ops, "Conflicting constraints on same axis")
            ops[key, a] = (row, ids, i, refs)
    deps = {key: [(r, key[1]) for r in op[3]] for key, op in ops.items()}
    shift = {k: np.zeros(3) for k in parts}
    for k, a in TopologicalSorter(deps).static_order():
        if (k, a) not in ops:
            continue
        row, ids, i, refs = ops[k, a]
        kind = row["op"]
        offset = number(row.get("offset", 0), "offset")
        lo, hi = bounds[k][:, a]
        b = bounds[refs[0]][:, a]
        if kind == "align":
            anchor = row.get("anchor", "center")
            require(anchor in ("min", "center", "max"), "Invalid anchor")
            f = {"min": 0, "center": 0.5, "max": 1}[anchor]
            d = b[0] - lo + f * (b[1] - b[0] - hi + lo)
        elif kind == "flush":
            sign = row.get("side", 1)
            require(sign in (-1, 1), "side must be +1 or -1")
            d = b[1] - lo if sign == 1 else b[0] - hi
            offset *= sign
        else:
            sizes = [np.ptp(bounds[r][:, a]) for r in ids]
            gap = (bounds[refs[1]][0, a] - b[1] - sum(sizes)) / (1 + len(ids))
            require(
                gap >= -1e-10 and abs(offset) <= gap + 1e-10, "Insufficient clear span"
            )
            d = b[1] + gap * (i + 1) + sum(sizes[:i]) - lo
        shift[k][a] = d + offset
        bounds[k][:, a] += d + offset
    return {k: v.moved(shift[k]) for k, v in parts.items()}


def _inside(points, t, tol):
    # Oriented solid angle is independent of ray direction and handles cavities.
    active = points[
        np.all((points > t.min((0, 1)) + tol) & (points < t.max((0, 1)) - tol), axis=1)
    ]
    require(
        len(active) * len(t) <= 40000000, "Reduce solid probes or use a local proxy"
    )
    surface = _Surface(t)
    step = max(1, 50000 // len(t))
    best = 0.0
    for j in range(0, len(active), step):
        p = active[j : j + step]
        v = t[None] - p[:, None, None, :]
        v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-30)
        a, b, c = v.transpose(2, 0, 1, 3)
        num = (a * np.cross(b, c)).sum(-1)
        den = 1 + (a * b + b * c + c * a).sum(-1)
        inside = np.abs(np.arctan2(num, den).sum(1)) > 1.5 * np.pi
        for x in p[inside]:
            best = max(best, surface.distance(x))
    return best


def _pairs(a, b, limit):
    from scipy.spatial import cKDTree

    ca, cb = a.mean(1), b.mean(1)
    ra = np.linalg.norm(a - ca[:, None], axis=-1).max(1)
    rb = np.linalg.norm(b - cb[:, None], axis=-1).max()
    tree = cKDTree(cb)
    low, high = b.min(1), b.max(1)
    for start in range(0, len(a), 128):
        rows = tree.query_ball_point(
            ca[start : start + 128], ra[start : start + 128] + rb + limit
        )
        if not any(map(len, rows)):
            continue
        i = np.repeat(np.arange(len(rows)) + start, list(map(len, rows)))
        j = np.concatenate(rows).astype(int)
        gap = np.maximum(0, np.maximum(a[i].min(1) - high[j], low[j] - a[i].max(1)))
        keep = (gap * gap).sum(1) <= limit**2
        i, j = i[keep], j[keep]
        for k in range(0, len(i), 4096):
            u, w = i[k : k + 4096], j[k : k + 4096]
            yield u, w, np.sqrt(_triangle_pair_squared(a[u], b[w]))


def _cross(a, b, tol):
    # A segment traversing the interior of a face detects thin interlocks.
    for k in range(3):
        p = a[:, k]
        d = a[:, (k + 1) % 3] - p
        e = b[:, 1] - b[:, 0]
        f = b[:, 2] - b[:, 0]
        q = np.cross(d, f)
        det = (e * q).sum(1)
        valid = abs(det) > 1e-12 * np.linalg.norm(d, axis=1) * np.linalg.norm(
            np.cross(e, f), axis=1
        )
        det = np.where(valid, det, 1.0)
        s = p - b[:, 0]
        h = np.cross(s, e)
        u = (s * q).sum(1) / det
        v = (d * h).sum(1) / det
        t = (f * h).sum(1) / det
        if np.any(
            valid
            & (np.minimum(t, 1 - t) * np.linalg.norm(d, axis=1) > tol)
            & (u > 1e-10)
            & (v > 1e-10)
            & (u + v < 1 - 1e-10)
        ):
            return True
    return False


def _test(source, target, tol, threshold):
    a = source.positions[source.triangles]
    b = target.positions[target.triangles]
    hits = set()
    nearest = np.inf
    cross = False
    for i, j, dist in _pairs(a, b, threshold):
        nearest = min(nearest, float(dist.min()))
        hit = dist <= tol
        hits.update(j[hit].tolist())
        if hit.any() and not cross:
            x, y = a[i[hit]], b[j[hit]]
            cross = _cross(x, y, tol) or _cross(y, x, tol)

    def probes(t):
        return np.unique(np.vstack((t.reshape(-1, 3), t.mean(1))), axis=0)

    depth = _inside(probes(a), b, tol)
    reverse = _inside(probes(b), a, tol)
    # Coincident or exactly aligned faces with the same outward direction.
    if hits and not cross and not max(depth, reverse) > tol:
        n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
        depth = max(
            depth,
            _inside(
                a.mean(1) - n / np.linalg.norm(n, axis=1)[:, None] * max(2 * tol, 1e-8),
                b,
                tol,
            ),
        )
    return sorted(hits), nearest, cross or max(depth, reverse) > tol, depth


def joint(
    source,
    target,
    *,
    direction=None,
    penetration_max=0.0,
    protected_volume=None,
    wall_min=0.0,
    allowed_faces=None,
    mode="required",
    tolerance=0.00001
):
    """Audit closed meshes for contact, directed embedding, forbidden target faces and clearance from a protected solid."""
    for x in (source, target):
        piece(x)
    tol = number(tolerance, "tolerance", 1e-10)
    depth = number(penetration_max, "penetration_max", 0)
    minimum = number(wall_min, "wall_min", 0)
    require(mode in ("required", "optional", "forbidden"), "Invalid contact mode")
    require(
        not minimum or protected_volume is not None, "wall_min needs protected_volume"
    )
    require(not depth or direction is not None, "Specify insertion direction")
    faces, _, overlap, estimate = _test(source, target, tol, tol)
    issues = []
    if mode == "required" and not faces:
        issues.append("missing_contact")
    if mode == "forbidden" and (faces or overlap):
        issues.append("forbidden_contact")
    if allowed_faces is not None:
        ids = allowed_faces
        if hasattr(ids, "faces"):
            require(ids.mesh is target, "Wrong target selection")
            ids = np.flatnonzero(ids.faces)
        require(
            all(
                isinstance(i, (int, np.integer)) and 0 <= i < len(target.triangles)
                for i in ids
            ),
            "Invalid target faces",
        )
        if set(faces) - set(ids):
            issues.append("outside_patch")
    if overlap and not depth:
        issues.append("penetration")
    if depth and (overlap or faces):
        result = contact(source, target, direction, tolerance=tol)
        if result["misses"]:
            issues.append("incomplete_probes")
        estimate = max(estimate, result["penetration_m"] or 0.0)
        if estimate > depth + tol:
            issues.append("too_deep")
    clearance = None
    if protected_volume is not None:
        piece(protected_volume)
        f, g, inside, _ = _test(source, protected_volume, tol, max(tol, minimum))
        if inside or f:
            issues.append("protected_volume")
        if inside or g < minimum - tol:
            if minimum:
                issues.append("thin_wall")
        if inside or np.isfinite(g):
            clearance = 0.0 if inside else g
    return dict(
        kind="joint",
        ok=not issues,
        issues=issues,
        faces=faces,
        overlap=bool(overlap),
        sampled_depth_m=float(estimate),
        clearance_m=clearance,
    )


def trim(source, point, normal):
    """Keep the positive side of a planar cut on a closed convex part, including a fitted cap."""
    return split(source, point, normal)[0].mesh
