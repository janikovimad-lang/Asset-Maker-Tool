from amt import diagnostics as d, discovery as s, geometry


def test_full_catalogue():
    for key in s._index():
        assert s.search(key, limit=1)[0]["id"] == key, key
        c = s.contract(key)
        assert c and "ok" in d.validate(key, {}), key
        if key.startswith("amt."):
            assert set(c["semantics"]["parameters"]) == set(
                c["parameter_contracts"]
            ), key


def test_intent_and_chain():
    assert (
        s.search("detach damaged geometry while preserving deformation")[0]["id"]
        == "amt.fracture.transfer"
    )
    assert "amt.acoustics.timeline" in [
        x["id"] for x in s.search("loop seam check", limit=2)
    ]
    assert (
        s.connect("fracture.split", "reactions.audio_from_events")["links"][0][
            "extract"
        ]["event_stream"]
        == "result[2]"
    )
    assert not d.validate("geometry.box", {"size": [0, 1, 1]})["ok"]
    c = s.contract("amt.particles.simulate")
    c["semantics"].clear()
    assert s.contract("amt.particles.simulate")["semantics"]["mutates"]


def test_bad_mesh():
    mesh = geometry.box((1, 1, 1))
    mesh.triangles[0, 0] = 9999
    assert "result:invalid_mesh" in d.inspect(mesh)["issues"]


def test_related_intents():
    for q, key in [
        ("crack texture", "surface_fields.cell_field"),
        ("propagate cracks", "fracture.propagate"),
        ("loop seam check", "acoustics.timeline"),
        ("place on table", "layout.on"),
        ("attach to wall", "layout.against"),
    ]:
        assert s.search(q)[0]["id"] == "amt." + key


def test_search_constraints():
    assert s.search("multiplatfrm")[0]["suggestion"] == "multiplatform"
    assert not s.search("module:geometry multiplatfrm")
    assert s.search("all platforms")[0]["id"] == "amt.runtime.multiplatform"
    assert {v["id"] for v in s.search("kind:dsp param:hz")} == {
        "dsp.filter",
        "dsp.oscillator",
    }
    assert s.search("kind:bridge param:device")
    assert (
        s.search("module:geometry param:segments param:bevel")[0]["id"]
        == "amt.geometry.box"
    )
    assert not d.validate("geometry.box", dict(size=[1] * 3, segments=2.5))["ok"]
    assert not d.validate("geometry.box", dict(size=[1, [], 1]))["ok"]
    assert not d.validate("nonsense", {})["ok"]
    assert not d.validate("dsp.oscillator", {})["ok"]
    assert not d.validate("dsp.filter", dict(type="bandpass", hz=[1000, 300]))["ok"]
    assert d.validate("dsp.filter", dict(type="bandpass", hz=[300, 1000]))["ok"]
    assert not d.validate("dsp.delay", dict(seconds=0.4, feedback=1))["ok"]
    assert d.validate("dsp.dsp", dict(eq=[], lowpass_hz=1000))["ok"]
    assert not d.validate("dsp.convolve", dict(contract=2))["ok"]
    assert sum(d.coverage()["modules"].values()) == len(s._index())
