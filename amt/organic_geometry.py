"""General static curved surfaces and deterministic branching. Units are metres.
No object presets, growth simulation, or runtime dependency.
"""
import hashlib
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from .common import require, vec
from .geometry import Mesh
from .custom_mesh import mesh_from_arrays


def unit(v):
    n=np.linalg.norm(v,axis=-1,keepdims=True)
    require(np.all(n>1e-10),'Degenerate curve tangent or frame')
    return v/n


def transport(u,a,b):
    """Shortest rotation from unit a to unit b, without a Frenet inflection flip."""
    k=np.cross(a,b); c=float(a@b)
    require(c>-.9999,'Curve reverses direction; add a smoother bend')
    q=u+np.cross(k,u)+np.cross(k,np.cross(k,u))/(1+c)
    return unit(q-b*(q@b))


class Curve:
    def __init__(self,points,up):
        p=np.asarray([vec(list(q),3,'path point',-1000,1000) for q in points]); require(2<=len(p)<=64,'Path needs 2..64 points')
        d=np.linalg.norm(np.diff(p,axis=0),axis=1);require(np.all(d>1e-5),'Consecutive path points must differ')
        knots=np.r_[0,np.cumsum(d)];knots/=knots[-1]
        self.spline=CubicSpline(knots,p,axis=0,bc_type='natural')
        self.knots=knots
        # Fixed high-resolution frame field, independent of export LOD. Include knots.
        self.ts=np.unique(np.r_[np.linspace(0,1,257),knots]);self.tangents=unit(self.spline(self.ts,1))
        a=self.tangents[0];u=np.asarray(vec(list(up),3,'frame reference'));u=unit(u-a*(u@a));frames=[u]
        for a,b in zip(self.tangents[:-1],self.tangents[1:]):frames.append(transport(frames[-1],a,b))
        self.frames=np.asarray(frames)
        self.arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(self.spline(self.ts),axis=0),axis=1))]
        self.length=float(self.arc[-1]); require(self.length>1e-5,'Path too short')

    def frame(self,t):
        t=np.asarray(t,dtype=float); require(np.all(np.isfinite(t)) and np.all((t>=0)&(t<=1)),'Curve parameter outside [0,1]'); a=unit(self.spline(t,1)); idx=np.maximum(0,np.searchsorted(self.ts,t,side='right')-1)
        u=np.asarray([transport(self.frames[i],self.tangents[i],b) for i,b in zip(idx.ravel(),a.reshape(-1,3))]).reshape(a.shape)
        return self.spline(t),a,u,np.cross(a,u)

    def sample(self,n):
        # Uniform approximate arc-length sampling, retaining exact endpoints.
        return np.interp(np.linspace(0,self.length,n+1),self.arc,self.ts)


class Profile:
    def __init__(self,values,dim,label):
        require(isinstance(values,list) and 2<=len(values)<=32,f'{label}: 2..32 keys required')
        k=np.asarray([vec(v,dim+1,label) for v in values]);require(k[0,0]==0 and k[-1,0]==1 and np.all(np.diff(k[:,0])>0),f'{label}: ordered keys from 0 to 1')
        require(np.all((k[:,1:]>=.0001)&(k[:,1:]<=100)),f'{label}: positive dimensions .0001..100 m')
        self.keys=k[:,0];self.f=PchipInterpolator(self.keys,k[:,1:],axis=0)

    def __call__(self,t):return self.f(t)


def ridge_factor(theta,t,ridges):
    if not ridges:return np.ones(np.broadcast_shapes(np.shape(theta),np.shape(t)))
    count,depth,twist,fade=ridges
    envelope=np.ones_like(t) if fade==0 else np.minimum(1,np.minimum(t,1-t)/fade)
    return 1+depth*envelope*(.5+.5*np.cos(count*(theta-2*np.pi*twist*t)))**2


def sweep(curve,profile,steps,sides,ridges=None):
    """Closed elliptic sweep; integral radial ridges, not intersecting rib meshes."""
    t=curve.sample(steps);c,a,u,v=curve.frame(t);r=profile(t)
    th=np.arange(sides)*2*np.pi/sides
    factor=ridge_factor(th[None,:],t[:,None],ridges)
    p=c[:,None,:]+factor[...,None]*(r[:,0,None,None]*np.cos(th)[None,:,None]*u[:,None,:]+r[:,1,None,None]*np.sin(th)[None,:,None]*v[:,None,:])
    f=[]
    for i in range(steps):
        for j in range(sides):
            x=i*sides+j;y=i*sides+(j+1)%sides
            f.extend([(x,y,x+sides),(y,y+sides,x+sides)])
    # Compute smooth normals on wrapped topology, then duplicate the UV seam.
    f=np.asarray(f);q=p.reshape(-1,3);cross=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
    normals=np.zeros_like(q)
    for i in range(3):np.add.at(normals,f[:,i],cross)
    normals=unit(normals).reshape(p.shape)
    radial=p-c[:,None,:]
    require(np.all(np.sum(normals*radial,axis=-1)>0),'Sweep folds inward; reduce radius or smooth the path')
    pos=np.concatenate([p,p[:,:1]],axis=1).reshape(-1,3);norm=np.concatenate([normals,normals[:,:1]],axis=1).reshape(-1,3)
    uu,vv=np.meshgrid(np.linspace(0,1,sides+1),np.linspace(0,1,steps+1));uv=np.column_stack([uu.ravel(),vv.ravel()]);faces=[]
    for i in range(steps):
        for j in range(sides):
            x=i*(sides+1)+j;y=x+1;z=x+sides+1;faces.extend([(x,y,z),(y,z+1,z)])
    for row,sign in ((0,-1),(-1,1)):
        start=len(pos);ring=p[row];pos=np.vstack([pos,c[row],ring]);norm=np.vstack([norm,np.tile(a[row]*sign,(sides+1,1))]);uv=np.vstack([uv,[.5,.5],np.column_stack([.5+.5*np.cos(th),.5+.5*np.sin(th)])]);
        for j in range(sides):
            x=start+1+j;y=start+1+(j+1)%sides;faces.append((start,x,y) if sign>0 else (start,y,x))
    return Mesh(pos,norm,uv,np.asarray(faces)).validate()


def ribbon(curve,profile,steps,across,camber,edge_wave):
    """Curved sheet with varying half-width, central camber and continuous edge modulation."""
    t=curve.sample(steps);c,a,u,v=curve.frame(t);w=profile(t)[:,0];s=np.linspace(-1,1,across+1)
    amp,cycles=edge_wave; width=w*(1+amp*np.sin(2*np.pi*cycles*t));
    p=c[:,None,:]+width[:,None,None]*(s[None,:,None]*u[:,None,:]+camber*(1-s*s)[None,:,None]*v[:,None,:]);
    uu,vv=np.meshgrid(np.linspace(0,1,across+1),np.linspace(0,1,steps+1));uv=np.column_stack([uu.ravel(),vv.ravel()]);f=[]
    for i in range(steps):
        for j in range(across):
            x=i*(across+1)+j;z=x+across+1;f.extend([(x,z,x+1),(x+1,z,z+1)])
    return mesh_from_arrays(p.reshape(-1,3),np.asarray(f),uv)


def stable_rng(seed,name):
    return np.random.default_rng(int.from_bytes(hashlib.sha256(f'{seed}:{name}'.encode()).digest()[:8],'little'))


def attach_frame(parent,t,angle,inset):
    curve,profile,ridges=parent;c,a,u,v=curve.frame(np.array([t]));c,a,u,v=(q[0] for q in (c,a,u,v));r=profile(t);th=np.deg2rad(angle)
    radial=u*np.cos(th)*r[0]+v*np.sin(th)*r[1];radial*=ridge_factor(th,t,ridges);x=unit(radial)
    return c+radial*inset,np.column_stack([x,a,np.cross(x,a)])
