"""Independent Y-up metre mesh construction. Duplicated UV seams are intentional."""
from dataclasses import dataclass
import numpy as np
from .common import require, vec, number, integer

@dataclass
class Mesh:
    positions: np.ndarray
    normals: np.ndarray
    uv: np.ndarray
    triangles: np.ndarray

    def validate(self):
        p, n, u, f = (self.positions, self.normals, self.uv, self.triangles)
        require(p.ndim == 2 and p.shape[1] == 3 and (n.shape == p.shape) and (u.shape == (len(p), 2)), 'Invalid mesh attributes')
        require(all((np.isfinite(a).all() for a in (p, n, u))), 'Nonfinite mesh')
        require(np.issubdtype(f.dtype, np.integer) and f.ndim == 2 and f.shape[1] == 3 and (len(f) > 0) and (f.min() >= 0) and (f.max() < len(p)), 'Invalid indices')
        cross = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        require(np.min(np.linalg.norm(cross, axis=1)) > 1e-12, 'Degenerate triangles')
        require(np.max(np.abs(np.linalg.norm(n, axis=1) - 1)) < 0.0001, 'Nonunit normals')
        require(np.min(np.sum(cross * n[f].mean(axis=1), axis=1)) >= -1e-08, 'Reversed winding')
        return self

    def moved(self, offset):
        return Mesh(self.positions + np.array(offset), self.normals.copy(), self.uv.copy(), self.triangles.copy())

    def rotated(self, rotation):
        return Mesh(self.positions @ rotation.T, self.normals @ rotation.T, self.uv.copy(), self.triangles.copy())

def box(size, bevel=0.0, segments=3, tile_m=None):
    half = np.array(vec(size, 3, 'size', 0.001, 1000)) / 2
    r = number(bevel, 'bevel', 0, float(half.min()) * 0.95)
    steps = integer(segments, 'segments', 1, 12)
    if tile_m is not None:
        tile_m = number(tile_m, 'tile_m', .001, 1000)
    inner = half - r
    p = []
    n = []
    uv = []
    f = []
    for axis in range(3):
        for sign in (-1, 1):
            a = (axis + 1) % 3
            b = (axis + 2) % 3
            if sign < 0:
                a, b = (b, a)

            def samples(k):
                if r == 0:
                    return np.array([-half[k], half[k]])
                return np.r_[np.linspace(-half[k], -inner[k], steps + 1), np.linspace(inner[k], half[k], steps + 1)]
            us, vs = (samples(a), samples(b))
            start = len(p)
            for v in vs:
                for u in us:
                    q = np.zeros(3)
                    q[axis] = sign * half[axis]
                    q[a] = u
                    q[b] = v
                    if r:
                        c = np.clip(q, -inner, inner)
                        normal = q - c
                        normal /= np.linalg.norm(normal)
                        q = c + r * normal
                    else:
                        normal = np.zeros(3)
                        normal[axis] = sign
                    p.append(q)
                    n.append(normal)
                    uv.append([(u + half[a]) / tile_m, (v + half[b]) / tile_m] if tile_m is not None else [(u / half[a] + 1) / 2, (v / half[b] + 1) / 2])
            for j in range(len(vs) - 1):
                for i in range(len(us) - 1):
                    k = start + j * len(us) + i
                    f.extend([(k, k + 1, k + len(us) + 1), (k, k + len(us) + 1, k + len(us))])
    return Mesh(np.array(p), np.array(n), np.array(uv), np.array(f)).validate()

def lathe(profile, segments=48):
    """Closed cross-section, given (radius,y) pairs; axis rings may have zero radius."""
    s = integer(segments, 'segments', 3, 256)
    require(len(profile) >= 3, 'lathe needs a cross-section')
    profile = np.array([vec(x, 2, 'profile') for x in profile])
    require(np.min(profile[:, 0]) >= 0, 'Negative radius')
    p = []
    n = []
    u = []
    f = []
    for k in range(len(profile)):
        r0, y0 = profile[k]
        r1, y1 = profile[(k + 1) % len(profile)]
        dr, dy = (r1 - r0, y1 - y0)
        length = np.hypot(dr, dy)
        if length < 1e-09 or max(r0, r1) < 1e-09:
            continue
        start = len(p)
        for j in range(s + 1):
            t = 2 * np.pi * j / s
            c, z = (np.cos(t), np.sin(t))
            normal = np.array([dy * c, -dr, dy * z]) / length
            for i, (r, y) in enumerate(((r0, y0), (r1, y1))):
                p.append([r * c, y, r * z])
                n.append(normal)
                u.append([j / s, i])
        for j in range(s):
            a = start + 2 * j
            b = a + 2
            if r0 > 0:
                f.append((a, a + 1, b))
            if r1 > 0:
                f.append((a + 1, b + 1, b))
    return Mesh(np.array(p), np.array(n), np.array(u), np.array(f)).validate()

def cylinder(radius, height, segments=48):
    radius = number(radius, 'radius', 0.0005, 1000)
    height = number(height, 'height', 0.001, 1000)
    return lathe([(0, -height / 2), (radius, -height / 2), (radius, height / 2), (0, height / 2)], segments)

def rotation_xyz(deg):
    x, y, z = np.radians(vec(deg, 3, 'rotation_degrees'))
    cx, sx = (np.cos(x), np.sin(x))
    cy, sy = (np.cos(y), np.sin(y))
    cz, sz = (np.cos(z), np.sin(z))
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])

def rounded_path(points, radius, steps=12):
    pts = np.array([vec(p, 3, 'path point') for p in points])
    require(2 <= len(pts) <= 100, 'Path needs 2..100 points')
    require(np.min(np.linalg.norm(np.diff(pts, axis=0), axis=1)) > 1e-06, 'Repeated path point')
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1:i + 2]
        u = (a - b) / np.linalg.norm(a - b)
        v = (c - b) / np.linalg.norm(c - b)
        theta = np.arccos(np.clip(u @ v, -1, 1))
        if theta > np.pi - 1e-05:
            out.append(b)
            continue
        require(theta > 0.001, 'Path reverses direction')
        d = radius / np.tan(theta / 2)
        require(d < 0.49 * min(np.linalg.norm(a - b), np.linalg.norm(c - b)), 'Bend radius too large for adjacent segments')
        start = b + u * d
        end = b + v * d
        center = b + (u + v) / np.linalg.norm(u + v) * radius / np.sin(theta / 2)
        x = (start - center) / radius
        y = (end - center) / radius
        angle = np.arccos(np.clip(x @ y, -1, 1))
        q = (y - x * np.cos(angle)) / np.sin(angle)
        out.extend((center + radius * (x * np.cos(t) + q * np.sin(t)) for t in np.linspace(0, angle, steps + 1)))
    out.append(pts[-1])
    return np.array(out)

def pipe(points, radius, wall, bend_radius, segments=32):
    r = number(radius, 'radius', 0.002, 10)
    w = number(wall, 'wall', 0.0001, r * 0.95)
    br = number(bend_radius, 'bend_radius', r * 1.1, 100)
    s = integer(segments, 'segments', 8, 128)
    path = rounded_path(points, br)
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    basis = []
    u = np.eye(3)[np.argmin(np.abs(tangent[0]))]
    for t in tangent:
        u = u - t * (u @ t)
        require(np.linalg.norm(u) > 1e-08, 'Unstable path frame')
        u /= np.linalg.norm(u)
        basis.append((u.copy(), np.cross(t, u)))
    p = []
    n = []
    uv = []
    f = []
    stride = s + 1
    distances = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    for rad, side in ((r, 1), (r - w, -1)):
        start = len(p)
        for i, (c, (u, v)) in enumerate(zip(path, basis)):
            for j in range(stride):
                t = 2 * np.pi * j / s
                normal = np.cos(t) * u + np.sin(t) * v
                p.append(c + rad * normal)
                n.append(side * normal)
                uv.append([j / s, distances[i] / (2 * np.pi * r)])
        for i in range(len(path) - 1):
            for j in range(s):
                a = start + i * stride + j
                b = a + stride
                faces = [(a, a + 1, b), (a + 1, b + 1, b)]
                f.extend(faces if side == 1 else [tuple(reversed(x)) for x in faces])
    for idx, side in ((0, -1), (-1, 1)):
        start = len(p)
        u, v = basis[idx]
        c = path[idx]
        for j in range(stride):
            t = 2 * np.pi * j / s
            radial = np.cos(t) * u + np.sin(t) * v
            for rad in (r - w, r):
                p.append(c + rad * radial)
                n.append(side * tangent[idx])
                uv.append([0.5 + rad / r * 0.5 * np.cos(t), 0.5 + rad / r * 0.5 * np.sin(t)])
        for j in range(s):
            a = start + 2 * j
            faces = [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
            f.extend(faces if side == 1 else [tuple(reversed(x)) for x in faces])
    return Mesh(np.array(p), np.array(n), np.array(uv), np.array(f)).validate()
