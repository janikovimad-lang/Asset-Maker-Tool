import json
import numpy as np
import pytest
from amt import layout as L, geometry, joinery
from examples.layout import build

B = L.Box
room = B((0, 0, 0), (6, 3, 4))


def test_seed_replay():
    a = build(42)
    assert a["status"] == "ok"
    L.stream(42, "other").random(500)
    assert a == build(42)
    assert a["scene"]["object"].low[1] == a["scene"]["table"].high[1]
    json.dumps(a["trace"])
    b = build(42, [a["fingerprint"]])
    assert b["status"] == "ok" and b["fingerprint"] != a["fingerprint"]
    assert L.fingerprint(dict(reversed(list(a["scene"].items())))) == a["fingerprint"]
    assert L.weighted(["a", "b"], [0, 1], L.stream(1)) == ["b"]
    assert len({build(i)["fingerprint"] for i in range(6)}) > 1


def test_real_contact():
    table = geometry.box([1, 0.6, 0.8]).moved([3, 0.3, 1])
    raw = geometry.box([0.2, 0.1, 0.3]).moved([8, 2, 4])
    p = L.on(L.bounds(table), L.bounds(raw).size(), uv=(1, 0))
    m = p.place(raw)
    assert joinery.contact(m, table)["coverage"] == 1
    assert L.under(L.bounds(table), (0.1, 0.2, 0.1)).high[1] == pytest.approx(0)
    with pytest.raises(ValueError):
        p.place(table)


@pytest.mark.parametrize(
    "face,axis,side,turn",
    [
        ("inner_left", 0, 0, 1),
        ("inner_right", 0, 1, 3),
        ("inner_front", 2, 1, 2),
        ("inner_back", 2, 0, 0),
        ("floor", 1, 0, 0),
        ("ceiling", 1, 1, 0),
    ],
)
def test_inner(face, axis, side, turn):
    p = L.attach(room, (0.8, 0.4, 0.1), face)
    assert room.contains(p) and p.turn == turn
    assert (p.low, p.high)[side][axis] == pytest.approx(
        (room.low, room.high)[side][axis]
    )
    assert np.allclose(
        L.bounds(p.place(geometry.box([0.8, 0.4, 0.1]))).size(), p.size()
    )


def test_row():
    row = L.along(room, (1, 1, 0.3), 4, "inner_left")
    assert all(p.low[1] == 0 and room.contains(p) for p in row)
    assert not any(a.overlaps(b) for a, b in zip(row, row[1:]))
    with pytest.raises(ValueError):
        L.along(room, (1, 1, 0.3), 5, "inner_left")
    assert not list(L.sites(room, (2, 4, 1), "ceiling"))
    assert len(list(L.sites(room, (2, 1, 1), "floor"))) == 9


def test_zones():
    a, b, c = L.divide(room, "x", [1, 2, 1])
    assert b.size()[0] == 3
    assert L.adjacent(dict(a=a, b=b, c=c), 4) == [("a", "b"), ("b", "c")]
    assert L.adjacent(dict(a=a, b=b), 4.1) == []
    assert not a.overlaps(b)


def test_passage():
    def path(gap):
        return L.reachable(
            room, [1, 2], [5, 2], [B((2, 0, 0), (3, 2, 4 - gap))], 0.8, 1.9
        )

    assert path(0.8) and not path(0.79)
    assert L.reachable(room, [1, 2], [5, 2], [B((2, 2, 0), (3, 3, 4))], 0.8, 1.9)
    assert not L.visible([1, 1, 2], [5, 1, 2], [B((2, 0, 0), (3, 2, 4))])
    assert L.visible([1, 2.5, 2], [5, 2.5, 2], [B((2, 0, 0), (3, 2, 4))])


def test_replan():
    a, b = L.divide(room, "x", [1, 1])
    tasks = {"first": lambda s, r: [a, b], "second": lambda s, r: [a]}
    result = L.solve(tasks, zone=room)
    assert result["scene"] == {"first": b, "second": a}
    assert result["backtracks"] == 1
    assert L.solve(tasks, budget=2)["status"] == "budget"
    assert L.solve(tasks, blocked=[a])["status"] == "unsatisfied"
    assert L.solve(tasks, score=lambda k, p, s: p.low[0])["backtracks"] == 0
    assert (
        L.solve(tasks, check=lambda k, p, s: "rule" if p == b else None)["status"]
        == "unsatisfied"
    )
    assert L.solve({}, fixed={"a": a}, accept=lambda s: "blocked")["scene"] == {}


def test_navigation_rejection():
    full = B((2, 0, 0), (3, 2, 4))
    short = B((2, 0, 0), (3, 2, 2))
    result = L.solve(
        {"x": lambda s, r: [full, short]},
        accept=lambda s: (
            None if L.reachable(room, [1, 2], [5, 2], s.values(), 0.8, 1.9) else "path"
        ),
    )
    assert result["scene"]["x"] == short and result["rejected"] == {"path": 1}
