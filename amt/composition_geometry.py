"""Reusable metre-scale primitive meshes, explicit surface groups and static GLB reuse."""
from copy import deepcopy
from dataclasses import dataclass, field
import numpy as np
from . import geometry as g
from .common import fields, require, number, integer, vec, ident
from .mesh_tools import prism
from .loft_geometry import _loft
from .custom_mesh import mesh_from_arrays
from .glb import inspect, read
from .glb_optimize import core_only, access_refs, material_texture_refs
from .animation_review import world
from .character_assets import accessor


@dataclass
class SurfaceMesh:
    mesh: g.Mesh
    slots: np.ndarray
    sockets: dict = field(default_factory=dict)


def primitive(p):
    """Strict shape contract; no guessed dimensions. All coordinates in metres."""
    require(isinstance(p, dict), 'Geometry must be an object')
    kind = p.get('shape')
    schemas = {
        'box': (('size',), ('bevel','segments','tile_m')),
        'cylinder': (('radius','height'), ('segments',)),
        'lathe': (('profile',), ('segments',)),
        'loft': (('outline', 'sections'), ('interpolation', 'steps', 'corner_cut', 'corner_segments', 'tile_m', 'wall_m', 'path', 'caps')),
        'pipe': (('points','radius','wall','bend_radius'), ('segments',)),
        'extrude': (('polygon','height'), ('tile_m',)),
        'ring': (('outer_radius','inner_radius','height'), ('segments',)),
        'sphere': (('radius',), ('segments','rings')),
        'mesh': (('positions','triangles','uv'), ('normals','face_slots')),
    }
    require(kind in schemas, f'Unsupported geometry: {kind}')
    required, optional = schemas[kind]
    fields(p, ('shape', *required, *optional), ('shape', *required))
    if kind=='loft':
        return SurfaceMesh(*_loft(p))
    s=p.get('segments', 48)
    if kind=='box':
        m=g.box(p['size'],p.get('bevel',0),p.get('segments',2),p.get('tile_m'))
    elif kind=='cylinder': m=g.cylinder(p['radius'],p['height'],s)
    elif kind=='lathe':
        require(isinstance(p['profile'],list) and 3<=len(p['profile'])<=256,'Lathe profile needs 3..256 points')
        # Validate a simple closed meridian; preserve authored order and normals.
        from .mesh_tools import triangulate
        profile,_=triangulate(p['profile'])
        m=g.lathe(profile.tolist(),s)
    elif kind=='pipe': m=g.pipe(p['points'],p['radius'],p['wall'],p['bend_radius'],s)
    elif kind=='extrude': m=prism(p['polygon'],p['height'],p.get('tile_m',1))
    elif kind=='ring':
        r=number(p['outer_radius'],'outer_radius',.001,1000);i=number(p['inner_radius'],'inner_radius',.0001,r-.0001);h=number(p['height'],'height',.001,1000)
        m=g.lathe([(i,-h/2),(r,-h/2),(r,h/2),(i,h/2)],s)
    elif kind=='sphere':
        r=number(p['radius'],'radius',.001,1000);s=integer(s,'segments',8,128);rings=integer(p.get('rings',24),'rings',4,64)
        # Use analytic spherical normals and continuous UV latitude; seam vertices are intentional.
        p0=[];n=[];u=[];f=[]
        for k in range(rings+1):
            a=np.pi*k/rings; y=-np.cos(a);rad=np.sin(a) if k not in (0,rings) else 0.
            for j in range(s+1):
                b=2*np.pi*j/s;q=[rad*np.cos(b),y,rad*np.sin(b)];p0.append(np.array(q)*r);n.append(q);u.append([j/s,k/rings])
        for k in range(rings):
            for j in range(s):
                a=k*(s+1)+j;b=a+s+1
                if k: f.append((a,b,a+1))
                if k<rings-1: f.append((a+1,b,b+1))
        m=g.Mesh(np.array(p0),np.array(n),np.array(u),np.array(f)).validate()
    else:
        m=mesh_from_arrays(p['positions'],p['triangles'],p['uv'],p.get('normals'))
    labels=np.full(len(m.triangles),'surface',dtype=object)
    if kind in ('box','cylinder','lathe','ring','extrude'):
        # Axis-aligned faces only; curved bevels remain in the side/surface slot.
        normals=m.normals[m.triangles]
        if kind=='box':
            for i,axis in enumerate('xyz'):
                for sign, suffix in ((1,'pos'),(-1,'neg')):
                    labels[np.all(normals[:,:,i]*sign>1-1e-7,axis=1)]=axis+'_'+suffix
        else:
            labels[:]='side';labels[np.all(normals[:,:,1]>1-1e-7,axis=1)]='top';labels[np.all(normals[:,:,1]<-1+1e-7,axis=1)]='bottom'
    elif kind=='mesh' and 'face_slots' in p:
        require(isinstance(p['face_slots'],list) and len(p['face_slots'])==len(labels),'One face_slots entry per triangle required')
        labels=np.array([ident(x) for x in p['face_slots']],dtype=object)
    return SurfaceMesh(m,labels)


def write_surfaces(writer, name, surface, materials):
    """Share vertex buffers among per-surface primitives and identical instances."""
    import hashlib, json
    m=surface.mesh.validate(); slots=surface.slots
    groups={s:writer.material(materials[s]) for s in sorted(set(slots))}
    digest=hashlib.sha256()
    for arr in (m.positions,m.normals,m.uv,m.triangles):
        digest.update(str(arr.shape).encode());digest.update(arr.tobytes())
    digest.update(json.dumps(slots.tolist()).encode())
    key=('compose',digest.hexdigest(),tuple(groups.items()))
    if key not in writer.mesh_cache:
        # Cache geometry independently of material variants. Same shape, different
        # paint or fastener finish does not duplicate its vertex/index buffers.
        cache=getattr(writer,'_composition_buffers',None)
        if cache is None:cache=writer._composition_buffers={}
        geom=digest.hexdigest()
        if geom not in cache:
            attrs={'POSITION':writer.accessor(m.positions,'position',34962),'NORMAL':writer.accessor(m.normals,'normal',34962),'TEXCOORD_0':writer.accessor(m.uv,'uv',34962)}
            cache[geom]=(attrs,{})
        attrs,indices=cache[geom]
        # Merge slots which resolve to the same material; no unnecessary draw calls.
        prims=[]
        for mi in sorted(set(groups.values())):
            subset=tuple(s for s,i in groups.items() if i==mi)
            if subset not in indices:
                mask=np.isin(slots,subset);indices[subset]=writer.accessor(m.triangles[mask].ravel(),'indices',34963)
            prims.append({'attributes':dict(attrs),'indices':indices[subset],'material':mi,'mode':4})
        writer.doc['meshes'].append({'name':name,'primitives':prims})
        writer.mesh_cache[key]=len(writer.doc['meshes'])-1
    return writer.mesh_cache[key],groups


class StaticAsset:
    """Reuse a declared static core GLB without replacing its source material or UV data.

    Buffer data and mesh definitions are copied once per dependency; nodes per instance.
    No animation, skin, morph, extension, external buffer or camera support.
    """
    def __init__(self,path):
        self.metrics=inspect(path);self.doc,self.blob=read(path);d=self.doc
        core_only(d)
        require(not d.get('skins') and not d.get('animations') and not d.get('cameras') and not any('skin' in n or 'camera' in n or 'weights' in n for n in d.get('nodes',[])), 'Static asset only: no skin, animation, morph or camera')
        require(not any(p.get('targets') or p.get('mode',4) not in (4,5,6) for m in d.get('meshes',[]) for p in m['primitives']),'Static triangle asset only; no morphs')
        require(not any('sparse' in a for a in d.get('accessors',[])), 'Sparse source accessor unsupported')
        require(self.metrics['scene_triangles']<=500_000,'Static dependency triangle limit exceeded')
        self.roots=d['scenes'][d.get('scene',0)]['nodes'];self.world=world(d)
        require(len(self.world)<=1024,'Static dependency node limit exceeded')
        pts=[]
        for i,mat in self.world.items():
            n=d['nodes'][i]
            if 'mesh' in n:
                for p in d['meshes'][n['mesh']]['primitives']:
                    v=accessor(d,self.blob,p['attributes']['POSITION']).astype(float);pts.append(v@mat[:3,:3].T+mat[:3,3])
        require(pts and sum(len(v) for v in pts)<=2_000_000,'Static dependency vertex limit exceeded')
        self.points=np.concatenate(pts)

    def register(self,w):
        d=deepcopy(self.doc);target=w.doc
        keys=('bufferViews','accessors','images','samplers','textures','materials','meshes')
        offsets={k:len(target.get(k,[])) for k in keys}
        w.data.extend(b'\0'*(-len(w.data)%4));base=len(w.data);w.data.extend(self.blob)
        for v in d.get('bufferViews',[]): v['byteOffset']=v.get('byteOffset',0)+base
        for a in d.get('accessors',[])+d.get('images',[]):
            if 'bufferView' in a: a['bufferView']+=offsets['bufferViews']
        for t in d.get('textures',[]):
            if 'source' in t:t['source']+=offsets['images']
            if 'sampler' in t:t['sampler']+=offsets['samplers']
        for obj,key in material_texture_refs(d):obj[key]+=offsets['textures']
        for obj,key,_ in access_refs(d):obj[key]+=offsets['accessors']
        for m in d.get('meshes',[]):
            for p in m['primitives']:
                if 'material' in p:p['material']+=offsets['materials']
        for k in keys:
            if d.get(k):target.setdefault(k,[]).extend(d[k])
        return offsets['meshes']

    def instantiate(self,w,mesh_offset,name):
        d=self.doc;target=w.doc['nodes'];mapping={old:len(target)+i for i,old in enumerate(self.world)}
        for old in self.world:
            n=deepcopy(d['nodes'][old]);n['name']=f'{name}::{n.get("name",old)}'
            if 'mesh' in n:n['mesh']+=mesh_offset
            if 'children' in n:n['children']=[mapping[i] for i in n['children']]
            target.append(n)
        return [mapping[i] for i in self.roots]
