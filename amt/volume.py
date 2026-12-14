"""Sparse global sample lattice with one owner per cell and shared boundary samples."""

from itertools import product
import numpy as np
from .common import require, number, integer
from .data_core import Field
from .events import Event, EventStream
from .geometry import Mesh
from .atelier import distance
from .composition_geometry import SurfaceMesh
from .fracture import accumulate


def _xyz(x):
    v = np.asarray(x, float)
    require(v.shape == (3,) and np.isfinite(v).all(), "Expected finite XYZ")
    return v


def _sample(source, x):
    if isinstance(source, Field):
        v = source.sample(x, points_axes=("x", "y", "z"))
    elif callable(source):
        v = source(x)
    else:
        v = source
    a = np.broadcast_to(np.asarray(v, float), x.shape[:-1])
    require(np.isfinite(a).all(), "Invalid grid sample")
    return a


class Volume:
    """Lazy signed volume with damage, material IDs, local edits and incremental chunk meshing."""

    def __init__(self, base, step, cells=16, origin=(0, 0, 0), material=0):
        self.base = base
        self.step = number(step, "step", 1e-5)
        self.cells = integer(cells, "cells", 2, 128)
        self.origin = _xyz(origin).copy()
        self.material = material
        self._blocks = {}
        self._dirty = set()

    def _start(self, key):
        a = _xyz(key)
        require(np.all(a == np.floor(a)), "Integer chunk index required")
        return a.astype(int) * self.cells

    def _read(self, lo, hi):
        shape = hi - lo + 1
        require(
            np.all(shape > 0) and shape.astype(float).prod() <= 4000000,
            "Split large bounds into smaller edits",
        )
        ids = np.indices(shape).reshape(3, -1).T + lo
        x = self.origin + ids * self.step
        labels = _sample(self.material, x)
        require(
            np.all((labels >= 0) & (labels == np.floor(labels))),
            "Expected natural material IDs",
        )
        a = np.zeros((len(x), 4))
        a[:, 0] = _sample(self.base, x)
        a[:, 2] = labels
        for k in product(
            *(range(l, h + 1) for l, h in zip(lo // self.cells, hi // self.cells))
        ):
            block = self._blocks.get(k)
            if not block:
                continue
            rel = np.array(list(block)) - lo
            keep = np.all((rel >= 0) & (rel < shape), axis=1)
            a[np.ravel_multi_index(rel[keep].T, shape)] = np.array(
                list(block.values())
            )[keep]
        return ids, x, a

    def _write(self, ids, rows):
        for i, row in zip(ids, rows):
            self._blocks.setdefault(tuple(i // self.cells), {})[tuple(i)] = tuple(row)
        # Chunk reads [start-1,start+cells+1], including both boundary layers.
        for side in product((-2, 0, 1) if self.cells == 2 else (-2, 1), repeat=3):
            self._dirty.update(
                map(tuple, np.unique((ids + side) // self.cells, axis=0).tolist())
            )

    def pop_dirty(self):
        """Return sorted chunk keys affected since last call and reset the queue."""
        keys = sorted(self._dirty)
        self._dirty.clear()
        return keys

    def field(self, key, channel="distance", halo=0):
        """Read a distance, damage, material or cut Field, optionally padded for collisions."""
        h = integer(halo, "halo", 0, 32)
        start = self._start(key)
        j = ("distance", "damage", "material", "cut").index(channel)
        a = self._read(start - h, start + self.cells + h)[2]
        return Field(
            a[:, j].reshape((self.cells + 1 + 2 * h,) * 3),
            tuple(self.origin + (start - h) * self.step),
            (self.step,) * 3,
            ("x", "y", "z"),
            "m" if j == 0 else "1",
        )

    def edit(self, path, radius, mode="carve", **options):
        """Sweep a sphere along XYZ points. Forward time, intensity, material and resistance to stamp."""
        p = np.asarray(path, float).reshape(-1, 3)
        require(len(p) > 0 and np.isfinite(p).all(), "Expected a finite path")
        r = number(radius, "radius", 1e-10)

        def sdf(x):
            if len(p) == 1:
                return np.linalg.norm(x - p[0], axis=1) - r
            return distance(x, np.stack((p[:-1], p[1:]), axis=1)) - r

        return self.stamp(sdf, (p.min(0) - r, p.max(0) + r), mode, **options)

    def stamp(
        self,
        shape,
        bounds,
        mode="carve",
        material=0,
        time=0,
        intensity=1,
        resistance=1,
        normal=None,
    ):
        """Apply a bounded custom signed shape. Emit one event per changed material and return EventStream."""
        require(mode in ("carve", "fill", "damage", "erode"), "Unknown edit")
        time = number(time, "time", 0)
        intensity = number(intensity, "intensity", 0)
        low, high = map(_xyz, bounds)
        require(np.all(high > low), "Empty bounds")
        ids, x, a = self._read(
            np.floor((low - self.origin) / self.step).astype(int) - 2,
            np.ceil((high - self.origin) / self.step).astype(int) + 2,
        )
        d = _sample(shape, x)
        before = a.copy()
        s, h, m, c = a.T
        if mode in ("damage", "erode"):
            active = (s < 0) & (d <= 0)
            h[:], _ = accumulate(h, active * intensity, _sample(resistance, x))
            if mode == "erode":
                remove = active & (h >= 1)
                s[remove] = self.step * 0.5
                c[remove] = 1
        else:
            fill = mode == "fill"
            target = np.minimum(s, d) if fill else np.maximum(s, -d)
            change = (d <= self.step * 1.75) & (target != s)
            s[change] = target[change]
            moved = (before[:, 0] < 0) != (s < 0)
            h[moved] = 0
            c[change] = 0 if fill else 1
            if fill:
                m[moved] = integer(material, "material", 0, 2147483647)
            active = moved
        changed = np.any(a != before, axis=1)
        active = active & changed
        events = []
        attrs = {}
        if normal is not None:
            v = _xyz(normal)
            require(np.linalg.norm(v) > 1e-10, "Expected a nonzero normal")
            attrs["normal"] = (v / np.linalg.norm(v)).tolist()
        for label in np.unique(m[active]):
            mask = active & (m == label)
            center = x[mask].mean(0)
            nearest = x[mask][np.argmin(np.linalg.norm(x[mask] - center, axis=1))]
            events.append(
                Event(
                    time,
                    mode,
                    nearest,
                    intensity,
                    **attrs,
                    material_id=int(label),
                    changed_volume_m3=float(
                        np.sum(mask & ((before[:, 0] < 0) != (s < 0))) * self.step**3
                    ),
                    samples=int(mask.sum()),
                    volume_m3=float(mask.sum() * self.step**3),
                    failed=int(np.sum(mask & (before[:, 1] < 1) & (h >= 1))),
                )
            )
        if changed.any():
            self._write(ids[changed], a[changed])
        return EventStream(events)

    def save(self, path):
        """Persist sparse overrides only in a compressed NumPy archive."""
        items = [item for b in self._blocks.values() for item in b.items()]
        with open(path, "wb") as f:
            np.savez_compressed(
                f,
                version=1,
                step=self.step,
                cells=self.cells,
                origin=self.origin,
                ids=np.array([i for i, v in items], int).reshape(-1, 3),
                rows=np.array([v for i, v in items], float).reshape(-1, 4),
            )

    @classmethod
    def restore(cls, path, base, material=0):
        """Restore overrides with the original user-provided base and material samplers."""
        with np.load(path, allow_pickle=False) as z:
            obj = cls(base, float(z["step"]), int(z["cells"]), z["origin"], material)
            i, a = z["ids"], z["rows"]
            require(
                z["version"] == 1
                and i.shape == (len(i), 3)
                and i.dtype.kind == "i"
                and a.shape == (len(i), 4)
                and np.isfinite(a).all()
                and np.all((a[:, 1] >= 0) & (a[:, 1] <= 1))
                and np.all(a[:, 2] == np.floor(a[:, 2]))
                and np.all(a[:, 2] >= 0)
                and np.isin(a[:, 3], [0, 1]).all(),
                "Invalid volume archive",
            )
            obj._write(i, a)
            return obj

    def mesh(self, key, tile=1):
        """Mesh signed chunks with consistent tetrahedral diagonals, world UVs and material slots."""
        from itertools import permutations

        start = self._start(key)
        n = self.cells
        tile = number(tile, "tile", 1e-7)
        grid = self._read(start - 1, start + n + 1)[2].reshape((n + 3,) * 3 + (4,))
        sdf = grid[..., 0]
        solid = sdf < 0
        count = sum(
            solid[i : i + n, j : j + n, k : k + n].astype(np.uint8)
            for i, j, k in product((1, 2), repeat=3)
        )
        active = np.argwhere((count > 0) & (count < 8)) + 1
        if not len(active):
            return None
        gradient = np.stack(np.gradient(sdf), axis=-1)
        basis = np.eye(3, dtype=int)
        # All six tetrahedra share the lower-to-upper body diagonal.
        pattern = np.array(
            [
                [basis[a] * 0, basis[a], basis[a] + basis[b], np.ones(3, int)]
                for a, b, c in permutations(range(3))
            ]
        )
        tet = (active[:, None, None, :] + pattern).reshape(-1, 4, 3)
        mask = solid[tuple(tet.transpose(2, 0, 1))]
        totals = mask.sum(1)
        pieces = []
        normals = []
        slots = []
        for size in (1, 2, 3):
            keep = totals == size
            if not keep.any():
                continue
            t = tet[keep]
            inside = t[mask[keep]].reshape(-1, size, 3)
            outside = t[~mask[keep]].reshape(-1, 4 - size, 3)
            # Fixed endpoint order makes shared crossings identical across chunks.
            left = np.repeat(inside, 4 - size, axis=1)
            right = np.tile(outside, (1, size, 1))
            il, ir = tuple(left.transpose(2, 0, 1)), tuple(right.transpose(2, 0, 1))
            a, b = grid[il], grid[ir]
            frac = a[..., 0] / (a[..., 0] - b[..., 0])
            eps = max(0.0001, 2e-6 / self.step)
            w = np.clip(frac, eps, 1 - eps)[..., None]
            xyz = self.origin + ((start - 1 + left) + (right - left) * w) * self.step
            normal = gradient[il] * (1 - w) + gradient[ir] * w
            direction = (right - left).mean(1)
            for pick in ([[0, 1, 2], [1, 3, 2]] if size == 2 else [[0, 1, 2]]):
                points = xyz[:, pick]
                ns = normal[:, pick]
                cross = np.cross(
                    points[:, 1] - points[:, 0], points[:, 2] - points[:, 0]
                )
                flip = (cross * direction).sum(1) < 0
                points[flip] = points[flip, ::-1]
                ns[flip] = ns[flip, ::-1]
                pieces.append(points)
                normals.append(ns)
                cut = np.maximum(a[:, pick, 3], b[:, pick, 3]).sum(1) >= 2
                labels = a[:, pick, 2]
                mat = np.where(labels[:, 1] == labels[:, 2], labels[:, 1], labels[:, 0])
                slots.extend(
                    ("cut_" if c else "surface_") + str(int(m))
                    for c, m in zip(cut, mat)
                )
        tri = np.concatenate(pieces)
        norms = np.concatenate(normals)
        g = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        norms /= np.maximum(np.linalg.norm(norms, axis=2, keepdims=True), 1e-20)
        bad = (np.sum(g * norms.mean(1), axis=1) <= 0) | (
            np.linalg.norm(norms, axis=2).min(1) < 0.99999
        )
        norms[bad] = (
            g[bad] / np.maximum(np.linalg.norm(g[bad], axis=1, keepdims=True), 1e-20)
        )[:, None, :]
        axis = np.argmax(abs(g), axis=1)
        uv = (
            np.take_along_axis(tri, ((axis[:, None, None] + [1, 2]) % 3), axis=2) / tile
        )
        mesh = Mesh(
            tri.reshape(-1, 3),
            norms.reshape(-1, 3),
            uv.reshape(-1, 2),
            np.arange(tri.size // 3).reshape(-1, 3),
        ).validate()
        return SurfaceMesh(mesh, np.asarray(slots))
