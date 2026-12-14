"""One reproducible audiovisual sketch. The design lives entirely in this example."""

import sys, shutil, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from amt.events import Timeline, EventStream
from amt import particles as pt, reactions as rx, foley, patina, atelier
from amt.geometry import box
from amt.material_fields import linear_to_srgb, as_image


def main(folder):
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=False)
    clock = Timeline(6, 48)
    rng = np.random.default_rng(746)
    labels = ["WOOD", "CERAMIC", "STEEL"]
    materials = ["wood", "ceramic", "steel"]
    colors = np.array([[0.91, 0.37, 0.075], [0.024, 0.68, 0.61], [0.42, 0.25, 0.96]])
    sequence = [
        (0, 0),
        (0.72, 1),
        (1.44, 2),
        (2.32, 1),
        (2.68, 0),
        (3.04, 2),
        (3.76, 0),
        (3.94, 1),
        (4.12, 2),
    ]
    birth = np.array([t for t, k in sequence])
    types = np.array([k for t, k in sequence])
    x = (types - 1) * 1.12 + rng.uniform(-0.22, 0.22, len(types))
    a = pt.ParticleSet(
        np.column_stack([x, np.full(len(x), 1.24), rng.uniform(-0.12, 0.12, len(x))]),
        birth=birth,
        lifetime=2,
    )
    plane = ([0, 0, 0], [0, 1, 0])
    frames, events = pt.simulate(
        a,
        clock.duration,
        clock.fps,
        substeps=3,
        acceleration=[0, -9, 0],
        target=plane,
        response="kill",
    )
    hits = events.filter("contact")
    for e in hits:
        e["surface_id"] = int(types[e["particle_id"]])
        e["intensity"] /= 5

    def voice(e):
        k = e["surface_id"]
        return foley.contact(
            foley.body("wood", size=0.27, support="fixed"),
            foley.body(materials[k], size=[0.85, 0.54, 0.42][k], support="suspended"),
            duration=1.1,
            seed=e["particle_id"],
            force=0.83,
        )

    mix = rx.audio_from_events(
        hits, voice, clock.duration, pan=lambda e: e["position"][0] * 0.52
    )
    dust = pt.emit(
        hits,
        count=62,
        direction="normal",
        spread=64,
        speed=rng.uniform(0.45, 3.8, 62 * len(hits)),
        seed=38,
        lifetime=rng.uniform(0.24, 0.82, 62 * len(hits)),
    )
    dust.attribute("color", colors[types[dust.attrs["parent_id"]]])
    spark, scatter = pt.simulate(
        dust,
        clock.duration,
        clock.fps,
        substeps=2,
        acceleration=[0, -10, 0],
        target=plane,
        response="deposit",
    )
    taps = scatter.filter("contact", where=lambda e: e["intensity"] > 0.65).cluster(
        0.035, 0.38, limit=24
    )
    tick = foley.contact(
        foley.body("ceramic", size=0.36), "wood", duration=0.09, force=0.41, seed=8
    )
    mix += rx.audio_from_events(
        taps,
        tick,
        clock.duration,
        gain=lambda e: min(0.16, e["intensity"] * 0.012),
        pan=lambda e: float(np.clip(e["position"][0] * 0.5, -1, 1)),
    )
    foley.export(mix, root / "mix.wav")
    envelope = rx.features(mix)["envelope"]
    print(rx.export(root / "data", spark, scatter, clock, {"envelope": envelope}))
    rx.export(root / "primary", frames, events, clock)
    grid = patina.bake(
        atelier.split(
            atelier.select(
                box([0.99, 0.16, 0.76]).moved([0, -0.08, 0]), normal=[0, 1, 0]
            )
        ),
        192,
    )
    surfaces = []
    maps = []
    for k in range(3):
        origin = [(k - 1) * 1.12, 0, 0]
        q = dict(grid, position=grid["position"] + origin)
        layer = patina.finish(192, [0.046, 0.072, 0.10], 0.61)
        grain = rng.normal(size=(192, 192))
        layer.color *= np.clip(1 + 0.12 * grain, 0.6, 1.4)[..., None]
        textures = []
        for e in [None] + [e for e in hits if e["surface_id"] == k]:
            if e is not None:
                w = rx.imprint([e], q, 0.19, softness=0.65)
                mask = np.clip(w.values * (0.85 + 0.22 * grain), 0, 1)
                layer = patina.paint(
                    layer,
                    mask,
                    color=colors[k],
                    roughness=0.22,
                    metallic=0.62,
                    height=-0.0002,
                )
            rgb = layer.color * (1.15 - 0.35 * layer.roughness[..., None])
            im = (
                as_image(linear_to_srgb(rgb))
                .transpose(Image.Transpose.TRANSPOSE)
                .resize((280, 100))
            )
            textures.append(im)
        surfaces.append(textures)
        maps.append(layer)
        patina.publish(layer, root / ("surface_" + str(k)), 0.99)
    if not shutil.which("ffmpeg"):
        return
    W, H = 1080, 608

    def font(n):
        try:
            return ImageFont.truetype("DejaVuSans.ttf", n)
        except OSError:
            return ImageFont.load_default(size=n)

    f1 = font(18)
    f2 = font(14)
    bg = Image.new("RGB", (W, H), "#0a111b")
    base = ImageDraw.Draw(bg)
    base.text((62, 38), "AMT   /   PARTICLES", font=f1, fill="#dce6e9")
    base.text(
        (1018, 38),
        "PARTICLES    +    MATERIAL    +    SOUND",
        anchor="ra",
        font=f1,
        fill="#aebdcc",
    )
    base.line((62, 80, 1018, 80), fill="#243344")
    for k in range(3):
        cx = 540 + (k - 1) * 320
        base.rounded_rectangle(
            (cx - 141, 389, cx + 141, 510), radius=8, fill="#16222f", outline="#344555"
        )
        base.text((cx, 531), labels[k], anchor="ma", font=f2, fill="#dce6ec")

    def screen(q):
        return (round(540 + q[0] * 285), round(439 - q[1] * 250 + q[2] * 132))

    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(clock.fps),
        "-i",
        "-",
        "-i",
        str(root / "mix.wav"),
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(root / "reactions.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i, t in enumerate(clock.times()):
            im = bg.copy()
            d = ImageDraw.Draw(im)
            glow = Image.new("RGB", im.size)
            gd = ImageDraw.Draw(glow)
            for k in range(3):
                cx = 540 + (k - 1) * 320
                rgb = tuple((linear_to_srgb(colors[k]) * 255).astype(int))
                stamps = [e for e in hits if e["surface_id"] == k and e["time"] <= t]
                im.paste(surfaces[k][len(stamps)], (cx - 140, 389))
                d.line((cx - 136, 490, cx + 136, 490), fill=rgb, width=2)
                if stamps:
                    e = stamps[-1]
                    age = t - e["time"]
                    u, v = screen(e["position"])
                    if age < 0.34:
                        r = int(8 + age * 250)
                        alpha = 1 - age / 0.34
                        d.ellipse(
                            (u - r, v - r * 0.42, u + r, v + r * 0.42),
                            outline=tuple(int(c * alpha) for c in rgb),
                            width=2,
                        )
                        gd.ellipse(
                            (u - 41, v - 21, u + 41, v + 21),
                            fill=tuple(int(c * alpha) for c in rgb),
                        )
            for q in frames[i]["position"]:
                u, v = screen(q)
                d.ellipse((u - 10, v - 10, u + 10, v + 10), fill="#ebd4a0")
                d.ellipse((u - 7, v - 7, u + 2, v + 2), fill="#fff8e0")
                gd.ellipse((u - 14, v - 14, u + 14, v + 14), fill="#997656")
            s = spark[i]
            for q, vel, c, age, life in zip(
                s["position"], s["velocity"], s["color"], s["age"], s["lifetime"]
            ):
                u, v = screen(q)
                a1, b = screen(q - 0.018 * vel)
                rgb = tuple(
                    (255 * linear_to_srgb(c) * (1 - (age / life) ** 2)).astype(int)
                )
                d.line((u, v, a1, b), fill=rgb, width=2)
                gd.ellipse((u - 4, v - 4, u + 4, v + 4), fill=rgb)
            from PIL import ImageChops

            im = ImageChops.add(im, glow.filter(ImageFilter.GaussianBlur(10)))
            d = ImageDraw.Draw(im)
            wave = envelope(np.linspace(t - 0.2, t + 0.2, 480))
            wave = np.minimum(23, wave * 160)
            for l, h in enumerate(wave):
                d.line(
                    (62 + l * 2, 578 - h, 62 + l * 2, 578 + h),
                    fill="#8ab0b9" if l <= 240 else "#334856",
                )
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg preview failed")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/reactions46")
