from amt import diagnostics as d, geometry, particles, fracture, foley
import numpy as np
from amt.catalog import catalog


def test_inventory():
    assert d.coverage()["ok"]
    g = d._guide()
    assert (
        set(g["source_inventory"]) == set(g["python"]) == set(g["operation_contracts"])
    )
    for k in g["python"]:
        assert "ok" in d.validate("amt." + k, {})
    for k in catalog():
        assert "ok" in d.validate(k, {})
    for k in g["cli"]:
        assert "ok" in d.validate("cli." + k, {})
    for k in g["audio_graph_nodes"]:
        assert "ok" in d.validate("dsp." + k, {})
    assert not d.validate("geometry.box", {"sizes": [1] * 3})["ok"]
    assert d.validate("geometry.box", {"size": [1] * 3})["ok"]


def test_value_review():
    p = particles.ParticleSet([[0, 0, 0]])
    p.velocity[0, 0] = np.nan
    assert "result.velocity:nonfinite" in d.inspect(p)["issues"]
    assert d.inspect(np.zeros((8, 8)), kind="texture")["status"] == "ok"
    assert "silence" in d.inspect(np.zeros(50), kind="audio")["issues"]
    assert d.inspect(geometry.box((1, 1, 1)))["status"] == "ok"
    assert d.inspect(fracture.Support({0: [0, 0, 0]}, [], []))["issues"]
    assert d.inspect({"nested": [np.array([np.inf])]})["issues"]
    assert (
        d.inspect(foley.contact("steel", "steel", "impact", duration=0.3))["kind"]
        == "audio"
    )
