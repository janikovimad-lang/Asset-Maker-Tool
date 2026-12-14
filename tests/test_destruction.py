import numpy as np
import pytest
from amt import fracture as f, particles, reactions, foley
from amt.geometry import box
from amt.volume import Volume
from amt.common import AssetError


def test_oblique_cut_and_reactions():
    m = box([1, 1, 1])
    a, b, e = f.split(
        f.piece(m, "outer"), [0, 0, 0], [1, 0.2, 0.1], inside="core", time=0.1
    )
    for part in (a, b):
        f.piece(part.mesh)
        assert part.measure(2)["mass"] == pytest.approx(1)
        assert set(part.slots) == {"outer", "core"}
        assert part.spec()
        q = particles.emit(part.region(), 5, direction="normal")
        assert np.allclose(q.position @ [1, 0.2, 0.1], 0)
    assert e[0]["area_m2"] == pytest.approx(np.sqrt(1.05))
    y = reactions.audio_from_events(e, foley.contact("wood", "concrete"), 0.3)
    assert not y[:4800].any() and y[4800:].any()
    with pytest.raises(AssetError):
        f.split(m, [1, 0, 0], [1, 0, 0])


def test_partition():
    r = f.partition(
        box([1] * 3), np.random.default_rng(42).uniform(-0.45, 0.45, (7, 3))
    )
    assert len(r) == 7 and sum(
        p.measure()["volume_m3"] for p in r.values()
    ) == pytest.approx(1)
    for part in r.values():
        f.piece(part.mesh)
    graph = f.Support({k: p.measure()["center"] for k, p in r.items()}, f.bonds(r), [0])
    assert len(graph.groups()) == 1
    assert sum(e["kind"] == "detach" for e in graph.load(5)) == 6
    assert not graph.load(5)


def test_support_chain():
    g = f.Support({i: [i, 0, 0] for i in range(3)}, [(0, 1, 1), (1, 2, 2)], [0])
    assert not g.load(0.5)
    events = g.load(lambda x: x[:, 0] < 1)
    assert [e["kind"] for e in events] == ["break", "detach"]
    assert events[-1]["parts"] == [1, 2]
    assert [e["kind"] for e in g.load(2)] == ["break"]


def test_weld_and_damage():
    m = box([1] * 3)
    w = f.influence(m.positions, [[-0.5, 0.5, 0.5], [0.5, 0.5, 0.5]], 0.2)
    a, delta = f.deform(m, w, [0, -0.1, 0], protect=m.positions[:, 0] < 0)
    assert delta.max() == pytest.approx(0.1)
    f.piece(a)
    q = Volume(-1, 0.1, 4).field([0] * 3, "damage")
    q, mask = f.accumulate(q, 2, protect=0.5)
    assert mask.values.all() and not f.accumulate(q, 1)[1].values.any()


def test_shared_edges_and_save(tmp_path):
    base = lambda x: np.linalg.norm(x, axis=1) - 0.53
    v = Volume(base, 0.05, 16, material=3)
    path = [[0.1, 0.55, 0.05], [-0.13, 0.24, -0.05]]
    events = v.edit(path, 0.14, time=0.3, normal=[0, 1, 0])
    assert events[0]["material_id"] == 3
    assert np.allclose(particles.emit(events, 3, direction="normal").birth, 0.3)
    keys = v.pop_dirty()
    assert (0, 0, 0) in keys and (-1, 0, 0) in keys and (2, 0, 0) not in keys
    assert not v.edit(path, 0.14) and not v.pop_dirty()
    assert np.array_equal(v.field((-1, 0, 0)).values[-1], v.field((0, 0, 0)).values[0])
    parts = [v.mesh(k) for k in np.ndindex(2, 2, 2) for k in [np.array(k) - 1]]
    assert {"surface_3", "cut_3"} == set(np.concatenate([p.slots for p in parts]))
    tri = np.concatenate([p.mesh.positions for p in parts]).reshape(-1, 3, 3)
    _, ids = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    t = ids.reshape(-1, 3)
    edges = np.stack((t, np.roll(t, -1, axis=1)), axis=-1).reshape(-1, 2)
    assert np.all(np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)[1] == 2)
    assert len(np.unique(edges, axis=0)) == len(edges)
    v.save(tmp_path / "v")
    restored = Volume.restore(tmp_path / "v", base, 3)
    assert restored.pop_dirty() == keys
    for k in keys:
        assert np.array_equal(v.field(k).values, restored.field(k).values)


def test_erode_and_fill():
    v = Volume(-1, 0.1, 8, material=lambda x: (x[:, 0] > 0).astype(int))

    def apply():
        return v.edit([0] * 3, 0.23, "erode", resistance=lambda x: 1 + (x[:, 0] > 0))

    first = apply()
    assert first[0]["changed_volume_m3"] > 0 and first[1]["changed_volume_m3"] == 0
    assert apply()[0]["material_id"] == 1 and not apply()
    assert v.edit([0] * 3, 0.15, "fill", material=8)[0]["material_id"] == 8
    assert v.field((0, 0, 0), "damage").values[0, 0, 0] == 0
    assert v.mesh([5] * 3) is None


def test_custom_shape():
    v = Volume(1, 0.05, 8)
    e = v.stamp(
        lambda x: np.max(abs(x), axis=1) - 0.12, ([-0.12] * 3, [0.12] * 3), "fill"
    )
    assert e[0]["samples"] == 125
    assert not v.stamp(
        lambda x: np.max(abs(x), axis=1) - 0.12, ([-0.12] * 3, [0.12] * 3), "fill"
    )
