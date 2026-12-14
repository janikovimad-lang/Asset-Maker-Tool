"""Surface-space material masks, texture projection and UV baking for AMT."""

import numpy as np
from scipy.ndimage import map_coordinates, distance_transform_edt
from .common import require, integer, number
from .data_core import Field
from .material_fields import Surface, smoothstep, height_normal
from .atelier import _unit, distance, _top
from .assembly_surface import _Surface


def _pixels(xy, size):
    lo = np.maximum(np.ceil(xy.min(0)).astype(int), 0)
    hi = np.minimum(np.floor(xy.max(0)).astype(int), size - 1)
    if np.any(hi < lo):
        return None
    a, b, c = xy
    u, v = b - a, c - a
    det = u[0] * v[1] - u[1] * v[0]
    if abs(det) < 1e-10:
        return None
    y, x = np.mgrid[lo[1] : hi[1] + 1, lo[0] : hi[0] + 1]
    dx = x - a[0]
    dy = y - a[1]
    s = (dx * v[1] - dy * v[0]) / det
    t = (dy * u[0] - dx * u[1]) / det
    w = np.stack([1 - s - t, s, t], axis=-1)
    ok = w.min(-1) >= -1e-8
    return y[ok], x[ok], w[ok]


def bake(mesh, size=256, values=None):
    """Rasterize unique 0..1 UVs to position, normal, coverage and optional vertex data."""
    integer(size, "size", 8, 2048)
    uv = mesh.uv
    require(np.all((uv >= -1e-8) & (uv <= 1 + 1e-8)), "Use a unique 0..1 UV chart")
    arrays = {"position": mesh.positions, "normal": mesh.normals, **(values or {})}
    out = {k: np.zeros((size, size) + np.shape(v)[1:]) for k, v in arrays.items()}
    valid = np.zeros((size, size), bool)
    for f in mesh.triangles:
        r = _pixels(uv[f] * size - 0.5, size)
        if r is None:
            continue
        y, x, w = r
        require(
            not np.any(valid[y, x] & (w.min(1) > 1e-7)),
            "Overlapping UV islands. Split the surfaces or unwrap.",
        )
        valid[y, x] = True
        for k, v in arrays.items():
            out[k][y, x] = w @ np.asarray(v)[f]
    require(valid.any(), "No mapped texels")
    if not valid.all():
        idx = tuple(
            distance_transform_edt(~valid, return_distances=False, return_indices=True)
        )
        out = {k: v[idx] for k, v in out.items()}
    out["normal"] = _unit(out["normal"])
    out["valid"] = valid
    return out


def mask(values, low=0, high=1, invert=False):
    """Smoothly map physical samples to a unitless AMT Field at UV texel centres."""
    v = np.asarray(values, float)
    require(v.ndim == 2 and high > low, "Need a 2D array and increasing range")
    a = smoothstep(low, high, v)
    step = 1 / np.array(a.shape)
    return Field(1 - a if invert else a, step / 2, step, ("v", "u"))


def edge_map(mesh, points, angle=30, side="both", radius=None):
    """World-space distance to dihedrals or accumulated bends across a rounded strip."""
    p, ix, t, e, a, c = _top(mesh)
    require(side in ("both", "convex", "concave", "boundary"), "Invalid side")
    sharp = {"both": abs(a), "convex": a, "concave": -a, "boundary": 180 * (c == 1)}[
        side
    ]
    if side in ("convex", "concave"):
        sharp = np.where(c == 2, sharp, 0)
    if radius is not None and side != "boundary":
        from scipy.spatial import cKDTree

        active = np.flatnonzero(sharp > 1e-4)
        mid = p[e[active]].mean(1)
        vectors = _unit(p[e[active, 1]] - p[e[active, 0]])
        scores = sharp.copy()
        tree = cKDTree(mid)
        for i, q in enumerate(mid):
            ids = tree.query_ball_point(q, radius)
            scores[active[i]] = sharp[active[ids]][
                abs(vectors[ids] @ vectors[i]) > 0.95
            ].sum()
        sharp = scores
    segments = p[e[sharp >= angle]]
    require(len(segments) > 0, "No matching edges")
    return distance(points, segments)


def proximity(points, target):
    """Exact triangle distance for local points, using closest-surface queries."""
    x = np.asarray(points, float)
    s = _Surface(target.positions[target.triangles])
    require(x.size // 3 * len(s.a) <= 50000000, "Use a smaller patch")
    return np.array([s.distance(q) for q in x.reshape(-1, 3)]).reshape(x.shape[:-1])


def stroke(points, curve, radius, softness=0.3):
    """Stamp one point or a polyline onto arbitrary world samples."""
    c = np.asarray(curve, float).reshape(-1, 3)
    number(softness, "softness", 1e-6, 1)
    number(radius, "radius", 1e-9)
    d = (
        np.linalg.norm(points - c[0], axis=-1)
        if len(c) == 1
        else distance(points, np.stack([c[:-1], c[1:]], 1))
    )
    return 1 - smoothstep(radius * (1 - softness), radius, d)


def project(
    image,
    points,
    mode="planar",
    normal=None,
    origin=(0, 0, 0),
    scale=1,
    axes="xy",
    sharpness=4,
):
    """Sample a linear image in world space. Decal uses a bounded planar projection."""
    img = np.asarray(image, float)
    p = (np.asarray(points) - origin) / number(scale, "scale", 1e-9)
    require(img.ndim in (2, 3) and np.isfinite(img).all(), "Invalid image")

    def sample(u, v):
        coord = np.stack([(1 - v) * img.shape[0] - 0.5, u * img.shape[1] - 0.5])

        def read(x):
            data = map_coordinates(
                x, coord, order=1, mode="nearest" if mode == "decal" else "grid-wrap"
            )
            return (
                np.where((u >= 0) & (u <= 1) & (v >= 0) & (v <= 1), data, 0)
                if mode == "decal"
                else data
            )

        return (
            read(img)
            if img.ndim == 2
            else np.stack([read(c) for c in np.moveaxis(img, -1, 0)], -1)
        )

    x, y, z = np.moveaxis(p, -1, 0)
    if mode in ("planar", "decal"):
        a, b = ["xyz".index(k) for k in axes]
        return sample(p[..., a], p[..., b])
    if mode in ("spherical", "cylindrical"):
        return sample(
            0.5 + np.arctan2(z, x) / (2 * np.pi),
            y if mode == "cylindrical" else 0.5 + np.arcsin(_unit(p)[..., 1]) / np.pi,
        )
    require(mode == "triplanar" and normal is not None, "Need triplanar normals")
    w = abs(_unit(normal)) ** sharpness
    w = w / w.sum(-1, keepdims=True)
    return sum(
        sample(u, v) * (w[..., i, None] if img.ndim == 3 else w[..., i])
        for i, (u, v) in enumerate([(z, y), (x, z), (x, y)])
    )


def paint(surface, weight, **channels):
    """Blend any subset of linear color, ao, metallic, roughness and height in metres."""
    w = weight.values if isinstance(weight, Field) else np.asarray(weight, float)
    require(
        w.shape == surface.roughness.shape and np.all((w >= 0) & (w <= 1)),
        "Invalid mask",
    )
    data = vars(surface).copy()
    for name, value in channels.items():
        require(
            name in ("color", "height", "roughness", "ao", "metallic"),
            "Unknown channel",
        )
        old = data[name] if data[name] is not None else np.zeros_like(w)
        q = w[..., None] if name == "color" else w
        data[name] = old * (1 - q) + np.broadcast_to(value, old.shape) * q
    if "height" in channels:
        data["normal"] = None
    return Surface(**data)


def finish(size, color, roughness=0.55, metallic=0):
    """Create a square editable linear Surface for masked layering."""
    n = integer(size, "size", 8, 2048)
    return Surface(
        np.broadcast_to(np.array(color, float), (n, n, 3)).copy(),
        np.full((n, n), roughness, float),
        np.full((n, n), metallic, float),
        np.ones((n, n)),
        np.zeros((n, n)),
    )


def atlas(mesh, padding=0.017):
    """Pack six dominant-axis projections for convex objects with distinct face UVs."""
    from .atelier import _faces, Mesh

    number(padding, "padding", 0, 0.45)
    f = mesh.triangles
    n = _faces(mesh)
    ax = abs(n).argmax(1)
    p = mesh.positions[f]
    v = mesh.positions
    span = np.ptp(v, axis=0)
    q = (p - v.min(0)) / np.maximum(span, 1e-10)
    uv = np.empty((len(f), 3, 2))
    for k in range(3):
        ids = ax == k
        a = q[ids][..., [(k + 1) % 3, (k + 2) % 3]]
        neg = n[ids, k] < 0
        a[neg, :, 0] = 1 - a[neg, :, 0]
        a = padding + (1 - 2 * padding) * a
        a[:, :, 0] = (a[:, :, 0] + k) / 3
        a[:, :, 1] = (a[:, :, 1] + neg[:, None]) / 2
        uv[ids] = a
    return Mesh(
        p.reshape(-1, 3),
        mesh.normals[f].reshape(-1, 3),
        uv.reshape(-1, 2),
        np.arange(f.size).reshape(-1, 3),
    ).validate()


def transfer(source, values, points, direction, max_distance=1.0):
    """Ray-transfer scalar or RGB vertex data with barycentric interpolation and hit mask."""
    from .common import AssetError

    tri = source.positions[source.triangles]
    s = _Surface(tri)
    d = _unit(direction)
    inputs = np.asarray(values)
    x = np.asarray(points)
    flat = x.reshape(-1, 3)
    require(
        len(flat) * len(tri) <= 12000000 and len(inputs) == len(source.positions),
        "Invalid transfer budget or channel",
    )
    out = np.zeros((len(flat),) + inputs.shape[1:])
    valid = np.zeros(len(flat), bool)
    a, b, c = np.moveaxis(tri, 1, 0)
    u, v = b - a, c - a
    h = np.cross(d, v)
    det = (u * h).sum(1)
    good = abs(det) > 1e-12
    det = np.where(good, det, 1)
    for i, o in enumerate(flat):
        r = o - a
        l = (r * h).sum(1) / det
        z = np.cross(r, u)
        k = z @ d / det
        t = (z * v).sum(1) / det
        ok = (
            good
            & (l >= -1e-8)
            & (k >= -1e-8)
            & (k + l <= 1 + 1e-8)
            & (t >= 0)
            & (t <= max_distance)
        )
        if not ok.any():
            continue
        j = np.argmin(np.where(ok, t, np.inf))
        valid[i] = True
        out[i] = np.array([1 - l[j] - k[j], l[j], k[j]]) @ inputs[source.triangles[j]]
    return out.reshape(x.shape[:-1] + inputs.shape[1:]), valid.reshape(x.shape[:-1])


def publish(surface, directory, tile):
    """Bake editable PBR maps to a new directory and return an AMT Writer material."""
    from pathlib import Path
    from .common import Context

    dest = Path(directory)
    dest.mkdir(parents=True, exist_ok=False)
    meta = surface.publish(
        Context(dest.parent, dest, {}), tile, dict(method="masked procedural surface")
    )
    return dict(
        color=[1] * 4,
        roughness=1,
        metallic=1,
        **{k: str(dest / v) for k, v in meta["maps"].items()}
    )
