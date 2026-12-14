"""Small, engine-neutral time and event operations. All times are seconds."""

from dataclasses import dataclass
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.integrate import cumulative_trapezoid
from .common import require, number, integer


@dataclass(frozen=True)
class Timeline:
    """Independent visual and audio clocks with half-open intervals."""

    duration: float
    fps: float = 60
    audio_rate: int = 48000

    def __post_init__(self):
        number(self.duration, "duration", 1e-5, 3600)
        number(self.fps, "fps", 0.01, 1000)
        integer(self.audio_rate, "audio_rate", 8000, 192000)

    def sample(self, time):
        """Nearest sample, without quantizing to a video frame."""
        return int(round(number(time, "time", 0, self.duration) * self.audio_rate))

    def frame(self, time):
        """Frame containing the instant. End time is exclusive."""
        return int(np.floor(number(time, "time", 0, self.duration) * self.fps + 1e-10))

    def times(self):
        """Video frame start times in seconds."""
        return np.arange(int(np.ceil(self.duration * self.fps - 1e-10))) / self.fps


class Event(dict):
    """JSON-compatible event. Optional world-space XYZ data and caller-defined attributes."""

    def __init__(self, time, kind="event", position=None, intensity=1.0, **attributes):
        require(isinstance(kind, str) and kind, "Expected event kind")
        super().__init__(
            time=float(number(time, "time", 0)),
            kind=kind,
            intensity=float(number(intensity, "intensity", 0)),
            **attributes
        )
        if position is not None:
            p = np.asarray(position, float)
            require(p.shape == (3,) and np.isfinite(p).all(), "Expected XYZ")
            self["position"] = p.tolist()


class EventStream(tuple):
    """Chronologically sorted events with stable order for equal timestamps."""

    def __new__(cls, rows=()):
        return super().__new__(
            cls, sorted((Event(**e) for e in rows), key=lambda e: e["time"])
        )

    def filter(self, kind=None, where=None, start=0, end=np.inf):
        """Select by kind, predicate or half-open interval."""
        return EventStream(
            e
            for e in self
            if start <= e["time"] < end
            and (kind is None or kind == e["kind"])
            and (where is None or where(e))
        )

    def cluster(self, window=0.025, radius=None, by=("kind",), limit=None):
        """Group by anchored time window and optional spatial radius. Preserve summed intensity."""
        number(window, "window", 0)
        if radius is not None:
            number(radius, "radius", 1e-12)
        groups = []
        active = {}
        for e in self:
            key = tuple(e.get(k) for k in by)
            cell = (
                tuple(np.floor(np.array(e["position"]) / radius).astype(int))
                if radius
                else ()
            )
            cells = (
                [()]
                if not radius
                else [
                    tuple(np.array(cell) + np.array(delta) - 1)
                    for delta in np.ndindex(3, 3, 3)
                ]
            )
            found = None
            for c in cells:
                candidates = active.get((key, c), [])
                candidates[:] = [
                    g for g in candidates if e["time"] - g[0]["time"] <= window
                ]
                for g in candidates:
                    if (
                        radius is None
                        or np.linalg.norm(np.subtract(g[0]["position"], e["position"]))
                        <= radius
                    ):
                        found = g
                        break
                if found is not None:
                    break
            if found is None:
                found = []
                groups.append(found)
                active.setdefault((key, cell), []).append(found)
            found.append(e)
        rows = []
        for group in groups:
            r = dict(group[0])
            w = np.array([e["intensity"] for e in group])
            r.update(
                count=len(group),
                intensity=float(sum(w)),
                peak=float(max(w)),
                end=group[-1]["time"],
            )
            if all("position" in e for e in group):
                r["position"] = np.average(
                    [e["position"] for e in group],
                    axis=0,
                    weights=w if w.sum() else None,
                ).tolist()
            rows.append(r)
        if limit is not None:
            rows = sorted(rows, key=lambda r: -r["intensity"])[
                : integer(limit, "limit", 1, 10000000)
            ]
        return EventStream(rows)

    def curve(self, duration, window=0.02, attribute="intensity", aggregation="sum"):
        """Bin events to a scalar Track. density reports occurrences per second."""
        number(duration, "duration", 1e-6)
        number(window, "window", 1e-7)
        n = max(1, int(np.ceil(duration / window - 1e-10)))
        require(n <= 2000000, "Too many bins")
        t = np.arange(n) * window
        out = np.zeros(n)
        count = np.zeros(n)
        require(
            aggregation in ("sum", "max", "mean", "density", "count", "accumulate"),
            "Unknown reducer",
        )
        for e in self:
            if e["time"] >= duration:
                break
            k = min(n - 1, int(np.floor(e["time"] / window + 1e-10)))
            count[k] += 1
            if aggregation == "max":
                out[k] = max(e[attribute], out[k]) if count[k] > 1 else e[attribute]
            elif aggregation not in ("count", "density"):
                out[k] += e[attribute]
        if aggregation == "density":
            out = count / np.minimum(window, duration - t)
        if aggregation == "count":
            out = count
        if aggregation == "mean":
            out /= np.maximum(1, count)
        if aggregation == "accumulate":
            out = out.cumsum()
        return Curve(np.column_stack([np.r_[t, duration], np.r_[out, out[-1]]]), "step")


class Curve:
    """Sampled scalar or vector track. Keys are rows of time followed by channels."""

    def __init__(self, keys, mode="linear"):
        a = np.array(keys, float)
        require(
            a.ndim == 2
            and min(a.shape) >= 2
            and np.isfinite(a).all()
            and np.all(np.diff(a[:, 0]) > 0)
            and mode in ("linear", "step"),
            "Need increasing finite keys",
        )
        self.t = a[:, 0]
        self.values = a[:, 1] if a.shape[1] == 2 else a[:, 1:]
        self.mode = mode

    def __call__(self, time):
        """Evaluate at one or more times with clamped ends."""
        x = np.asarray(time, float)
        if self.mode == "step":
            return self.values[
                (np.searchsorted(self.t, x, side="right") - 1).clip(0, len(self.t) - 1)
            ]
        if self.values.ndim == 1:
            return np.interp(x, self.t, self.values)
        return np.stack([np.interp(x, self.t, c) for c in self.values.T], -1)

    def edit(self, op, value=None, seed=0):
        """Transform keys using delay, stretch, reverse, scale, noise, power, resample, smooth, derivative, integral, loop or a callback."""
        t = self.t.copy()
        y = self.values.copy()
        if callable(op):
            y = op(y)
        elif op == "delay":
            t += value
        elif op == "stretch":
            t = t[0] + (t - t[0]) * number(value, "stretch", 1e-10)
        elif op == "reverse":
            t = t[0] + t[-1] - t[::-1]
            y = y[::-1]
        elif op == "scale":
            y *= value
        elif op == "noise":
            y += np.random.default_rng(seed).normal(size=y.shape) * value
        elif op == "power":
            y = np.sign(y) * abs(y) ** value
        elif op == "resample":
            t = np.linspace(t[0], t[-1], integer(value, "count", 2, 2000000))
            y = self(t)
        elif op == "smooth":
            require(
                np.allclose(np.diff(t), t[1] - t[0]),
                "Resample uniformly before smoothing",
            )
            y = gaussian_filter1d(
                y, number(value, "sigma", 1e-12) / (t[1] - t[0]), axis=0, mode="nearest"
            )
        elif op == "derivative":
            y = np.gradient(y, t, axis=0)
        elif op == "integral":
            y = cumulative_trapezoid(y, t, axis=0, initial=0)
        elif op == "loop":
            n = integer(value, "repeats", 1, 10000)
            require(
                n * len(t) <= 2000000
                and (self.mode == "step" or np.allclose(y[0], y[-1])),
                "Loop needs matching endpoints or step mode",
            )
            t = np.r_[
                np.concatenate([t[:-1] + i * np.ptp(t) for i in range(n)]),
                t[0] + n * np.ptp(t),
            ]
            y = np.concatenate([y[:-1]] * n + [y[-1:]])
        else:
            raise ValueError("Unknown track operation")
        return Curve(np.column_stack([t, y]), self.mode)

    def remap(self, low, high, bounds=None):
        """Clamp and map the input range into new limits, per channel."""
        a, b = (
            bounds if bounds is not None else (self.values.min(0), self.values.max(0))
        )
        require(np.all(np.asarray(b) >= a), "Inverted bounds")
        return self.edit(
            lambda y: low
            + (high - low)
            * np.clip((y - a) / np.maximum(np.subtract(b, a), 1e-12), 0, 1)
        )

    def combine(self, other, op=np.add):
        """Evaluate both curves at their union of knots and combine values."""
        t = np.union1d(self.t, other.t)
        return Curve(np.column_stack([t, op(self(t), other(t))]), self.mode)

    def triggers(self, level, kind="trigger"):
        """Find upward threshold crossings, interpolating continuous keys."""
        y = self.values
        require(y.ndim == 1, "Use a scalar curve")
        out = []
        for i in np.flatnonzero((y[1:] >= level) & (y[:-1] < level)):
            f = 1 if self.mode == "step" else (level - y[i]) / (y[i + 1] - y[i])
            out.append(
                Event(
                    self.t[i] + f * (self.t[i + 1] - self.t[i]),
                    kind,
                    intensity=abs(y[i + 1]),
                )
            )
        return EventStream(out)


Track = Curve
