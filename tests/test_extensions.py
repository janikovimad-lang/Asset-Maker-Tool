import numpy as np
import pytest
from amt import (
    acoustics,
    fracture as f,
    geometry,
    lookdev,
    incremental as inc,
    godot,
    runtime,
)


def test_time():
    t = np.arange(24000) / 48000
    a = np.r_[np.sin(2 * np.pi * 200 * t), np.sin(2 * np.pi * 3000 * t)]
    r = acoustics.timeline(a, steps=6, reference=a)
    assert r["timeline"][0][0] < 300 and r["timeline"][-1][0] > 2500
    assert r["reference"]["trajectory_mae_db"] == 0
    tone = np.sin(2 * np.pi * 400 * t)
    assert "stable_narrow_tone" in acoustics.timeline(tone)["flags"]
    assert (
        "loop_discontinuity"
        in acoustics.timeline(np.linspace(-0.9, 0.9, len(t)), loop=True)["flags"]
    )
    assert acoustics.timeline(np.zeros(50))["flags"] == ["silence"]
    noise = np.random.default_rng(42).normal(size=12001)
    assert acoustics.timeline(np.tile(noise, 3))["repeat"]["period_s"] == pytest.approx(
        12001 / 48000, abs=1e-6
    )


def test_transfer():
    m = geometry.box([1] * 3)
    vec = f.combine(m.positions, [[1, 0, 0], lambda p: p * 0.1], [0.3, 1])
    target, _ = f.deform(m, 1, vec)
    parts = f.split(m, [0, 0, 0], [1, 0, 0])[:2]
    result = f.transfer(
        m, target, parts, attributes={"grain": np.arange(len(m.triangles))}
    )
    for src, (out, attr) in zip(parts, result):
        assert np.allclose(out.mesh.positions, src.mesh.positions * 1.1 + [0.3, 0, 0])
        assert np.array_equal(src.slots, out.slots) and len(attr["grain"]) == len(
            src.slots
        )
    assert f.balance(target, [x[0] for x in result], 2500)["ok"]
    assert not f.balance(m, parts, densities=[2, 2])["ok"]


def test_structure():
    s = f.Support({i: [0, i, 0] for i in range(3)}, [(0, 1, 0.5), (1, 2, 2)], [0])
    r = f.stress(s, {2: [1, 0, 0]})
    assert r["critical"] == [(0, 1)] and not s.damage.any()
    assert f.propagate(s, {2: [1, 0, 0]}).filter("detach")
    assert set(f.stress(s, {})["unsupported"]) == {1, 2}


def test_view():
    m = geometry.box([1] * 3)
    report = lookdev.assembly({"shell": m, "core": geometry.box([0.2] * 3)})
    assert report["unseen"] == ["core"]
    assert lookdev.assembly({"a": m.moved([0, 2, 0]), "b": m}, [("a", "b")])["issues"]


def test_increment():
    src = {"voice": 1, "color": 2}
    tasks = {
        "mix": ("v1", ["voice"]),
        "map": ("v1", ["color"]),
        "final": ("v1", ["mix", "map"]),
    }
    cache = {}
    builders = {"mix": float, "map": int, "final": lambda a, b: a + b}
    first = inc.update(src, tasks, builders, cache)
    src["voice"] = 3
    assert inc.update(src, tasks, builders, cache, first["state"])["rebuild"] == [
        "mix",
        "final",
    ]
    assert cache["final"] == 5
    with pytest.raises(ValueError):
        inc.plan({}, dict(a=(1, ["a"])))


def test_godot(tmp_path):
    a = np.diag([2.0, 1, 1, 1])
    a[0, 3] = 3
    assert np.allclose(godot.convert([1, 0, 0], a, np.eye(4)), [5, 0, 0])
    assert np.allclose(
        godot.convert([1, 1, 0], a, np.eye(4), "normal"),
        np.array([1, 2, 0]) / np.sqrt(5),
    )
    runtime.export(tmp_path / "bundle", {"v": np.ones(3)}, target="godot")
    (tmp_path / "export_presets.cfg").write_text(
        '[preset.0]\nname="test"\nexport_filter="all_resources"\nexclude_filter="*.bin"\n'
    )
    assert (
        godot.preflight(tmp_path, tmp_path / "bundle")["issues"]["bundle/runtime.bin"]
        == "excluded"
    )
