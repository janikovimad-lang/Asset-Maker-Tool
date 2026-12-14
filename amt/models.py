"""Parametric props, assemblies and portable spatial metadata (not physics code)."""
import numpy as np
from . import geometry as g
from .glb import Writer, inspect
from .common import Recipe, fields, require, vec, number, integer, ident
DEFAULTS = {'wood': {'color': [0.34, 0.19, 0.09, 1], 'roughness': 0.8}, 'steel': {'color': [0.35, 0.39, 0.43, 1], 'metallic': 0.8, 'roughness': 0.32}, 'paint': {'color': [0.08, 0.22, 0.28, 1], 'metallic': 0.45, 'roughness': 0.5}, 'rubber': {'color': [0.025, 0.025, 0.025, 1], 'roughness': 0.9}}

def material(ctx, value):
    if isinstance(value, str):
        if value in DEFAULTS:
            return dict(DEFAULTS[value], name=value)
        dep = ctx.dependency(value)
        meta = dep['metadata']
        require(meta['type'] == 'material', f'{value} is not material')
        base = ctx.output.parent / value
        return {'name': value, 'color': [1, 1, 1, 1], 'roughness': 1, 'metallic': 1, 'alpha_mode': meta['alpha_mode'], 'alpha_cutoff': meta['alpha_cutoff'], **{k: str(base / v) for k, v in meta['maps'].items() if k in ('basecolor', 'orm', 'normal', 'emission')}}
    fields(value, ('name', 'color', 'roughness', 'metallic'))
    return value

def part(name, shape, position, mat, **kw):
    return dict(name=name, shape=shape, position=position, material=mat, **kw)

def b(name, size, pos, mat, bevel=0.004):
    return part(name, 'box', pos, mat, size=size, bevel=bevel)

def c(name, r, h, pos, mat):
    return part(name, 'cylinder', pos, mat, radius=r, height=h)

def assembly(ctx, p):
    fields(p, ('parts', 'origin', 'sockets', 'collider', 'animations'), ('parts',))
    parts = p['parts']
    require(isinstance(parts, list) and 1 <= len(parts) <= 256, '1..256 parts required')
    origin = p.get('origin', 'ground')
    require(origin in ('ground', 'center', 'authored'), 'Invalid origin')
    writer = Writer()
    meshes = []
    names = set()
    for spec in parts:
        fields(spec, ('name', 'shape', 'position', 'material', 'rotation', 'size', 'bevel', 'segments', 'radius', 'height', 'profile', 'points', 'wall', 'bend_radius', 'uv_tile_m'), ('name', 'shape'))
        name = ident(spec['name'])
        require(name not in names, 'Duplicate part name')
        names.add(name)
        shape = spec['shape']
        pos = vec(spec.get('position', [0, 0, 0]), 3, 'position')
        rot = g.rotation_xyz(spec.get('rotation', [0, 0, 0]))
        seg = spec.get('segments', 48 if shape != 'box' else 2)
        if shape == 'box':
            mesh = g.box(spec['size'], spec.get('bevel', 0), seg, spec.get('uv_tile_m'))
        elif shape == 'cylinder':
            mesh = g.cylinder(spec['radius'], spec['height'], seg)
        elif shape == 'lathe':
            mesh = g.lathe(spec['profile'], seg)
        elif shape == 'pipe':
            mesh = g.pipe(spec['points'], spec['radius'], spec['wall'], spec['bend_radius'], seg)
        else:
            raise ValueError(f'Unsupported shape {shape}')
        meshes.append((name, mesh.rotated(rot), np.array(pos), material(ctx, spec.get('material', 'steel'))))
    allp = np.concatenate([m.positions + pos for _, m, pos, _ in meshes])
    lo = allp.min(axis=0)
    hi = allp.max(axis=0)
    center = (lo + hi) / 2
    shift = np.zeros(3) if origin == 'authored' else -center
    if origin == 'ground':
        shift[1] = -lo[1]
    nodes = {}
    transforms = {}
    for name, m, pos, mat in meshes:
        nodes[name] = writer.add(name, m, mat, pos + shift)
        transforms[name] = (pos + shift).tolist()
    clip_names = set()
    for clip in p.get('animations', []):
        fields(clip, ('name', 'part', 'times', 'offsets'), ('name', 'part', 'times', 'offsets'))
        name = ident(clip['name'])
        require(name not in clip_names, 'Duplicate clip name')
        clip_names.add(name)
        node = clip['part']
        require(node in nodes, 'Unknown animation part')
        offsets = np.array([vec(x, 3, 'offset') for x in clip['offsets']])
        writer.translation_clip(name, nodes[node], clip['times'], offsets + np.array(transforms[node]))
    lo += shift
    hi += shift
    size = hi - lo
    center = (lo + hi) / 2
    sockets = {}
    require(isinstance(p.get('sockets', {}), dict), 'sockets must be object')
    for name, position in p.get('sockets', {}).items():
        sockets[ident(name)] = (np.array(vec(position, 3, 'socket')) + shift).tolist()
    writer.write(ctx.output / 'model.glb')
    metrics = inspect(ctx.output / 'model.glb')
    collider = p.get('collider', 'box')
    require(collider in ('box', 'none'), 'Unknown collider suggestion')
    return {'type': 'model', 'file': 'model.glb', 'units': 'm', 'up': '+Y', 'front': '+Z', 'handedness': 'right', 'origin': origin, 'bounds': {'min': lo.tolist(), 'max': hi.tolist(), 'size': size.tolist(), 'center': center.tolist()}, 'rest_pose_only': True, 'collider_suggestion': None if collider == 'none' else {'shape': 'box', 'center': center.tolist(), 'size': size.tolist(), 'approximation': 'not a collision mesh'}, 'sockets': sockets, 'parts': transforms, 'metrics': metrics}

def prop(ctx, p):
    fields(p, ('style', 'size', 'material', 'accent', 'origin'), ('style',))
    style = p['style']
    defaults = {'crate': [0.6, 0.45, 0.45], 'barrel': [0.55, 0.8, 0.55], 'workbench': [1.5, 0.9, 0.7], 'hammer': [0.28, 0.65, 0.13]}
    require(style in defaults, 'Unknown prop style')
    x, y, z = vec(p.get('size', defaults[style]), 3, 'size', 0.05, 30)
    m = p.get('material', 'wood' if style in ('crate', 'workbench', 'hammer') else 'paint')
    a = p.get('accent', 'steel')
    parts = []
    sockets = {}
    if style == 'crate':
        t = min(x, y, z) * 0.08
        parts.append(b('core', [x - 2 * t, y - 2 * t, z - 2 * t], [0, y / 2, 0], m, t * 0.15))
        for k in range(5):
            yy = t + (k + 0.5) * (y - 2 * t) / 5
            for sign in (-1, 1):
                parts.append(b(f'front_{k}_{sign + 1}', [x - 2 * t, (y - 2 * t) / 5 * 0.95, t], [0, yy, sign * (z - t) / 2], m, t * 0.12))
                parts.append(b(f'side_{k}_{sign + 1}', [t, (y - 2 * t) / 5 * 0.95, z - 2 * t], [sign * (x - t) / 2, yy, 0], m, t * 0.12))
        for i in (-1, 1):
            for j in (-1, 1):
                parts.append(b(f'corner_{i + 1}_{j + 1}', [t, y, t], [i * (x - t) / 2, y / 2, j * (z - t) / 2], a, t * 0.12))
        for k in range(5):
            xx = -x / 2 + (k + 0.5) * x / 5
            for sign in (-1, 1):
                parts.append(b(f'lid_{k}_{sign + 1}', [x / 5 * 0.97, t, z], [xx, y / 2 + sign * (y - t) / 2, 0], m, t * 0.12))
        sockets['top'] = [0, y, 0]
    elif style == 'barrel':
        require(abs(x - z) < 1e-06, 'Barrel width and depth must match')
        r = x / 2
        profile = [(0, 0), (r * 0.94, 0), (r, 0.04 * y), (r, 0.96 * y), (r * 0.94, y), (0, y)]
        parts.append(part('shell', 'lathe', [0, 0, 0], m, profile=profile, segments=64))
        for i, h in enumerate((0.06, 0.31, 0.69, 0.94)):
            parts.append(part(f'band_{i}', 'lathe', [0, y * h, 0], a, profile=[(r * 0.99, -y * 0.015), (r * 1.025, -y * 0.015), (r * 1.025, y * 0.015), (r * 0.99, y * 0.015)], segments=64))
        parts.append(c('cap', r * 0.12, y * 0.025, [r * 0.42, y + y * 0.0125, 0], a))
        sockets['top'] = [0, y, 0]
    elif style == 'workbench':
        t = min(y * 0.08, z * 0.13)
        parts.append(b('top', [x, t, z], [0, y - t / 2, 0], m, t * 0.12))
        for i in (-1, 1):
            for j in (-1, 1):
                parts.append(b(f'leg_{i + 1}_{j + 1}', [t, y - t, t], [i * (x / 2 - t), (y - t) / 2, j * (z / 2 - t)], a, t * 0.12))
        for j in (-1, 1):
            parts.append(b(f'rail_{j + 1}', [x - 2 * t, t, t], [0, y * 0.22, j * (z / 2 - t)], a, t * 0.1))
        parts.append(b('shelf', [x - 2 * t, t * 0.5, z - 2 * t], [0, y * 0.22 + t * 0.65, 0], m, t * 0.05))
        sockets['top'] = [0, y, 0]
    else:
        r = min(x, z) * 0.18
        parts.append(c('handle', r, y * 0.82, [0, y * 0.41, 0], m))
        parts.append(c('grip', r * 1.16, y * 0.28, [0, y * 0.17, 0], 'rubber'))
        parts.append(b('head', [x, y * 0.2, z], [0, y * 0.9, 0], a, min(x, y * 0.2, z) * 0.12))
        sockets['grip'] = [0, y * 0.19, 0]
    return assembly(ctx, {'parts': parts, 'origin': p.get('origin', 'ground'), 'sockets': sockets, 'collider': 'none' if style in ('workbench', 'hammer') else 'box'})

def pipe(ctx, p):
    fields(p, ('points', 'radius', 'wall', 'bend_radius', 'segments', 'material', 'origin'), ('points', 'radius', 'wall', 'bend_radius'))
    spec = {k: v for k, v in p.items() if k not in ('origin',)}
    spec.update(name='pipe', shape='pipe')
    return assembly(ctx, {'parts': [spec], 'origin': p.get('origin', 'authored'), 'collider': 'none', 'sockets': {'start': p['points'][0], 'end': p['points'][-1]}})
RECIPES = [Recipe('model.assembly', 'Build multi-part GLB from parametric meshes with optional translation clips.', {'parts': 'list: name, shape(box/cylinder/lathe/pipe), dimensions, position, rotation, material', 'origin': 'ground/center/authored', 'sockets': 'named local positions', 'animations': 'list: name, part, times, offsets', 'collider': 'box/none'}, assembly), Recipe('model.prop', 'Parametric crate, barrel, workbench or hammer.', {'style': 'crate/barrel/workbench/hammer', 'size': 'XYZ metres', 'material': 'material ID or preset', 'accent': 'material ID or preset', 'origin': 'ground/center/authored'}, prop), Recipe('model.pipe', 'Continuous hollow pipe with rounded bends.', {'points': 'XYZ metre points', 'radius': 'metres', 'wall': 'metres', 'bend_radius': 'metres', 'segments': '8..128', 'material': 'material ID or preset', 'origin': 'authored/ground/center'}, pipe)]
