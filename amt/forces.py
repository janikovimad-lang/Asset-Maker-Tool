"""Portable field expressions. XYZ in metres, acceleration in m/s²."""

import numpy as np
from .common import require, vec, number, integer
from .data_core import Field
from .events import Timeline


def field(*terms):
    """Compose uniform, radial and vortex acceleration terms. Negative radial strength attracts."""
    require(0 < len(terms) <= 64, "Expected 1..64 forces")
    result = []
    for t in terms:
        require(
            isinstance(t, dict) and t.get("kind") in ("uniform", "radial", "vortex"),
            "Unknown force",
        )
        k = t["kind"]
        allowed = {"kind", "strength"}
        row = dict(kind=k, strength=number(t.get("strength", 1), "strength", -1e8, 1e8))
        if k != "radial":
            allowed.add("axis")
            a = np.array(vec(t.get("axis", [0, 1, 0]), 3, "axis", -1e8, 1e8), float)
            require(np.linalg.norm(a) > 1e-10, "Zero force axis")
            row["axis"] = (a / np.linalg.norm(a)).tolist()
        if k != "uniform":
            allowed.update(("center", "radius"))
            row.update(
                center=vec(t.get("center", [0, 0, 0]), 3, "center", -1e8, 1e8),
                radius=number(t.get("radius", 1), "radius", 1e-6, 1e8),
            )
        require(t.keys() <= allowed, "Unexpected force parameter")
        result.append(row)
    return dict(kind="forces", terms=result)


def evaluate(spec, points):
    """Sample a portable expression at N×3 points. Return N×3 accelerations."""
    x = np.asarray(points, float)
    require(
        x.ndim == 2 and x.shape[1] == 3 and np.isfinite(x).all(),
        "Expected finite N×3 points",
    )
    out = np.zeros_like(x)
    for t in field(*spec["terms"])["terms"]:
        if t["kind"] == "uniform":
            out += np.array(t["axis"]) * t["strength"]
            continue
        q = x - t["center"]
        if t["kind"] == "vortex":
            q = np.cross(t["axis"], q)
        d = np.linalg.norm(q, axis=1, keepdims=True)
        out += (
            q
            / np.maximum(d, 1e-6)
            * t["strength"]
            * np.maximum(0, 1 - d / t["radius"]) ** 2
        )
    return out


def bake(spec, low, high, shape):
    """Sample an inclusive XYZ box to a ZYX Field with XYZ components for texture upload."""
    lo, hi = [np.asarray(vec(p, 3, "corner"), float) for p in (low, high)]
    require(len(shape) == 3 and (hi > lo).all(), "Invalid grid")
    n = np.array([integer(i, "size", 2, 1024) for i in shape])
    require(n.prod() * 3 <= 16000000, "Field too large")
    x, y, z = [np.linspace(l, h, k) for l, h, k in zip(lo, hi, n)]
    xx, yy = np.meshgrid(x, y)
    p = np.column_stack([xx.ravel(), yy.ravel(), xx.ravel()])
    out = np.empty((*n[::-1], 3))
    for i, value in enumerate(z):
        p[:, 2] = value
        out[i] = evaluate(spec, p).reshape(len(y), len(x), 3)
    return Field(out, lo[::-1], ((hi - lo) / (n - 1))[::-1], ("z", "y", "x"), "m/s²")


def shader(spec, language="godot"):
    """Emit a pure amt_force(p) function for Godot, GLSL or WGSL shaders."""
    require(language in ("godot", "glsl", "wgsl"), "Unknown language")
    wg = language == "wgsl"
    v = "vec3<f32>" if wg else "vec3"

    def literal(x):
        return str(float(x))

    def vector(a):
        return v + "(" + ",".join(map(literal, a)) + ")"

    lines = [
        (
            "fn amt_force(p: vec3<f32>) -> vec3<f32> {"
            if wg
            else "vec3 amt_force(vec3 p) {"
        ),
        ("var a = " if wg else "vec3 a = ") + v + "(0.0);",
    ]
    for t in field(*spec["terms"])["terms"]:
        s = literal(t["strength"])
        if t["kind"] == "uniform":
            lines.append(f"a += {vector(t['axis'])} * {s};")
            continue
        q = "p - " + vector(t["center"])
        if t["kind"] == "vortex":
            q = f"cross({vector(t['axis'])}, {q})"
        lines.extend(
            [
                "{",
                ("let " if wg else "vec3 ") + f"q = {q};",
                ("let " if wg else "float ") + "d = length(q);",
                ("let " if wg else "float ")
                + f"w = max(0.0, 1.0 - d / {literal(t['radius'])});",
                f"a += q / max(d, 0.000001) * ({s}) * w * w;",
                "}",
            ]
        )
    return "\n".join(lines + ["return a;", "}"])


def cache(spec, positions, velocities, duration, *, fps=30, substeps=1):
    """Bake fixed population particles with compact offsets and XYZ positions, omitting unused channels."""
    integer(substeps, "substeps", 1, 256)
    times = Timeline(duration, fps).times()
    x = np.array(positions, dtype=float, copy=True)
    require(
        x.ndim == 2
        and x.shape[1] == 3
        and 0 < len(x) * len(times) <= 5000000
        and np.isfinite(x).all(),
        "Invalid positions or more than 5M samples",
    )
    v = np.broadcast_to(velocities, x.shape).astype(float).copy()
    require(np.isfinite(v).all(), "Invalid velocities")
    n = len(x)
    out = np.empty((len(times), n, 3), dtype="<f4")
    dt = 1 / (fps * substeps)
    field(*spec["terms"])
    for i in range(len(times)):
        out[i] = x
        if i + 1 < len(times):
            for _ in range(substeps):
                v += evaluate(spec, x) * dt
                x += v * dt
    require(np.isfinite(out).all(), "Particle overflow")
    return dict(
        times=times,
        offsets=np.arange(len(times) + 1, dtype=np.int32) * n,
        id=np.tile(np.arange(n, dtype=np.int32), len(times)),
        position=out.reshape(-1, 3),
    )
