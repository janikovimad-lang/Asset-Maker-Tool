"""Small reusable descriptors for offline sound matching and parameter search."""

from pathlib import Path
import numpy as np
from scipy import signal
from .audio import RATE
from .audio_dsp import as_audio, read_source, fade
from .common import require, number, integer

EDGES = np.geomspace(20, 22000, 29)


def _mono(source):
    if isinstance(source, (str, Path)):
        source = read_source(Path(source))
    x = as_audio(source.mix() if hasattr(source, "mix") else source)
    if x.ndim == 2:
        x = x.mean(axis=1)
    require(
        len(x) >= 480 and np.max(np.abs(x)) > 1e-9,
        "Need at least 10 ms of non-silent mono audio",
    )
    return x


def analyze(source):
    """WAV, Sound or 48 kHz array to JSON-compatible spectrum and envelope."""
    x = _mono(source)
    f, p = signal.welch(x, fs=RATE, nperseg=min(4096, len(x)), detrend=False)
    bands = np.sqrt(np.histogram(f, bins=EDGES, weights=p)[0])
    require(bands.max() > 0, "No measurable band energy")
    peaks = signal.find_peaks(p)[0]
    dominant = peaks[np.argsort(-p[peaks])[:5]]
    blocks = np.add.reduceat(x * x, np.arange(0, len(x), 96)) ** 0.5
    i = int(blocks.argmax())
    active = np.flatnonzero(blocks > blocks[i] * 0.05)
    env = np.sqrt(np.add.reduceat(x * x, np.linspace(0, len(x), 65, dtype=int)[:-1]))
    return dict(
        duration=len(x) / RATE,
        attack_ms=int(2 * (i - active[0])),
        decay_ms=int(2 * (active[-1] - i)),
        dominant_hz=np.round(f[dominant], 1).tolist(),
        brightness=round(float((p * f).sum() / p.sum() / 24000), 5),
        secondary_events=int(
            len(
                signal.find_peaks(blocks[i:], distance=10, prominence=0.08 * blocks[i])[
                    0
                ]
            )
        ),
        spectrum=(bands / bands.max()).round(7).tolist(),
        envelope=(env / env.max()).round(7).tolist(),
    )


def _profile(reference):
    p = reference if isinstance(reference, dict) else analyze(reference)
    for k, n in [("spectrum", 28), ("envelope", 64)]:
        v = np.asarray(p[k], float)
        require(
            v.shape == (n,) and np.all((v >= 0) & (v <= 1)) and v.max() > 0,
            "Invalid profile " + k,
        )
    number(p["duration"], "duration", 0.01, 120)
    return p


def match(sound, reference, strength=0.75, parts=("spectrum", "envelope")):
    """Bounded spectral and envelope transfer. Returns a mono render."""
    x = _mono(sound)
    target = _profile(reference)
    original = analyze(x)
    number(strength, "strength", 0, 1)
    require(set(parts) <= {"spectrum", "envelope", "decay"}, "Unknown match part")
    if not strength:
        return x.copy()
    y = x.copy()
    if "spectrum" in parts:
        ratio = (np.array(target["spectrum"]) + 0.015) / (
            np.array(original["spectrum"]) + 0.015
        )
        bins = np.sqrt(EDGES[:-1] * EDGES[1:])
        taps = signal.firwin2(
            513,
            np.r_[0, bins, 24000],
            np.r_[1, np.clip(ratio, 0.25, 4) ** strength, 1],
            fs=RATE,
        )
        y = signal.fftconvolve(y, taps, mode="same")
    if "envelope" in parts:
        ratio = (np.array(target["envelope"]) + 0.01) / (
            np.array(analyze(y)["envelope"]) + 0.01
        )
        y *= np.interp(
            np.arange(len(y)) / len(y),
            (np.arange(64) + 0.5) / 64,
            np.clip(ratio, 0.2, 5) ** strength,
        )
    if "decay" in parts:
        delta = 1000 / max(10, target["decay_ms"]) - 1000 / max(
            10, original["decay_ms"]
        )
        y *= np.exp(np.clip(-strength * delta * np.arange(len(y)) / RATE, -3, 1.4))
    return fade(y, 0.15)


def _score(p, q):
    score = 0.0
    for key in ("spectrum", "envelope"):
        a, b = np.array(p[key]), np.array(q[key])
        score += 0.45 * float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))
    return min(
        1.0,
        score
        + 0.1 * min(p["duration"], q["duration"]) / max(p["duration"], q["duration"]),
    )


def search(sound, reference, vary=None, trials=32, keep=3, seed=0, score=None):
    """Return top candidates with render and parameters. Trial zero is baseline."""
    from .foley import contact, body

    integer(trials, "trials", 1, 512)
    integer(keep, "keep", 1, min(16, trials))
    target = _profile(reference)
    rng = np.random.default_rng(seed)
    ranges = {
        "damping": (0.4, 2.4),
        "size": (0.25, 2.0),
        "contact_ms": (0.2, 6),
        "brightness": (0.4, 1.8),
        "resonance": (0.2, 2),
        "force": (0.1, 1),
        "friction": (0, 1),
        "position": (0.05, 0.95),
    }
    if vary is None:
        vary = ["damping", "size", "contact_ms", "brightness"]
    require(set(vary) <= ranges.keys(), "Unknown search parameter")
    if isinstance(vary, dict):
        ranges.update(vary)
    best = []
    for i in range(trials):
        params = {key: float(rng.uniform(*ranges[key])) for key in vary} if i else {}
        spec = sound.spec.copy()
        for key, value in params.items():
            if key in ("damping", "size"):
                spec["a"] = body(spec["a"], **{key: value})
            else:
                spec[key] = value
        candidate = contact(**spec) if i else sound
        similarity = float((score or _score)(analyze(candidate), target))
        require(np.isfinite(similarity), "Nonfinite score")
        best.append(dict(score=similarity, params=params, sound=candidate))
        best.sort(key=lambda item: -item["score"])
        del best[keep:]
    return best
