"""Offline source-first audio processing, WAV outputs; no mixer or spatial playback."""
import math
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly, butter, sosfilt
from .common import Recipe, fields, number, integer, require, sha
RATE = 48000

def load(path):
    rate, a = wavfile.read(path)
    require(8000 <= rate <= 192000, 'Unsupported sample rate')
    require(a.ndim in (1, 2) and (a.ndim == 1 or a.shape[1] in (1, 2)) and (len(a) > 1), 'Need mono/stereo WAV')
    if a.dtype.kind == 'u':
        a = (a.astype(np.float64) - 128) / 128
    elif a.dtype.kind == 'i':
        a = a.astype(np.float64) / 2 ** (a.dtype.itemsize * 8 - 1)
    else:
        a = a.astype(np.float64)
    require(np.isfinite(a).all(), 'Invalid audio samples')
    gcd = math.gcd(RATE, rate)
    return resample_poly(a, RATE // gcd, rate // gcd, axis=0) if rate != RATE else a

def normalize(a, db):
    peak = np.max(np.abs(a))
    require(peak > 1e-09, 'Silent audio')
    return a / peak * 10 ** (db / 20)

def output(ctx, name, a, db):
    a = normalize(a, db)
    pcm = np.round(np.clip(a, -1, 1) * 32767).astype('<i2')
    path = ctx.output / name
    wavfile.write(path, RATE, pcm)
    return {'file': name, 'duration_s': len(a) / RATE, 'channels': 1 if a.ndim == 1 else a.shape[1], 'peak_dbfs': float(20 * np.log10(np.max(np.abs(a)))), 'rms_dbfs': float(20 * np.log10(max(np.sqrt(np.mean(a * a)), 1e-12))), 'seam_jump': float(np.max(np.abs(a[-1] - a[0])))}

def prepare(ctx, p):
    fields(p, ('sources', 'license', 'credit', 'mono', 'peak_db', 'fade_ms', 'loop_crossfade_ms', 'trim_seconds'), ('sources', 'license'))
    require(isinstance(p['license'], str) and p['license'].strip(), 'Source license required')
    src = p['sources']
    require(isinstance(src, list) and 1 <= len(src) <= 32, '1..32 WAV sources')
    db = number(p.get('peak_db', -3), 'peak_db', -30, -0.1)
    fade = number(p.get('fade_ms', 5), 'fade_ms', 0, 1000)
    overlap = number(p.get('loop_crossfade_ms', 0), 'loop_crossfade_ms', 0, 5000)
    require(not (overlap and 'fade_ms' in p and fade), 'Loop cannot use endpoint fade')
    result = []
    prov = []
    for i, s in enumerate(src):
        path = ctx.input(s)
        a = load(path)
        prov.append({'file': s, 'sha256': sha(path)})
        a = a.mean(axis=1) if p.get('mono', False) and a.ndim == 2 else a
        if 'trim_seconds' in p:
            lo, hi = p['trim_seconds']
            lo = number(lo, 'start', 0, len(a) / RATE)
            hi = number(hi, 'end', lo + 1 / RATE, len(a) / RATE)
            a = a[round(lo * RATE):round(hi * RATE)]
            require(len(a) >= 2, 'Trimmed audio must contain at least two samples')

        def envelope(n):
            return np.linspace(0, 1, n).reshape((-1,) + (1,) * (a.ndim - 1))
        if overlap:
            n = round(overlap * RATE / 1000)
            require(1 < n < len(a) // 2, 'Loop overlap too long')
            e = envelope(n)
            a = np.concatenate((a[-n:] * (1 - e) + a[:n] * e, a[n:-n]))
        elif fade:
            n = min(len(a) // 2, round(fade * RATE / 1000))
            if n > 1:
                e = envelope(n)
                a[:n] *= e
                a[-n:] *= e[::-1]
        result.append(output(ctx, f'take_{i + 1:02}.wav', a, db))
    return {'type': 'audio', 'rate': RATE, 'loop': bool(overlap), 'takes': result, 'provenance': {'license': p['license'], 'credit': p.get('credit', ''), 'sources': prov}}

def impact(ctx, p):
    fields(p, ('style', 'duration', 'seed', 'variants', 'peak_db'), ('style',))
    style = p['style']
    profiles = {'metal': ([220, 619, 997, 1741], 0.13, 4000), 'wood': ([100, 218, 360], 0.047, 1800), 'stone': ([73, 180, 411], 0.035, 2700), 'ui': ([440, 660, 880], 0.06, 5000)}
    require(style in profiles, 'Unknown designed impact style')
    duration = number(p.get('duration', 0.5), 'duration', 0.05, 3)
    seed = integer(p.get('seed', 0), 'seed', 0, 2 ** 32 - 1)
    count = integer(p.get('variants', 3), 'variants', 1, 16)
    db = number(p.get('peak_db', -4), 'peak_db', -30, -0.1)
    rng = np.random.default_rng(seed)
    t = np.arange(round(RATE * duration)) / RATE
    freq, decay, cut = profiles[style]
    out = []
    for i in range(count):
        a = np.zeros_like(t)
        pitch = rng.uniform(0.94, 1.06)
        for j, f in enumerate(freq):
            a += np.sin(2 * np.pi * f * pitch * t) * np.exp(-t / (decay / (1 + j * 0.35))) * (0.6 / (j + 1))
        noise = sosfilt(butter(2, cut, fs=RATE, output='sos'), rng.normal(size=len(t)))
        a += noise * np.exp(-t / (decay * 0.25)) * 0.7
        a *= np.minimum(t / 0.001, 1) * np.minimum((duration - t) / 0.025, 1)
        out.append(output(ctx, f'take_{i + 1:02}.wav', a, db))
    return {'type': 'audio', 'rate': RATE, 'loop': False, 'takes': out, 'provenance': {'method': 'designed synthesis; not a field recording', 'style': style, 'seed': seed}}
RECIPES = [Recipe('audio.prepare', 'Prepare selected licensed WAV takes, resample, normalize, trim and optionally crossfade loops.', {'sources': 'local WAV list', 'license': 'required', 'mono': 'bool', 'peak_db': '-30..-.1', 'fade_ms': '0..1000', 'loop_crossfade_ms': '0..5000', 'trim_seconds': '[start,end]'}, prepare), Recipe('audio.impact', 'Designed impact/UI sound variations, not real recordings.', {'style': 'metal/wood/stone/ui', 'duration': 'seconds', 'seed': 'integer', 'variants': '1..16', 'peak_db': '-30..-.1'}, impact)]
