"""Reusable polygon extrusion and solid annulus tessellation in Y-up metres."""
import numpy as np
from .common import require, number
from .geometry import Mesh


def _cross(a,b): return a[0]*b[1]-a[1]*b[0]


def triangulate(poly):
    p=np.asarray(poly,dtype=float)
    require(p.ndim==2 and p.shape[1]==2 and 3<=len(p)<=256 and np.isfinite(p).all(),'Invalid polygon')
    area=sum(_cross(a,b) for a,b in zip(p,np.roll(p,-1,axis=0)))
    require(abs(area)>1e-10,'Zero polygon area')
    if area<0: p=p[::-1].copy()
    # Reject touching/crossing nonadjacent edges, including collinear overlaps.
    def intersects(a,b,c,d):
        def side(x,y,z): return _cross(y-x,z-x)
        def on(x,y,z): return abs(side(x,y,z))<1e-12 and np.all(z>=np.minimum(x,y)-1e-12) and np.all(z<=np.maximum(x,y)+1e-12)
        s,t,u,v=side(a,b,c),side(a,b,d),side(c,d,a),side(c,d,b)
        return (s*t<0 and u*v<0) or on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)
    for i in range(len(p)):
        require(np.linalg.norm(p[i]-p[(i+1)%len(p)])>1e-8,'Repeated polygon point')
        for j in range(i+1,len(p)):
            if j in (i+1,) or (i==0 and j==len(p)-1): continue
            require(not intersects(p[i],p[(i+1)%len(p)],p[j],p[(j+1)%len(p)]),'Self-intersecting polygon')
    ids=list(range(len(p))); faces=[]
    while len(ids)>3:
        for j,b in enumerate(ids):
            a,c=ids[j-1],ids[(j+1)%len(ids)]
            if _cross(p[b]-p[a],p[c]-p[b])<=1e-12: continue
            def inside(q): return min(_cross(p[b]-p[a],q-p[a]),_cross(p[c]-p[b],q-p[b]),_cross(p[a]-p[c],q-p[c]))>=-1e-12
            if any(inside(p[k]) for k in ids if k not in (a,b,c)): continue
            faces.append((a,b,c)); ids.pop(j); break
        else: raise ValueError('Polygon cannot be triangulated; remove collinear points')
    faces.append(tuple(ids)); return p,np.array(faces)


def prism(poly, height, tile=1):
    """Extrude a simple XZ polygon along Y, centered vertically. Metric UVs."""
    p, f=triangulate(poly); h=number(height,'height',.001,1000); tile=number(tile,'tile_m',.001,1000)
    v=[]; n=[]; u=[]; tri=[]
    def face(points,normal,uv,faces):
        i=len(v); v.extend(points); n.extend([normal]*len(points)); u.extend(uv); tri.extend(np.asarray(faces)+i)
    for s in (-1,1):
        face(np.column_stack([p[:,0],np.full(len(p),s*h/2),p[:,1]]),[0,s,0],p/tile,f if s<0 else f[:,::-1])
    dist=0
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        dx,dz=b-a; length=np.hypot(dx,dz); normal=[dz/length,0,-dx/length]
        face([[a[0],-h/2,a[1]],[a[0],h/2,a[1]],[b[0],h/2,b[1]],[b[0],-h/2,b[1]]],normal,[[dist/tile,0],[dist/tile,h/tile],[(dist+length)/tile,h/tile],[(dist+length)/tile,0]],[[0,1,2],[0,2,3]])
        dist+=length
    return Mesh(np.array(v),np.array(n),np.array(u),np.array(tri)).validate()


def annulus(outer, inner, height, tile=1):
    """Matched counterclockwise XZ rings, solid caps with genuine through-hole."""
    outer=np.asarray(outer,float); inner=np.asarray(inner,float)
    require(outer.shape==inner.shape and len(outer)>=3,'Invalid rings')
    h=number(height,'height',.001,1000); tile=number(tile,'tile_m',.001,1000)
    v=[];n=[];u=[];f=[]
    def quad(q,normal,uv):
        start=len(v); v.extend(q); n.extend([normal]*4); u.extend(uv); f.extend([(start,start+1,start+2),(start,start+2,start+3)])
    def point(p,y):return [p[0],y,p[1]]
    for j in range(len(outer)):
        k=(j+1)%len(outer)
        a,b,c,d=outer[j],outer[k],inner[k],inner[j]
        for s in (-1,1):
            q=[a,b,c,d] if s<0 else [d,c,b,a]
            quad([point(x,s*h/2) for x in q],[0,s,0],np.asarray(q)/tile)
        for a,b in ((outer[j],outer[k]),(inner[k],inner[j])):
            dx,dz=b-a; length=np.hypot(dx,dz)
            quad([point(a,-h/2),point(a,h/2),point(b,h/2),point(b,-h/2)],[dz/length,0,-dx/length],[[0,0],[0,h/tile],[length/tile,h/tile],[length/tile,0]])
    return Mesh(np.array(v),np.array(n),np.array(u),np.array(f)).validate()
