"""Model-authoring regression cases, no external renderer required."""

import numpy as np
import pytest
from amt import atelier as g, joinery as j, patina as p, lookdev
from amt.common import AssetError
from amt.geometry import box, rotation_xyz
from amt.glb import Writer
from amt.composition import pose, expand_parts, local_transforms
from amt.cli import main
from amt.data_core import Field
from amt.discovery import search_operations
from amt.assembly_clearance import _mesh_distance


def setup_parts():
    floor = box([1, 0.1, 1]).moved([0, -0.05, 0])
    m = box([0.2, 0.04, 0.1]).moved([0.1, 0.02, 0])
    return m, floor


def test_three_zeroes():
    m, floor = setup_parts()
    sunk = m.moved([0, -0.002, 0])
    tilt = m.rotated(rotation_xyz([0, 0, 3]))
    for mesh in (m, sunk, tilt):
        assert (
            _mesh_distance(
                mesh.positions[mesh.triangles], floor.positions[floor.triangles]
            )
            == 0
        )
    assert j.contact(m, floor)["coverage"] == 1
    assert j.contact(sunk, floor)["penetration_m"] == pytest.approx(0.002)
    assert j.contact(tilt, floor)["maximum_m"] == pytest.approx(0.01046719)
    assert j.contact(tilt, floor)["coverage"] < 0.1
    assert j.contact(j.fit(tilt, floor, mode="flush"), floor)["coverage"] == 1
    assert (
        j.diagnose(dict(a=tilt, b=floor), [("a", "b")])["issues"][0]["suggest"]
        == "flush"
    )
    assert j.contact(j.fit(m, floor, mode="insert", gap=0.002), floor)[
        "minimum_m"
    ] == pytest.approx(-0.002)
    assert j.contact(j.fit(sunk, floor, mode="conform"), floor)["coverage"] == 1
    assert j.contact(j.fit(m, floor, gap=0.003), floor, gap=0.003)["coverage"] == 1


def test_partial_support():
    m, t = setup_parts()
    m = m.moved([0.4, 0, 0])
    assert 0.4 < j.contact(m, t)["unsupported"] < 0.6
    with pytest.raises(AssetError):
        j.fit(m, t)
    assert j.fit_inside(
        m, [-1, -1, -1], [1, 1, 1], 0.1
    ).positions.max() == pytest.approx(0.9)


def test_selections():
    m, _ = setup_parts()
    a = g.select(m, normal=[0, 1, 0])
    b = g.select(m, normal=[0, -1, 0])
    assert a.faces.sum() == 2 and len(a.boundary()[0]) == 4
    assert a.combine(b).faces.sum() == 4 and a.combine(b, "intersect").faces.sum() == 0
    assert a.combine(b, "subtract").faces.sum() == 2
    assert a.grow(0.05).vertices.all()
    assert len(g.select(m, angle=45).edges) == 12
    assert g.field(m, "convexity").min() == pytest.approx(90)
    assert g.field(m, "concavity").max() == 0
    assert g.field(m, "thickness").min() == pytest.approx(0.04)
    assert g.field(m, "edge_distance", selection=g.select(m, angle=45)).max() < 1e-8
    assert g.field(m, "slope").max() == 180
    assert len(g.path(m, m.positions[0], m.positions[-1])) >= 2
    assert a.weights(0.08).min() == pytest.approx(0.5)
    assert len(g.chains(g.section(m, [0.1, 0, 0], [1, 0, 0]))) == 1
    assert len(g.intersection(m, m.moved([0.01, 0.01, 0.01]))) > 0
    assert g.trim(m, [0.1, 0, 0], [1, 0, 0]).positions[:, 0].min() >= 0.1 - 1e-9


@pytest.mark.parametrize(
    "mode,amount",
    [
        ("noise", 0.002),
        ("bend", 0.2),
        ("twist", 0.2),
        ("taper", 0.1),
        ("flatten", 0.1),
        ("inflate", 0.001),
        ("offset", [0, 0.002, 0]),
        ("relax", 0.01),
    ],
)
def test_protected(mode, amount):
    m, _ = setup_parts()
    a = g.select(m, normal=[0, -1, 0])
    new = g.deform(m, mode, amount, protect=a)
    np.testing.assert_array_equal(
        new.positions[m.positions[:, 1] == 0], m.positions[m.positions[:, 1] == 0]
    )
    assert not np.allclose(m.positions, new.positions)
    assert len(np.unique(new.positions, axis=0)) == 8


def test_field_edit_and_panel():
    m, _ = setup_parts()
    weights = Field(np.ones((2, 2, 2)), (0, 0, 0), (1, 1, 1), ("x", "y", "z"))
    assert np.allclose(
        g.deform(m, "offset", [0, 1, 0], weights).positions, m.positions + [0, 1, 0]
    )
    s = g.select(m, normal=[0, 1, 0])
    for depth in [0.01, -0.01]:
        q = g.panel(s, 0.01, depth, 0.003)
        assert np.all(g._top(q)[5] == 2)
    with pytest.raises(AssetError):
        g.panel(s, 0.18, 0.01)
    assert np.all(g._top(g.shell(g.split(s), 0.002))[5] == 2)


def test_paths():
    p = [[0, 0, 0], [0, 0.1, 0], [0.1, 0.1, 0]]
    profile = [[0, 0], [0.01, 0], [0.01, 0.01], [0, 0.01]]
    m = j.sweep(p, profile)
    assert np.all(g._top(m)[5] == 2)
    assert np.all(g._top(j.between(p[0], p[-1], profile))[5] == 2)
    assert (
        len(
            g.transition(
                m.positions[:3], m.positions[:3] + [0, 0.01, 0.03], 8
            ).triangles
        )
        == 16
    )
    matrices = j.frames(p, 5)
    np.testing.assert_allclose(np.linalg.det(matrices[:, :3, :3]), 1)
    assert np.allclose(matrices[-1, :3, 3], p[-1])


def test_subtree():
    parts = [
        dict(name="base", definition="a"),
        dict(name="pin", definition="b", attach=dict(part="base", socket="top")),
    ]
    rows = j.repeat(
        parts,
        [pose(), pose([1, 0, 0], [0, 30, 0])],
        overrides={1: {"pin": {"material": "silver"}}},
    )
    assert (
        rows[-1]["attach"]["part"] == "copy_1_base"
        and rows[2]["attach"]["part"] == "copy_0_base"
    )
    assert "material" not in parts[1] and rows[-1]["material"] == "silver"
    expanded = expand_parts(rows)
    assert len(expanded) == 6
    anchors = {name: {"top": pose([0, 1, 0])} for name in expanded}
    parents, local, world = local_transforms(expanded, anchors)
    assert np.allclose(world["copy_1_pin"][:3, 3], [1, 1, 0])


@pytest.mark.parametrize("r", [0, 0.005])
def test_wear(r):
    m = box([0.4, 0.2, 0.3], r)
    samples = np.array([[0, 0.1, 0], [0.2 - r, 0.1, 0]])
    d = p.edge_map(m, samples, angle=45, radius=0.01)
    assert d[0] > 0.13 and d[1] < 0.001
    tex = p.bake(p.atlas(m), 64)
    assert tex["valid"].mean() > 0.8
    with pytest.raises(AssetError):
        p.bake(m, 64)
    w = p.mask(tex["position"][..., 0], -0.2, 0.2)
    assert w.axes == ("v", "u")
    s = p.finish(64, [0.1, 0.1, 0.1])
    q = p.paint(s, w, roughness=0.1, height=0.002)
    assert s.height.max() == 0 and q.height.max() > 0.0019
    assert p.stroke(samples, [[0, 0.1, 0]], 0.01).tolist() == [1, 0]


@pytest.mark.parametrize(
    "mode", ["planar", "decal", "spherical", "cylindrical", "triplanar"]
)
def test_project(mode):
    img = np.ones((8, 8, 3))
    data = p.project(
        img,
        np.array([[0.2, 0.5, 0.5], [1.5, 0, 0.4]]),
        mode,
        normal=np.array([[1.0, 0, 0], [0, 0, 1.0]]),
    )
    assert data.shape == (2, 3) and np.allclose(data[0], 1)
    assert data[1, 0] == (0 if mode == "decal" else 1)


def test_transfer():
    m, t = setup_parts()
    points = np.array([[0.02, 0.08, 0], [2.0, 0.08, 0]])
    x, h = p.transfer(t, t.positions, points, [0, -1, 0])
    assert h.tolist() == [True, False] and np.allclose(x[0], [0.02, 0, 0])
    assert p.proximity(points, t)[0] == pytest.approx(0.08)
    assert j.gap_map(points, t)[0] == pytest.approx(0.08)
    assert np.isnan(j.gap_map(points, t)[1])


def test_preview(tmp_path, capsys):
    m, t = setup_parts()
    w = Writer()
    w.add("m", m, dict(color=[1, 0, 0, 1]))
    w.add("floor", t, {})
    file = tmp_path / "a.glb"
    w.write(file)
    im = lookdev.render(file, views=["perspective", "front"], size=96)
    assert im.size == (192, 96) and np.max(np.array(im)[:, :, 0]) > 140
    for mode in ("material", "normal", "uv", "clay", "roughness", "silhouette"):
        assert lookdev.render(file, size=64, mode=mode).size == (64, 64)
    assert (
        main(
            [
                "geometry",
                "preview",
                str(file),
                "--out",
                str(tmp_path / "a.png"),
                "--size",
                "64",
            ]
        )
        == 0
    )
    assert main(["geometry", "tools", "--compact"]) == 0
    assert main(["material", "help", "paint"]) == 0
    assert main(["find", "connect different outlines"]) == 0
    assert "transition" in capsys.readouterr().out
    assert search_operations("out:mesh bridge")["total_matches"] > 0


def test_fixes_and_spec(tmp_path):
    from amt.composition_geometry import primitive

    m, t = setup_parts()
    rows = {"part": m.moved([0, 0.01, 0]), "base": t}
    fixes = j.diagnose(rows, [("part", "base")])["issues"]
    new = j.apply_fixes(rows, fixes)
    assert new["part"].positions[:, 1].min() == pytest.approx(0)
    assert rows["part"].positions[:, 1].min() == pytest.approx(0.01)
    q = primitive(g.geometry_spec(m, ["wall"] * 12))
    assert q.slots.tolist() == ["wall"] * 12
    spec = p.publish(p.finish(32, [0.1, 0.2, 0.3]), tmp_path / "maps", 0.1)
    w = Writer()
    g.add_to(w, "wall", q.mesh, spec)
    w.write(tmp_path / "model.glb")
    assert lookdev.render(tmp_path / "model.glb", size=80).size == (80, 80)


def test_gap_view():
    m, t = setup_parts()
    tex = p.bake(g.split(g.select(m, normal=[0, -1, 0])), 32)
    gap = j.gap_map(tex["position"], t)
    im = lookdev.render([(m, {"gap": gap})], size=96, mode="contact")
    assert np.asarray(im)[:, :, 1].max() > 160
