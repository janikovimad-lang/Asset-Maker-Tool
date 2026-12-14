"""Offline particles, arbitrary channels, sampling and swept contacts in XYZ metres."""

import numpy as np
from scipy.spatial import cKDTree
from .common import require, integer, number, AssetError
from .atelier import Selection, _unit
from .geometry import Mesh
from .assembly_surface import _Surface
from .data_core import Field
from .events import Event, EventStream, Curve


class ParticleSet:
    """Mutable structure of arrays. Time is absolute, birth inclusive, death exclusive."""

    def __init__(self, position, velocity=(0, 0, 0), birth=0, lifetime=1, **attrs):
        q = np.asarray(position, float)
        require(
            q.ndim == 2
            and q.shape[1] == 3
            and len(q) <= 1000000
            and np.isfinite(q).all(),
            "Expected Nx3 positions",
        )
        self.position = q.copy()
        self.velocity = np.broadcast_to(velocity, q.shape).astype(float).copy()
        self.birth = np.broadcast_to(birth, (len(q),)).astype(float).copy()
        self.lifetime = np.broadcast_to(lifetime, (len(q),)).astype(float).copy()
        require(
            np.isfinite(self.velocity).all()
            and np.isfinite(self.birth).all()
            and np.isfinite(self.lifetime).all()
            and np.all(self.birth >= 0)
            and np.all(self.lifetime > 0),
            "Invalid state",
        )
        self.time = 0.0
        self.id = np.arange(len(q))
        self.active = np.ones(len(q), bool)
        self.fixed = np.zeros(len(q), bool)
        self.attrs = {}
        for k, v in dict(
            size=0.01,
            mass=1.0,
            opacity=1.0,
            emission=0.0,
            color=np.ones(q.shape),
            parent_id=-1,
            rotation=0.0,
            angular_velocity=0.0,
        ).items():
            self.attribute(k, v)
        for k, v in attrs.items():
            self.attribute(k, v)

    @property
    def age(self):
        return self.time - self.birth

    @property
    def alive(self):
        return self.active & (self.age >= 0) & (self.time < self.birth + self.lifetime)

    def attribute(self, name, value):
        """Add or replace a numeric custom channel. One row per particle or a scalar."""
        v = np.asarray(value)
        require(
            name.isidentifier()
            and not hasattr(self, name)
            and v.dtype.kind in "fiub"
            and np.isfinite(v).all(),
            "Invalid particle channel",
        )
        if v.ndim == 0:
            v = np.full(len(self.id), v)
        require(len(v) == len(self.id), "Expected one value per particle")
        self.attrs[name] = v.copy()
        return self

    def map(self, source, target, curve):
        """Map age, life fraction, speed or a named scalar through a Curve or callback."""
        x = (
            self.age
            if source == "age"
            else (
                self.age / self.lifetime
                if source == "life"
                else (
                    np.linalg.norm(self.velocity, axis=1)
                    if source == "speed"
                    else self.attrs[source]
                )
            )
        )
        return self.attribute(target, curve(x))

    def snapshot(self):
        """Independent active arrays including identity, time, age and arbitrary attributes."""
        mask = self.alive
        return dict(
            time=self.time,
            **{
                k: v[mask].copy()
                for k, v in dict(
                    id=self.id,
                    position=self.position,
                    velocity=self.velocity,
                    age=self.age,
                    birth=self.birth,
                    lifetime=self.lifetime,
                    **self.attrs
                ).items()
            }
        )


def schedule(duration, rate=None, bursts=(), path=None, spacing=None, seed=0, jitter=0):
    """Return spawn times from bursts, rate per second or distance along a vector Curve."""
    number(duration, "duration", 1e-8, 3600)
    times = []
    for t, n in bursts:
        require(len(times) + n <= 1000000, "Burst budget exceeded")
        times.extend([number(t, "time", 0, duration)] * integer(n, "count", 0, 1000000))
    if rate is not None:
        t = np.linspace(0, duration, 4097)
        r = np.broadcast_to(rate(t) if callable(rate) else rate, t.shape)
        require(np.all(r >= 0), "Negative emission rate")
        area = np.r_[0, np.cumsum((r[1:] + r[:-1]) * 0.5 * np.diff(t))]
        require(area[-1] <= 1000000, "Emission budget exceeded")
        times.extend(np.interp(np.arange(0.5, area[-1], 1), area, t))
    if path is not None:
        dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path.values, axis=0), axis=1))]
        require(
            dist[-1] / number(spacing, "spacing", 1e-9) <= 1000000,
            "Path emission budget exceeded",
        )
        times.extend(np.interp(np.arange(0, dist[-1], spacing), dist, path.t))
    require(len(times) <= 1000000, "Emission budget exceeded")
    a = np.array(times) + np.random.default_rng(seed).uniform(
        -jitter, jitter, len(times)
    )
    return np.sort(np.clip(a, 0, np.nextafter(float(duration), 0)))


def emit(
    source,
    count=1,
    seed=0,
    speed=0,
    direction=(0, 1, 0),
    spread=0,
    birth=0,
    lifetime=1,
    weights=None,
    surface=None,
    **attrs
):
    """Sample point, polyline, bounds, mesh, selection, scalar Field, events or live parent particles."""
    rng = np.random.default_rng(seed)
    if isinstance(source, EventStream) and callable(count):
        counts = [integer(count(e), "children", 0, 1000000) for e in source]
        require(sum(counts) <= 1000000, "Child budget exceeded")
        source = EventStream(e for e, k in zip(source, counts) for _ in range(k))
        count = 1
    n = integer(count, "count", 0, 1000000)
    data = {}
    norm = None
    if isinstance(source, ParticleSet):
        s = source.snapshot()
        ix = rng.choice(len(s["id"]), n)
        p = s["position"][ix]
        data["parent_id"] = s["id"][ix]
    elif isinstance(source, EventStream):
        require(n * len(source) <= 1000000, "Child budget exceeded")
        rows = [e for e in source for _ in range(n)]
        n = len(rows)
        p = np.array([e["position"] for e in rows]).reshape(-1, 3)
        birth = np.array([e["time"] for e in rows]) + birth
        norm = np.array([e.get("normal", [0, 1, 0]) for e in rows]).reshape(-1, 3)
        data["parent_id"] = np.array([e.get("particle_id", -1) for e in rows])
        data["intensity"] = np.array([e["intensity"] for e in rows])
    elif isinstance(source, (Mesh, Selection)):
        m = source.mesh if isinstance(source, Selection) else source
        ids = (
            np.flatnonzero(source.faces)
            if isinstance(source, Selection)
            else np.arange(len(m.triangles))
        )
        f = m.triangles[ids]
        a, b, c = m.positions[f].transpose(1, 0, 2)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        if weights is not None:
            area *= np.asarray(weights)[ids]
        require(area.sum() > 0, "Empty emission region")
        idx = rng.choice(len(f), n, p=area / area.sum())
        tri = f[idx]
        data["face_id"] = ids[idx]
        w = rng.dirichlet([1, 1, 1], n)
        p = (m.positions[tri] * w[..., None]).sum(1)
        norm = _unit((m.normals[tri] * w[..., None]).sum(1))
        uv = (m.uv[tri] * w[..., None]).sum(1)
        data["uv"] = uv
        if surface is not None:
            from .lookdev import _sample

            for k in ("color", "metallic", "roughness", "ao", "height"):
                if getattr(surface, k) is not None:
                    data[k] = _sample(getattr(surface, k), uv)
    elif isinstance(source, Field):
        a = source.values
        require(
            a.ndim == len(source.axes)
            and set(source.axes) <= set("xyz")
            and a.min() >= 0
            and a.sum() > 0,
            "Expected positive spatial mask",
        )
        idx = rng.choice(a.size, n, p=a.ravel() / a.sum())
        q = np.stack(np.unravel_index(idx, a.shape), 1) * source.spacing + source.origin
        p = np.zeros((n, 3))
        p[:, ["xyz".index(k) for k in source.axes]] = q
        data["weight"] = a.ravel()[idx]
    elif isinstance(source, dict):
        p = rng.uniform(source["low"], source["high"], (n, 3))
    elif isinstance(source, Curve):
        p = source(np.broadcast_to(birth, (n,)))
    else:
        a = np.asarray(source, float)
        if a.shape == (3,):
            p = np.broadcast_to(a, (n, 3))
        else:
            seg = np.stack([a[:-1], a[1:]], 1) if a.ndim == 2 else a
            length = np.linalg.norm(seg[:, 1] - seg[:, 0], axis=1)
            ix = rng.choice(len(seg), n, p=length / length.sum())
            p = seg[ix, 0] + rng.random((n, 1)) * (seg[ix, 1] - seg[ix, 0])
    if norm is not None:
        data["normal"] = norm
    axis = _unit(
        np.broadcast_to(
            norm if isinstance(direction, str) and direction == "normal" else direction,
            (n, 3),
        )
    )
    tangent = _unit(np.cross(axis, np.eye(3)[np.argmin(abs(axis), axis=1)]))
    cos = rng.uniform(np.cos(np.deg2rad(number(spread, "spread", 0, 180))), 1, (n, 1))
    phi = rng.uniform(0, 2 * np.pi, (n, 1))
    d = cos * axis + np.sqrt(1 - cos * cos) * (
        np.cos(phi) * tangent + np.sin(phi) * np.cross(axis, tangent)
    )
    return ParticleSet(
        p,
        d * np.broadcast_to(speed, (n,))[:, None],
        birth,
        lifetime,
        **{**data, **attrs}
    )


def force(
    p, kind, strength=1, axis=(0, -1, 0), center=(0, 0, 0), scale=1, field=None, mask=1
):
    """Return accelerations for gravity, drag, wind, attract, repel, vortex, curl, follow, cohesion or separation."""
    x = p.position - center
    v = p.velocity
    u = _unit(axis)
    number(scale, "scale", 1e-9)
    if kind in ("wind", "gravity"):
        a = np.broadcast_to(u, v.shape)
    elif kind == "drag":
        a = -v
    elif kind in ("attract", "repel"):
        a = (
            x
            / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), scale)
            * (-1 if kind == "attract" else 1)
        )
    elif kind == "vortex":
        a = np.cross(u, x) / scale
    elif kind in ("curl", "turbulence"):
        q = x / scale + p.time
        a = np.sin(np.roll(q, 1, axis=1)) + np.cos(np.roll(q, 2, axis=1) * 1.71)
        if kind == "turbulence":
            a += np.sin(q * 2.35)
    elif kind == "follow":
        require(
            set(field.axes) == set("xyz")
            and field.values.ndim == 4
            and field.values.shape[-1] == 3,
            "Expected XYZ velocity field",
        )
        a = (
            field.sample(p.position, points_axes=("x", "y", "z"))[
                :, [field.axes.index(k) for k in "xyz"]
            ]
            - v
        )
    elif kind == "curve":
        path = np.asarray(field, float)
        idx = cKDTree(path).query(p.position)[1]
        a = path[idx] - p.position + np.gradient(path, axis=0)[idx] - v
    elif kind in ("separation", "cohesion"):
        ids = np.flatnonzero(p.alive)
        tree = cKDTree(x[ids])
        require(
            tree.count_neighbors(tree, scale) < 2000000, "Neighbour budget exceeded"
        )
        i, j = ids[tree.query_pairs(scale, output_type="ndarray")].T
        diff = (x[i] - x[j]) / scale * (1 if kind == "separation" else -1)
        a = np.zeros_like(v)
        np.add.at(a, i, diff)
        np.add.at(a, j, -diff)
    else:
        raise ValueError("Unknown force")
    return a * np.broadcast_to(np.asarray(strength) * mask, (len(v),))[:, None]


def _sphere_hit(tris, x, d, length, r):
    # Candidate face planes, edge cylinders and vertex spheres.
    lo = np.minimum(x, x + d * length) - r
    hi = np.maximum(x, x + d * length) + r
    keep = np.all((tris.max(1) >= lo) & (tris.min(1) <= hi), axis=1)
    best = None

    def consider(t, n):
        nonlocal best
        if (
            -1e-10 <= t <= length + 1e-10
            and n @ d < -1e-10
            and (best is None or t < best[0])
        ):
            best = max(0, t), n

    def root(q, w):
        a = w @ w
        b = q @ w
        c = q @ q - r * r
        det = b * b - a * c
        if a > 1e-16 and det >= 0 and b < 0:
            return max(0, c / (-b + np.sqrt(det)))

    for tri in tris[keep]:
        normal = _unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
        edges = list(zip(tri, np.roll(tri, -1, axis=0)))
        n = normal if normal @ d < 0 else -normal
        height = (x - tri[0]) @ n
        if n @ d < -1e-12 and height >= 0:
            t = max(0, (r - height) / (n @ d))
            if all(np.cross(b - a, x + t * d - a) @ normal >= -1e-12 for a, b in edges):
                consider(t, n)
        for a, b in edges:
            e = _unit(b - a)
            q = x - a
            t = root(q, d)
            if t is not None:
                consider(t, _unit(q + t * d))
            perp = q - e * (e @ q)
            v = d - e * (e @ d)
            t = root(perp, v)
            if t is not None and 0 <= (q + t * d) @ e <= np.linalg.norm(b - a):
                consider(t, _unit(perp + t * v))
    return best


def _collider(target):
    if isinstance(target, Selection):
        from .atelier import split

        target = split(target)
    if isinstance(target, Mesh):
        s = _Surface(target.positions[target.triangles])

        def hit(x, d, length, radius=0):
            if radius:
                return _sphere_hit(
                    target.positions[target.triangles], x, d, length, radius
                )
            try:
                point, n, t = s.project(x, d, length, "both")
            except AssetError:
                return None
            return max(0, t), n if n @ d < 0 else -n

        return hit
    if isinstance(target, Field):
        require(
            len(target.axes) == 3 and target.values.ndim == 3,
            "Expected signed distance Field",
        )

        def sdf(x, d, length, radius=0):
            n = int(np.ceil(length / min(target.spacing) * 3))
            require(n <= 1024, "Reduce step length")

            def val(q):
                return target.sample(q, points_axes=("x", "y", "z")) - radius

            ts = np.linspace(0, length, n + 1)
            v = val(x + ts[:, None] * d)
            k = np.flatnonzero((v[:-1] >= 0) & (v[1:] < 0))
            if not len(k):
                return None
            i = k[0]
            t = ts[i] + (ts[i + 1] - ts[i]) * v[i] / (v[i] - v[i + 1])
            q = x + t * d
            delta = np.eye(3) * min(target.spacing) * 0.25
            return t, _unit(val(q + delta) - val(q - delta))

        return sdf
    o, n = target
    n = _unit(n)

    def plane(x, d, length, radius=0):
        if d @ n >= -1e-12:
            return None
        t = ((o - x) @ n + radius) / float(d @ n)
        if radius and t < 0 and (x - o) @ n >= 0:
            t = 0
        if -1e-10 <= t <= length + 1e-10:
            return max(t, 0), n

    return plane


def advance(
    p,
    dt,
    acceleration=(0, 0, 0),
    target=None,
    response="bounce",
    restitution=0.4,
    friction=0.2,
    surface_id=None,
    radius=None,
    max_hits=1,
):
    """Advance in place and return timestamped birth, contact and death events. Swept points or spheres with a bounded contact count."""
    number(dt, "dt", 1e-9, 1)
    number(restitution, "restitution", 0, 1)
    number(friction, "friction", 0, 1)
    require(
        callable(response)
        or response
        in ("bounce", "slide", "stick", "stop", "kill", "pass", "deposit", "split"),
        "Unknown response",
    )
    integer(max_hits, "max_hits", 1, 64)
    if radius is None:
        radius = p.attrs.get("radius", 0.0)
    radii = np.broadcast_to(
        np.asarray(radius(p) if callable(radius) else radius, float), (len(p.id),)
    )
    require(np.all(np.isfinite(radii) & (radii >= 0)), "Invalid collision radius")
    end = p.time + dt
    start = np.maximum(p.time, p.birth)
    stop = np.minimum(end, p.birth + p.lifetime)
    delta = np.maximum(0, stop - start)
    live = p.active & (delta > 0)
    mobile = live & ~p.fixed
    acc = acceleration(p) if callable(acceleration) else acceleration
    a = np.broadcast_to(acc, p.velocity.shape)
    require(np.isfinite(a).all(), "Nonfinite acceleration")
    rows = []
    for i in np.flatnonzero(live & (p.birth >= p.time)):
        rows.append(Event(p.birth[i], "birth", p.position[i], particle_id=int(i)))
    v = p.velocity.copy()
    v[mobile] += a[mobile] * delta[mobile, None]
    new = p.position.copy()
    new[mobile] += v[mobile] * delta[mobile, None]
    if target is not None:
        hit = target if callable(target) else _collider(target)
        for i in np.flatnonzero(mobile):
            center = p.position[i].copy()
            now = start[i]
            for iteration in range(max_hits):
                speed = np.linalg.norm(v[i])
                if speed < 1e-12:
                    break
                d = v[i] / speed
                length_limit = speed * (stop[i] - now)
                if length_limit <= 1e-12:
                    break
                r = (
                    hit(center, d, length_limit, radii[i])
                    if radii[i] > 0
                    else hit(center, d, length_limit)
                )
                if r is None:
                    break
                length, n = r
                if (
                    not radii[i]
                    and length <= 1e-10
                    and getattr(p, "_last_hit", {}).get(i) == start[i]
                ):
                    break
                time = now + length / speed
                center = center + length * d
                point = center - radii[i] * n
                if not hasattr(p, "_last_hit"):
                    p._last_hit = {}
                if response in ("pass", "bounce"):
                    p._last_hit[i] = stop[i] if abs(time - stop[i]) < 1e-10 else time
                normal = v[i] @ n
                source = v[i].copy()
                if callable(response):
                    v[i] = response(i, point.copy(), source.copy(), n.copy())
                elif response in ("stop", "stick", "kill", "deposit", "split"):
                    v[i] = 0
                elif response != "pass":
                    v[i] = (v[i] - normal * n) * (1 - friction) - normal * n * (
                        restitution if response == "bounce" else 0
                    )
                require(np.isfinite(v[i]).all(), "Nonfinite collision response")
                if response == "stick":
                    p.fixed[i] = True
                if response in ("kill", "deposit", "split"):
                    p.active[i] = False
                if response != "pass":
                    new[i] = center + v[i] * max(0, stop[i] - time)
                rows.append(
                    Event(
                        time,
                        "contact",
                        point,
                        abs(normal),
                        normal=n.tolist(),
                        velocity=source.tolist(),
                        velocity_after=v[i].tolist(),
                        particle_id=int(i),
                        surface_id=surface_id,
                        collision_radius=float(radii[i]),
                        center=center.tolist(),
                        mass=float(p.attrs["mass"][i]),
                    )
                )
                if not p.active[i]:
                    rows.append(Event(time, "death", point, particle_id=int(i)))
                if response == "pass" or not p.active[i] or p.fixed[i]:
                    break
                now = time
                center = center + 1e-9 * n
                if max_hits > 1 and iteration + 1 == max_hits:
                    new[i] = center
    for i in np.flatnonzero(live & p.active & (p.birth + p.lifetime <= end)):
        rows.append(Event(stop[i], "death", new[i], particle_id=int(i)))
    p.attrs["rotation"] = (
        p.attrs["rotation"] + p.attrs["angular_velocity"] * delta * live
    )
    p.position[:] = new
    p.velocity[:] = v
    p.time = end
    return EventStream(rows)


def simulate(p, duration, fps=60, substeps=1, record=True, **options):
    """Run a bounded offline interval, sampling the state at frame starts. Return snapshots and events."""
    from .events import Timeline

    clock = Timeline(duration, fps)
    integer(substeps, "substeps", 1, 256)
    if options.get("target") is not None and not callable(options["target"]):
        options["target"] = _collider(options["target"])
    start = p.time
    frames = []
    events = []
    bindings = options.pop("bindings", ())
    if record:
        require(
            len(clock.times()) * len(p.id) <= 5000000,
            "Reduce cached duration, count or fps, or stream advance()",
        )
    for i, t in enumerate(clock.times()):
        for source, target, curve in bindings:
            p.map(source, target, curve)
        if record:
            frames.append(p.snapshot())
        until = start + min((i + 1) / fps, duration)
        dt = (until - p.time) / substeps
        for sub in range(substeps):
            events.extend(
                advance(p, until - p.time if sub == substeps - 1 else dt, **options)
            )
        p.time = until
    return frames, EventStream(events)


def emit_mask(mesh, weight, count=1, seed=0, **options):
    """Sample a UV material mask on a unique chart with area-corrected barycentric emission."""
    from .lookdev import _sample

    a = weight.values if isinstance(weight, Field) else np.asarray(weight, float)
    require(
        a.ndim == 2 and np.isfinite(a).all() and np.min(a) >= 0 and a.max() > 0,
        "Nonempty nonnegative mask required",
    )
    rng = np.random.default_rng(seed)
    integer(count, "count", 1, 1000000)
    need = count
    groups = []
    for _ in range(64):
        n = min(100000, max(128, need * 3))
        q = emit(mesh, n, seed=int(rng.integers(2**32)), **options)
        require("uv" in q.attrs, "Need a mesh or selection")
        ids = np.flatnonzero(rng.random(n) * a.max() < _sample(a, q.attrs["uv"]))[:need]
        groups.append((q, ids))
        need -= len(ids)
        if not need:
            break
    require(
        need == 0,
        "Insufficient mask coverage. Restrict source faces or increase mask area.",
    )

    def gather(fn):
        return np.concatenate([fn(q)[ids] for q, ids in groups])

    return ParticleSet(
        gather(lambda q: q.position),
        gather(lambda q: q.velocity),
        gather(lambda q: q.birth),
        gather(lambda q: q.lifetime),
        **{k: gather(lambda q: q.attrs[k]) for k in groups[0][0].attrs}
    )


def distance_field(mask):
    """Convert a 3D occupied grid to approximate signed distances, negative inside."""
    from scipy.ndimage import distance_transform_edt

    inside = mask.values > 0
    require(
        inside.ndim == 3 and len(mask.axes) == 3 and inside.any() and not inside.all(),
        "Expected mixed voxel occupancy",
    )
    return mask.with_values(
        distance_transform_edt(~inside, sampling=mask.spacing)
        - distance_transform_edt(inside, sampling=mask.spacing),
        "m",
    )


def surface_force(p, mesh, axis=(0, -1, 0), offset=0, strength=10):
    """Project along an axis and return a damped normal acceleration for surface following."""
    s = _Surface(mesh.positions[mesh.triangles])
    a = np.zeros_like(p.velocity)
    d = _unit(axis)
    for i in np.flatnonzero(p.alive):
        try:
            q, n, _ = s.project(p.position[i], d, 1e5, "front", signed=True)
        except AssetError:
            continue
        a[i] = n * (
            strength * ((q - p.position[i]) @ n + offset)
            - 2 * np.sqrt(strength) * (p.velocity[i] @ n)
        )
    return a
