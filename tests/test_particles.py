"""Cross-domain numerical regressions. Use small independent synthetic fixtures."""

import json
import numpy as np
import pytest
from amt import particles as pt, reactions as rx, patina, atelier
from amt.events import Curve, Event, EventStream, Timeline
from amt.geometry import box
from amt.data_core import Field
from amt.common import AssetError
from amt.cli import main

PLANE = ([0, 0, 0], [0, 1, 0])


def hit_at(y=0.252):
    return pt.emit([0, y, 0], speed=0.6, direction=(0, -1, 0))


@pytest.mark.parametrize("fps", [24, 30, 60, 120])
def test_one_clock(fps):
    p = hit_at()
    frames, e = pt.simulate(p, 1, fps, target=PLANE, response="deposit")
    c = e.filter("contact")
    assert len(c) == 1
    assert c[0]["time"] == pytest.approx(0.42) and c[0]["intensity"] == pytest.approx(
        0.6
    )
    child = pt.emit(c, count=lambda event: 2, direction="normal", speed=1)
    np.testing.assert_allclose(child.birth, 0.42)
    assert child.velocity[0, 1] == 1 and not child.alive.any()
    x = rx.audio_from_events(c, np.ones(480), 1)
    assert np.flatnonzero(x)[0] == 20160 and x.max() == pytest.approx(0.6)
    m = atelier.split(
        atelier.select(box([1, 0.1, 1]).moved([0, -0.05, 0]), normal=[0, 1, 0])
    )
    tex = patina.bake(m, 32)
    w = rx.imprint(c, tex, 0.12, softness=0.3)
    assert w.values.max() == pytest.approx(0.6)
    surface = patina.paint(patina.finish(32, [0, 0, 0]), w, metallic=1)
    assert surface.metallic.max() == pytest.approx(0.6)
    assert not frames[-1]["id"].size


@pytest.mark.parametrize(
    "mode", ["bounce", "slide", "stop", "stick", "pass", "deposit", "kill", "split"]
)
def test_response(mode):
    p = hit_at(0.3)
    _, e = pt.simulate(p, 0.75, 4, target=PLANE, response=mode)
    assert len(e.filter("contact")) == 1
    if mode == "bounce":
        assert p.position[0, 1] == pytest.approx(0.06)
    elif mode == "pass":
        assert p.position[0, 1] == pytest.approx(-0.15)
    else:
        assert abs(p.position[0, 1]) < 1e-8
    assert bool(p.alive[0]) == (mode not in ("kill", "deposit", "split"))


def test_mesh_voxel():
    ground = box([1, 0.1, 1]).moved([0, -0.05, 0])
    p = hit_at()
    assert pt.advance(p, 0.5, target=ground).filter("contact")[0][
        "time"
    ] == pytest.approx(0.42)
    assert pt.surface_force(p, ground)[0, 1] < 0
    mask = np.zeros((4, 5, 4))
    mask[:, :2] = 1
    sdf = pt.distance_field(
        Field(mask, (-0.2, -0.15, -0.2), (0.1,) * 3, ("z", "y", "x"))
    )
    assert pt.advance(hit_at(0.12), 0.4, target=sdf).filter("contact")[0][
        "time"
    ] == pytest.approx(0.2)


def test_empty_and_silence():
    zero = EventStream([Event(0.1, intensity=0)])

    def fail(e):
        raise AssertionError

    assert not rx.audio_from_events(zero, fail, 0.5).any()
    assert not rx.features(np.zeros(4800))["onsets"]
    assert not len(pt.emit(EventStream(), direction="normal").id)
    assert not len(pt.schedule(0.1, rate=0))


def test_cluster():
    e = EventStream(
        [
            Event(0.01 * i, "hit", [0, 0, i * 0.01], i + 1, material=i % 2)
            for i in range(6)
        ]
    )
    groups = e.cluster(0.03, 0.028, by=("material",))
    assert len(groups) == 4 and sum(x["intensity"] for x in groups) == 21
    assert len(e.filter(where=lambda x: x["intensity"] > 3)) == 3
    assert len(e.cluster(limit=2)) == 2
    assert e.curve(0.06, 0.02, aggregation="sum")(0.02) == 7
    assert e.curve(0.06, 0.02, aggregation="mean")(0.02) == 3.5
    assert e.curve(0.06, 0.02, aggregation="accumulate")(0.055) == 21


def test_controls():
    c = Curve([[0, 0], [1, 1], [2, 0]])
    assert c.triggers(0.5)[0]["time"] == 0.5
    assert c.edit("loop", 2)(3) == 1
    assert c.edit("integral")(2) == 1
    assert c.remap(2, 5)(0.5) == 3.5
    assert c.combine(c)(1) == 2
    assert c.edit("resample", 11).edit("smooth", 0.2)(1) < 1
    t = Timeline(1, 24)
    assert t.frame(0.42) == 10 and t.sample(0.42) == 20160
    p = hit_at()
    p.map("speed", "heat", c)
    assert p.attrs["heat"][0] == 0.6
    assert len(pt.schedule(2, c)) == 1
    path = Curve([[0, 0, 0, 0], [1, 1, 0, 0]])
    b = pt.schedule(1, path=path, spacing=0.25)
    np.testing.assert_allclose(pt.emit(path, 4, birth=b).position[:, 0], b)


def test_emission():
    ground = atelier.split(atelier.select(box([1, 0.1, 1]), normal=[0, 1, 0]))
    w = np.zeros((32, 32))
    w[:, :16] = 1
    s = patina.finish(32, [0.1, 0.2, 0.3], 0.65)
    a = pt.emit_mask(ground, w, 20, surface=s, direction="normal", speed=1)
    assert a.attrs["uv"][:, 0].max() < 0.52
    assert np.allclose(a.attrs["roughness"], 0.65)
    assert np.allclose(a.velocity[:, 1], 1)
    assert np.allclose(pt.emit(a, 10).position[:, 1], 0.05)
    assert pt.emit({"low": [0] * 3, "high": [1] * 3}, 8).position.shape == (8, 3)
    assert np.allclose(pt.emit([[0, 0, 0], [1, 0, 0]], 15).position[:, 1:], 0)


def test_splat():
    grid = Field(np.zeros((3, 4)), (0, 0), (1, 1), ("z", "x"))
    p = pt.ParticleSet([[0.3, 1, 0.65], [3, 0, 2]], mass=[0.6, 0.7])
    assert rx.deposit(p, grid, sigma=0.6).values.sum() == pytest.approx(1.3)
    f = rx.deposit(p, grid, "mass")
    assert f.values[-1, -1] == 0.7
    assert rx.deposit([], f, decay=0.5).values.sum() == pytest.approx(0.65)
    assert pt.emit(f, 6).position.shape == (6, 3)
    v = grid.with_values(np.zeros((3, 4, 3)))
    np.testing.assert_allclose(rx.deposit(p, v, "color").values.sum((0, 1)), 2)


def test_features():
    t = np.arange(48000) / 48000
    x = np.sin(2 * np.pi * 440 * t) * (t >= 0.25)
    f = rx.features(x)
    assert f["mid"](0.5) > f["low"](0.5) * 10
    assert abs(f["onsets"][0]["time"] - 0.25) < 0.02
    assert np.allclose(rx.modulate(x, Curve([[0, 0], [1, 1]])), t * x)


def test_geometry_and_export(tmp_path):
    p = pt.emit([0, 1, 0], count=4, speed=1, spread=10)
    frames, e = pt.simulate(p, 0.3, 30)
    assert rx.instances(frames[0]).shape == (4, 4, 4)
    for mode in ("billboard", "streak"):
        assert rx.sprites(frames[0], mode=mode).shape == (4, 4, 3)
    assert len(rx.ribbon(rx.trails(frames)[0], 0.02).triangles) == 16
    assert rx.statistics(frames, "count")(0.1) == 4
    m = np.eye(4)
    m[0, 3] = 3
    assert rx.transform(frames[0], m)["position"][0, 0] == 3
    dest = tmp_path / "cache"
    rx.export(dest, frames, e, Timeline(0.3, 30))
    with np.load(dest / "particles.npz", allow_pickle=False) as data:
        assert data["offsets"][-1] == 36
    assert len(json.loads((dest / "events.json").read_text())) == 4
    with pytest.raises(AssetError):
        rx.export(dest, frames, e, Timeline(0.3, 30))


@pytest.mark.parametrize(
    "kind",
    [
        "gravity",
        "drag",
        "wind",
        "attract",
        "repel",
        "vortex",
        "curl",
        "turbulence",
        "separation",
        "cohesion",
    ],
)
def test_forces(kind):
    p = pt.emit([0, 0, 0], count=5)
    assert np.isfinite(pt.force(p, kind)).all()


def test_discovery(capsys):
    assert main(["particles", "tools", "--compact"]) == 0
    assert len(capsys.readouterr().out) < 500
    assert main(["events", "help", "EventStream.cluster"]) == 0
    assert "radius" in capsys.readouterr().out
    assert main(["find", "particles to audio"]) == 0
    assert "audio_from_events" in json.loads(capsys.readouterr().out)[0]


def test_flipbook(tmp_path):
    from PIL import Image

    f, e = pt.simulate(
        hit_at(), 0.2, 20, bindings=[("life", "opacity", Curve([[0, 1], [1, 0]]))]
    )
    assert f[-1]["opacity"][0] == pytest.approx(0.85)
    m = rx.flipbook(
        tmp_path / "images",
        f,
        lambda s, n: Image.new("RGBA", (n, n), "red"),
        20,
        size=32,
        columns=2,
    )
    assert len(m["frames"]) == 4 and (tmp_path / "images" / "atlas.png").exists()
