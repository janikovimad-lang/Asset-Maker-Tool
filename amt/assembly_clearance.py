"""Bounded minimum unsigned distance between two triangle surfaces."""
import numpy as np

from .common import fields, require, vec

_MAX_PAIRS = 300_000
_CHUNK = 8192


def _dot(a, b):
    return np.einsum('ij,ij->i',a,b)


def _between(a, b, point, normal_squared):
    aa, ab, bb = _dot(a,a), _dot(a,b), _dot(b,b)
    ap, bp = _dot(a,point), _dot(b,point)
    u = (bb*ap-ab*bp)/normal_squared
    v = (aa*bp-ab*ap)/normal_squared
    return (u>=-1e-10) & (v>=-1e-10) & (u+v<=1+1e-10)


def _triangle_features(triangle):
    a,b,c = np.moveaxis(triangle,1,0)
    e,f=b-a,c-a
    cross=np.cross(e,f)
    normal_squared=_dot(cross,cross)
    return (a,b,c),(e,c-b,-f),e,f,cross,normal_squared


def _point_candidates(points, target, best):
    vertices,edges,e,f,cross,norm_squared=target
    for point in points:
        relative=point-vertices[0]
        height=_dot(relative,cross)
        use=_between(e,f,relative,norm_squared)
        best=np.minimum(best,np.where(use,height*height/norm_squared,np.inf))
        for vertex,edge in zip(vertices,edges):
            dx=point-vertex
            t=np.clip(_dot(dx,edge)/_dot(edge,edge),0,1)
            remainder=dx-edge*t[:,None]
            best=np.minimum(best,_dot(remainder,remainder))
    return best


def _intersection(source, target):
    vertices,edges,*_=source
    target_vertices,_,e,f,cross,norm_squared=target
    hit=np.zeros(len(e),dtype=bool)
    for vertex,edge in zip(vertices,edges):
        rel=vertex-target_vertices[0]
        denominator=_dot(edge,cross)
        # Coplanar pairs are handled via vertex/face and edge/edge distances.
        valid=np.abs(denominator)>1e-12*np.sqrt(_dot(edge,edge)*norm_squared)
        t=np.divide(-_dot(rel,cross),denominator,out=np.zeros_like(denominator),where=valid)
        hit|=valid & (t>=0) & (t<=1) & _between(e,f,rel+edge*t[:,None],norm_squared)
    return hit


def _triangle_pair_squared(a, b):
    first,second=_triangle_features(a),_triangle_features(b)
    intersects=_intersection(first,second)|_intersection(second,first)
    if np.all(intersects):
        return np.zeros(len(a))
    best=np.where(intersects,0.,np.inf)
    best=_point_candidates(first[0],second,best)
    best=_point_candidates(second[0],first,best)
    for vertex,edge in zip(*first[:2]):
        for other,direction in zip(*second[:2]):
            # Only interior/interior extrema remain after vertex/edge tests.
            cross=np.cross(edge,direction)
            denom=_dot(cross,cross)
            valid=denom>1e-24*_dot(edge,edge)*_dot(direction,direction)
            delta=other-vertex
            s=np.divide(_dot(np.cross(delta,direction),cross),denom,out=np.zeros_like(denom),where=valid)
            t=np.divide(_dot(np.cross(delta,edge),cross),denom,out=np.zeros_like(denom),where=valid)
            remainder=edge*s[:,None]-direction*t[:,None]-delta
            inside=valid & (s>=0) & (s<=1) & (t>=0) & (t<=1)
            best=np.minimum(best,np.where(inside,_dot(remainder,remainder),np.inf))
    return best


def _mesh_distance(a, b):
    a,b=(p[_triangle_features(p)[-1]>1e-24] for p in (a,b))
    require(len(a)>0 and len(b)>0,'Mesh clearance requires non-degenerate triangles')
    pairs=len(a)*len(b)
    require(pairs<=_MAX_PAIRS,'Mesh clearance pair limit exceeded; use contact probes or a simpler measurement pair')
    best=np.inf
    for start in range(0,pairs,_CHUNK):
        pairs_here=np.arange(start,min(start+_CHUNK,pairs))
        x,y=a[pairs_here//len(b)],b[pairs_here%len(b)]
        gap=np.maximum(np.maximum(x.min(axis=1)-y.max(axis=1),y.min(axis=1)-x.max(axis=1)),0)
        candidates=_dot(gap,gap)<best
        if not np.any(candidates):
            continue
        best=min(best,float(_triangle_pair_squared(x[candidates],y[candidates]).min()))
        if best<=1e-24:
            return 0.
    return float(np.sqrt(best))


def _clearance(spec, local_triangles, world, cache):
    fields(spec, ('kind','a','b','range_m','intent'), ('kind','a','b','range_m'))
    a,b = spec['a'],spec['b']
    require(isinstance(a,str) and isinstance(b,str) and a!=b and a in world and b in world,
            'Unknown or identical mesh clearance target')
    mode=spec.get('intent','measurement')
    require(mode in ('measurement','clearance','contact','overlap_expected'),'Unknown mesh clearance intent')
    lo,hi = vec(spec['range_m'],2,'mesh clearance range',0,10000)
    require(lo<=hi, 'range_m must increase')
    pair=tuple(sorted((a,b)))
    if pair not in cache:
        first,second=(local_triangles(n) for n in pair)
        require(len(first)*len(second)<=_MAX_PAIRS,'Mesh clearance pair limit exceeded; use contact probes or a simpler measurement pair')
        require(sum(size for size,_ in cache.values())+len(first)*len(second)<=4*_MAX_PAIRS,
                'Assembly mesh clearance total pair budget exceeded')
        transform=np.linalg.inv(world[pair[0]]) @ world[pair[1]]
        second=second @ transform[:3,:3].T+transform[:3,3]
        cache[pair]=(len(first)*len(second),_mesh_distance(first,second))
    value=cache[pair][1]
    return value,lo<=value+1e-9 and value<=hi+1e-9
