"""Directed patch contact, path frames, profile generation and reusable component trees."""

from copy import deepcopy
import numpy as np
from scipy.spatial.transform import Rotation
from .common import require, integer, number, AssetError, ident
from .assembly_surface import _Surface, _frame
from .atelier import _unit, _faces, _edited, _flat, merge, bridge, select
from .mesh_tools import prism, triangulate
from .geometry import Mesh


def _basis(n):
    return _unit(np.cross(np.eye(3)[np.argmin(abs(n))], n))


def _rays(target, points, d):
    surf = _Surface(target.positions[target.triangles])
    require(
        len(points) * len(surf.a) <= 40000000,
        "Reduce contact samples or use a local target",
    )
    hits = np.full(len(points), np.nan)
    norms = np.zeros_like(points, dtype=float)
    for i, p in enumerate(points):
        try:
            _, norms[i], hits[i] = surf.project(p, d, 1e5, "front", signed=True)
        except AssetError:
            pass
    return hits, norms


def _patch(source, d, region, samples):
    keep = (
        select(source, normal=d, tolerance=25).faces if region is None else region.faces
    )
    require(
        keep.any() and (region is None or region.mesh is source),
        "Choose contact faces on source",
    )
    t = source.positions[source.triangles[keep]]
    area = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ d)
    require(area.sum() > 1e-12, "Contact patch has zero projected area")
    i = np.arange(integer(samples, "samples", 16, 4096)) + 0.5
    tri = t[np.searchsorted(np.cumsum(area) / area.sum(), i / samples)]
    u = np.sqrt((i * 0.754877666) % 1)
    v = (i * 0.569840296) % 1
    pts = (
        tri[:, 0] * (1 - u[:, None])
        + tri[:, 1] * (u * (1 - v))[:, None]
        + tri[:, 2] * (u * v)[:, None]
    )
    return np.vstack([pts, np.unique(t.reshape(-1, 3), axis=0)]), keep


def contact(
    source,
    target,
    direction=(0, -1, 0),
    region=None,
    samples=256,
    tolerance=0.0002,
    gap=0,
):
    """Signed directed clearance. Missed rays count as unsupported. Positive gaps mean air."""
    d = _unit(direction)
    pts, _ = _patch(source, d, region, samples)
    values, _ = _rays(target, pts, d)
    ok = np.isfinite(values)
    number(tolerance, "tolerance", 0)
    hit = values[ok]
    main = values[:samples]
    return dict(
        minimum_m=float(hit.min()) if len(hit) else None,
        maximum_m=float(hit.max()) if len(hit) else None,
        mean_m=float(np.nanmean(main)) if np.isfinite(main).any() else None,
        penetration_m=max(0.0, -float(hit.min())) if len(hit) else None,
        coverage=float(np.mean(abs(main - gap) <= tolerance)),
        unsupported=float(np.mean(~np.isfinite(main))),
        misses=int((~ok).sum()),
    )


def fit(
    source,
    target,
    direction=(0, -1, 0),
    region=None,
    mode="seat",
    gap=0,
    samples=256,
    tolerance=0.0002,
):
    """Propose an independent mesh by translation, rigid flush alignment or conforming vertices."""
    d = _unit(direction)
    pts, keep = _patch(source, d, region, samples)
    hits, norms = _rays(target, pts, d)
    require(
        np.isfinite(hits).all(),
        "Incomplete support. Choose another target, footprint or direction",
    )
    require(mode in ("seat", "flush", "insert", "conform"), "Unknown fitting operation")
    if mode == "conform":
        from .atelier import _weld

        active = np.zeros(len(source.positions))
        active[source.triangles[keep]] = 1
        ids = _weld(source, active, "max") > 0
        dist, _ = _rays(target, source.positions[ids], d)
        v = source.positions.copy()
        v[ids] += (dist - gap)[:, None] * d
        return _edited(source, v)
    if mode == "flush":
        t = source.positions[source.triangles[keep]]
        n = _unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]).sum(0))
        goal = -_unit(norms.mean(0))
        require(n @ goal > 0, "Incompatible surface normals")
        axis = np.cross(n, goal)
        r = Rotation.from_rotvec(
            axis
            * np.arctan2(np.linalg.norm(axis), n @ goal)
            / max(np.linalg.norm(axis), 1e-15)
        ).as_matrix()
        pivot = pts[samples:].mean(0)
        source = source.moved(-pivot).rotated(r).moved(pivot)
        hits, _ = _rays(target, (pts - pivot) @ r.T + pivot, d)
        require(
            np.isfinite(hits).all() and np.ptp(hits) <= tolerance,
            "Cannot seat rigidly within tolerance",
        )
    if mode == "insert":
        gap = -abs(gap)
    return source.moved(d * (hits.min() - gap))


def fit_inside(mesh, low, high, clearance=0, uniform=True):
    """Center and scale inside an axis-aligned envelope, with per-side clearance."""
    lo, hi = np.asarray(low), np.asarray(high)
    size = hi - lo - 2 * number(clearance, "clearance", 0)
    span = np.ptp(mesh.positions, axis=0)
    require(np.all(size > 0) and np.all(span > 0), "Empty extent")
    scale = size / span
    if uniform:
        scale = scale.min()
    v = (mesh.positions - (mesh.positions.min(0) + span / 2)) * scale + (lo + hi) / 2
    return Mesh(
        v, _unit(mesh.normals / scale), mesh.uv.copy(), mesh.triangles.copy()
    ).validate()


def between(start, end, profile):
    """Extrude a closed 2D outline precisely between endpoints in metres."""
    a, b = np.asarray(start), np.asarray(end)
    d = _unit(b - a)
    frame = _frame((a + b) / 2, d, _basis(d))
    return (
        prism(profile, float(np.linalg.norm(b - a)))
        .rotated(frame[:3, :3])
        .moved(frame[:3, 3])
    )


def frames(points, count, closed=False, up=None):
    """Equidistant rigid frames along a polyline. Local +Y follows the tangent."""
    p = np.array(points, float)
    integer(count, "count", 2, 4096)
    if closed:
        p = np.vstack([p, p[0]])
    ds = np.linalg.norm(np.diff(p, axis=0), axis=1)
    require(len(ds) and min(ds) > 1e-10, "Repeated path point")
    cum = np.r_[0, np.cumsum(ds)]
    xs = np.linspace(0, cum[-1], count, endpoint=not closed)
    i = np.searchsorted(cum, xs, side="right").clip(1, len(cum) - 1) - 1
    dirs = _unit(np.diff(p, axis=0))[i]
    return _transport(p[i] + dirs * (xs - cum[i])[:, None], dirs, up, closed)


def _transport(p, dirs, up, closed):
    z = _basis(dirs[0]) if up is None else _unit(up)
    out = []
    for point, d in zip(p, dirs):
        if out:
            prev = out[-1][:3, 1]
            axis = np.cross(prev, d)
            s = np.linalg.norm(axis)
            if s > 1e-10:
                z = Rotation.from_rotvec(axis * np.arctan2(s, prev @ d) / s).apply(z)
        m = _frame(point, d, z)
        out.append(m)
        z = m[:3, 2]
    if closed:
        a = out[0][:3, 1]
        b = out[-1][:3, 1]
        axis = np.cross(b, a)
        s = np.linalg.norm(axis)
        if s > 1e-10:
            z = Rotation.from_rotvec(axis * np.arctan2(s, b @ a) / s).apply(z)
        target = out[0][:3, 2]
        angle = np.arctan2(a @ np.cross(z, target), z @ target)
        for i, m in enumerate(out):
            m[:3, :3] = (
                m[:3, :3]
                @ Rotation.from_rotvec([0, angle * i / len(out), 0]).as_matrix()
            )
    return np.array(out)


def sweep(points, profile, closed=False, up=None, caps=True):
    """Sweep arbitrary polygon sections along exact path knots, with parallel transport."""
    p = np.asarray(points, float)
    q, faces = triangulate(profile)
    require(
        len(p) >= (3 if closed else 2) and len(p) * len(q) <= 200000,
        "Invalid sweep length",
    )
    dirs = _unit(np.diff(np.vstack([p, p[0]]) if closed else p, axis=0))
    tangents = (
        _unit(dirs + np.roll(dirs, 1, axis=0))
        if closed
        else np.vstack([dirs[0], _unit(dirs[:-1] + dirs[1:]), dirs[-1]])
    )
    mats = _transport(p, tangents, up, closed)
    rings = [m[:3, 3] + q[:, :1] * m[:3, 0] + q[:, 1:] * m[:3, 2] for m in mats]
    parts = [bridge(b, a) for a, b in zip(rings, rings[1:])]
    if closed:
        parts.append(bridge(rings[0], rings[-1]))
    elif caps:
        parts.extend([_flat(rings[0][faces]), _flat(rings[-1][faces[:, ::-1]])])
    return merge(parts)


def repeat(parts, placements, prefix="copy", overrides=None):
    """Expand a complete model.compose subtree, preserving internal attachments and sockets."""
    from scipy.spatial.transform import Rotation

    names = {ident(p["name"]) for p in parts}
    require(
        len(names) == len(parts) > 0 and 0 < len(placements) * (len(parts) + 1) <= 512,
        "Invalid subtree or count",
    )
    result = []
    ident(prefix)
    for i, m in enumerate(placements):
        key = f"{prefix}_{i}"
        matrix = np.asarray(m, float)
        r = matrix[:3, :3]
        require(
            matrix.shape == (4, 4)
            and np.allclose(matrix[3], [0, 0, 0, 1])
            and np.allclose(r.T @ r, np.eye(3))
            and np.linalg.det(r) > 0,
            "Rigid placements required",
        )
        result.append(
            dict(
                name=key,
                position=matrix[:3, 3].tolist(),
                rotation=Rotation.from_matrix(r).as_euler("xyz", degrees=True).tolist(),
            )
        )
        for raw in parts:
            child = deepcopy(raw)
            name = child["name"]
            child["name"] = ident(key + "_" + name)
            patch = (overrides or {}).get(i, {}).get(name, {})
            require(
                set(patch)
                <= {"slots", "material", "definition", "position", "rotation"},
                "Unsupported override",
            )
            child.update(deepcopy(patch))
            if "attach" in child:
                ref = child["attach"]["part"]
                require(ref in names, "External attachment")
                child["attach"]["part"] = key + "_" + ref
            elif "parent" in child:
                require(child["parent"] in names, "External parent")
                child["parent"] = key + "_" + child["parent"]
            else:
                child["parent"] = key
            result.append(child)
    return result


def diagnose(parts, links, tolerance=0.0002):
    """Report only failed author-declared joints. Never modify geometry."""
    issues = []
    for a, b in links:
        c = contact(parts[a], parts[b], tolerance=tolerance)
        if c["misses"] or c["minimum_m"] < -tolerance or c["maximum_m"] > tolerance:
            suggestion = (
                "reposition"
                if c["misses"]
                else "flush" if c["maximum_m"] - c["minimum_m"] > tolerance else "seat"
            )
            issues.append(dict(source=a, target=b, suggest=suggestion, **c))
    return dict(checked=len(links), issues=issues)


def gap_map(points, target, direction=(0, -1, 0)):
    """Signed metre gaps for a baked contact patch. NaN marks unsupported pixels."""
    p = np.asarray(points, float)
    return _rays(target, p.reshape(-1, 3), _unit(direction))[0].reshape(p.shape[:-1])


def apply_fixes(parts, approved, tolerance=0.0002):
    """Apply only selected seat or flush proposals to a copy. Reject unresolved joints."""
    fixed = parts.copy()
    for issue in approved:
        a, b, mode = (issue[k] for k in ("source", "target", "suggest"))
        require(mode in ("seat", "flush"), "Reposition unsupported parts manually")
        fixed[a] = fit(fixed[a], fixed[b], mode=mode, tolerance=tolerance)
    check = diagnose(fixed, [(r["source"], r["target"]) for r in approved], tolerance)
    require(not check["issues"], "One or more selected joints still fail after fitting")
    return fixed
