"""Time-resolved review of decoded AMT audio. No perceptual quality claims."""

from pathlib import Path
import numpy as np
from scipy import signal
from .audio import RATE
from .audio_dsp import read_source, as_audio
from .common import require

_EDGES = [0, 80, 250, 1000, 4000, 10000, RATE // 2]


def _source(x):
    a = read_source(Path(x)) if isinstance(x, (str, Path)) else as_audio(x)
    return a.reshape(len(a), -1)


def _db(x):
    return 20 * np.log10(np.maximum(x, 1e-7))


def _spectral(a):
    size = 2048
    hop = 480
    frames = np.lib.stride_tricks.sliding_window_view(
        np.pad(a, ((size // 2, size // 2), (0, 0))), size, axis=0
    )[::hop]
    win = np.hanning(size)
    freq = np.fft.rfftfreq(size, 1 / RATE)
    starts = np.searchsorted(freq, _EDGES[:-1])
    blocks = []
    for i in range(0, len(frames), 128):
        p = (abs(np.fft.rfft(frames[i : i + 128] * win)) ** 2).mean(axis=1)
        p[:, 1:-1] *= 2
        p /= size * (win @ win)
        power = p.sum(1)
        centroid = p @ freq / np.maximum(power, 1e-18)
        tone = p.max(1) / np.maximum(power, 1e-18)
        blocks.append(
            np.column_stack([centroid, tone, np.add.reduceat(p, starts, axis=1)])
        )
    return np.vstack(blocks)


def _repeat(a):
    # Estimate lag from the strongest channel, validate it on every channel.
    if len(a) < RATE * 0.24:
        return None
    x = a[:, np.argmax(np.var(a, axis=0))]
    x = x - x.mean()
    if x @ x < 1e-10:
        return None
    n = len(x)
    sums = np.r_[0, np.cumsum(x * x)]
    lags = np.arange(round(0.12 * RATE), n // 2 + 1)
    if not len(lags):
        return None
    r = signal.correlate(x, x, method="fft")[n - 1 + lags] / np.maximum(
        np.sqrt(sums[n - lags] * np.maximum(0, sums[-1] - sums[lags])), 1e-15
    )
    k = int(lags[np.argmax(r >= r.max() - 1e-8)])
    best = (-1, 0)
    for lag in (k - 1, k, k + 1):
        u, v = a[lag:], a[:-lag]
        score = 1 - np.sum((u - v) ** 2) / max(1e-15, np.sum(u * u + v * v))
        best = max(best, (float(score), -lag))
    return dict(period_s=round(-best[1] / RATE, 6), similarity=round(best[0], 4))


def _profile(a, steps):
    f = _spectral(a)
    rms = np.sqrt(f[:, 2:].sum(1))
    active = rms > max(1e-6, rms.max() * 0.01)
    tone = float(np.median(f[active, 1])) if active.any() else 0
    variation = (
        float(np.std(f[active, 0]) / max(1, np.mean(f[active, 0])))
        if active.any()
        else 0
    )
    rows = []
    for block in np.array_split(f, min(steps, len(f))):
        power = block[:, 2:].sum(1)
        rows.append(
            [
                round(float(np.average(block[:, 0], weights=power + 1e-18)), 1),
                *np.round(_db(np.sqrt(block[:, 2:].mean(0))), 1).tolist(),
            ]
        )
    repeat = _repeat(a)
    flags = []
    if not active.any():
        flags.append("silence")
    if tone > 0.36 and variation < 0.08 and len(a) >= RATE * 0.2:
        flags.append("stable_narrow_tone")
    if repeat and repeat["similarity"] > 0.94:
        flags.append("periodic_waveform")
    return dict(
        duration_s=len(a) / RATE,
        peak_dbfs=round(float(_db(abs(a).max())), 2),
        band_edges_hz=_EDGES,
        columns="centroid_hz then band RMS dBFS",
        timeline=rows,
        tonal_fraction=round(tone, 4),
        centroid_cv=round(variation, 4),
        repeat=repeat,
        flags=flags,
    )


def timeline(source, *, reference=None, steps=12, loop=False):
    """Measure spectral evolution, stable tones, waveform repetition and optional seam and reference differences."""
    require(type(steps) is int and 1 <= steps <= 256, "Expected 1..256 time bins")
    a = _source(source)
    result = _profile(a, steps)
    if loop:
        jump = abs(a[-1] - a[0])
        delta = np.diff(a, axis=0)
        slope = abs(delta[0] - delta[-1])
        scale = np.maximum(1e-5, np.sqrt(np.mean(delta**2, axis=0)))
        result["seam"] = dict(
            jump=jump.tolist(),
            slope_jump=slope.tolist(),
            relative_jump=(jump / scale).tolist(),
        )
        if np.any((jump > 4 * scale) & (jump > 0.001)) or np.any(
            (slope > 6 * scale) & (slope > 0.002)
        ):
            result["flags"].append("loop_discontinuity")
    if reference is not None:
        ref = _profile(_source(reference), steps)

        def aligned(x):
            rows = np.array(x["timeline"])
            return np.stack(
                [
                    np.interp(np.linspace(0, 1, steps), np.linspace(0, 1, len(c)), c)
                    for c in rows.T
                ],
                1,
            )

        diff = aligned(result) - aligned(ref)
        result["reference"] = dict(
            duration_ratio=result["duration_s"] / ref["duration_s"],
            centroid_mae_hz=round(float(abs(diff[:, 0]).mean()), 1),
            band_delta_db=np.round(diff[:, 1:].mean(0), 2).tolist(),
            trajectory_mae_db=round(float(abs(diff[:, 1:]).mean()), 2),
        )
    return result
