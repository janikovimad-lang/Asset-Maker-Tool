"""Static triangle projection and contact probes in a component's local space."""
import numpy as np

from .character_assets import accessor
from .common import fields, integer, number, require, vec

_MAX_TESTS = 24_000_000


def _unit(v, name):
    v = np.array(vec(v, 3, name), dtype=float)
    length = np.linalg.norm(v)
    require(np.isfinite(length) and length > 1e-10, f'{name} needs a nonzero direction')
    return v / length


def _frame(point, up, forward):
    z = forward - np.dot(forward, up) * up
    length = np.linalg.norm(z)
    require(length > 1e-7, 'Frame forward is parallel to up; provide another direction')
    z /= length
    matrix = np.eye(4)
    matrix[:3, :3] = np.column_stack((np.cross(up, z), up, z))
    matrix[:3, 3] = point
    return matrix


def _surface_grid(spec, origin):
    fields(spec, ('mode', 'points', 'counts', 'step_u', 'step_v', 'jitter', 'seed'), ('mode',))
    if 'points' in spec:
        require(set(spec) == {'mode', 'points'}, 'Choose explicit points or a surface grid')
        points = spec['points']
        require(isinstance(points, list) and 2 <= len(points) <= 128, 'Surface repeat needs 2..128 points')
        return [vec(point, 3, 'surface point', -10000, 10000) for point in points]
    fields(spec, ('mode', 'counts', 'step_u', 'step_v', 'jitter', 'seed'),
           ('mode', 'counts', 'step_u', 'step_v'))
    counts = spec['counts']
    require(isinstance(counts, list) and len(counts) == 2, 'counts must be [columns,rows]')
    nx, ny = (integer(c, 'axis count', 1, 128) for c in counts)
    require(2 <= nx * ny <= 128, 'Surface repeat needs 2..128 points')
    origin = np.array(vec(origin, 3, 'surface origin', -10000, 10000))
    u = np.array(vec(spec['step_u'], 3, 'step_u', -10000, 10000))
    v = np.array(vec(spec['step_v'], 3, 'step_v', -10000, 10000))
    require(nx == 1 or np.linalg.norm(u) > 1e-8, 'Zero active U step')
    require(ny == 1 or np.linalg.norm(v) > 1e-8, 'Zero active V step')
    if nx > 1 and ny > 1:
        require(np.linalg.norm(np.cross(u, v)) > 1e-8 * np.linalg.norm(u) * np.linalg.norm(v),
                'Surface grid steps must be independent')
    jitter = number(spec.get('jitter', 0), 'jitter', 0, .45)
    rng = np.random.default_rng(integer(spec.get('seed', 0), 'seed', 0, 2**32-1))
    perturb = rng.uniform(-jitter, jitter, (ny, nx, 2))
    return [(origin+(i+du)*u+(j+dv)*v).tolist()
            for j, row in enumerate(perturb) for i, (du, dv) in enumerate(row)]


def _glb_triangles(doc, blob, transforms, indices):
    """Expand actual primitive triangles in the caller's coordinate frame."""
    chunks = []
    for i in indices:
        node = doc['nodes'][i]
        matrix = transforms[i]
        for prim in doc['meshes'][node['mesh']]['primitives']:
            positions = accessor(doc, blob, prim['attributes']['POSITION']).astype(float)
            ix = (accessor(doc, blob, prim['indices']).ravel() if 'indices' in prim
                  else np.arange(len(positions)))
            mode = prim.get('mode', 4)
            if mode == 4:
                triangles = ix.reshape(-1, 3)
            elif mode == 5:
                triangles = np.column_stack((ix[:-2], ix[1:-1], ix[2:]))
                triangles[1::2, :2] = triangles[1::2, 1::-1]
            else:
                require(mode == 6, 'Projection requires triangle geometry')
                triangles = np.column_stack((np.full(len(ix)-2, ix[0]), ix[1:-1], ix[2:]))
            points = positions @ matrix[:3, :3].T + matrix[:3, 3]
            # Mirror parity matches glTF front-face handling for negative scales.
            if np.linalg.det(matrix[:3, :3]) < 0:
                triangles = triangles[:, ::-1]
            chunks.append(points[triangles])
    require(chunks, 'Surface target needs actual geometry')
    return np.concatenate(chunks)


class _Surface:
    def __init__(self, triangles):
        a,b,c = np.moveaxis(np.asarray(triangles, dtype=float), 1, 0)
        e, f = b-a, c-a
        cross = np.cross(e, f)
        lengths = np.linalg.norm(cross, axis=1)
        valid = lengths > 1e-12
        require(valid.any(), 'Surface target has no non-degenerate triangles')
        self.a, self.e, self.f = a[valid], e[valid], f[valid]
        self.normal = cross[valid] / lengths[valid, None]
        self.area_sq = lengths[valid]**2

    def project(self, origin, direction, maximum, side, *, signed=False):
        facing = self.normal @ direction
        candidates = np.flatnonzero(facing < -1e-9 if side == 'front' else np.abs(facing) > 1e-9)
        a,e,f = self.a[candidates],self.e[candidates],self.f[candidates]
        p = np.cross(direction, f)
        det = np.einsum('ij,ij->i', e, p)
        delta = origin-a
        u = np.einsum('ij,ij->i', delta, p)/det
        q = np.cross(delta, e)
        v = (q @ direction)/det
        t = np.einsum('ij,ij->i', f, q)/det
        valid = (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9) & (np.abs(t) <= maximum+1e-9)
        if not signed:
            valid &= t >= -1e-9
        hits = np.flatnonzero(valid)
        require(len(hits)>0, 'Surface ray missed; adjust origin, direction, side or range')
        distance = np.abs(t[hits])
        hits = hits[distance <= distance.min()+1e-9]
        normals = self.normal[candidates[hits]]
        # Resolve edge ties deterministically across material-group reordering.
        order = np.lexsort((t[hits], normals[:, 2], normals[:, 1], normals[:, 0], np.round(facing[candidates[hits]], 8)))
        hit = hits[order[0]]
        return origin+t[hit]*direction, self.normal[candidates[hit]], float(t[hit])

    def distance(self, point):
        # Orthogonal projection in each triangle interior, plus its three edges.
        d = point-self.a
        signed = np.einsum('ij,ij->i', d, self.normal)
        ee = np.einsum('ij,ij->i', self.e, self.e)
        ef = np.einsum('ij,ij->i', self.e, self.f)
        ff = np.einsum('ij,ij->i', self.f, self.f)
        de = np.einsum('ij,ij->i', d, self.e)
        df = np.einsum('ij,ij->i', d, self.f)
        u = (ff*de-ef*df)/self.area_sq
        v = (ee*df-ef*de)/self.area_sq
        inside = (u >= 0) & (v >= 0) & (u+v <= 1)
        best = np.min(np.where(inside, signed*signed, np.inf))
        for edge, start in ((self.e,d),(self.f,d),(self.f-self.e,d-self.e)):
            t = np.clip(np.einsum('ij,ij->i', start, edge)/np.einsum('ij,ij->i', edge, edge),0,1)
            remainder = start-t[:,None]*edge
            best = min(best, float(np.min(np.einsum('ij,ij->i', remainder, remainder))))
        return float(np.sqrt(best))


def _budgeted(load):
    stored = {}
    tested = 0

    def get(name):
        nonlocal tested
        surface = stored.get(name)
        if surface is None:
            surface = stored[name] = _Surface(load(name))
        tested += len(surface.a)
        require(tested <= _MAX_TESTS, 'Surface-query triangle budget exceeded; reduce projections or target triangles')
        return surface

    return get


def _project(surface, spec):
    fields(spec, ('origin','direction','max_distance_m','side','tangent','offset_m'),
           ('origin','direction','max_distance_m'))
    origin = np.array(vec(spec['origin'],3,'ray origin',-10000,10000))
    direction = _unit(spec['direction'], 'surface direction')
    maximum = number(spec['max_distance_m'], 'max_distance_m', 1e-6, 10000)
    side = spec.get('side','front')
    require(side in ('front','both'), 'Surface side must be front or both')
    hit, up, distance = surface.project(origin,direction,maximum,side)
    if 'tangent' in spec:
        tangent = _unit(spec['tangent'], 'surface tangent')
    else:
        axes = np.array([[0.,0,1],[1.,0,0],[0.,1,0]])
        tangent = axes[np.argmin(np.round(np.abs(axes@up),8))]
    offset = number(spec.get('offset_m',0), 'surface offset_m',-1000,1000)
    return _frame(hit+offset*up,up,tangent), hit, distance


def _probe(spec, frames, world, surface):
    kind = spec['kind']
    limit = ('search_m',) if kind == 'surface_gap' else ()
    fields(spec, ('kind','probe','target','range_m','intent',*limit), ('kind','probe','target','range_m',*limit))
    ref = spec['probe']
    require(isinstance(ref,list) and len(ref)==2 and all(isinstance(s,str) for s in ref)
            and ref[1] in frames.get(ref[0],{}),'Unknown probe socket')
    target = spec['target']
    require(isinstance(target,str) and target in world and target!=ref[0], 'Unknown or identical probe target')
    mode=spec.get('intent','measurement')
    require(mode in ('measurement','clearance','contact','insertion'), 'Unknown probe intent')
    lo,hi = vec(spec['range_m'],2,'range_m',-10000,10000)
    require(lo<=hi, 'range_m must increase')
    if kind=='surface_distance':
        require(lo>=0 and mode!='insertion','Unsigned surface_distance requires a nonnegative range')
    matrix = np.linalg.inv(world[target]) @ frames[ref[0]][ref[1]]
    point = matrix[:3,3]
    target_surface = surface(target)
    if kind=='surface_gap':
        length=number(spec['search_m'],'search_m',1e-6,10000)
        _,_,distance=target_surface.project(point,matrix[:3,1],length,'both',signed=True)
        value=-distance
    else:
        value=target_surface.distance(point)
    return value,lo<=value+1e-9 and value<=hi+1e-9
