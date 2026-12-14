"""One original portable radio. Dimensions are metres. Run from source root."""

from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from amt import atelier as g, patina as p, joinery as j, lookdev
from amt.geometry import box, cylinder, rotation_xyz
from amt.glb import Writer

from amt.material_fields import periodic_noise


def main(folder):
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=False)
    w = Writer()
    rng = np.random.default_rng(42)

    def add(name, m, s):
        return g.add_to(w, name, m, s)

    def solid(rgb, metal=0.0, rough=0.45):
        return dict(color=[*rgb, 1], metallic=metal, roughness=rough)

    brass = solid([0.80, 0.46, 0.165], 0.64, 0.32)
    dark = solid([0.017, 0.022, 0.023], 0.1, 0.38)
    gum = solid([0.046, 0.028, 0.017], 0, 0.7)
    ivory = solid([0.88, 0.75, 0.49], 0.05, 0.34)
    red = solid([0.86, 0.104, 0.032])

    def painted(name, surface, tile):
        return p.publish(surface, root / name, tile)

    def piece(name, dims, pos, mat, r=0):
        add(name, box(list(dims), r, 2).moved(pos), mat)

    def disc(name, r, h, pos, mat):
        add(name, cylinder(r, h, 32).rotated(rotation_xyz([90, 0, 0])).moved(pos), mat)

    # Use the same coordinates for the enamel, scratches and material break-through.
    raw = box([0.36, 0.205, 0.117], 0.018, 3)
    body = p.atlas(raw, 0.026)
    n = 512
    tex = p.bake(body, n)
    xyz = tex["position"]
    dist = p.edge_map(raw, xyz, angle=12, side="convex")
    grain = periodic_noise(rng, n, 0.65)
    cloud = periodic_noise(rng, n, 6)
    wear = p.mask(dist + 0.0022 * cloud + 0.0012 * grain + 0.0016, 0, 0.002, True)
    paint = p.finish(n, [0.023, 0.245, 0.224], 0.36, 0.11)
    paint = p.paint(
        paint,
        wear,
        color=[0.54, 0.34, 0.15],
        metallic=0.8,
        roughness=0.52,
        height=-0.0002,
    )
    paint.roughness = np.clip(paint.roughness + 0.04 * grain + 0.03 * cloud, 0.15, 0.85)
    paint.height += grain * 0.000016
    add("enamel", body, painted("enamel_maps", paint, 0.82))
    # Raised front lip and woven speaker grille.
    piece("lip", [0.331, 0.17, 0.009], [0, 0, 0.062], brass, 0.004)
    piece("recess", [0.325, 0.164, 0.006], [0, 0, 0.069], dark, 0.002)
    piece("grille frame", [0.184, 0.153, 0.006], [-0.064, 0, 0.0745], brass, 0.0025)
    grille = box([0.178, 0.147, 0.004]).moved([-0.064, 0, 0.079])
    face = g.select(grille, normal=[0, 0, 1])
    add("grille return", g.split(face.combine(op="invert")), dark)
    weave = p.finish(n, [0.04, 0.023, 0.014], 0.85)
    y, x = np.mgrid[:n, :n] / n
    a = np.cos(2 * np.pi * x * 63)
    b = np.sin(2 * np.pi * y * 47)
    c = np.sin(2 * np.pi * (y * 23 + x * 31))
    weave = p.paint(
        weave,
        np.clip(0.4 + 0.26 * a + 0.28 * b + 0.14 * c + 0.035 * grain, 0, 1),
        color=[0.66, 0.47, 0.245],
        height=0.0008,
    )
    add("weave", g.split(face), painted("weave_maps", weave, 0.17))
    # A rail derived from the grille boundary.
    ring = face.boundary()[0] + [0, 0, 0.0007]
    profile = [
        [0.00085 * np.cos(u), 0.00085 * np.sin(u)] for u in np.arange(8) * np.pi / 4
    ]
    add("piping", j.sweep(ring, profile, closed=True, up=[0, 0, 1]), brass)
    piece("dial bezel", [0.117, 0.057, 0.006], [0.095, 0.045, 0.075], brass, 0.002)
    screen = box([0.11, 0.05, 0.002]).moved([0.095, 0.045, 0.079])
    im = Image.new("RGB", (880, 400), (23, 44, 43))
    draw = ImageDraw.Draw(im)
    for i in range(61):
        px = 42 + i * 13
        draw.line(
            (px, 146, px, 146 - (56 if i % 5 == 0 else 21)), fill="#f5d894", width=4
        )
        draw.line(
            (px, 196, px, 196 + (36 if i % 5 == 0 else 17)), fill="#f5d894", width=3
        )
    draw.line((36, 173, 838, 173), fill="#eaba74", width=3)
    font = ImageFont.load_default(size=41)
    for i in range(7):
        draw.text(
            (42 + i * 130, 47), str(88 + 3 * i), font=font, fill="#ffdea2", anchor="mm"
        )
    draw.text(
        (440, 310),
        "V L N A   /   4 5",
        font=ImageFont.load_default(size=58),
        fill="#ffdea2",
        anchor="mm",
    )
    draw.line((535, 25, 535, 255), fill="#ff5220", width=10)
    im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(root / "tuner.png")
    add(
        "tuner",
        g.split(g.select(screen, normal=[0, 0, 1])),
        dict(color=[1] * 4, basecolor=str(root / "tuner.png"), roughness=0.27),
    )
    add(
        "tuner case",
        g.split(g.select(screen, normal=[0, 0, 1]).combine(op="invert")),
        dark,
    )
    for i, cx in enumerate([0.063, 0.127]):
        for k, (r, h, z, mat) in enumerate(
            [
                (0.026, 0.004, 0.074, brass),
                (0.023, 0.013, 0.082, dark),
                (0.019, 0.003, 0.09, ivory),
                (0.014, 0.001, 0.092, brass),
            ]
        ):
            disc(f"dial_{i}_{k}", r, h, [cx, -0.033, z], mat)
        for k in range(13):
            theta = (k - 6) * 0.355
            m = (
                box([0.0013, 0.003, 0.001])
                .moved([0, 0.03, 0])
                .rotated(rotation_xyz([0, 0, float(np.degrees(theta))]))
            )
            add(f"tick_{i}_{k}", m.moved([cx, -0.033, 0.0725]), ivory)
        piece(f"indicator_{i}", [0.0018, 0.011, 0.001], [cx, -0.02, 0.0929], dark)
    for i in range(4):
        piece(
            f"key_{i}",
            [0.019, 0.008, 0.01],
            [0.057 + i * 0.025, 0.006, 0.077],
            red if i == 0 else ivory,
            0.0018,
        )
    for side in (-1, 1):
        foot = box([0.044, 0.014, 0.078], 0.003).moved([side * 0.119, -0.116, 0])
        add(f"foot_{side}", j.fit(foot, raw, direction=(0, 1, 0)), gum)
        post = box([0.03, 0.012, 0.036], 0.002).moved([side * 0.112, 0.12, 0])
        post = j.fit(post, raw)
        assert j.contact(post, raw)["coverage"] == 1
        add(f"post_{side}", post, brass)
    track = [
        [-0.112, 0.114, 0],
        [-0.112, 0.137, 0],
        [-0.108, 0.146, 0],
        [-0.098, 0.15, 0],
        [0.098, 0.15, 0],
        [0.108, 0.146, 0],
        [0.112, 0.137, 0],
        [0.112, 0.114, 0],
    ]
    add(
        "leather",
        j.sweep(
            track,
            [[-0.005, -0.013], [0.005, -0.013], [0.005, 0.013], [-0.005, 0.013]],
            up=[0, 0, 1],
        ),
        gum,
    )
    for side in [-1, 1]:
        add(
            "thread" + str(side),
            j.between(
                [-0.094, 0.155, side * 0.009], [0.094, 0.155, side * 0.009], profile
            ),
            brass,
        )
    w.write(root / "radio.glb")
    lookdev.render(
        root / "radio.glb", root / "preview.png", ["perspective", "front"], size=576
    )


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/radio45")
