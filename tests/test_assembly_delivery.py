import numpy as np
import pytest, subprocess, shutil
from amt import (
    geometry as g,
    relations as r,
    diagnostics as d,
    forces as f,
    godot,
    discovery as s,
    foley,
    atelier,
    runtime,
)


def box(w=1):
    return g.box([w, 1, 1])


def test_relations():
    parts = dict(base=box(), a=box(), b=box(), stop=box().moved([5, 0, 0]))
    rules = [
        dict(op="align", axis="x", part="a", target="b"),
        dict(op="flush", part="b", target="base", axis="x"),
        dict(op="flush", part="a", target="b", axis="y"),
    ]
    for w in [1, 2]:
        parts["base"] = box(w)
        out = r.arrange(parts, rules)
        assert np.allclose(out["a"].positions.mean(0), [w / 2 + 0.5, 1, 0])
    assert np.allclose(parts["a"].positions.mean(0), 0)
    with pytest.raises(ValueError):
        r.arrange(parts, rules + rules)
    with pytest.raises(ValueError):
        r.arrange(parts, [rules[0], dict(op="align", axis="x", part="b", target="a")])
    p = r.arrange(
        parts,
        [dict(op="distribute", axis="x", parts=["b", "a"], left="base", right="stop")],
    )
    assert np.allclose(p["a"].positions.mean(0), [3.5, 0, 0])
    mid = r.arrange(
        parts, [dict(op="between", axis="x", part="a", left="base", right="stop")]
    )
    assert np.isclose(mid["a"].positions.mean(0)[0], 2.75)
    assert np.isclose(np.ptp(r.trim(box(), [0, 0, 0], [1, 0, 0]).positions[:, 0]), 0.5)


def test_joint():
    a = g.box([0.4, 0.4, 0.4])
    b = box()
    top = atelier.select(b, normal=[0, 1, 0], tolerance=5)
    assert r.joint(a.moved([0, 0.7, 0]), b, allowed_faces=top)["ok"]
    assert (
        "outside_patch"
        in r.joint(a.moved([0, -0.7, 0]), b, allowed_faces=top)["issues"]
    )
    assert not r.joint(a.moved([0, 0.7, 0]), b, mode="forbidden")["ok"]
    assert r.joint(
        a.moved([0, 0.69, 0]), b, direction=[0, -1, 0], penetration_max=0.011
    )["ok"]
    assert (
        "too_deep"
        in r.joint(
            a.moved([0, 0.68, 0]), b, direction=[0, -1, 0], penetration_max=0.011
        )["issues"]
    )
    assert not r.joint(a, b, mode="optional")["ok"]
    assert (
        "thin_wall"
        in r.joint(
            a.moved([0, 0.7, 0]), b, protected_volume=g.box([0.92] * 3), wall_min=0.05
        )["issues"]
    )
    assert not r.joint(g.box([4, 0.1, 0.1]), g.box([0.1, 4, 0.1]))["ok"]
    cup = g.lathe([(0.42, 0), (0.5, 0), (0.5, 1), (0.42, 1)], 24)
    cavity = g.cylinder(0.419, 0.999, 24).moved([0, 0.5, 0])
    handle = (
        g.lathe([(0.19, -0.02), (0.23, -0.02), (0.23, 0.02), (0.19, 0.02)], 22)
        .rotated(g.rotation_xyz([90, 0, 0]))
        .moved([0.54, 0.5, 0])
    )
    result = r.joint(handle, cup, protected_volume=cavity)
    assert "protected_volume" in result["issues"]
    assert d.inspect(result)["status"] == "review"
    assert (
        "protected_volume"
        in d.inspect(
            {"h": handle, "c": cup},
            joints=[dict(source="h", target="c", protected_volume=cavity)],
        )["issues"]
    )


def test_foley_profiles(tmp_path):
    assert len(foley.PROFILES) == 18
    seen = set()
    for name in foley.PROFILES:
        take = foley.contact(name, "wood", duration=0.15, seed=5)
        a = take.mix()
        assert np.isfinite(a).all() and np.max(np.abs(a)) > 0
        seen.add(a.tobytes())
        assert d.validate("foley.contact", dict(a=name, b="wood"))["ok"]
    assert len(seen) == 18
    assert not d.validate("foley.contact", dict(a="unknown", b="wood"))["ok"]
    runtime.export(
        tmp_path / "sound", dict(audio=foley.contact("ice", "brass")), target="godot"
    )


def spec():
    return f.field(
        dict(kind="uniform", strength=-2),
        dict(kind="radial", radius=2, strength=4),
        dict(kind="vortex", radius=2, strength=8),
    )


def test_fields(tmp_path):
    a = spec()
    assert np.allclose(f.evaluate(a, [[1, 0, 0], [0, 0, 0]]), [[1, -2, -2], [0, -2, 0]])
    grid = f.bake(a, [-1, -1, -1], [1, 1, 1], [5, 3, 7])
    assert grid.values.shape == (7, 3, 5, 3) and np.allclose(
        grid.values[3, 1, 4], [1, -2, -2]
    )
    assert d.inspect(a)["status"] == "ok"
    assert d.inspect(dict(kind="forces", terms=[]))["status"] == "review"
    for lang in ["glsl", "godot", "wgsl"]:
        assert "amt_force" in f.shader(a, lang)
    cache = f.cache(a, [[1, 0, 0]], [0, 0, 0], 0.25, fps=20)
    assert np.allclose(cache["position"][1], [1.0025, -0.005, -0.005])
    assert d.inspect(cache)["status"] == "ok"
    assert d.inspect(dict(cache, offsets=np.array([1, 0])))["status"] == "review"
    with pytest.raises(ValueError):
        f.field(dict(kind="vortex", axis=[0, 0, 0]))
    with pytest.raises(ValueError):
        godot.assembly({"a": box()}, parents={"a": "a"})
    with pytest.raises(ValueError):
        godot.publish(tmp_path / "x", parts={"a": box()}, extra={"assembly": {}})
    assert d.inspect(godot.assembly({"a": box()}))["status"] == "ok"


@pytest.mark.skipif(not shutil.which("godot"), reason="needs Godot")
def test_delivery(tmp_path):
    (tmp_path / "project.godot").write_text("config_version=5\n")
    m = box()
    x = np.eye(4)
    x[1, 3] = 2
    cache = f.cache(spec(), np.tile([1.0, 0, 0], (10000, 1)), [0, 0, 0], 0.1, fps=20)
    grid = f.bake(spec(), [-1, -1, -1], [1, 1, 1], [5, 3, 7])
    godot.publish(
        tmp_path / "bridge",
        parts={"base": m, "cap": m},
        parents={"cap": "base"},
        transforms={"cap": x},
        materials={"base": {"color": [1, 0, 0]}},
        grid=grid,
        cache=cache,
        forces=spec(),
        extra={"audio": foley.contact("ice", "brass", duration=0.2)},
    )
    (tmp_path / "run.gd").write_text("""extends SceneTree
const B=preload("res://bridge/amt_bridge.gd")
func _init():
 var bundle=B.read_runtime("res://bridge/bridge.json")
 var root3=B.make_assembly(bundle.assembly)
 assert(root3.get_node("base/cap").position.y==2)
 assert(root3.get_node("base").mesh==root3.get_node("base/cap").mesh)
 assert(root3.get_node("base").material_override.albedo_color==Color.RED)
 assert(B.audio_stream(bundle.audio).get_length()>0)
 var p=PackedVector3Array([Vector3.RIGHT])
 var v=PackedVector3Array([Vector3.ZERO])
 assert(B.advance_particles(bundle.forces,p,v,0.05))
 assert(p[0].is_equal_approx(Vector3(1.0025,-.005,-.005)))
 var tex=B.vector_texture(bundle.grid)
 assert(tex!=null)
 var player=B.particle_player(bundle.cache,BoxMesh.new())
 assert(player.multimesh.instance_count==10000)
 player.seek(.05)
 assert(player._last==1 and player.multimesh.visible_instance_count==10000)
 assert(is_equal_approx(player._buffer[3],p[0].x))
 player.paused=true
 player._process(1)
 assert(player._last==1)
 player.free()
 root3.free()
 print("bridge OK")
 quit()
""")
    p = subprocess.run(
        ["godot", "--headless", "-s", "run.gd"],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert p.returncode == 0 and "ERROR:" not in p.stderr and "bridge OK" in p.stdout, (
        p.stdout + p.stderr
    )


def test_multiplatform(tmp_path, monkeypatch):
    dest = tmp_path / "multi"
    packed = []
    pack = runtime._pack

    def track(*args):
        packed.append(1)
        return pack(*args)

    monkeypatch.setattr(runtime, "_pack", track)
    force = f.field({"kind": "vortex", "strength": 1.2})
    report = runtime.multiplatform(dest, {"part": box()}, force=force)
    assert len(packed) == 1 and len(report["targets"]) == 4
    assert d.inspect(dest)["status"] == "ok"
    for target in report["targets"]:
        assert d.inspect(dest / target)["status"] == "ok"
        assert (dest / target / "runtime.bin").read_bytes() == (
            dest / "godot/runtime.bin"
        ).read_bytes()
    for target, ext in [
        ("webgl", "glsl"),
        ("webgpu", "wgsl"),
        ("godot", "gdshaderinc"),
    ]:
        assert "amt_force" in (dest / target / ("force." + ext)).read_text()
    (dest / "webgpu/force.wgsl").write_text("broken")
    assert d.inspect(dest)["issues"]
    for targets in ([], ["godot", "godot"], ["other"], "javascript"):
        params = dict(directory=tmp_path / "invalid", data={}, targets=targets)
        assert not d.validate("runtime.multiplatform", params)["ok"]
        with pytest.raises(ValueError):
            runtime.multiplatform(**params)
        assert not params["directory"].exists()
    with pytest.raises(ValueError):
        runtime.multiplatform(dest, {})
    with pytest.raises(ValueError):
        runtime.multiplatform(tmp_path / "broken", {"bad": np.array([np.nan])})
    assert not (tmp_path / "broken").exists()
