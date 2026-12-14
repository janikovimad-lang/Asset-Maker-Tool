"""Rest-pose mounting frames on the lateral triangles of exported organic sweeps."""
import numpy as np
from .common import fields, ident, require, vec


def _anchors(specs, level, records, instances, shift):
    require(isinstance(specs, dict) and len(specs) <= 1024, 'anchors must be an object with at most 1024 entries')
    parts = {name: (mesh, offset) for name, mesh, _, offset in level}
    result = {}
    for name, spec in specs.items():
        ident(name)
        fields(spec, ('part', 'uv'), ('part', 'uv'))
        part = ident(spec['part'])
        require(part in parts and records.get(part, {}).get('kind') == 'sweep',
                f'anchors.{name}.part must name an exported, unfused sweep instance')
        u, v = vec(spec['uv'], 2, 'anchor uv', 0, 1)
        steps, sides = records[part]['resolutions'][0]
        col, row = min(int(u*sides), sides-1), min(int(v*steps), steps-1)
        du, dv = u*sides-col, v*steps-row
        mesh, offset = parts[part]
        second = du + dv > 1
        face = 2*(row*sides + col) + int(second)
        a,b,c = mesh.positions[mesh.triangles[face]]
        if second:
            point = (1-dv)*a + (du+dv-1)*b + (1-du)*c
            tangent = b-c
        else:
            point = (1-du-dv)*a + du*b + dv*c
            tangent = b-a
        normal = np.cross(b-a,c-a)
        normal /= np.linalg.norm(normal)
        tangent = tangent / np.linalg.norm(tangent)
        if part in instances:
            transform = instances[part]
            rot = transform['rotation']
            point = rot @ point * transform['scale']
            normal, tangent = rot @ normal, rot @ tangent
        result[name] = dict(part=part, uv=[u,v], triangle=face, position_m=(point+offset+shift).tolist(),
                            normal=normal.tolist(), tangent_u=tangent.tolist())
    return {'schema':1, 'file':'model.glb', 'space':'model rest pose, metres', 'points':result}
