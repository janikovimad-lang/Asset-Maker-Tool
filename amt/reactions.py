"""Cross-domain operations on AMT particles, events, audio, Fields and materials."""

from pathlib import Path
import json
from itertools import product
import numpy as np
from scipy import signal, ndimage
from .common import require, number, integer
from .events import EventStream, Event, Curve, Timeline
from .data_core import Field
from .audio import RATE
from .audio_dsp import as_audio, read_source


def _mono(source):
    if isinstance(source, (str, Path)):
        source = read_source(Path(source))
    x = as_audio(source.mix() if hasattr(source, "mix") else source)
    return x.mean(axis=1) if x.ndim == 2 else x


def deposit(source, grid, attribute=None, mode="sum", sigma=0, decay=1):
    """Conservative linear splat into 2D/3D scalar or vector Fields. Grid coordinates follow named axes."""
    if hasattr(source, "snapshot"):
        source = source.snapshot()
    if isinstance(source, dict):
        if attribute is None:
            attribute = "mass"
        p = source["position"]
        w = source[attribute] if isinstance(attribute, str) else attribute
    else:
        if attribute is None:
            attribute = "intensity"
        p = [e["position"] for e in source]
        w = [e[attribute] for e in source] if isinstance(attribute, str) else attribute
    x = np.asarray(p, float).reshape(-1, 3)
    require(set(grid.axes) <= set("xyz"), "Use spatial axes")
    a = grid.values * number(decay, "decay", 0, 1)
    d = len(grid.axes)
    shape = np.array(a.shape[:d])
    vector = a.ndim == d + 1
    if not len(x):
        return grid.with_values(a)
    q = (x[:, ["xyz".index(k) for k in grid.axes]] - grid.origin) / grid.spacing
    require(
        np.all((q >= -1e-8) & (q <= shape - 1 + 1e-8)),
        "Sample outside deposition domain",
    )
    q = q.clip(0, shape - 1)
    i = np.floor(q).astype(int)
    r = q - i
    w = np.broadcast_to(w, (len(x),) + a.shape[d:])
    require(mode in ("sum", "mean", "max", "min", "replace"), "Unknown deposition mode")
    total = np.zeros_like(a)
    den = np.zeros(tuple(shape))
    for corner in product((0, 1), repeat=d):
        weight = np.prod(np.where(corner, r, 1 - r), axis=1)
        valid = weight > 0
        ix = tuple((i[valid] + corner).T)
        value = w[valid] * (weight[valid, None] if vector else weight[valid])
        if mode in ("sum", "mean"):
            np.add.at(total, ix, value)
            np.add.at(den, ix, weight[valid])
        elif mode == "replace":
            a[ix] = value
        else:
            (np.maximum if mode == "max" else np.minimum).at(a, ix, value)
    if mode == "mean":
        divisor = den[..., None] if vector else den
        a = np.where(divisor > 0, total / np.maximum(divisor, 1e-30), a)
    if mode == "sum":
        a += total
    if sigma:
        a = ndimage.gaussian_filter(
            a,
            [number(sigma, "sigma", 0, 100)] * d + ([0] if vector else []),
            mode="reflect",
        )
    return grid.with_values(a)


def imprint(
    events, baked, radius, attribute="intensity", mode="sum", base=None, softness=0.6
):
    """Project world-space contact footprints to UV texels. Return a scalar v,u Field."""
    from .patina import stroke

    x = baked["position"]
    m = np.zeros(x.shape[:2]) if base is None else np.array(base.values, float)
    require(mode in ("sum", "max", "min", "replace"), "Unknown stamp blend")
    for e in events:
        k = stroke(x, e["position"], e.get("radius", radius), softness)
        val = k * e[attribute]
        if mode == "sum":
            m += val
        elif mode == "replace":
            m = m * (1 - k) + val
        else:
            m = np.where(
                k > 0, (np.maximum if mode == "max" else np.minimum)(m, val), m
            )
    step = 1 / np.array(m.shape)
    return Field(m, step / 2, step, ("v", "u"))


def audio_from_events(
    events, source, duration, gain="intensity", pan=None, threshold=0
):
    """Mix a shared mono take or event callback directly at sample times. No per-particle WAVs."""
    number(threshold, "threshold", 0)
    clock = Timeline(number(duration, "duration", 0.01, 120))
    n = clock.sample(duration)
    out = np.zeros(n if pan is None else (n, 2))
    fixed = None if callable(source) else _mono(source)
    for e in events:
        if e["time"] >= duration or e["intensity"] <= threshold:
            continue
        start = clock.sample(e["time"])
        if start >= n:
            continue
        amp = gain(e) if callable(gain) else e[gain] if isinstance(gain, str) else gain
        if amp == 0:
            continue
        x = _mono(source(e)) if fixed is None else fixed
        x = x[: n - start] * amp
        if pan is not None:
            a = (number(pan(e), "pan", -1, 1) + 1) * np.pi / 4
            x = x[:, None] * [np.cos(a), np.sin(a)]
        out[start : start + len(x)] += x
    require(np.isfinite(out).all(), "Invalid gain")
    return out


def features(sound, bands=None, window=0.02, hop=0.005, sensitivity=0.12):
    """Extract audio envelope, named band amplitudes, positive spectral flux and onset events."""
    x = _mono(sound)
    n = round(number(window, "window", 0.002, 0.25) * RATE)
    h = round(number(hop, "hop", 0.0005, window) * RATE)
    freq = np.fft.rfftfreq(n, 1 / RATE)
    win = np.hanning(n)
    bands = (
        {"low": (20, 200), "mid": (200, 3000), "high": (3000, 16000)}
        if bands is None
        else bands
    )
    require(not set(bands) & {"envelope", "flux", "onsets"}, "Reserved band name")
    masks = {}
    for key, (a, b) in bands.items():
        masks[key] = (freq >= a) & (freq < b)
        require(
            0 <= a < b <= RATE / 2 and masks[key].any(),
            "Band too narrow for analysis window",
        )
    values = {k: [] for k in ["flux", "envelope", *bands]}
    prev = np.zeros(len(freq))
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, (n // 2, n)), n)[::h][
        : max(2, int(np.ceil(len(x) / h)))
    ]
    for i in range(0, len(frames), 128):
        part = frames[i : i + 128]
        spec = np.abs(np.fft.rfft(part * win, axis=1)) / win.sum()
        values["flux"].extend(
            np.maximum(0, np.diff(np.vstack([prev, spec]), axis=0)).sum(1)
        )
        prev = spec[-1]
        values["envelope"].extend(np.sqrt((part**2).mean(1)))
        for k, mask in masks.items():
            values[k].extend(np.sqrt((spec[:, mask] ** 2).sum(1)))
    t = np.arange(len(frames)) * h / RATE
    tracks = {k: Curve(np.column_stack([t, v])) for k, v in values.items()}
    flux = tracks["flux"].values
    ids = (
        signal.find_peaks(
            np.r_[0, flux, 0],
            height=number(sensitivity, "sensitivity", 0, 1) * max(flux),
            distance=max(1, round(0.025 * RATE / h)),
        )[0]
        - 1
    )
    tracks["onsets"] = EventStream(
        Event(float(t[i]), "onset", intensity=float(flux[i]))
        for i in ids
        if flux[i] > 1e-10
    )
    return tracks


def modulate(sound, track):
    """Multiply a mono audio buffer by sample-accurate scalar gain."""
    x = _mono(sound)
    g = track(np.arange(len(x)) / RATE)
    require(g.shape == x.shape, "Need scalar track")
    return x * g


def trails(frames):
    """Group XYZ history by particle ID. Use the resulting arrays with sweep or stroke."""
    paths = {}
    for frame in frames:
        for i, q in zip(frame["id"], frame["position"]):
            paths.setdefault(int(i), []).append(q)
    return {k: np.asarray(v) for k, v in paths.items()}


def instances(frame, align="velocity"):
    """Return one scaled transform per particle with local +Y aligned to the requested channel."""
    from .atelier import _unit

    q = frame["position"]
    m = np.broadcast_to(np.eye(4), (len(q), 4, 4)).copy()
    if align is not None:
        y = np.array(frame[align], float)
        y[np.linalg.norm(y, axis=1) < 1e-10] = [0, 1, 0]
        y = _unit(y)
        x = _unit(np.cross(y, np.eye(3)[np.argmin(abs(y), axis=1)]))
        m[:, :3, :3] = np.stack([x, y, np.cross(x, y)], axis=2)
    m[:, :3, :3] *= frame["size"][:, None, None]
    m[:, :3, 3] = q
    return m


def export(directory, frames, events, clock, tracks=None):
    """Publish ragged NPZ cache, event JSON and portable time metadata to a fresh folder."""
    import tempfile

    root = Path(directory)
    require(not root.exists(), "Choose a new export path")
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        dest = Path(tmp) / "data"
        dest.mkdir()
        arrays = {}
        if frames:
            keys = set(frames[0]) - {"time"}
            require(
                all(set(s) == keys | {"time"} for s in frames),
                "Inconsistent cache attributes",
            )
            require(
                not keys & {"offsets", "times", "file", "allow_pickle"},
                "Reserved channel",
            )
            arrays = {k: np.concatenate([s[k] for s in frames]) for k in keys}
            arrays["offsets"] = np.cumsum([0] + [len(s["id"]) for s in frames])
            arrays["times"] = np.array([s["time"] for s in frames])
            np.savez_compressed(dest / "particles.npz", **arrays)
        data = dict(
            schema=1,
            units="m",
            up="+Y",
            time="seconds",
            duration=clock.duration,
            fps=clock.fps,
            audio_rate=clock.audio_rate,
            events=len(events),
            frames=len(frames),
            channels={
                k: dict(shape=list(a.shape), dtype=str(a.dtype))
                for k, a in arrays.items()
            },
            tracks={
                k: dict(mode=v.mode, keys=np.column_stack([v.t, v.values]).tolist())
                for k, v in (tracks or {}).items()
            },
        )
        for name, content in [("events", list(events)), ("timeline", data)]:
            (dest / (name + ".json")).write_text(
                json.dumps(
                    content,
                    allow_nan=False,
                    default=lambda value: value.tolist(),
                    separators=(",", ":"),
                ),
                encoding="utf8",
            )
        dest.rename(root)
    return dict(
        frames=len(frames),
        events=len(events),
        alive_peak=max((len(f["id"]) for f in frames), default=0),
        directory=str(root),
    )


def sprites(frame, right=(1, 0, 0), up=(0, 1, 0), mode="billboard", stretch=0):
    """Return four XYZ corners per particle for camera-facing, normal-oriented or streak quads."""
    from .atelier import _unit

    require(mode in ("billboard", "normal", "streak"), "Invalid sprite mode")
    p = frame["position"]
    size = frame["size"][:, None] * 0.5
    a = np.broadcast_to(_unit(right), p.shape)
    b = np.broadcast_to(_unit(up), p.shape)
    n = _unit(np.cross(a, b))
    b = np.cross(n, a)
    if mode == "normal":
        m = instances(frame, "normal")
        a = m[:, :3, 0]
        b = m[:, :3, 2]
        size = np.full_like(size, 0.5)
    if mode == "streak":
        v = frame["velocity"]
        d = v - (v * n).sum(1, keepdims=True) * n
        length = np.linalg.norm(d, axis=1, keepdims=True)
        b = np.where(length > 1e-10, d / np.maximum(length, 1e-10), b)
        a = np.cross(b, n)
        b = b * (1 + stretch * length)
    if "rotation" in frame:
        theta = frame["rotation"][:, None]
        a, b = a * np.cos(theta) + b * np.sin(theta), b * np.cos(theta) - a * np.sin(
            theta
        )
    return np.stack(
        [p + size * (x * a + y * b) for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]], 1
    )


def ribbon(points, width, view=(0, 0, 1)):
    """Build a camera-oriented triangle strip as an AMT Mesh from an XYZ history."""
    from .atelier import _unit, _flat

    p = np.asarray(points, float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-10]]
    require(len(p) >= 2, "Expected a nonstationary path")
    lateral = (
        _unit(np.cross(view, np.gradient(p, axis=0)))
        * number(width, "width", 1e-9)
        * 0.5
    )
    a, b = p - lateral, p + lateral
    return _flat(
        np.concatenate(
            [np.stack([a[:-1], a[1:], b[1:]], 1), np.stack([a[:-1], b[1:], b[:-1]], 1)]
        )
    )


def statistics(frames, attribute="speed", aggregation="mean"):
    """Turn active particle count or scalar statistics over time into a Curve."""
    rows = []
    for f in frames:
        n = len(f["id"])
        if attribute == "count":
            y = n
        elif not n:
            y = 0.0
        else:
            x = (
                np.linalg.norm(f["velocity"], axis=1)
                if attribute == "speed"
                else f[attribute]
            )
            require(x.ndim == 1, "Choose a scalar channel")
            y = {"mean": np.mean, "max": np.max, "min": np.min, "sum": np.sum}[
                aggregation
            ](x)
        rows.append([f["time"], y])
    return Curve(rows)


def transform(frame, matrix):
    """Move a cached local snapshot to a rigid parent frame, including directions."""
    m = np.asarray(matrix, float)
    r = m[:3, :3]
    require(
        m.shape == (4, 4)
        and np.allclose(m[3], [0, 0, 0, 1])
        and np.allclose(r.T @ r, np.eye(3))
        and np.linalg.det(r) > 0,
        "Expected rigid transform",
    )
    out = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in frame.items()}
    out["position"] = frame["position"] @ r.T + m[:3, 3]
    for k in ("velocity", "normal"):
        if k in frame:
            out[k] = frame[k] @ r.T
    return out


def flipbook(directory, frames, draw, fps, size=128, columns=8, padding=2):
    """Render cached frames through a caller-supplied RGBA callback into an AMT atlas."""
    from .common import Context
    from .vfx_artwork import check, export as pack

    dest = Path(directory)
    integer(size, "size", 8, 1024)
    integer(columns, "columns", 1, 64)
    integer(padding, "padding", 1, 16)
    number(fps, "fps", 0.01, 1000)
    require(
        len(frames) > 0 and not dest.exists(), "Choose a new path and nonempty cache"
    )
    check(size, len(frames), columns, padding)
    images = [draw(f, size) for f in frames]
    require(
        all(im.mode == "RGBA" and im.size == (size, size) for im in images),
        "Return square RGBA images",
    )
    dest.mkdir(parents=True)
    report = pack(Context(dest.parent, dest, {}), images, columns, padding, fps)
    (dest / "atlas.json").write_text(json.dumps(report), encoding="utf8")
    return report
