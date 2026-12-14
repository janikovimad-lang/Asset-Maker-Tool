"""Reusable offline liquid velocities, particle transport and accumulation helpers."""
import numpy as np
from scipy.spatial import cKDTree
from .common import require
from .data_core import Field


def path_velocity(size, phase, physical, seed=0):
    """Periodic UV velocity artwork. Mean longitudinal speed is authored; local deviations
    depend on kinematic viscosity, cohesion and turbulence. Not a CFD solution."""
    require(isinstance(size,int) and 2<=size<=1024 and np.isfinite(phase),'Invalid velocity grid')
    y,x=np.mgrid[0:size,0:size]/size;phase=phase%1
    speed=physical['speed_m_s'];nu=physical['viscosity_pa_s']/physical['density_kg_m3'];rng=np.random.default_rng(seed);a,b,c=rng.uniform(0,2*np.pi,3)
    t=physical['turbulence']*(1-.5*physical['cohesion'])*(.65+.35*speed/(1+speed))/(1+np.sqrt(nu/.002))
    u=.28*t*np.sin(2*np.pi*(y-phase)+a)*np.sin(2*np.pi*x+b)
    v=1+.32*t*np.cos(2*np.pi*(2*x+y-phase)+c)+(.06+.12*np.sqrt(nu/(nu+.002))+.06*speed/(1+speed))*np.cos(2*np.pi*x+b)
    return speed*np.stack([u,v],-1)


def particle_step(positions, velocities, field, dt, *, obstacles=None, radius=.02, separation=1., viscosity=.25, follow=1.):
    """2D/3D particle parcels driven by shared vector fields; local repulsion and velocity
    averaging, static voxel obstacles and closed bounds. Not pressure-calibrated SPH.
    Caller owns emission, time integration and particle sizes. Units match the field."""
    p=np.asarray(positions,float).copy();v=np.asarray(velocities,float).copy();d=len(field.axes);shape=field.values.shape[:d]
    require(field.values.shape==shape+(d,) and p.ndim==2 and p.shape==v.shape and p.shape[1]==d and 0<len(p)<=10000 and np.isfinite(p).all() and np.isfinite(v).all(),'Invalid particle/velocity buffers')
    require(all(np.isfinite(q) for q in (dt,radius,separation,viscosity,follow)) and 0<dt<=1 and radius>0 and separation>=0 and 0<=viscosity<=1 and 0<=follow<=1,'Invalid step parameters')
    lo=np.asarray(field.origin);hi=lo+(np.asarray(shape)-1)*field.spacing
    require(np.all(p>=lo) and np.all(p<=hi),'Particle outside domain')
    mask=None if obstacles is None else np.asarray(obstacles,bool)
    require(mask is None or mask.shape==shape,'Obstacle grid mismatch')
    def blocked(q):
        ix=np.rint((q-lo)/field.spacing).astype(int);return mask[tuple(ix.T)] if mask is not None else np.zeros(len(q),bool)
    require(not blocked(p).any(),'Particle begins inside obstacle')
    v=(1-follow)*v+follow*field.sample(p)
    # Cap neighbor allocation before materializing pairs (dense inputs can be quadratic).
    tree=cKDTree(p);require(tree.count_neighbors(tree,radius)<=2_000_000,'Particle neighbor budget exceeded')
    pairs=tree.query_pairs(radius,output_type='ndarray')
    if len(pairs):
        i,j=pairs.T;delta=p[i]-p[j];r=np.linalg.norm(delta,axis=1);direction=delta/np.maximum(r[:,None],1e-12);w=np.clip(1-r/radius,0,1);force=direction*w[:,None]*separation*dt
        smooth=(v[j]-v[i])*w[:,None];acc=np.zeros_like(v);weights=np.zeros(len(v));np.add.at(acc,i,smooth);np.add.at(acc,j,-smooth);np.add.at(weights,i,w);np.add.at(weights,j,w)
        np.add.at(v,i,force);np.add.at(v,j,-force);v+=viscosity*acc/np.maximum(1,weights[:,None])
    sub=max(1,int(np.ceil(np.max(np.linalg.norm(v,axis=1))*dt/(.4*min(field.spacing)))));require(sub<=256,'Particle step budget exceeded; reduce dt')
    for _ in range(sub):
        # Resolve one axis at a time: retain tangential motion along solid cells.
        for axis in range(d):
            q=p.copy();q[:,axis]+=v[:,axis]*dt/sub;outside=(q[:,axis]<lo[axis])|(q[:,axis]>hi[axis]);q[:,axis]=np.clip(q[:,axis],lo[axis],hi[axis]);v[outside,axis]=0
            hit=blocked(q);q[hit]=p[hit];v[hit,axis]=0;p=q
    return p,v


def deposit_particles(positions, field, *, weights=None):
    """Conservative nearest-cell deposition of arbitrary particle mass/volume."""
    p=np.asarray(positions,float);shape=field.values.shape[:len(field.axes)];d=len(shape)
    require(p.ndim==2 and p.shape[1]==d and np.isfinite(p).all(),'Invalid particle positions')
    w=np.ones(len(p)) if weights is None else np.asarray(weights,float);require(w.shape==(len(p),) and np.isfinite(w).all() and np.all(w>=0),'Invalid particle weights')
    coords=(p-field.origin)/field.spacing;require(np.all(coords>=0) and np.all(coords<=np.array(shape)-1),'Particle outside deposition grid');ix=np.rint(coords).astype(int);a=np.zeros(shape);np.add.at(a,tuple(ix.T),w);return field.with_values(a,'particle_weight')
