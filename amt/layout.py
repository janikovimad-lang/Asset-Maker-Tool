"""Deterministic spatial composition with explicit support faces and bounded search."""

import hashlib
import json
from collections import Counter
from dataclasses import dataclass, asdict
from itertools import combinations
from types import MappingProxyType
import numpy as np
from .common import require, number, integer

_EPS = 1e-8
_faces = {
    "top": (1, 1),
    "bottom": (1, -1),
    "left": (0, -1),
    "right": (0, 1),
    "front": (2, 1),
    "back": (2, -1),
}


def _hash(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def subseed(seed, *names):
    """Derive a stable independent 128-bit seed from JSON labels."""
    return int(_hash([seed, *names])[:32], 16)


def stream(seed, *names):
    """Open a repeatable PCG64 random stream for one named decision."""
    return np.random.Generator(np.random.PCG64(subseed(seed, *names)))


def weighted(items, weights, rng):
    """Order variants without replacement by relative weight. Zero excludes a variant."""
    items = list(items)
    w = np.asarray(weights, float)
    require(
        w.shape == (len(items),) and np.isfinite(w).all() and np.all(w >= 0),
        "Invalid weights",
    )
    ids = np.flatnonzero(w > 0)
    return [
        items[i]
        for i in ids[np.argsort(rng.exponential(size=len(ids)) / w[ids], kind="stable")]
    ]


def _xyz(x):
    a = np.asarray(x, float)
    require(a.shape == (3,) and np.isfinite(a).all(), "Expected finite XYZ")
    return a


@dataclass(frozen=True)
class Box:
    """World bounds in metres, optionally carrying an asset identifier and a Y quarter turn."""

    low: tuple
    high: tuple
    asset: str = ""
    turn: int = 0
    relation: str = ""
    parent: str = ""

    def __post_init__(self):
        lo, hi = _xyz(self.low), _xyz(self.high)
        require(
            np.all(hi > lo)
            and all(
                isinstance(s, str) for s in (self.asset, self.relation, self.parent)
            ),
            "Invalid bounds or labels",
        )
        object.__setattr__(self, "low", tuple(lo.tolist()))
        object.__setattr__(self, "high", tuple(hi.tolist()))
        integer(self.turn, "turn", 0, 3)

    def size(self):
        """Return world XYZ extents."""
        return np.subtract(self.high, self.low)

    def center(self):
        """Return the XYZ midpoint."""
        return np.add(self.high, self.low) * 0.5

    def contains(self, other):
        """Test full containment including boundary contact."""
        return bool(
            np.all(np.subtract(other.low, self.low) >= -_EPS)
            and np.all(np.subtract(self.high, other.high) >= -_EPS)
        )

    def overlaps(self, other):
        """Test positive 3D overlap. Flush face contacts are allowed."""
        return bool(
            np.all(
                np.minimum(self.high, other.high) - np.maximum(self.low, other.low)
                > _EPS
            )
        )

    def place(self, mesh):
        """Rotate a matching Mesh about Y and translate its actual bounds to this placement."""
        r = np.linalg.matrix_power(
            np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]), self.turn
        )
        m = mesh.rotated(r)
        require(
            np.allclose(np.ptp(m.positions, axis=0), self.size(), rtol=0, atol=1e-6),
            "Mesh dimensions differ from placement",
        )
        return m.moved(self.low - m.positions.min(0))


def bounds(mesh, asset=""):
    """Extract an axis-aligned planning proxy from a solid mesh."""
    return Box(mesh.positions.min(0), mesh.positions.max(0), asset)


def divide(zone, axis, ratios, gap=0):
    """Split a region proportionally along x, y or z with optional space between children."""
    i = ("x", "y", "z").index(axis)
    w = np.asarray(ratios, float)
    require(
        w.ndim == 1 and len(w) > 0 and np.isfinite(w).all() and np.all(w > 0),
        "Invalid ratios",
    )
    space = zone.size()[i] - number(gap, "gap", 0) * (len(w) - 1)
    require(space > 0, "No space left")
    lo = np.array(zone.low)
    out = []
    for width in space * w / w.sum():
        hi = np.array(zone.high)
        hi[i] = lo[i] + width
        out.append(Box(lo, hi))
        lo[i] = hi[i] + gap
    return out


def adjacent(zones, width=0):
    """List pairs of side-adjacent zones with enough shared horizontal span and height overlap."""
    width = number(width, "width", 0)
    result = []
    for (a, x), (b, y) in combinations(zones.items(), 2):
        d = np.minimum(x.high, y.high) - np.maximum(x.low, y.low)
        if d[1] > _EPS and any(
            abs(d[i]) <= _EPS and d[2 - i] > _EPS and d[2 - i] + _EPS >= width
            for i in (0, 2)
        ):
            result.append((a, b))
    return result


def attach(
    target, size, face="top", uv=(0.5, 0.5), gap=0, asset="", turn=None, parent=""
):
    """Place on top, hang under a ceiling or mount against a wall at normalized face coordinates."""
    opposite = {
        "floor": "top",
        "ceiling": "bottom",
        "inner_left": "right",
        "inner_right": "left",
        "inner_back": "front",
        "inner_front": "back",
    }
    side = opposite.get(face, face)
    require(side in _faces, "Unknown face")
    axis, sign = _faces[side]
    turn = (
        {"right": 1, "left": 3, "back": 2}.get(side, 0)
        if turn is None
        else integer(turn, "turn", 0, 3)
    )
    shape = _xyz(size)
    if turn % 2:
        shape = shape[::-1]
    require(np.all(shape > 0), "Invalid size")
    axes = [i for i in range(3) if i != axis]
    if axis == 0:
        axes.reverse()
    uv = np.asarray(uv, float)
    require(uv.shape == (2,) and np.all((uv >= 0) & (uv <= 1)), "Expected UV in 0..1")
    free = target.size() - shape
    require(np.all(free[axes] >= -_EPS), "Footprint exceeds face")
    lo = np.array(target.low)
    lo[axes] += free[axes] * uv
    gap = number(gap, "gap", 0)
    if face in opposite:
        require(free[axis] + _EPS >= gap, "Footprint exceeds face")
        lo[axis] += gap if sign > 0 else free[axis] - gap
    else:
        lo[axis] = (
            target.high[axis] + gap
            if sign > 0
            else target.low[axis] - gap - shape[axis]
        )
    return Box(lo, lo + shape, asset, turn, face, parent)


def on(target, size, **options):
    """Rest an object on a support or tabletop."""
    return attach(target, size, "top", **options)


def under(target, size, **options):
    """Hang an object flush under a ceiling or shelf."""
    return attach(target, size, "bottom", **options)


def against(target, size, face="front", **options):
    """Mount on a vertical wall, facing outward. Use uv=(u,0) for floor alignment."""
    require(
        face
        in (
            "left",
            "right",
            "front",
            "back",
            "inner_left",
            "inner_right",
            "inner_front",
            "inner_back",
        ),
        "Expected vertical face",
    )
    return attach(target, size, face, **options)


def along(target, size, count, face="front", v=0, **options):
    """Space a row along a wall or support without overlapping footprints."""
    count = integer(count, "count", 1, 10000)
    row = [
        attach(target, size, face, (u, v), **options)
        for u in (np.linspace(0, 1, count) if count > 1 else [0.5])
    ]
    require(count == 1 or not row[0].overlaps(row[1]), "Row exceeds face")
    return row


def sites(target, size, face="top", grid=(3, 3), **options):
    """Yield alternative contact placements including corners and edges. Skip oversize variants."""
    a, b = [integer(k, "grid", 1, 256) for k in grid]
    for u in (np.linspace(0, 1, a) if a > 1 else [0.5]):
        for v in (np.linspace(0, 1, b) if b > 1 else [0.5]):
            try:
                yield attach(target, size, face, (u, v), **options)
            except ValueError as exc:
                if str(exc) == "Footprint exceeds face":
                    return
                raise


def visible(start, end, obstacles):
    """Test a line segment against solid boxes. Touching a box blocks visibility."""
    a = _xyz(start)
    delta = _xyz(end) - a
    for box in obstacles:
        lo, hi = 0.0, 1.0
        for i, d in enumerate(delta):
            if abs(d) < 1e-14:
                if not box.low[i] <= a[i] <= box.high[i]:
                    break
            else:
                l, h = sorted(((box.low[i] - a[i]) / d, (box.high[i] - a[i]) / d))
                lo = max(lo, l)
                hi = min(hi, h)
                if lo > hi:
                    break
        else:
            return False
    return True


def reachable(zone, start, end, obstacles, width, height):
    """Check an XZ passage on a flat floor for an upright square footprint using rectangle boundaries."""
    from scipy.ndimage import label

    r = (number(width, "width", 1e-8) - 1e-9) / 2
    top = zone.low[1] + number(height, "height", 1e-8)
    low = np.array(zone.low)[::2] + r
    high = np.array(zone.high)[::2] - r
    if top > zone.high[1] + _EPS or np.any(low >= high):
        return False
    points = np.asarray([start, end], float)
    require(points.shape == (2, 2) and np.isfinite(points).all(), "Expected XZ points")
    if np.any(points < low - _EPS) or np.any(points > high + _EPS):
        return False
    rects = []
    for obj in obstacles:
        if obj.high[1] <= zone.low[1] + _EPS or obj.low[1] >= top - _EPS:
            continue
        l = np.maximum(low, np.array(obj.low)[::2] - r)
        h = np.minimum(high, np.array(obj.high)[::2] + r)
        if np.all(h - l > _EPS):
            rects.append((l, h))
    axes = [
        np.unique([low[i], high[i], *(p[i] for pair in rects for p in pair)])
        for i in range(2)
    ]
    require(
        len(axes[0]) * len(axes[1]) <= 4000000, "Split navigation into smaller regions"
    )
    x, z = axes
    free = np.ones((len(x) - 1, len(z) - 1), bool)
    for l, h in rects:
        a, b = np.searchsorted(x, [l[0], h[0]])
        c, d = np.searchsorted(z, [l[1], h[1]])
        free[a:b, c:d] = False
    groups, _ = label(free)

    def ids(point):
        masks = [
            (axis[:-1] <= p + _EPS) & (axis[1:] >= p - _EPS)
            for axis, p in zip(axes, point)
        ]
        return set(groups[np.ix_(*masks)].flat) - {0}

    return bool(ids(points[0]) & ids(points[1]))


def solve(
    tasks,
    seed=0,
    zone=None,
    blocked=(),
    fixed=None,
    check=None,
    score=None,
    accept=None,
    budget=10000,
    exclude=(),
):
    """Search ordered candidate factories with backtracking, hard rules, local preferences and replay metadata."""
    integer(budget, "budget", 1, 10000000)
    scene = dict(fixed or {})
    keys = list(tasks)
    require(
        len(keys) < 500
        and all(isinstance(k, str) and k for k in [*keys, *scene])
        and not set(keys).intersection(scene),
        "Invalid or duplicate task",
    )
    blocked = tuple(blocked)
    excluded = set(exclude)
    failures = Counter()
    trace = []
    attempts = 0
    returns = 0
    limited = False

    def reason(box):
        if zone is not None and not zone.contains(box):
            return "outside"
        if any(box.overlaps(b) for b in blocked):
            return "reserved"
        for k, b in scene.items():
            if box.overlaps(b):
                return "collision/" + k
        return None

    for key, box in list(scene.items()):
        del scene[key]
        require(reason(box) is None, "Invalid fixed object " + key)
        scene[key] = box

    def visit(depth):
        nonlocal attempts, returns, limited
        state = MappingProxyType(scene.copy())
        if depth == len(keys):
            if fingerprint(state) in excluded:
                failures["duplicate"] += 1
                return False
            issue = accept(state) if accept else None
            if issue:
                failures[str(issue)] += 1
                return False
            return True
        key = keys[depth]
        rng = stream(seed, key)
        candidates = tasks[key](state, rng)

        def ordered():
            if score is None:
                for i, b in enumerate(candidates):
                    yield i, b, 0.0
            else:
                ranked = []
                for i, b in enumerate(candidates):
                    require(i < 10000, "Too many ranked options per task")
                    rank = float(score(key, b, state))
                    require(np.isfinite(rank), "Invalid preference")
                    ranked.append((i, b, rank))
                yield from sorted(ranked, key=lambda item: -item[2])

        found = False
        for index, box, rank in ordered():
            found = True
            if attempts >= budget:
                limited = True
                return False
            attempts += 1
            issue = reason(box) or (check(key, box, state) if check else None)
            if issue:
                failures[key + "/" + str(issue)] += 1
                continue
            scene[key] = box
            trace.append(
                dict(
                    task=key,
                    seed=str(subseed(seed, key)),
                    index=index,
                    score=rank,
                    **asdict(box)
                )
            )
            if visit(depth + 1):
                return True
            trace.pop()
            del scene[key]
            returns += 1
            if limited:
                return False
        if not found:
            failures[key + "/empty"] += 1
        return False

    ok = visit(0)
    return dict(
        status="ok" if ok else "budget" if limited else "unsatisfied",
        scene=scene if ok else {},
        fingerprint=fingerprint(scene) if ok else None,
        seed=seed,
        trace=trace,
        attempts=attempts,
        backtracks=returns,
        rejected=dict(failures),
    )


def fingerprint(scene, precision=4):
    """Hash the asset layout without the seed, input order or decision trace."""
    integer(precision, "precision", 0, 12)
    return _hash(
        sorted(
            (b.asset, b.turn, *[round(x, precision) or 0 for x in b.low + b.high])
            for b in scene.values()
        )
    )
