
import json
import numpy as np
import pytest
from scipy.io import wavfile
from amt import foley as a
from amt.common import AssetError
from amt.cli import main
from amt.data_core import Field
from amt.audio_graph import export_stems
from amt.discovery import search_operations


@pytest.mark.parametrize("action", a.ACTIONS)
def test_sound(action):
    b = a.body("steel", form="tube", wear=0.3)
    s = a.contact(b, "concrete", action, duration=0.32)
    x = s.mix()
    assert x.shape == (15360,) and np.isfinite(x).all() and np.max(abs(x)) > 0.001
    assert x[0] == x[-1] == 0
    np.testing.assert_array_equal(
        x, a.contact(b, "concrete", action, duration=0.32).mix()
    )
    assert not np.array_equal(x, a.contact(b, "wood", action, duration=0.32).mix())


@pytest.mark.parametrize("kind", a.DETAILS)
def test_detail(kind):
    x = a.contact("wood", "concrete", duration=0.32).mix()
    assert not np.allclose(x, a.detail(x, kind))
    np.testing.assert_allclose(x, a.detail(x, kind, 0), atol=1e-10)


def test_variants_layers(tmp_path):
    s = a.contact("steel", "glass", "drop", duration=0.4)
    takes = a.vary(s, 4, force=(0.4, 0.7), seed=44)
    assert len({v.mix().tobytes() for v in takes}) == 4
    assert all(0.4 <= v.spec["force"] <= 0.7 for v in takes)
    s.remove("bounce").gain("source", -4).decay("target", 0.12).add(
        "custom", takes[0].mix()
    )
    report = export_stems(tmp_path / "stems", s.layers)
    assert {v["name"] for v in report["stems"]} == {
        "attack",
        "source",
        "target",
        "friction",
        "custom",
    }
    timeline = a.sequence([(0, s), (0.4, s)], 0.8)
    np.testing.assert_allclose(timeline.mix(), np.tile(s.mix(), 2))


def test_reference(tmp_path):
    s = a.contact("steel", "concrete", duration=0.24)
    p = tmp_path / "ref.wav"
    a.export(s, p)
    with pytest.raises(AssetError):
        a.export(s, p)
    profile = json.loads(json.dumps(a.analyze(p)))
    assert len(profile["spectrum"]) == 28
    other = a.contact("wood", "concrete", duration=0.24)
    assert not np.allclose(other.mix(), a.match(other, profile))
    np.testing.assert_allclose(other.mix(), a.match(other, profile, 0))
    best = a.search(s, s, trials=6)
    assert best[0]["score"] == pytest.approx(1) and best[0]["params"] == {}
    assert len(best) == 3 and best[1]["score"] >= best[2]["score"]


def test_field_and_size():
    b = a.body_from_model(dict(material="wood", dimensions=[0.02, 1, 1]))
    assert b.form == "plate"
    f = Field([[0.1, 0.3], [0.6, 1]], (0, 0), (1, 1), ("z", "x"))
    clips = a.from_field("steel", b, f, [[1, 0], [1, 1]], ("x", "z"))
    assert [s.spec["force"] for s in clips] == [0.3, 1.0]


def test_group(tmp_path):
    dest = tmp_path / "set"
    r = a.batch("steel", ["wood"], ["impact"], [0.15, 0.5, 1.0], dest)
    records = json.loads((dest / "manifest.json").read_text())["takes"]
    assert len(set(x["gain_db"] for x in records)) == 1 and r["generated"] == 3
    levels = [np.max(abs(wavfile.read(dest / x["file"])[1])) for x in records]
    assert levels[0] < levels[1] < levels[2] < 32767
    with pytest.raises(AssetError):
        a.batch("steel", ["wood"], ["impact"], [1], dest)
    with pytest.raises(AssetError):
        a.batch("steel", ["wood"], ["impact", "invalid"], [1], tmp_path / "bad")
    assert not (tmp_path / "bad").exists()


@pytest.mark.parametrize("mode", ["individual", "group", "preserve", "reference"])
def test_gain(tmp_path, mode):
    x = np.sin(np.arange(4800) / 10) * 0.1
    a.export(x, tmp_path / "s.wav", normalize=mode, reference=0.5)
    peak = np.max(abs(wavfile.read(tmp_path / "s.wav")[1])) / 32767
    assert peak == pytest.approx(
        dict(individual=0.794, group=0.794, preserve=0.1, reference=0.159)[mode],
        abs=0.001,
    )


def test_discovery(capsys):
    assert main(["audio", "tools", "--compact"]) == 0
    raw = capsys.readouterr().out
    assert len(raw) < 600 and "contact" in json.loads(raw)["tools"]
    assert search_operations("foley contact out:foley_sound")["total_matches"] >= 1
