"""Allocation-free checks for recipe parameters with predictable build cost."""
import math

from .common import AssetError, fields, integer, number, require
from .surface_fields import field_names, lattice_counts, MAX_FIELDS, MAX_FIELD_SAMPLES


def _organic_resolutions(kind, steps, width, lod, ridges=None, edge=(0, 1)):
    for i in range(lod + 1):
        st = max(2, steps // 2**i)
        wi = max(4 if kind == 'sweep' else 1, width // 2**i)
        if ridges:
            wi = max(wi, ridges[0] * 4)
            st = max(st, math.ceil(abs(ridges[2]) * ridges[0] * 4))
        if edge[0]:
            st = max(st, edge[1] * 4)
        yield st, wi


def _organic_cost(kind, resolutions, count):
    caps = kind == 'sweep'
    return (
        count * sum(2 * st * wi + caps * 2 * wi for st, wi in resolutions),
        count * sum((st + 1 + 2 * caps) * (wi + 1) for st, wi in resolutions),
    )


def _organic_limits(p):
    caps = p.get('budget', {})
    fields(caps, ('max_parts', 'max_triangles', 'max_vertices'))
    return (
        integer(caps.get('max_parts', 256), 'max_parts', 1, 2048),
        integer(caps.get('max_triangles', 1_000_000), 'max_triangles', 1, 3_000_000),
        integer(caps.get('max_vertices', 1_500_000), 'max_vertices', 1, 3_000_000),
    )


def _organic(p, check):
    limits = check('params.budget', 'invalid_budget', lambda: _organic_limits(p))
    lod = check('params.lod_count', 'invalid_lod_count', lambda: integer(p.get('lod_count', 0), 'lod_count', 0, 2))
    parts = p.get('parts')
    if not isinstance(parts, list) or not 1 <= len(parts) <= 128:
        check('params.parts', 'invalid_parts', lambda: require(False, 'Expected 1..128 part definitions'))
        return {}
    if limits is None or lod is None:
        return {}
    expanded = triangles = vertices = 0
    by_part = []
    for i, spec in enumerate(parts):
        path = f'params.parts[{i}]'
        def cost():
            require(isinstance(spec, dict), 'Expected a part object')
            kind = spec.get('kind')
            require(kind in ('sweep', 'ribbon'), 'Expected sweep or ribbon')
            repeat = spec.get('repeat')
            count = 1
            if repeat is not None:
                require(isinstance(repeat, dict) and isinstance(spec.get('attach'), dict), 'Repeat requires attachment')
                count = integer(repeat.get('count'), 'repeat.count', 2, min(512, max(128, limits[0])))
            steps = integer(spec.get('steps', 32), 'steps', 8, 256)
            width = (integer(spec.get('sides', 24), 'sides', 8, 256) if kind == 'sweep'
                     else integer(spec.get('across', 4), 'across', 2, 32))
            ridges = edge = None
            if kind == 'sweep' and 'ridges' in spec:
                r = spec['ridges']
                require(isinstance(r, dict), 'Expected a ridges object')
                n = integer(r.get('count'), 'ridges.count', 1, 32)
                twist = number(r.get('twist_turns', 0), 'ridges.twist_turns', -2, 2)
                require(width >= n * 8 and steps >= max(8, int(abs(twist) * n * 8)), 'Ridges under-resolved')
                ridges = (n, None, twist)
            if kind == 'ribbon' and 'edge_wave' in spec:
                e = spec['edge_wave']
                require(isinstance(e, dict), 'Expected an edge_wave object')
                edge = (number(e.get('amplitude'), 'edge_wave.amplitude', 0, .4),
                        integer(e.get('cycles'), 'edge_wave.cycles', 1, 32))
                require(steps >= edge[1] * 8, 'Edge wave under-resolved')
            res = list(_organic_resolutions(kind, steps, width, lod, ridges, edge or (0, 1)))
            return count, *_organic_cost(kind, res, count)
        counts = check(path, 'invalid_part_resolution', cost)
        if counts is None:
            continue
        count, nt, nv = counts
        expanded += count
        triangles += nt
        vertices += nv
        by_part.append({'path': path, 'expanded_parts': count, 'triangles': nt, 'vertices': nv})
    metrics = dict(zip(('max_parts', 'max_triangles', 'max_vertices'), (expanded, triangles, vertices)))
    for (name, value), maximum in zip(metrics.items(), limits):
        check('params.budget.' + name, 'organic_budget_exceeded', lambda: require(
            value <= maximum, f'Estimated {value} exceeds {maximum}; reduce repeats or resolution, or raise {name} explicitly'))
    return {'expanded_parts': expanded, 'input_triangles_all_lods': triangles,
            'input_vertices_all_lods': vertices, 'complete': len(by_part) == len(parts),
            'parts': by_part}


def _material(p, check):
    size = check('params.size', 'invalid_size', lambda: integer(p.get('size', 512), 'size', 64, 2048))
    tile = check('params.tile_m', 'invalid_tile', lambda: number(p.get('tile_m'), 'tile_m', .01, 100))
    specs = p.get('fields', {})
    if not isinstance(specs, dict) or len(specs) > MAX_FIELDS:
        check('params.fields', 'invalid_fields', lambda: require(False, f'Expected at most {MAX_FIELDS} named fields'))
        return {}
    check('params.fields', 'invalid_field_names', lambda: field_names(specs))
    if size is None or tile is None:
        return {}
    samples = len(specs) * size**2
    check('params.fields', 'field_sample_budget_exceeded', lambda: require(
        samples <= MAX_FIELD_SAMPLES, f'{samples} field texels exceed {MAX_FIELD_SAMPLES}; reduce size or field count'))
    lattices = {}
    edges = {}
    for name, spec in specs.items():
        path = 'params.fields.' + name
        kind = spec.get('kind') if isinstance(spec, dict) else None
        if kind in ('noise', 'cells', 'blocks', 'weave'):
            def lattice():
                try:
                    counts, effective = lattice_counts(spec.get('scale_m'), tile, size)
                except AssetError as error:
                    if 'under-resolved' not in str(error):
                        raise
                    minimum = tile / min(256, size // 4)
                    raise AssetError(f'{error}. Try a scale of at least {minimum:.6g} m per axis '
                                     f'at {size}px / {tile:g} m, or adjust size or tile_m') from error
                require(kind != 'cells' or counts[0] == counts[1] >= 2,
                        'Cells require isotropic scale and at least two cells per axis')
                return {'cells': counts, 'effective_scale_m': effective, 'texels_per_cell': [size / c for c in counts]}
            result = check(path + '.scale_m', 'invalid_field_scale', lattice)
            if result is not None:
                lattices[name] = result
        elif kind not in ('marks', 'constant', 'bands', 'remap', 'invert', 'combine', 'image'):
            check(path + '.kind', 'invalid_field_kind', lambda: require(False, 'Unknown scalar field kind'))
        refs = {'remap': ('field',), 'invert': ('field',), 'combine': ('a', 'b'), 'bands': ()}.get(kind, ()) if isinstance(kind, str) else ()
        if kind == 'bands' and 'warp' in spec:
            refs = ('warp',)
        if kind == 'combine' and spec.get('op') == 'mix' and isinstance(spec.get('weight'), str):
            refs += ('weight',)
        edges[name] = []
        for key in refs:
            ref = spec.get(key)
            if check(path + '.' + key, 'unknown_field', lambda: require(isinstance(ref, str) and ref in specs, f'Unknown field: {ref}')):
                edges[name].append(ref)
    active, done = set(), set()
    def visit(name):
        if name in active:
            check('params.fields.' + name, 'field_cycle', lambda: require(False, 'Scalar field dependency cycle'))
        elif name not in done:
            active.add(name)
            for ref in edges[name]:
                visit(ref)
            active.remove(name)
            done.add(name)
    for name in edges:
        visit(name)
    layers = p.get('layers', [])
    if not isinstance(layers, list) or len(layers) > 16:
        check('params.layers', 'invalid_layers', lambda: require(False, 'Expected at most 16 layers'))
        layers = []
    for path, layer in [('params.base', p.get('base')), *((f'params.layers[{i}]', x) for i, x in enumerate(layers))]:
        if not isinstance(layer, dict):
            check(path, 'invalid_layer', lambda: require(False, 'Expected a layer object'))
            continue
        surface = layer.get('surface')
        refs = {f'surface.{role}.field': value.get('field') for role, value in surface.items()
                if isinstance(value, dict)} if isinstance(surface, dict) else {}
        mask = layer.get('mask')
        if isinstance(mask, str):
            refs['mask'] = mask
        for key, name in refs.items():
            check(path + '.' + key, 'unknown_field',
                  lambda: require(isinstance(name, str) and name in specs, f'Unknown field: {name}'))
    return {'field_texels': samples, 'texel_m': tile / size, 'lattices': lattices}


def _analyze(kind, params):
    diagnostics = []
    def check(path, code, operation):
        try:
            result = operation()
            return True if result is None else result
        except (ValueError, TypeError) as error:
            diagnostics.append({'path': path, 'code': code, 'message': str(error), 'severity': 'error'})
    checker = {'model.organic': _organic, 'material.compose': _material}.get(kind)
    return diagnostics, checker(params, check) if checker else {}
