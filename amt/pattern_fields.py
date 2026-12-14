"""Periodic structural masks for offline materials, independent of surface colors."""

import numpy as np
from .common import fields, integer, number, require
from .material_fields import smoothstep


def _blocks(spec, size, tile, counts, rng):
    nx, ny = counts
    px, py = tile / nx, tile / ny
    joint = number(spec.get('joint_m', .06 * min(px, py)), 'joint_m', 0, .35 * min(px, py))
    stagger = number(spec.get('stagger', .5 if ny % 2 == 0 else 0), 'stagger', 0, .99)
    require(not stagger or ny % 2 == 0, 'Alternating stagger needs an even row count')
    variation = number(spec.get('variation', .22), 'variation', 0, .90)
    output = spec.get('output', 'face')
    require(output in ('face', 'variation'), 'Block output must be face or variation')
    pixel = tile / size
    feather = number(spec.get('feather_m', min(pixel, .2 * min(px, py))), 'feather_m', 0, .2 * min(px, py))
    axis = (np.arange(size) + .5) * pixel
    result = np.empty((size, size), dtype=np.float32)
    rows = (axis / py).astype(int).clip(0,ny-1)
    for row in range(ny):
        select = rows == row
        edges = np.arange(nx+1, dtype=float)
        edges[1:-1] += variation*.5*rng.uniform(-1,1,nx-1)
        values = rng.random(nx)
        u = (axis/px + stagger*(row%2)) % nx
        index = np.searchsorted(edges,u,side='right')-1
        if output=='variation':
            result[select] = values[index]
            continue
        dx = np.minimum(u-edges[index],edges[index+1]-u)*px
        dy = np.minimum(axis[select]-row*py,(row+1)*py-axis[select])
        margin = np.minimum(dx[None,:],dy[:,None])-.5*joint
        result[select] = smoothstep(0,feather,margin) if feather else margin >= 0
    return result, {'output':output,'joint_m':joint,'stagger':stagger,'feather_m':feather,'variation':variation}


def _weave(spec, size, counts):
    nx,ny = counts
    require(nx>=2 and ny>=2 and nx%2==0 and ny%2==0,
            'Plain weave needs even effective counts on both axes')
    width=number(spec.get('fill',.86),'fill',.15,.98)
    require(width*size/max(nx,ny)>=2,'Weave strands need at least two texels across their width')
    output=spec.get('output','relief')
    require(output in ('relief','coverage','warp'), 'Weave output must be relief, coverage or warp')
    u=(np.arange(size)+.5)*(nx/size)
    v=(np.arange(size)+.5)*(ny/size)
    fx=(u%1)[None,:]-.5
    fy=(v%1)[:,None]-.5
    x=np.abs(fx)/(width*.5)
    y=np.abs(fy)/(width*.5)
    edge= min(.38, max(nx,ny)/size/width)
    warp=1-smoothstep(1-edge,1+edge,x)
    weft=1-smoothstep(1-edge,1+edge,y)
    # Continuous lift on either side of a crossing keeps a strand joined
    # through cell boundaries, including the wrap at the tile edge.
    interlace=np.sin(np.pi*u)[None,:]*np.sin(np.pi*v)[:,None]
    order=smoothstep(-.3,.3,interlace)
    visible_warp=warp*(1-(1-order)*weft)
    visible_weft=weft*(1-order*warp)
    if output=='coverage':
        return warp+(1-warp)*weft, {'output':output,'fill':width}
    if output=='warp':
        return visible_warp, {'output':output,'fill':width}
    rounded_x=np.sqrt(np.clip(1-x*x,0,1))
    rounded_y=np.sqrt(np.clip(1-y*y,0,1))
    return (visible_warp*(.28+.67*rounded_x)*(.81+.19*interlace)
            + visible_weft*(.28+.67*rounded_y)*(.81-.19*interlace)), {'output':output,'fill':width}


def _marks(spec, size, tile, rng):
    fields(spec, ('kind','seed','count','length_m','width_m','angle','spread','variation','softness'),
           ('kind','length_m','width_m'))
    count=integer(spec.get('count',96),'count',1,512)
    length=number(spec['length_m'],'length_m',1e-6,tile*.70)
    width=number(spec['width_m'],'width_m',1e-6,length)
    angle=number(spec.get('angle',0),'angle',-360,360)
    spread=number(spec.get('spread',15),'spread',0,180)
    variation=number(spec.get('variation',.20),'variation',0,.40)
    softness=number(spec.get('softness',.42),'softness',.05,1)
    require(width*(1-variation)*size/tile>=2,'Mark width is under-resolved; use at least two texels')
    half_limit=length*(1+variation)*size/(2*tile)
    require(count*(2*half_limit+3)**2 <= 48_000_000,
            'Mark sample budget exceeded; decrease size, amount or mark length')
    result=np.zeros((size,size),dtype=np.float32)
    for _ in range(count):
        u,v=rng.uniform(0,size,2)
        theta=np.deg2rad(angle+rng.uniform(-spread,spread))
        a=np.cos(theta)
        b=np.sin(theta)
        scale=rng.uniform(1-variation,1+variation)*size/(2*tile)
        along,cross=length*scale,width*scale
        dx=np.hypot(along*a,cross*b)
        dy=np.hypot(along*b,cross*a)
        ix=np.arange(np.floor(u-dx-.5),np.ceil(u+dx+.5),dtype=int)
        iy=np.arange(np.floor(v-dy-.5),np.ceil(v+dy+.5),dtype=int)
        x=ix[None,:]+.5-u
        y=iy[:,None]+.5-v
        radius=np.hypot((a*x+b*y)/along,(-b*x+a*y)/cross)
        footprint=(1-smoothstep(1-softness,1,radius))*rng.uniform(.72,1)
        indices=np.ix_(iy%size,ix%size)
        np.maximum.at(result,indices,footprint)
    return result, {'count':count,'length_m':length,'width_m':width,'angle_deg':angle,'spread_deg':spread,
                    'min_width_texels':width*(1-variation)*size/tile}
