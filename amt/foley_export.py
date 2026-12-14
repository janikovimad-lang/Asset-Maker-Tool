"""Shared-gain PCM export. Stage large batches on disk instead of holding all takes."""

import hashlib, json, tempfile
from pathlib import Path
from dataclasses import asdict
from itertools import product
import numpy as np
from scipy.io import wavfile
from .audio import RATE
from .audio_dsp import as_audio, peak_estimate, db
from .common import require, integer, number


def _peak(x):
    p = peak_estimate(x)
    require(p > 1e-9, "Silent take")
    return p


def _write(path, x, gain):
    y = np.rint(x * gain * 32767)
    require(np.max(abs(y)) <= 32767, "Clipping: reduce gain")
    wavfile.write(path, RATE, y.astype("<i2"))


def export(sound, path, peak_db=-2, normalize="individual", reference=None):
    """Write one new mono PCM16 file. Reference mode uses a common reference peak."""
    path = Path(path)
    require(
        not path.exists() and not path.is_symlink() and path.suffix.lower() == ".wav",
        "Select a new .wav path",
    )
    x = as_audio(sound.mix() if hasattr(sound, "mix") else sound)
    ceiling = 10 ** (number(peak_db, "peak_db", -60, -0.1) / 20)
    p = _peak(x)
    gain = _gain(normalize, p, p, ceiling, reference)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        _write(f, x, gain)
    return dict(file=str(path), gain_db=db(gain), peak_dbtp=db(p * gain))


def _gain(mode, p, group, ceiling, reference):
    if mode == "preserve":
        return 1.0
    if mode == "reference":
        require(reference is not None, "Provide linear reference peak")
        return min(ceiling / group, ceiling / number(reference, "reference", 1e-9, 1e9))
    require(mode in ("group", "individual"), "Unknown normalization")
    return ceiling / (group if mode == "group" else p)


def batch(
    source,
    targets,
    actions,
    forces,
    out,
    variants=1,
    seed=0,
    normalize="group",
    peak_db=-2,
    reference=None,
    **options,
):
    """Cartesian product to a fresh folder. Relative dynamics preserved by default."""
    from .foley import body, contact

    out = Path(out)
    require(not out.exists() and not out.is_symlink(), "Select a new output directory")
    integer(variants, "variants", 1, 128)
    integer(seed, "seed", 0, 2**32 - 1)
    ceiling = 10 ** (number(peak_db, "peak_db", -60, -0.1) / 20)
    total = len(targets) * len(actions) * len(forces) * variants
    require(
        1 <= total <= 4096 and total * options.get("duration", 1.2) <= 4800,
        "Invalid batch size",
    )
    source = body(source)
    targets = list(map(body, targets))
    out.parent.mkdir(parents=True, exist_ok=True)
    records = []
    seen = {}
    issues = []
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        dest = tmp / "result"
        dest.mkdir()
        for i, (b, action, f, j) in enumerate(
            product(targets, actions, forces, range(variants))
        ):
            s = contact(
                source, b, action=action, force=f, seed=(seed + i) % 2**32, **options
            )
            x = s.mix()
            p = _peak(x)
            name = f"{i+1:04}_{b.material}_{action}_{f:.3f}_{j+1:02}.wav"
            np.save(tmp / (name + ".npy"), x)
            records.append(
                dict(
                    file=name,
                    spec={
                        k: asdict(v) if k in ("a", "b") else v
                        for k, v in s.spec.items()
                    },
                    peak=p,
                )
            )
        group = max(r["peak"] for r in records)
        for r in records:
            name = r["file"]
            p = r.pop("peak")
            gain = _gain(normalize, p, group, ceiling, reference)
            src = tmp / (name + ".npy")
            x = np.load(src, allow_pickle=False)
            src.unlink()
            path = dest / name
            _write(path, x, gain)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in seen:
                issues.append(f"{name}: duplicate of {seen[digest]}")
            seen[digest] = name
            if np.max(abs(x[-960:])) > 0.35 * p:
                issues.append(f"{name}: strong tail")
            if p * gain < 1 / 32767:
                issues.append(f"{name}: near silence")
            r.update(
                gain_db=db(gain),
                peak_dbtp=db(p * gain),
                rms_dbfs=db(np.sqrt(np.mean(x * x)) * gain),
                sha256=digest,
            )
        report = dict(
            generated=total,
            warnings=len(issues),
            issues=issues[:8],
            manifest=str(out / "manifest.json"),
        )
        (dest / "manifest.json").write_text(
            json.dumps(
                dict(normalize=normalize, rate=RATE, takes=records, issues=issues),
                indent=2,
            ),
            encoding="utf8",
        )
        dest.rename(out)
    return report
