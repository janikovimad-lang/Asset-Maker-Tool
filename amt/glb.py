"""Minimal glTF 2.0 writer and GLB container inspector. No target-engine code."""
import hashlib, json, struct
from pathlib import Path
import numpy as np
from .common import require, vec, number, json_decode
from . import __version__

class Writer:

    def __init__(self):
        self.data = bytearray()
        self.images = {}
        self.materials = {}
        self.mesh_cache = {}
        self.doc = {'asset': {'version': '2.0', 'generator': 'AMT ' + __version__}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'bufferViews': [], 'accessors': [], 'buffers': [{}]}

    def view(self, data, target=None):
        self.data.extend(b'\x00' * (-len(self.data) % 4))
        off = len(self.data)
        self.data.extend(data)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target:
            v['target'] = target
        self.doc['bufferViews'].append(v)
        return len(self.doc['bufferViews']) - 1

    def accessor(self, array, kind, target=None):
        a = np.asarray(array, dtype='<u4' if kind == 'indices' else '<f4')
        width = 1 if a.ndim == 1 else a.shape[1]
        v = self.view(a.tobytes(), target)
        d = {'bufferView': v, 'componentType': 5125 if kind == 'indices' else 5126, 'count': len(a), 'type': {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[width]}
        if kind in ('position', 'indices', 'time'):
            d.update(min=np.atleast_1d(a.min(axis=0)).tolist(), max=np.atleast_1d(a.max(axis=0)).tolist())
        self.doc['accessors'].append(d)
        return len(self.doc['accessors']) - 1

    def texture(self, path):
        data = Path(path).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest in self.images:
            return self.images[digest]
        imgs = self.doc.setdefault('images', [])
        tex = self.doc.setdefault('textures', [])
        mime = 'image/png' if data.startswith(b'\x89PNG') else 'image/jpeg' if data.startswith(b'\xff\xd8') else None
        require(mime, 'GLB textures must be PNG or JPEG')
        imgs.append({'bufferView': self.view(data), 'mimeType': mime})
        tex.append({'source': len(imgs) - 1})
        self.images[digest] = len(tex) - 1
        return len(tex) - 1

    def material(self, spec):
        key = json.dumps(spec, sort_keys=True, default=str)
        if key in self.materials:
            return self.materials[key]
        p = {'baseColorFactor': vec(spec.get('color', [0.6, 0.6, 0.6, 1]), 4, 'color', 0, 1), 'metallicFactor': number(spec.get('metallic', 0), 'metallic', 0, 1), 'roughnessFactor': number(spec.get('roughness', 0.6), 'roughness', 0, 1)}
        m = {'name': spec.get('name', 'surface'), 'pbrMetallicRoughness': p}
        if 'basecolor' in spec:
            p['baseColorTexture'] = {'index': self.texture(spec['basecolor'])}
        if 'orm' in spec:
            idx = self.texture(spec['orm'])
            p['metallicRoughnessTexture'] = {'index': idx}
            m['occlusionTexture'] = {'index': idx}
        if 'normal' in spec:
            m['normalTexture'] = {'index': self.texture(spec['normal'])}
            if 'normal_strength' in spec:
                m['normalTexture']['scale'] = number(spec['normal_strength'], 'normal_strength', 0, 4)
        if 'ao_strength' in spec and 'occlusionTexture' in m:
            m['occlusionTexture']['strength'] = number(spec['ao_strength'], 'ao_strength', 0, 1)
        if 'emission' in spec:
            m['emissiveTexture'] = {'index': self.texture(spec['emission'])}
        if 'emission' in spec or 'emissive_factor' in spec:
            m['emissiveFactor'] = vec(spec.get('emissive_factor', [1, 1, 1]), 3, 'emissive_factor', 0, 1)
        if spec.get('double_sided', False): m['doubleSided'] = True
        if spec.get('alpha_mode', 'OPAQUE') != 'OPAQUE':
            m['alphaMode'] = spec['alpha_mode']
            m['doubleSided'] = True
        if m.get('alphaMode') == 'MASK':
            m['alphaCutoff'] = spec.get('alpha_cutoff', 0.5)
        self.doc['materials'].append(m)
        i = len(self.doc['materials']) - 1
        self.materials[key] = i
        return i

    def add(self, name, mesh, material, translation=(0, 0, 0), *, tangents=None):
        mesh.validate()
        mi = self.material(material)
        fingerprint = hashlib.sha256()
        for arr in (mesh.positions, mesh.normals, mesh.uv, mesh.triangles):
            fingerprint.update(str(arr.shape).encode())
            fingerprint.update(arr.tobytes())
        if tangents is not None:
            require(tangents.shape==(len(mesh.positions),4),'Invalid tangent array')
            fingerprint.update(tangents.astype('<f4').tobytes())
        key = (mi, fingerprint.hexdigest())
        if key not in self.mesh_cache:
            attrs = {'POSITION': self.accessor(mesh.positions, 'position', 34962), 'NORMAL': self.accessor(mesh.normals, 'normal', 34962), 'TEXCOORD_0': self.accessor(mesh.uv, 'uv', 34962)}
            if tangents is not None:
                attrs['TANGENT'] = self.accessor(tangents,'tangent',34962)
            indices = self.accessor(mesh.triangles.ravel(), 'indices', 34963)
            self.doc['meshes'].append({'name': name, 'primitives': [{'attributes': attrs, 'indices': indices, 'material': mi, 'mode': 4}]})
            self.mesh_cache[key] = len(self.doc['meshes']) - 1
        self.doc['nodes'].append({'name': name, 'mesh': self.mesh_cache[key], 'translation': list(translation)})
        i = len(self.doc['nodes']) - 1
        self.doc['scenes'][0]['nodes'].append(i)
        return i

    def translation_clip(self, name, node, times, positions):
        ts = np.array(times)
        pos = np.array(positions)
        require(len(ts) >= 2 and pos.shape == (len(ts), 3) and np.isfinite(pos).all() and np.isfinite(ts).all() and (ts[0] >= 0) and (np.diff(ts) > 0).all(), 'Invalid animation keys')
        self.doc.setdefault('animations', []).append({'name': name, 'samplers': [{'input': self.accessor(ts, 'time'), 'output': self.accessor(pos, 'translation'), 'interpolation': 'LINEAR'}], 'channels': [{'sampler': 0, 'target': {'node': node, 'path': 'translation'}}]})

    def write(self, path):
        self.doc['buffers'][0]['byteLength'] = len(self.data)
        raw = json.dumps(self.doc, separators=(',', ':'), allow_nan=False).encode()
        raw += b' ' * (-len(raw) % 4)
        self.data.extend(b'\x00' * (-len(self.data) % 4))
        with Path(path).open('wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(raw) + 8 + len(self.data)))
            f.write(struct.pack('<I4s', len(raw), b'JSON'))
            f.write(raw)
            f.write(struct.pack('<I4s', len(self.data), b'BIN\x00'))
            f.write(self.data)

def read(path):
    data = Path(path).read_bytes()
    require(len(data) >= 20, 'Truncated GLB')
    magic, version, length = struct.unpack_from('<4sII', data)
    require(magic == b'glTF' and version == 2 and (length == len(data)), 'Invalid GLB header')
    offset = 12
    chunks = {}
    while offset < len(data):
        require(offset + 8 <= len(data), 'Truncated GLB chunk')
        size, tag = struct.unpack_from('<I4s', data, offset)
        offset += 8
        require(size % 4 == 0 and offset + size <= len(data) and (tag not in chunks), 'Invalid GLB chunk')
        chunks[tag] = data[offset:offset + size]
        offset += size
    require(b'JSON' in chunks, 'Missing GLB JSON')
    require(next(iter(chunks)) == b'JSON', 'JSON must be the first GLB chunk')
    doc = json_decode(chunks[b'JSON'])
    require(isinstance(doc, dict), 'Invalid GLB JSON object')
    return (doc, chunks.get(b'BIN\x00', b''))

def inspect(path):
    """Structural inspection of uncompressed, self-contained GLB; not full Khronos validation."""
    doc, bin = read(path)
    require(doc.get('asset', {}).get('version') == '2.0', 'Not glTF 2.0')
    require(len(doc.get('buffers', [])) <= 1, 'Only self-contained single-buffer GLB supported')
    require(not set(doc.get('extensionsRequired', [])) & {'KHR_draco_mesh_compression', 'EXT_meshopt_compression'}, 'Compressed geometry not supported by AMT inspector')
    buffers = doc.get('buffers', [])
    for b in buffers:
        require('uri' not in b and type(b['byteLength']) is int and 0 <= b['byteLength'] <= len(bin) and len(bin)-b['byteLength'] <= 3, 'External/truncated buffer or invalid BIN padding')
    declared = buffers[0]['byteLength'] if buffers else 0
    for im in doc.get('images', []):
        require('uri' not in im or im['uri'].startswith('data:'), 'External image in GLB')
    views = doc.get('bufferViews', [])
    accessors = doc.get('accessors', [])
    def ref(i, items, label):
        require(type(i) is int and 0 <= i < len(items), f'Invalid {label} reference')
        return i
    for im in doc.get('images', []):
        if 'bufferView' in im: ref(im['bufferView'], views, 'image bufferView')
    for tex in doc.get('textures', []):
        if 'source' in tex: ref(tex['source'], doc.get('images', []), 'texture source')
        if 'sampler' in tex: ref(tex['sampler'], doc.get('samplers', []), 'texture sampler')
    for mat in doc.get('materials', []):
        pbr = mat.get('pbrMetallicRoughness', {})
        for entry, keys in ((pbr, ('baseColorTexture','metallicRoughnessTexture')), (mat, ('normalTexture','occlusionTexture','emissiveTexture'))):
            for key in keys:
                if key in entry: ref(entry[key]['index'], doc.get('textures', []), 'material texture')
    for v in views:
        require(buffers and type(v['buffer']) is int and v['buffer'] == 0 and type(v.get('byteOffset', 0)) is int and type(v['byteLength']) is int and v.get('byteOffset', 0) >= 0 and v['byteLength'] > 0 and v.get('byteOffset', 0) + v['byteLength'] <= declared, 'Invalid buffer view')
    dtypes = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
    types = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16, 'MAT3': 9, 'MAT2': 4}
    for a in accessors:
        require(type(a.get('count')) is int and a['count'] > 0, 'Empty or invalid accessor count')
        require(a.get('componentType') in dtypes and a.get('type') in types, 'Unsupported accessor format')
        require('sparse' not in a, 'Sparse accessors not supported; re-export uncompressed')
        if 'bufferView' in a:
            v = views[ref(a['bufferView'], views, 'bufferView')]
            width = np.dtype(dtypes[a['componentType']]).itemsize * types[a['type']]
            stride = v.get('byteStride', width)
            if a['type'] in ('MAT2', 'MAT3') and np.dtype(dtypes[a['componentType']]).itemsize < 4:
                rows = int(a['type'][-1])
                colwidth = rows * np.dtype(dtypes[a['componentType']]).itemsize
                width = (colwidth + 3) // 4 * 4 * rows
                stride = v.get('byteStride', width)
            require(type(a.get('byteOffset',0)) is int and type(stride) is int and a.get('byteOffset', 0) >= 0 and stride >= width and (a.get('byteOffset', 0) + (a['count'] - 1) * stride + width <= v['byteLength']), 'Accessor out of bounds')
    cache = {}

    def array(i):
        if i in cache:
            return cache[i]
        a = accessors[ref(i, accessors, 'accessor')]
        require('bufferView' in a, 'Explicit accessor buffer required')
        dt = np.dtype(dtypes[a['componentType']])
        cols = types[a['type']]
        v = views[a['bufferView']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        arr = np.ndarray((a['count'], cols), dtype=dt, buffer=bin, offset=off, strides=(v.get('byteStride', cols * dt.itemsize), dt.itemsize))
        require(np.isfinite(arr).all(), 'Nonfinite accessor')
        cache[i] = arr
        return arr
    triangles = 0
    verts = 0
    skinned = False
    mesh_triangles = []
    positions = []
    warnings = []
    degenerates = 0
    for mesh in doc.get('meshes', []):
        before = triangles
        points = []
        for p in mesh['primitives']:
            at = p['attributes']
            require('POSITION' in at, 'Missing positions')
            pos = array(at['POSITION'])
            count = len(pos)
            require(pos.shape[1] == 3, 'POSITION is not VEC3')
            verts += count
            points.append(pos)
            require(all((accessors[ref(i, accessors, 'attribute')]['count'] == count for i in at.values())), 'Mismatched attribute counts')
            if 'material' in p: ref(p['material'], doc.get('materials', []), 'material')
            for k, i in at.items():
                values = array(i)
                if k == 'NORMAL' and accessors[i]['componentType'] == 5126 and (np.max(np.abs(np.linalg.norm(values, axis=1) - 1)) > 0.02):
                    warnings.append('Nonunit normals found')
            if 'WEIGHTS_0' in at and 'WEIGHTS_1' not in at and accessors[at['WEIGHTS_0']]['componentType'] == 5126:
                weights = array(at['WEIGHTS_0'])
                require((weights >= 0).all() and np.max(np.abs(weights.sum(axis=1) - 1)) < 0.03, 'Invalid float skin weights')
            mode = p.get('mode', 4)
            require(type(mode) is int and 0 <= mode <= 6, 'Invalid primitive mode')
            if 'indices' in p:
                a = accessors[ref(p['indices'], accessors, 'index accessor')]
                require(a['componentType'] in (5121, 5123, 5125) and a['type'] == 'SCALAR', 'Invalid index accessor')
                inds = array(p['indices']).ravel()
                require(inds.max() < count, 'Index out of bounds')
            else:
                inds = np.arange(count)
            c = len(inds)
            if mode in (4, 5, 6):
                require(c >= 3, 'Incomplete triangle primitive')
                if mode == 4:
                    require(c % 3 == 0, 'Incomplete triangle')
                    faces = inds.reshape(-1, 3)
                elif mode == 5:
                    faces = np.stack((inds[:-2], inds[1:-1], inds[2:]), axis=1)
                else:
                    faces = np.stack((np.full(c-2, inds[0]), inds[1:-1], inds[2:]), axis=1)
                triangles += len(faces)
                face = pos[faces].astype(np.float64)
                degenerates += int((np.linalg.norm(np.cross(face[:, 1] - face[:, 0], face[:, 2] - face[:, 0]), axis=1) < 1e-12).sum())
            else:
                warnings.append('Non-triangle primitive; triangle count excludes it')
            if 'material' in p:
                material=doc['materials'][p['material']]
                pbr=material.get('pbrMetallicRoughness',{})
                textures=[entry[k] for entry,keys in ((pbr,('baseColorTexture','metallicRoughnessTexture')),
                          (material,('normalTexture','occlusionTexture','emissiveTexture'))) for k in keys if k in entry]
                if any(f'TEXCOORD_{texture.get("texCoord",0)}' not in at for texture in textures):
                    warnings.append('Textured primitive is missing a required UV channel')
                if 'normalTexture' in material and 'TANGENT' not in at:
                    warnings.append('Normal-mapped primitive has no tangents; relies on target importer tangent generation')
            skinned |= 'JOINTS_0' in at and 'WEIGHTS_0' in at
        mesh_triangles.append(triangles - before)
        positions.append(np.concatenate(points) if points else np.empty((0, 3)))
    require(verts > 0, 'GLB has no mesh vertices')
    nodes = doc.get('nodes', [])
    scenes = doc.get('scenes', [])
    require(scenes, 'GLB has no scene')
    roots = scenes[ref(doc.get('scene', 0), scenes, 'scene')]['nodes']
    scene_points = []
    instance_triangles = 0
    active = set()
    visited = set()

    def walk(i, parent):
        nonlocal instance_triangles
        require(i not in active and i not in visited, 'Node cycle or shared node in active scene')
        active.add(i)
        visited.add(i)
        node = nodes[ref(i, nodes, 'node')]
        if 'matrix' in node:
            require(not set(node) & {'translation','rotation','scale'}, 'Node matrix and TRS are mutually exclusive')
            local = np.array(vec(node['matrix'], 16, 'matrix')).reshape(4, 4).T
        else:
            x, y, z, w = vec(node.get('rotation', [0, 0, 0, 1]), 4, 'quaternion')
            require(abs(x * x + y * y + z * z + w * w - 1) < 0.01, 'Nonunit node quaternion')
            scale = np.array(vec(node.get('scale', [1, 1, 1]), 3, 'scale'))
            local = np.eye(4)
            local[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * scale
            local[:3, 3] = vec(node.get('translation', [0, 0, 0]), 3, 'translation')
        require(np.allclose(local[3], [0,0,0,1], atol=1e-8, rtol=0), 'Non-affine node transform')
        with np.errstate(over='ignore',invalid='ignore'):
            matrix = parent @ local
        require(np.isfinite(matrix).all(), 'Nonfinite world transform')
        if 'mesh' in node:
            mi = ref(node['mesh'], mesh_triangles, 'mesh')
            instance_triangles += mesh_triangles[mi]
            points = positions[mi]
            if len(points):
                with np.errstate(over='ignore',invalid='ignore'):
                    p = points @ matrix[:3, :3].T + matrix[:3, 3]
                require(np.isfinite(p).all(), 'Nonfinite world positions')
                scene_points.extend([p.min(axis=0), p.max(axis=0)])
        for child in node.get('children', []):
            walk(child, matrix)
        active.remove(i)
    for node in nodes:
        if 'skin' in node: ref(node['skin'], doc.get('skins', []), 'skin')
    for skin in doc.get('skins', []):
        for joint in skin['joints']: ref(joint, nodes, 'joint')
        if 'skeleton' in skin: ref(skin['skeleton'], nodes, 'skeleton')
        if 'inverseBindMatrices' in skin: ref(skin['inverseBindMatrices'], accessors, 'bind matrix')
    for animation in doc.get('animations', []):
        samplers=animation['samplers']; channels=animation['channels']
        require(samplers, 'Empty animation samplers')
        for sampler in samplers:
            ti=ref(sampler['input'], accessors, 'animation input')
            vi=ref(sampler['output'], accessors, 'animation output')
            require(accessors[ti]['type']=='SCALAR' and accessors[ti]['componentType']==5126, 'Animation time must be float SCALAR')
            t=array(ti).ravel()
            require(t[0]>=0 and (t[1:]>t[:-1]).all(), 'Animation times must be nonnegative and strictly increasing')
            require(sampler.get('interpolation','LINEAR') in ('LINEAR','STEP','CUBICSPLINE'), 'Invalid animation interpolation')
            array(vi)
        require(channels, 'Empty animation channels')
        used=set()
        for channel in channels:
            sampler=samplers[ref(channel['sampler'], samplers, 'animation sampler')]
            target=channel['target']
            # Extension-defined channels (e.g. animation pointer) are not interpreted here.
            if 'node' not in target:
                require(target.get('extensions'), 'Missing animation target node')
                warnings.append('Extension animation target not semantically inspected');continue
            ni=ref(target['node'], nodes, 'animation target');channel_path=target.get('path')
            require(channel_path in ('translation','rotation','scale','weights'), 'Invalid animation target path')
            require((ni,channel_path) not in used, 'Duplicate animation target');used.add((ni,channel_path))
            require('matrix' not in nodes[ni] or channel_path=='weights', 'TRS animation targets matrix node')
            a=accessors[sampler['output']];v=array(sampler['output']);n=accessors[sampler['input']]['count'];factor=3 if sampler.get('interpolation')=='CUBICSPLINE' else 1
            require(a['componentType']==5126, 'Animation output must be float')
            if channel_path=='weights':
                mi=ref(nodes[ni].get('mesh'), doc.get('meshes',[]), 'morph mesh')
                counts={len(p.get('targets',[])) for p in doc['meshes'][mi]['primitives']}
                require(len(counts)==1 and next(iter(counts))>0, 'Invalid animated morph targets')
                require(a['type']=='SCALAR' and len(v)==n*factor*next(iter(counts)), 'Animation morph key count mismatch')
            else:
                require(a['type']==('VEC4' if channel_path=='rotation' else 'VEC3') and len(v)==n*factor, 'Animation key shape/count mismatch')
                if channel_path=='rotation':
                    q=v[1::3] if factor==3 else v
                    require(np.max(np.abs(np.linalg.norm(q.astype(float),axis=1)-1))<.01, 'Nonunit animation quaternion')
    for i in roots:
        walk(i, np.eye(4))
    require(scene_points, 'No visible mesh in default scene')
    lo = np.min(scene_points, axis=0)
    hi = np.max(scene_points, axis=0)
    if degenerates:
        warnings.append(f'{degenerates} degenerate base triangles')
    if skinned:
        warnings.append('Bounds use base mesh and node transforms, not deformed skin/animation')
    return {'vertices': verts, 'triangles': triangles, 'scene_triangles': instance_triangles, 'images': len(doc.get('images', [])), 'nodes': len(nodes), 'skins': len(doc.get('skins', [])), 'skinned': bool(skinned), 'clips': [a.get('name', '') for a in doc.get('animations', [])], 'bytes': Path(path).stat().st_size, 'bounds': {'min': lo.tolist(), 'max': hi.tolist(), 'size': (hi - lo).tolist(), 'center': ((hi + lo) / 2).tolist()}, 'warnings': sorted(set(warnings))}
