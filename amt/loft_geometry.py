"""Section-driven solid and hollow lofts in metre-scale XZ planes along local +Y."""

import warnings

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation

from .common import fields, ident, integer, number, require, vec
from .geometry import Mesh, rotation_xyz
from .organic_geometry import Curve
from .mesh_tools import triangulate


def _outline(values, cut, segments):
    require(isinstance(values, list) and 3 <= len(values) <= 32,
            'Loft outline needs 3..32 points')
    contour, faces = triangulate([vec(point, 2, 'outline point', -100, 100) for point in values])
    if not cut:
        return contour, faces

    vertices = []
    t = np.linspace(0, 1, segments + 1)[:, None]
    for i, point in enumerate(contour):
        before = contour[i - 1] - point
        after = contour[(i + 1) % len(contour)] - point
        before_length, after_length = np.linalg.norm(before), np.linalg.norm(after)
        distance = cut * min(before_length, after_length)
        start = point + before * distance / before_length
        end = point + after * distance / after_length
        vertices.extend((1 - t)**2 * start + 2 * t * (1 - t) * point + t**2 * end)
    return triangulate(vertices)


def _sections(values, default_wall):
    require(isinstance(values, list) and 2 <= len(values) <= 32,
            'Loft needs 2..32 sections')
    heights, transforms, slots, sockets, walls = [], [], [], {}, []
    for i, section in enumerate(values):
        fields(section, ('y', 'scale', 'offset', 'rotation', 'slot', 'socket', 'wall_m', 'outline', 'crease'), ('y',))
        require(type(section.get('crease', False)) is bool, f'sections[{i}].crease must be boolean')
        y = number(section['y'], f'sections[{i}].y', -1000, 1000)
        require(not heights or y - heights[-1] >= 1e-5,
                'Loft section y must increase by at least 0.00001 m')
        offset = vec(section.get('offset', [0, 0]), 2, f'sections[{i}].offset', -1000, 1000)
        scale = vec(section.get('scale', [1, 1]), 2, f'sections[{i}].scale', .001, 100)
        angle = number(section.get('rotation', 0), f'sections[{i}].rotation', -720, 720)
        if default_wall is None:
            require('wall_m' not in section, f'sections[{i}].wall_m requires geometry.wall_m')
        else:
            walls.append(number(section.get('wall_m', default_wall), f'sections[{i}].wall_m', 1e-5, 1000))
        heights.append(y)
        transforms.append([*scale, *offset, angle])
        if i < len(values) - 1:
            slots.append(ident(section.get('slot', 'side')))
        else:
            require('slot' not in section, 'Final loft section has no following band for a slot')
        if 'socket' in section:
            name = ident(section['socket'])
            require(name.casefold() not in {key.casefold() for key in sockets},
                    f'Duplicate loft section socket: {name}')
            sockets[name] = {'position': [offset[0], y, offset[1]], 'rotation': [0, angle, 0]}
    return np.asarray(heights), np.asarray(transforms), slots, sockets, walls


def _loft(spec):
    """Build loft walls and optional ends with intentional normal and UV splits."""
    default_wall = number(spec['wall_m'], 'wall_m', 1e-5, 1000) if 'wall_m' in spec else None
    caps = spec.get('caps','both')
    require(caps in ('both','start','end','none'), 'Loft caps must be both, start, end or none')
    require(default_wall is None or 'caps' not in spec, 'Hollow lofts use paired end rims')
    cap_mask = (caps in ('both','start'),caps in ('both','end'))
    heights, transforms, slots, sockets, walls = _sections(spec['sections'], default_wall)
    if default_wall is not None:
        transforms = np.column_stack([transforms, walls])
    interpolation = spec.get('interpolation', 'smooth')
    require(interpolation in ('linear', 'smooth'), 'Loft interpolation must be linear or smooth')
    steps = integer(spec.get('steps', 8), 'steps', 1, 64)
    cut = number(spec.get('corner_cut', 0), 'corner_cut', 0, .45)
    corner_segments = integer(spec.get('corner_segments', 4), 'corner_segments', 2, 7)
    tile = number(spec.get('tile_m', 1), 'tile_m', .001, 1000)
    morph = any('outline' in section for section in spec['sections'])
    contour, cap = _outline(spec['outline'], cut, corner_segments)
    profiles = None
    if morph:
        profiles = _corresponding_profiles(spec, cut, corner_segments)
        count = profiles.shape[1]
        point = np.arange(count)
        cap = np.column_stack([np.full(count, count), point, (point+1) % count])
    else:
        count = len(contour)
    guide = _guide(spec['path']) if 'path' in spec else None

    # More divisions for authored twist; all user sections remain exact samples.
    divisions = np.maximum(steps, np.ceil(abs(np.diff(transforms[:, 4])) / 15).astype(int))
    if guide is not None:
        density = 8 * (len(guide.knots) - 1)
        divisions = np.maximum(divisions, np.ceil(np.diff(heights) * density / np.ptp(heights)).astype(int))
    span_count = int(sum(divisions))
    face_count = span_count * count * 2 + len(cap) * sum(cap_mask)
    if default_wall is not None:
        face_count = (span_count + 1) * count * 4
    require(face_count <= 250_000, 'Loft triangle budget exceeded')
    bands = [np.linspace(a, b, steps_here, endpoint=False)
             for a, b, steps_here in zip(heights[:-1], heights[1:], divisions)]
    y = np.concatenate([*bands, heights[-1:]])
    if interpolation == 'smooth':
        samples = PchipInterpolator(heights, transforms, axis=0)(y)
    else:
        samples = np.stack([np.interp(y, heights, channel) for channel in transforms.T], axis=1)
    # PCHIP can concentrate the rotation near a change of slope.
    require(np.max(np.abs(np.diff(samples[:, 4]))) <= 30, 'Loft twist needs more steps')
    if morph:
        section_ids = np.repeat(np.arange(len(divisions)), divisions)
        factor = (y[:-1]-heights[section_ids])/np.diff(heights)[section_ids]
        if interpolation == 'smooth':
            factor = factor**2 * (3 - 2*factor)
        blend = profiles[section_ids] + factor[:, None, None] * (
            profiles[section_ids+1]-profiles[section_ids])
        contour = np.concatenate([blend, profiles[-1:]])
        _require_convex(contour, 'Loft transition crosses or folds; align the first outline points or add a section')
    x = samples[:, 0, None] * contour[..., 0]
    z = samples[:, 1, None] * contour[..., 1]
    cosine = np.cos(np.deg2rad(samples[:, 4, None]))
    sine = np.sin(np.deg2rad(samples[:, 4, None]))
    rings = np.stack([cosine * x + sine * z + samples[:, 2, None],
                      np.broadcast_to(y[:, None], x.shape),
                      -sine * x + cosine * z + samples[:, 3, None]], axis=2)
    ring_indices = np.r_[0, np.cumsum(divisions)]
    creases = [ring_indices[i] for i, section in enumerate(spec['sections'])
               if 0 < i < len(heights)-1 and section.get('crease', False)]
    inner = _inset_rings(rings, samples[:, 5], y, morph) if default_wall is not None else None
    parallel = rings
    parallel_inner = inner
    frames = centers = None
    v = y-y[0]
    if guide is not None:
        t = v/np.ptp(y)
        centers, tangent, axis_x, neg_z = guide.frame(t)
        require(np.min(np.sum(tangent[1:]*tangent[:-1], axis=1)) >= np.cos(np.deg2rad(28)),
                'Loft path bends too quickly between samples; increase steps')
        frames = np.stack([axis_x, tangent, -neg_z], axis=2)
        rings = _on_path(rings, centers, frames)
        if inner is not None:
            inner = _on_path(inner, centers, frames)
        v = np.interp(t, guide.ts, guide.arc)
        for socket in sockets.values():
            px, section_y, pz = socket['position']
            j = int(ring_indices[np.searchsorted(heights, section_y)])
            socket['position'] = (centers[j]+frames[j]@np.array([px, 0, pz])).tolist()
            rotation = frames[j]@rotation_xyz(socket['rotation'])
            with warnings.catch_warnings():
                # Euler singularities still return an equivalent rotation.
                warnings.filterwarnings('ignore', message='Gimbal lock detected.*', category=UserWarning)
                socket['rotation'] = Rotation.from_matrix(rotation).as_euler('xyz', degrees=True).tolist()

    outer = _wall_surface(rings, y, v, tile, bool(cut), creases)
    side_slots = np.repeat(slots, divisions * (2 * count))
    bottom, top = parallel[0], parallel[-1]
    if inner is None:
        if morph:
            bottom = np.vstack([bottom, bottom.mean(axis=0)])
            top = np.vstack([top, top.mean(axis=0)])
        profiles = ((bottom, cap, -1, 'bottom'), (top, cap[:, ::-1], 1, 'top'))
        ends = tuple(_end_surface(ring,faces,sign,tile)
                     for active,(ring,faces,sign,_) in zip(cap_mask,profiles) if active)
        labels = np.concatenate((side_slots, *(np.repeat(slot,len(cap))
                                for active,(_,_,_,slot) in zip(cap_mask,profiles) if active)))
        walls = (outer,)
    else:
        inward = _wall_surface(inner, y, v, tile, bool(cut), creases)
        inward = (inward[0], -inward[1], inward[2], inward[3][:, ::-1])
        ends = (_rim(bottom, parallel_inner[0], -1, tile), _rim(top, parallel_inner[-1], 1, tile))
        labels = np.r_[side_slots, np.repeat('inner', len(inward[3])),
                       np.repeat('bottom', 2 * count), np.repeat('top', 2 * count)]
        walls = (outer, inward)
    if guide is not None:
        ends = tuple((_on_path(p[None], centers[j][None], frames[j][None])[0],
                      n@frames[j].T, u, f)
                     for j, (p,n,u,f) in zip((j for j,active in zip((0,-1),cap_mask) if active), ends))
    mesh = Mesh(*_join_surfaces((*walls, *ends))).validate()
    return mesh, labels, sockets


def _join_surfaces(surfaces):
    positions, normals, uv, faces = [], [], [], []
    offset = 0
    for p, n, u, f in surfaces:
        positions.append(p)
        normals.append(n)
        uv.append(u)
        faces.append(f + offset)
        offset += len(p)
    return np.vstack(positions), np.vstack(normals), np.vstack(uv), np.vstack(faces)


def _require_convex(contours, message):
    edges = np.roll(contours, -1, axis=-2)-contours
    length = np.linalg.norm(edges, axis=-1)
    require(np.min(length)>1e-8, 'Loft has coincident outlines at a transition; align outline start points')
    direction = edges/length[..., None]
    prev = np.roll(direction, 1, axis=-2)
    cross = prev[...,0]*direction[...,1]-prev[...,1]*direction[...,0]
    dot = np.sum(prev*direction, axis=-1)
    # A consistently turning convex contour makes exactly one positive turn.
    turn = np.arctan2(cross, dot)
    require(np.min(turn)>=-1e-7 and np.allclose(turn.sum(axis=-1),2*np.pi,rtol=0,atol=1e-6), message)
    return length


def _corresponding_profiles(spec, cut, corner_segments):
    contours, aligned, knots = [], [], []
    for section in spec['sections']:
        raw = section.get('outline', spec['outline'])
        points, _ = _outline(raw, cut, corner_segments)
        # Editor's first XZ point anchors the phase even with clockwise input.
        raw_points = np.asarray(raw)
        area = np.sum(raw_points[:,0]*np.roll(raw_points[:,1],-1)-raw_points[:,1]*np.roll(raw_points[:,0],-1))
        if area < 0:
            points = np.roll(points, corner_segments+1 if cut else 1, axis=0)
        edges = _require_convex(points, 'Changing loft outlines requires convex profiles')
        perimeter = np.r_[0,np.cumsum(edges)]/edges.sum()
        contours.append(points)
        knots.append(perimeter)
    # Use a common perimeter grid with the union of each contour's corners.
    # Snap numerically equivalent fractions so they cannot make sliver faces.
    grid = np.sort(np.concatenate([k[:-1] for k in knots]))
    grid = grid[np.r_[True, np.diff(grid)>1e-8]]
    grid = grid[grid < 1-1e-8]
    require(len(grid)<=512, 'Loft outline alignment needs more than 512 samples; use fewer points or corner segments')
    for points,k in zip(contours,knots):
        prev = np.r_[points,points[:1]]
        aligned.append(np.stack([np.interp(grid,k,axis) for axis in prev.T],axis=1))
    return np.asarray(aligned)


def _guide(spec):
    fields(spec, ('points','reference'), ('points',))
    require(isinstance(spec['points'],list) and 2<=len(spec['points'])<=64,
            'Loft path needs 2..64 points')
    points = [vec(p,3,'path point',-1000,1000) for p in spec['points']]
    require(np.linalg.norm(np.asarray(points[-1])-points[0])>1e-5,
            'Loft and repeat paths must have distinct endpoints')
    initial = np.asarray(points[1])-points[0]
    default = np.eye(3)[np.argmin(np.abs(initial))].tolist()
    return Curve(points, vec(spec.get('reference',default),3,'path reference'))


def _on_path(rings, centers, frames):
    return centers[:,None,:]+rings[:,:,:1]*frames[:,None,:,0]+rings[:,:,2:3]*frames[:,None,:,2]


def _wall_surface(rings, y, v, tile, rounded, creases):
    u = np.r_[0, np.cumsum(np.linalg.norm(np.roll(rings[0], -1, axis=0)-rings[0],axis=1))]
    if not creases:
        return _side_surface(rings, y, u, v, tile, rounded)
    cuts = [0, *creases, len(y)-1]
    surfaces = [_side_surface(rings[a:b+1], y[a:b+1], u, v[a:b+1], tile, rounded)
                for a,b in zip(cuts[:-1],cuts[1:])]
    return _join_surfaces(surfaces)


def _side_surface(rings, y, u, v, tile, rounded):
    count = rings.shape[1]
    span_count = len(y) - 1
    closed = np.concatenate([rings, rings[:, :1]], axis=1)
    edges = np.diff(closed, axis=1)
    vertical = np.gradient(rings, y, axis=0)

    if rounded:
        # Use the same angle bisector on either side of the UV seam.
        directions = edges / np.linalg.norm(edges, axis=2, keepdims=True)
        tangent = np.roll(directions, 1, axis=1) + directions
        normals = np.cross(vertical, tangent)
        normals = np.concatenate([normals, normals[:, :1]], axis=1)
        side = closed
        left = np.arange(count)
        right = left + 1
    else:
        # Sharp outline edges own separate vertices and shading normals.
        paired = np.column_stack([np.arange(count), (np.arange(count) + 1) % count]).ravel()
        side = rings[:, paired]
        normals = np.cross(vertical[:, paired], np.repeat(edges, 2, axis=1))
        u = np.column_stack([u[:-1], u[1:]]).ravel()
        left = np.arange(0, 2 * count, 2)
        right = left + 1

    magnitude = np.linalg.norm(normals, axis=2, keepdims=True)
    require(np.min(magnitude) > 1e-15, 'Loft produces singular normals')
    normals /= magnitude
    stride = side.shape[1]
    row = np.arange(span_count)[:, None] * stride
    a, b = row + left, row + right
    sides = np.stack([a, a + stride, b + stride, a, b + stride, b], axis=2).reshape(-1, 3)
    uv = np.stack(np.meshgrid(u / tile, v / tile), axis=-1).reshape(-1, 2)

    return side.reshape(-1, 3), normals.reshape(-1, 3), uv, sides


def _inset_rings(rings, thickness, y, allow_realign=False):
    """Intersect the two adjacent inward-shifted edges at each convex corner."""
    contour = rings[:, :, [0, 2]]
    edges = np.roll(contour, -1, axis=1) - contour
    tangents = edges / np.linalg.norm(edges, axis=2, keepdims=True)
    prev = np.roll(tangents, 1, axis=1)
    turns = prev[:, :, 0] * tangents[:, :, 1] - prev[:, :, 1] * tangents[:, :, 0]
    require(np.min(turns) >= -1e-9, 'Hollow loft requires a convex outline')
    inward = np.stack([-tangents[:, :, 1], tangents[:, :, 0]], axis=2)
    prev_inward = np.roll(inward, 1, axis=1)
    denominator = 1 + np.sum(prev_inward * inward, axis=2)
    require(np.min(denominator) > 1e-9, 'Hollow loft has an excessively sharp corner')
    inset = contour + (prev_inward + inward) * (thickness[:, None] / denominator)[:, :, None]
    inset_edges = np.roll(inset, -1, axis=1) - inset
    # Positive length along every original edge preserves the convex boundary
    # and vertex correspondence required by both the wall and rim quads.
    remaining = np.sum(inset_edges * tangents, axis=2)
    valid = np.all(remaining > 1e-8, axis=1)
    for j in np.flatnonzero(~valid):
        shifted = _realign_inset(contour[j], inward[j], thickness[j]) if allow_realign else None
        require(shifted is not None, f'Hollow loft wall collapses the inner contour at y={y[j]:.6g} m; '
                                    'reduce wall_m, enlarge the section or reduce corner rounding')
        inset[j] = shifted
    result = rings.copy()
    result[:, :, [0, 2]] = inset
    return result


def _realign_inset(contour, inward, thickness):
    """Clip the inset if an edge disappears, then project the same ordered rays."""
    supports = np.sum(contour*inward, axis=1)+thickness
    center = contour.mean(axis=0)
    if np.min(inward@center-supports) <= 1e-8:
        clipped = contour
        for direction, limit in zip(inward, supports):
            values = clipped@direction-limit
            follow = np.roll(clipped, -1, axis=0)
            next_values = np.roll(values, -1)
            inside = values >= 0
            crosses = inside != (next_values >= 0)
            if inside.all():
                continue
            if not inside.any():
                return None
            cut = clipped.copy()
            ratio = values[crosses]/(values[crosses]-next_values[crosses])
            cut[crosses] = clipped[crosses]+ratio[:,None]*(follow[crosses]-clipped[crosses])
            clipped = np.stack([clipped, cut], axis=1)[np.column_stack([inside,crosses])]
        center = clipped.mean(axis=0)
    margin = inward@center-supports
    if np.min(margin)<=1e-8:
        return None
    rays = contour-center
    slope = -rays@inward.T
    hits = np.full(slope.shape,np.inf)
    np.divide(margin, slope, out=hits, where=slope>1e-10)
    return center + rays*np.min(hits,axis=1)[:,None]


def _end_surface(points, faces, direction, tile):
    normals = np.tile([0, direction, 0], (len(points), 1))
    return points, normals, points[:, [0, 2]] / tile, faces


def _rim(outer, inner, direction, tile):
    count = len(outer)
    a = np.arange(count)
    b = (a + 1) % count
    faces = np.stack([a, b, b + count, a, b + count, a + count], axis=1).reshape(-1, 3)
    if direction > 0:
        faces = faces[:, ::-1]
    return _end_surface(np.vstack([outer, inner]), faces, direction, tile)
