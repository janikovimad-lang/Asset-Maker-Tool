"""Small CPU perspective preview for opaque static GLBs and AMT Mesh."""

from pathlib import Path
from io import BytesIO
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from .atelier import _unit
from .common import require, integer
from .character_assets import accessor
from .animation_review import world
from .glb import read
from .geometry import Mesh
from .material_fields import srgb_to_linear, linear_to_srgb, as_image
from .patina import _pixels


def _scene(source):
    if isinstance(source, Mesh):
        return [(source, {})]
    if isinstance(source, (list, tuple)):
        return source
    doc, blob = read(source)
    images = {}
    items = []

    def texture(ref):
        i = doc["textures"][ref["index"]]["source"]
        if i not in images:
            view = doc["bufferViews"][doc["images"][i]["bufferView"]]
            off = view.get("byteOffset", 0)
            with Image.open(BytesIO(blob[off : off + view["byteLength"]])) as im:
                require(im.width * im.height <= 16777216, "Preview map too large")
                images[i] = np.asarray(im.convert("RGB")) / 255.0
        return images[i]

    for i, m in world(doc).items():
        node = doc["nodes"][i]
        if "mesh" not in node:
            continue
        require("skin" not in node, "Static preview only")
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            require(
                prim.get("mode", 4) == 4 and not prim.get("targets"),
                "Static triangles required",
            )
            attr = prim["attributes"]
            r = m[:3, :3]
            p = accessor(doc, blob, attr["POSITION"]) @ r.T + m[:3, 3]
            f = (
                accessor(doc, blob, prim["indices"]).ravel()
                if "indices" in prim
                else np.arange(len(p))
            ).reshape(-1, 3)
            uv = (
                accessor(doc, blob, attr["TEXCOORD_0"])
                if "TEXCOORD_0" in attr
                else np.zeros((len(p), 2))
            )
            if "NORMAL" in attr:
                n = _unit(accessor(doc, blob, attr["NORMAL"]) @ np.linalg.inv(r))
            else:
                from .atelier import _flat

                flat = _flat(p[f], uv[f])
                p, n, uv, f = flat.positions, flat.normals, flat.uv, flat.triangles
            mat = doc["materials"][prim["material"]] if "material" in prim else {}
            require(
                mat.get("alphaMode", "OPAQUE") == "OPAQUE", "Opaque materials required"
            )
            b = mat.get("pbrMetallicRoughness", {})
            spec = dict(
                color=b.get("baseColorFactor", [1, 1, 1, 1]),
                metallic=b.get("metallicFactor", 1),
                roughness=b.get("roughnessFactor", 1),
            )
            for src, key, k in [
                (b, "baseColorTexture", "basecolor"),
                (b, "metallicRoughnessTexture", "orm"),
                (mat, "normalTexture", "normal"),
                (mat, "occlusionTexture", "ao"),
            ]:
                if key in src:
                    spec[k] = texture(src[key])
            spec["normal_strength"] = mat.get("normalTexture", {}).get("scale", 1)
            items.append((Mesh(p, n, uv, f), spec))
    return items


def _norm(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-10)


def _sample(img, uv):
    h, w = img.shape[:2]
    x, y = (uv % 1 * [w, h] - 0.5).T
    from scipy.ndimage import map_coordinates

    def read(a):
        return map_coordinates(a, [y, x], order=1, mode="grid-wrap")

    return (
        read(img)
        if img.ndim == 2
        else np.stack([read(a) for a in np.moveaxis(img, 2, 0)], 1)
    )


def _view(items, view, size, mode, focus, zoom):
    v = _unit(view)
    right = _unit(np.cross([0, 1, 0] if abs(v[1]) < 0.98 else [0, 0, -1], v))
    up = np.cross(v, right)
    points = np.concatenate([m.positions for m, _ in items])
    center = (points.min(0) + points.max(0)) / 2 if focus is None else np.asarray(focus)
    radius = np.linalg.norm(points - center, axis=1).max()
    eye = center + v * radius * 3.6
    depth = np.full((size, size), np.inf)
    idx = np.full((size, size), -1)
    nbuf = np.zeros((size, size, 3))
    uvbuf = np.zeros((size, size, 2))
    pbuf = nbuf.copy()
    tbuf = nbuf.copy()
    bbuf = nbuf.copy()
    for j, (m, spec) in enumerate(items):
        q = m.positions - eye
        z = -q @ v
        xy = size * 0.5 + (q @ np.stack([right, -up], 1)) * (
            size * 1.52 * zoom / z[:, None]
        )
        for f in m.triangles:
            hit = _pixels(xy[f], size)
            if hit is None:
                continue
            y, x, w = hit
            w = w / z[f]
            dep = 1 / w.sum(1)
            keep = dep < depth[y, x]
            if not keep.any():
                continue
            y, x, dep = y[keep], x[keep], dep[keep]
            w = w[keep] * dep[:, None]
            depth[y, x] = dep
            idx[y, x] = j
            nbuf[y, x] = w @ m.normals[f]
            uvbuf[y, x] = w @ m.uv[f]
            pbuf[y, x] = w @ m.positions[f]
            if "normal" in spec:
                a, b, c = m.positions[f]
                u, l, h = m.uv[f]
                mat = np.array([l - u, h - u])
                if abs(np.linalg.det(mat)) > 1e-10:
                    tbuf[y, x], bbuf[y, x] = np.linalg.solve(mat, [b - a, c - a])
    if mode == "_part_ids":
        return idx
    bg = (
        np.linspace(0.075, 0.019, size)[:, None, None]
        * np.ones((1, size, 3))
        * [0.82, 0.94, 1.12]
    )
    if mode == "silhouette":
        return as_image(np.repeat((idx >= 0)[..., None], 3, axis=2))
    for j, (_, spec) in enumerate(items):
        ids = idx == j
        if not ids.any():
            continue
        uv = uvbuf[ids]
        n = _norm(nbuf[ids])
        d = _norm(eye - pbuf[ids])
        color = np.broadcast_to(
            np.array(spec.get("color", [0.48, 0.5, 0.54])[:3], float), n.shape
        ).copy()
        rough = np.full(len(n), spec.get("roughness", 0.5), float)
        metal = np.full(len(n), spec.get("metallic", 0), float)
        ao = np.ones(len(n))
        if "basecolor" in spec:
            color *= srgb_to_linear(_sample(spec["basecolor"], uv))
        if "orm" in spec:
            orm = _sample(spec["orm"], uv)
            rough *= orm[:, 1]
            metal *= orm[:, 2]
        if "ao" in spec:
            ao = _sample(spec["ao"], uv)[:, 0]
        if mode == "clay":
            color[:] = [0.59, 0.55, 0.49]
            rough[:] = 0.75
            metal[:] = 0
            ao[:] = 1
        elif "normal" in spec:
            tn = _sample(spec["normal"], uv) * 2 - 1
            tn[:, :2] *= spec.get("normal_strength", 1)
            tangent = tbuf[ids]
            tangent = _norm(tangent - n * (tangent * n).sum(1, keepdims=True))
            bit = np.cross(n, tangent)
            bit *= np.sign((bit * bbuf[ids]).sum(1, keepdims=True))
            n = _norm(tn[:, :1] * tangent + tn[:, 1:2] * bit + tn[:, 2:] * n)
        if mode == "normal":
            bg[ids] = srgb_to_linear(n * 0.5 + 0.5)
            continue
        if mode == "uv":
            bg[ids] = np.column_stack([uv % 1, (np.floor(uv * 10).sum(1) % 2) * 0.7])
            continue
        if mode == "roughness":
            bg[ids] = rough[:, None]
            continue
        if mode == "material":
            bg[ids] = color
            continue
        if mode in ("contact", "intersection"):
            require(
                "gap" in spec, "Supply a UV map of signed distances in metres via gap"
            )
            gap = _sample(np.asarray(spec["gap"]), uv).reshape(-1)
            bg[ids] = np.where(
                (gap < -0.0002)[:, None],
                [1, 0.025, 0.01],
                np.where((gap > 0.0002)[:, None], [0.1, 0.35, 1], [0.05, 0.8, 0.2]),
            )
            if mode == "intersection":
                bg[ids] = np.where(
                    (gap < -0.0002)[:, None], [1, 0.025, 0.01], [0.21, 0.23, 0.26]
                )
            colors = bg[ids]
            colors[~np.isfinite(gap)] = [0.95, 0.49, 0.01]
            bg[ids] = colors
            continue
        rough = rough[:, None].clip(0.065, 1)
        metal = metal[:, None]
        fresnel = 0.04 * (1 - metal) + color * metal
        base = color * (1 - metal)
        rgb = (0.14 + 0.09 * n[:, 1:2]) * (base + fresnel) * ao[:, None]
        for light, tint in [
            (right * -0.65 + up + v * 0.78, [1.36, 1.23, 1.09]),
            (right + up * 0.6 - v * 0.5, [0.66, 0.84, 1.1]),
            (v + right * 0.8, [0.21, 0.26, 0.35]),
        ]:
            l = _unit(light)
            h = _norm(l + d)
            nl = (n @ l).clip(0, 1)[:, None]
            nh = (n * h).sum(1, keepdims=True).clip(0, 1)
            power = np.minimum(600, 2 / (rough**4 + 0.007))
            rgb += (
                (base + fresnel * nh**power * (power + 2) / 8) * nl * tint * ao[:, None]
            )
        bg[ids] = rgb / (1 + rgb * 0.62)
    if mode in ("beauty", "clay"):
        inside = idx >= 0
        z = np.where(inside, depth, 0)
        sig = size * 0.011
        occ = gaussian_filter(z, sig) / np.maximum(
            gaussian_filter(inside.astype(float), sig), 1e-6
        )
        bg *= 1 - 0.42 * np.clip((z - occ) / radius * 12, 0, 1)[..., None]
    return as_image(linear_to_srgb(bg))


def render(
    source,
    out=None,
    views=((0.8, 0.55, 1),),
    size=384,
    mode="beauty",
    focus=None,
    zoom=1,
):
    """Preview a static opaque GLB, Mesh or list of (Mesh, material) pairs in perspective."""
    items = _scene(source)
    integer(size, "size", 64, 1536)
    require(
        items
        and 1 <= len(views) <= 8
        and sum(len(m.triangles) for m, _ in items) <= 150000,
        "Preview budget exceeded",
    )
    require(
        mode
        in (
            "beauty",
            "clay",
            "normal",
            "material",
            "uv",
            "roughness",
            "silhouette",
            "contact",
            "intersection",
        ),
        "Invalid preview mode",
    )
    views_by_name = {
        "perspective": (0.8, 0.55, 1),
        "front": (0, 0, 1),
        "back": (0, 0, -1),
        "side": (1, 0, 0),
        "top": (0, 1, 0),
    }
    require(0 < zoom <= 20, "Zoom out of range")
    internal = size * 2 if size <= 600 else size
    result = Image.new("RGB", (size * len(views), size))
    for i, v in enumerate(views):
        result.paste(
            _view(
                items,
                views_by_name[v] if isinstance(v, str) else v,
                internal,
                mode,
                focus,
                zoom,
            ).resize((size, size), Image.Resampling.LANCZOS),
            (i * size, 0),
        )
    if out is not None:
        path = Path(out)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            result.save(f, format="PNG")
    return result


def assembly(
    parts,
    links=(),
    *,
    views=((0, 0, 1), (1, 0, 0), (0.8, 0.55, 1)),
    size=96,
    tolerance=0.0002
):
    """Inspect declared directional joints and part visibility with the same camera and z-buffer as Lookdev."""
    from .joinery import diagnose

    require(
        parts and type(size) is int and 8 <= size <= 1024 and len(views) > 0,
        "Expected parts, views and 8..1024 pixels",
    )
    items = [(m, {}) for m in parts.values()]
    result = diagnose(parts, list(links), tolerance)
    result["pixels"] = {name: [] for name in parts}
    for view in views:
        require(
            np.shape(view) == (3,)
            and np.isfinite(view).all()
            and np.linalg.norm(view) > 0,
            "Invalid view direction",
        )
        ids = _view(items, view, size, "_part_ids", None, 1)
        counts = np.bincount(ids[ids >= 0], minlength=len(items))
        for name, count in zip(parts, counts):
            result["pixels"][name].append(int(count))
    result["unseen"] = [k for k, v in result["pixels"].items() if max(v) == 0]
    result["subpixel_risk"] = [k for k, v in result["pixels"].items() if 0 < max(v) < 4]
    return result
