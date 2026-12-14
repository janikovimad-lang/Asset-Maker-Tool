from pathlib import Path
import numpy as np
import pytest
from amt import geometry, atelier, fracture, particles, planar, discovery
from amt.volume import Volume


def test_full_index():
    assert discovery._find("box")[0].startswith("geometry.box")
    assert "layout.against" in discovery._find("mount on wall")[0]
    assert "audio_from_events" in discovery._find("particles to audio")[0]
    assert all("box" in v.lower() for v in discovery._find("out:mesh geometry.box")[:1])
    text = (Path(__file__).parents[1] / "AGENTS.md").read_text()
    assert "python -m amt find" in text
    for name in [
        "geometry.box",
        "layout.on",
        "layout.solve",
        "joinery.contact",
        "joinery.fit",
        "planar.triangulate",
    ]:
        assert discovery._find(name)[0].startswith(name + "(")


def test_caps():
    outer = np.array([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]])
    inner = np.array([[1, 1, 0], [3, 1, 0], [3, 3, 0], [1, 3, 0]])
    cap = planar.triangulate([outer, inner], [0, 0, 1])
    solid = atelier.shell(cap, 1)
    a, b, _ = fracture.split(solid, [0, 0, -0.5], [0, 0, 1])
    assert a.measure()["volume_m3"] == pytest.approx(6)
    assert b.measure()["volume_m3"] == pytest.approx(6)
    assert len(a.region().boundary()) == 2
    up = atelier.panel(atelier.select(solid, normal=[0, 0, 1]), depth=0.5)
    assert fracture.piece(up).measure()["volume_m3"] == pytest.approx(18)


def test_concave():
    u = np.array([[0, 0], [3, 0], [3, 3], [2, 3], [2, 1], [1, 1], [1, 3], [0, 3]])
    solid = atelier.shell(
        planar.triangulate([np.c_[u, np.zeros(len(u))]], [0, 0, 1]), 1
    )
    for point, n in [([0, 0, -0.5], [0, 0, 1]), ([0, 2, 0], [0, 1, 0])]:
        a, b, _ = fracture.split(solid, point, n)
        assert a.measure()["volume_m3"] + b.measure()["volume_m3"] == pytest.approx(7)
    field = planar.voxelize(solid, 0.2)
    assert field.sample([1.5, 2, -0.5]) > 0 and field.sample([0.5, 2, -0.5]) < 0
    v = Volume(field, 0.2, cells=20, origin=field.origin)
    assert v.mesh([0] * 3).mesh.validate()


def test_sweep():
    p = particles.ParticleSet([[0, 1, 0]], velocity=[0, -10, 0], radius=0.2)
    e = particles.advance(
        p, 0.1, target=([0, 0, 0], [0, 1, 0]), response="stick"
    ).filter(kind="contact")[0]
    assert e["time"] == pytest.approx(0.08) and e["position"][1] == pytest.approx(0)
    assert p.position[0, 1] == pytest.approx(0.2)
    m = geometry.box([1] * 3)
    for x, z in [(0.6, 0), (0.6, 0.6), (0, 0)]:
        p = particles.ParticleSet([[x, 2, z]], velocity=[0, -30, 0])
        e = particles.advance(
            p, 0.1, target=m, radius=lambda p: 0.2, response="stop"
        ).filter(kind="contact")[0]
        assert e["position"] == pytest.approx([min(0.5, x), 0.5, min(0.5, z)])
    p = particles.ParticleSet([[0, 0, 0]], velocity=[8, 0, 0])
    e = particles.advance(
        p, 0.25, target=m, radius=0.1, max_hits=5, restitution=1, friction=0
    ).filter(kind="contact")
    assert len(e) == 3


def test_cells_and_repair():
    m = geometry.box([1] * 3)
    cells = planar.convex_cells(planar.voxelize(m, 0.1))
    assert len(cells) == 1 and np.allclose(cells[0].size(), 1)
    m.triangles = np.vstack([m.triangles, m.triangles[0]])
    clean, kept = planar.repair(m)
    assert len(kept) == 12 and fracture.piece(clean)
