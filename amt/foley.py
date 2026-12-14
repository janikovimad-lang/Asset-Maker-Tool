"""Editable offline contact sounds. Mono floating point layers at 48 kHz."""

from dataclasses import dataclass, field
import numpy as np
from scipy.signal import fftconvolve
from .audio import RATE
from .audio_synthesis import PROFILES
from .audio_dsp import as_audio, band_noise, fade
from .common import require, number, integer, ident
from .foley_reference import analyze, match, search
from .foley_export import export, batch

# Frequency multiplier, relative decay and cavity contribution.
FORMS = {
    "solid": (1, 0.8, 0),
    "block": (0.84, 0.72, 0),
    "plate": (1.14, 1.35, 0.1),
    "slab": (0.67, 0.6, 0),
    "tube": (1.36, 1.48, 0.46),
    "rod": (1.68, 1.22, 0),
    "shell": (0.93, 1.32, 0.65),
    "membrane": (0.54, 0.91, 0.35),
}
ACTIONS = "impact drop bounce scrape slide drag roll crack fracture crush rattle creak tear flex".split()


@dataclass(frozen=True)
class Body:
    material: str
    form: str = "solid"
    size: float = 1.0
    thickness: float = 0.02
    support: str = "free"
    wear: float = 0.0
    roughness: float = 0.45
    fill: float = 0.0
    hollow: bool = False
    damping: float = 1.0
    modes: tuple = ()

    def __post_init__(self):
        require(
            self.material in PROFILES and self.form in FORMS, "Unknown material/form"
        )
        require(
            self.support in ("free", "fixed", "suspended")
            and type(self.hollow) is bool,
            "Invalid support/hollow",
        )
        for key, lo, hi in [
            ("size", 0.01, 100),
            ("thickness", 0.0001, 10),
            ("wear", 0, 1),
            ("roughness", 0, 1),
            ("fill", 0, 1),
            ("damping", 0.1, 10),
        ]:
            number(getattr(self, key), key, lo, hi)
        require(
            len(self.modes) <= 32
            and all(
                len(m) == 3
                and 10 <= m[0] <= 20000
                and 0 <= m[1] <= 2
                and 0.001 <= m[2] <= 8
                for m in self.modes
            ),
            "Expected modes [Hz,weight,decay_s]",
        )
        object.__setattr__(self, "modes", tuple(map(tuple, self.modes)))


def body(material, **properties):
    """Material name + optional Body fields, or an existing Body / dictionary."""
    if isinstance(material, Body):
        return Body(**{**vars(material), **properties})
    if isinstance(material, dict):
        return Body(**{**material, **properties})
    return Body(material, **properties)


def body_from_model(model, material=None, **overrides):
    """Infer dimensions from Mesh.positions or metadata with dimensions in metres."""
    data = model if isinstance(model, dict) else {}
    dims = np.sort(
        np.asarray(
            data["dimensions"] if data else np.ptp(model.positions, axis=0), float
        )
    )
    require(
        dims.shape == (3,)
        and np.isfinite(dims).all()
        and dims[0] >= 0
        and dims[-1] > 0,
        "Invalid dimensions",
    )
    form = (
        "rod"
        if dims[2] > 4 * dims[1]
        else ("plate" if dims[0] < dims[1] * 0.18 else "solid")
    )
    defaults = dict(
        size=float(np.clip(dims[-1], 0.01, 100)),
        form=form,
        thickness=float(np.clip(dims[0], 0.0001, 10)),
    )
    return body(material or data.get("material"), **{**defaults, **overrides})


@dataclass
class Sound:
    layers: dict
    spec: dict = field(default_factory=dict)

    def mix(self):
        return as_audio(sum(self.layers.values()))

    def add(self, name, buffer):
        ident(name)
        x = as_audio(buffer)
        require(
            x.ndim == 1 and len(x) == len(self.mix()), "Expected aligned mono layer"
        )
        self.layers[name] = x.copy()
        return self

    def remove(self, name):
        require(len(self.layers) > 1, "Keep one layer")
        del self.layers[name]
        return self

    def gain(self, name, db):
        self.layers[name] *= 10 ** (number(db, "db", -100, 30) / 20)
        return self

    def decay(self, name, seconds):
        self.layers[name] *= np.exp(
            -np.arange(len(self.layers[name]))
            / (RATE * number(seconds, "seconds", 0.001, 60))
        )
        return self


def _ring(b, t, rng, position, hardness):
    freqs, tau, _ = PROFILES[b.material]
    scale, sustain, cavity = FORMS[b.form]
    scale *= np.clip(b.thickness / 0.02, 0.1, 4) ** 0.17 / b.size**0.54
    sustain *= (
        b.size**0.25
        * {"free": 1, "fixed": 0.43, "suspended": 1.32}[b.support]
        / (b.damping * (1 + 2 * b.fill + b.wear))
    )
    modes = b.modes or [
        (f * scale, 0.52 / (1 + 0.43 * i), tau / (1 + 0.24 * i))
        for i, f in enumerate(freqs)
    ]
    if not b.modes and (cavity or b.hollow):
        modes.append(
            (110 / b.size**0.65, max(0.3, cavity) * (1 - 0.8 * b.fill), tau * 0.77)
        )
    out = np.zeros_like(t)
    for i, (hz, w, d) in enumerate(modes):
        if not 16 < hz < 20000:
            continue
        weight = (
            w
            * (0.28 + 0.72 * abs(np.sin(np.pi * (i + 1) * position)))
            / (1 + (hz / (900 + 10000 * hardness)) ** 2)
        )
        out += weight * np.sin(2 * np.pi * hz * t) * np.exp(-t / (d * sustain))
    return out


def detail(buffer, kind, amount=0.1, seed=0):
    """Transform any mono buffer. Use result - input for a separate residual layer."""
    x = as_audio(buffer)
    require(x.ndim == 1, "Expected mono")
    amount = number(amount, "amount", 0, 1)
    rng = np.random.default_rng(seed)
    n = len(x)
    t = np.arange(n) / RATE
    require(kind in DETAILS, "Invalid detail")
    if kind in ("flutter", "drift", "jitter", "irregularity"):
        hz = {"flutter": 7, "drift": 0.8, "jitter": 85, "irregularity": 22}[kind]
        count = max(3, int(t[-1] * hz) + 2)
        mod = np.interp(t, np.linspace(0, t[-1], count), rng.uniform(-1, 1, count))
        if kind == "irregularity":
            return x * (1 + amount * mod)
        speed = 1 + amount * 0.065 * (
            np.sin(2 * np.pi * hz * t) if kind == "flutter" else mod
        )
        samples = np.cumsum(speed) - speed[0]
        return np.interp(samples * (n - 1) / samples[-1], np.arange(n), x)
    if kind in ("surface_noise", "wear"):
        grain = band_noise(rng, n, 350, 9300)
        return x + amount * (
            abs(x) * grain * 0.3
            if kind == "surface_noise"
            else 0.18 * np.tanh(5 * x) * grain + 0.22 * np.tanh(6 * x)
        )
    count, span, decay = {
        "micro_impacts": (6, 0.05, 0.03),
        "rattle": (13, 0.25, 0.19),
        "residue": (9, 0.6, 0.27),
        "settling": (7, 0.45, 0.2),
    }[kind]
    y = x.copy()
    for j in range(count):
        u = (j + rng.uniform(0.25, 0.95)) / count
        delay = span * (1 - (1 - u) ** 1.8 if kind == "settling" else u)
        k = max(1, round(RATE * delay))
        if k < n:
            y[k:] += amount * rng.uniform(0.25, 0.75) * np.exp(-delay / decay) * x[:-k]
    return y


def contact(
    a,
    b,
    action="impact",
    force=0.75,
    angle=0,
    duration=1.2,
    seed=0,
    secondary=True,
    position=None,
    friction=None,
    contact_ms=None,
    resonance=1.0,
    brightness=1.0,
):
    """Render two objects into editable layers. Angle in degrees from the normal."""
    a, b = body(a), body(b)
    require(action in ACTIONS and type(secondary) is bool, "Invalid action/secondary")
    number(force, "force", 0.001, 1)
    number(angle, "angle", 0, 90)
    number(resonance, "resonance", 0, 4)
    number(brightness, "brightness", 0.1, 3)
    rng = np.random.default_rng(integer(seed, "seed", 0, 2**32 - 1))
    n = round(number(duration, "duration", 0.08, 12) * RATE)
    t = np.arange(n) / RATE
    spec = dict(
        a=a,
        b=b,
        action=action,
        force=force,
        angle=angle,
        duration=duration,
        seed=seed,
        secondary=secondary,
        position=position,
        friction=friction,
        contact_ms=contact_ms,
        resonance=resonance,
        brightness=brightness,
    )
    pos = (
        rng.uniform(0.15, 0.85)
        if position is None
        else number(position, "position", 0.01, 0.99)
    )
    rough = (
        (a.roughness + b.roughness) / 2
        if friction is None
        else number(friction, "friction", 0, 1)
    )
    tangent = np.sin(np.deg2rad(angle))
    hi = min(
        19000,
        brightness
        * np.sqrt(PROFILES[a.material][2][1] * PROFILES[b.material][2][1])
        * (0.48 + 0.65 * force),
    )
    hard = hi / 18000
    ms = (
        number(contact_ms, "contact_ms", 0.1, 80)
        if contact_ms is not None
        else 0.25 + 2.7 * (1 - hard * 0.8) * (1.12 - force)
    )
    attack = (
        band_noise(rng, n, min(hi * 0.3, 260), hi) * np.exp(-t / (ms * 0.002)) * 0.28
    )
    attack += band_noise(rng, n, 32, 175) * np.exp(-t / 0.031) * 0.15
    smooth = np.minimum(1, t / (ms * 0.001))
    layers = {
        "attack": attack,
        "source": _ring(a, t, rng, pos, hard) * smooth * resonance,
        "target": _ring(b, t, rng, 1 - pos * 0.61, hard) * smooth * resonance * 0.86,
    }
    sustain = {
        "scrape": (33, 0.94),
        "slide": (12, 0.34),
        "drag": (15, 0.78),
        "roll": (7, 0.46),
        "creak": (21, 0.26),
        "flex": (4, 0.18),
        "tear": (55, 0.7),
        "crush": (24, 0.5),
    }
    if action in sustain or tangent > 0 or action == "drop":
        rate, level = sustain.get(action, (14, 0.18 + 0.46 * tangent))
        u = t / duration
        phase = rate * t * (1 - 0.39 * u) + 0.05 * np.sin(28 * t)
        env = np.sin(np.pi * u) ** 0.52 if action in sustain else np.exp(-t / 0.1)
        if action in sustain:
            excitation = band_noise(rng, n, 50, max(180, hi * 0.67))
            impulse = (layers["source"] + layers["target"])[: min(n, 14400)]
            response = fftconvolve(excitation * env, impulse, mode="full")[:n]
            response /= max(0.1, np.linalg.norm(impulse))
            layers = {k: v * 0.12 for k, v in layers.items()}
        pulses = (0.5 + 0.5 * np.cos(2 * np.pi * phase)) ** (2 + rough * 5)
        grain = band_noise(
            rng, n, 65, max(160, hi * (0.16 if action == "roll" else 0.85))
        )
        texture = grain * (0.06 + 0.23 * rough) * (0.22 + pulses)
        if action in sustain:
            layers["surface"] = (
                response
                * level
                * (0.025 + 0.095 * rough)
                * (0.55 + pulses)
                * np.minimum(1, (duration - t) / min(0.12, duration * 0.25))
            )
        if action in ("creak", "flex"):
            texture += (
                0.32
                * np.sin(
                    2
                    * np.pi
                    * np.cumsum((150 + 160 * u + 40 * pulses) / a.size**0.3)
                    / RATE
                )
                * (0.25 + pulses)
            )
        layers["friction"] = detail(texture, "irregularity", 0.7, seed) * env * level
    patterns = {
        "drop": (4, 0.6),
        "bounce": (6, 0.72),
        "fracture": (23, 0.51),
        "crack": (5, 0.12),
        "crush": (32, 0.86),
        "rattle": (19, 0.88),
        "tear": (35, 0.83),
        "roll": (11, 0.82),
    }
    if action in patterns and (secondary or action != "drop"):
        count, span = patterns[action]
        bounced = action in ("drop", "bounce")
        if action in ("rattle", "fracture", "crack"):
            for v in layers.values():
                v *= 0.35 if action == "rattle" else 0.78
        events = np.zeros(n)
        count = max(2, round(count * (0.55 + 0.45 * force)))
        kernel = attack + 0.53 * (layers["source"] + layers["target"])
        for j in range(count):
            u = (j + rng.uniform(0.3, 0.96)) / count
            at = (
                1 - (1 - u) ** 1.9
                if bounced
                else (u**1.65 if action in ("crack", "fracture") else u)
            )
            k = int(n * span * at)
            rate = rng.uniform(0.96, 1.06) if bounced else rng.uniform(0.78, 2.4)
            length = min(n - k, int(n / rate), RATE if bounced else 7200)
            burst = np.interp(
                np.arange(length) * rate,
                np.arange(min(n, int(length * rate) + 2)),
                kernel[: int(length * rate) + 2],
            )
            amp = (
                0.62 ** (j + 1) if bounced else rng.uniform(0.12, 0.65) * (1 - 0.65 * u)
            )
            events[k : k + length] += fade(burst, 0.22) * amp
        layers["bounce" if bounced else "events"] = events
    wear = max(a.wear, b.wear)
    if secondary and wear:
        layers["rattle"] = detail(attack, "rattle", wear, seed) - attack
    for name, x in layers.items():
        x *= force**1.25 * (1 if name == "friction" else 1 - 0.64 * tangent)
        x[:8] *= np.linspace(0, 1, 8)
        x[-960:] *= np.linspace(1, 0, 960) ** 2
    return Sound(layers, spec)


interaction = contact


def vary(sound, count=4, force=None, consistency=0.85, seed=0):
    """Rerender the original contact specification with linked variations."""
    number(consistency, "consistency", 0, 1)
    spec = sound.spec
    require("force" in spec, "Expected contact specification")
    spread = 1 - consistency
    low, high = (
        force
        if force is not None
        else (
            max(0.001, spec["force"] * (1 - 0.3 * spread)),
            min(1, spec["force"] * (1 + 0.3 * spread)),
        )
    )
    require(0.001 <= low <= high <= 1, "Invalid force range")
    rng = np.random.default_rng(seed)
    center = spec["position"] if spec["position"] is not None else 0.45
    return [
        contact(
            **{
                **spec,
                "force": float(rng.uniform(low, high)),
                "position": float(
                    np.clip(center + rng.uniform(-spread, spread), 0.01, 0.99)
                ),
                "seed": int(rng.integers(2**32)),
            }
        )
        for _ in range(integer(count, "count", 1, 128))
    ]


def from_field(a, b, field, points, axes, seed=0, **options):
    """Map scalar field values at contact coordinates to force."""
    values = field.sample(points, points_axes=axes)
    require(values.ndim == 1 and len(values) <= 128, "Expected <=128 scalar samples")
    return [
        contact(a, b, force=float(np.clip(v, 0.001, 1)), seed=seed + i, **options)
        for i, v in enumerate(values)
    ]


DETAILS = "flutter drift jitter irregularity wear surface_noise micro_impacts rattle residue settling".split()


def sequence(events, duration):
    """Align (time_s, Sound or mono array) pairs to animation markers, retaining layers."""
    n = round(number(duration, "duration", 0.01, 120) * RATE)
    result = {}
    for i, (time, sound) in enumerate(events):
        start = round(number(time, "time", 0, duration) * RATE)
        require(
            start < n and n * (i + 1) <= RATE * 600,
            "Invalid position or sequence budget",
        )
        x = as_audio(sound.mix() if isinstance(sound, Sound) else sound)
        require(x.ndim == 1 and start + len(x) <= n, "Mono event must fit timeline")
        result[f"event_{i}"] = np.pad(x, (start, n - start - len(x)))
    require(result, "Empty sequence")
    return Sound(result)
