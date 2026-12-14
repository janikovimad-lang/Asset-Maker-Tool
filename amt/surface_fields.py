"""Reusable scalar fields for offline, periodic material authoring.
Physical scales are quantized to a whole number of cells per tile. The same
seed and effective lattice define the same continuous field at other sizes.
"""
import hashlib
from pathlib import PurePath
import numpy as np
from PIL import Image, ImageOps
from .common import fields, require, integer, number, vec, ident, sha
from .material_fields import smoothstep
from .pattern_fields import _blocks, _weave, _marks

MAX_FIELDS = 32
MAX_FIELD_SAMPLES = 32 * 1024 * 1024


def lattice_counts(scale, tile_m, size):
    """Return x/y lattice counts; reject unresolved detail rather than alias it."""
    pair = vec(scale, 2, 'scale_m', 0.000001, 1000) if isinstance(scale, (list, tuple)) else [number(scale, 'scale_m', 0.000001, 1000)] * 2
    counts = [max(1, int(np.floor(tile_m / s + .5))) for s in pair]
    require(max(counts) <= min(256, size // 4), 'Field scale is under-resolved: require at least four texels per cell and at most 256 cells per axis')
    require(all(s <= tile_m for s in pair), 'Field scale exceeds tile_m; choose a larger tile or an explicit constant')
    return counts, [tile_m / c for c in counts]


def centers(size, count):
    return (np.arange(size, dtype=np.float32) + .5) * (count / size)


def value_noise(size, counts, rng):
    nx, ny = counts
    grid = rng.random((ny, nx), dtype=np.float32)
    x, y = centers(size, nx), centers(size, ny)
    ix, iy = x.astype(int), y.astype(int)
    wx, wy = x - ix, y - iy
    wx = (wx*wx*(3-2*wx)).astype(np.float32)[None, :]
    wy = (wy*wy*(3-2*wy)).astype(np.float32)[:, None]
    a = grid[iy[:, None] % ny, ix[None, :] % nx] * (1-wx) + grid[iy[:, None] % ny, (ix[None, :]+1) % nx] * wx
    b = grid[(iy[:, None]+1) % ny, ix[None, :] % nx] * (1-wx) + grid[(iy[:, None]+1) % ny, (ix[None, :]+1) % nx] * wx
    return a * (1-wy) + b * wy


def cell_field(size, count, rng, output, jitter):
    """Periodic jittered lattice F1/F2 distances or nearest-site value.
    A 5x5 neighborhood is sufficient for the bounded in-cell site locations.
    Distance is in cell units; the edge approximation is F2-F1, not a true SDF.
    """
    points = .5 + (rng.random((count, count, 2), dtype=np.float32)-.5)*jitter
    values = rng.random((count, count), dtype=np.float32)
    x = centers(size, count)[None, :]; y = centers(size, count)[:, None]
    ix = x.astype(int); iy = y.astype(int)
    first = np.full((size,size), np.inf, np.float32); second = first.copy(); value = np.zeros_like(first)
    for dy in range(-2,3):
        for dx in range(-2,3):
            sx, sy = ix+dx, iy+dy
            gx, gy = sx % count, sy % count
            delta_x = (sx.astype(np.float32)-x) + points[gy,gx,0]
            delta_y = (sy.astype(np.float32)-y) + points[gy,gx,1]
            d = delta_x*delta_x + delta_y*delta_y
            hit = d < first
            second = np.where(hit, first, np.minimum(second,d))
            first = np.minimum(first,d)
            if output == 'value': value = np.where(hit, values[gy,gx], value)
    if output == 'value': return value
    if output == 'distance': return np.clip(np.sqrt(first),0,1)
    return np.clip(np.sqrt(second)-np.sqrt(first),0,1)


def field_names(spec):
    require(isinstance(spec,dict) and len(spec)<=MAX_FIELDS, 'fields must be an object with at most 32 entries')
    for name in spec: ident(name)
    require(len({x.casefold() for x in spec})==len(spec),'Field names must be distinct ignoring case')


def read_scalar_image(ctx, spec, size):
    require(isinstance(spec['license'],str) and spec['license'].strip(),'Scalar image license required')
    path = ctx.input(spec['file'])
    with Image.open(path) as raw:
        im = ImageOps.exif_transpose(raw)
        require(im.width==im.height and im.mode in ('L','I;16','I;16B','I;16L','I'), 'Scalar image must be square 8/16-bit grayscale')
        a=np.asarray(im,dtype=np.float32)/(255 if im.mode=='L' else 65535)
        require(np.isfinite(a).all() and a.min()>=0 and a.max()<=1,'Scalar image values outside supported range')
    if a.shape!=(size,size):
        a=np.asarray(Image.fromarray(a).resize((size,size),Image.Resampling.BILINEAR),dtype=np.float32)
    return a, {'file':spec['file'],'sha256':sha(path),'license':spec['license']}


def evaluate_fields(ctx, spec, size, tile_m, seed=0, *, shared_fields=None):
    """Evaluate named scalar DAG; forward references allowed, cycles rejected.
    Returns float32 [0,1] fields and reproducible per-field descriptors.
    """
    field_names(spec);integer(size,'size',64,2048);number(tile_m,'tile_m',.01,100);integer(seed,'seed',0,2**32-1)
    require(len(spec)*size*size<=MAX_FIELD_SAMPLES,'Field sample budget exceeded; reduce size or number of fields')
    values={}; descriptions={}; active=set()
    shared_fields={} if shared_fields is None else shared_fields
    require(isinstance(shared_fields,dict),'shared_fields must map names to Field objects')
    def visit(name):
        require(isinstance(name,str) and name in spec,'Unknown field: '+str(name))
        if name in values:return values[name]
        require(name not in active,'Field dependency cycle: '+name);active.add(name)
        p=spec[name];require(isinstance(p,dict),'Field definition must be an object');kind=p.get('kind');desc={'kind':kind}
        local_seed=int.from_bytes(hashlib.sha256(f'{seed}:{name}'.encode()).digest()[:4],'little')
        if kind in ('noise','cells'):
            allowed=('kind','scale_m','seed') if kind=='noise' else ('kind','scale_m','seed','output','jitter')
            fields(p,allowed,('kind','scale_m'));local_seed=integer(p.get('seed',local_seed),'field seed',0,2**32-1)
            counts, effective = lattice_counts(p['scale_m'],tile_m,size);rng=np.random.default_rng(local_seed)
            desc.update(seed=local_seed,requested_scale_m=p['scale_m'],effective_scale_m=effective,cells=counts,texels_per_cell=[size/c for c in counts])
            if kind=='noise':a=value_noise(size,counts,rng)
            else:
                require(counts[0]==counts[1] and counts[0]>=2,'Cells require an isotropic scale and at least two cells per axis')
                output=p.get('output','distance');require(output in ('distance','edge','value'),'Unknown cell output')
                jitter=number(p.get('jitter',.9),'jitter',0,1);a=cell_field(size,counts[0],rng,output,jitter);desc.update(output=output,jitter=jitter)
        elif kind in ('blocks','weave'):
            controls = ('stagger','joint_m','feather_m','variation','seed') if kind=='blocks' else ('fill',)
            fields(p,('kind','scale_m','output',*controls),('kind','scale_m'))
            counts,effective=lattice_counts(p['scale_m'],tile_m,size)
            local_seed=integer(p.get('seed',local_seed),'field seed',0,2**32-1)
            if kind=='blocks':
                a,info=_blocks(p,size,tile_m,counts,np.random.default_rng(local_seed))
            else:
                a,info=_weave(p,size,counts)
            if kind=='blocks':desc['seed']=local_seed
            desc.update(info,requested_scale_m=p['scale_m'],effective_scale_m=effective,
                        cells=counts,texels_per_cell=[size/c for c in counts])
        elif kind=='marks':
            local_seed=integer(p.get('seed',local_seed),'field seed',0,2**32-1)
            a,info=_marks(p,size,tile_m,np.random.default_rng(local_seed))
            desc.update(info,seed=local_seed)
        elif kind=='constant':
            fields(p,('kind','value'),('kind','value'));a=np.full((size,size),number(p['value'],'value',0,1),np.float32)
        elif kind=='bands':
            fields(p,('kind','cycles','phase','warp','warp_cycles'),('kind','cycles'))
            require(isinstance(p['cycles'],list) and len(p['cycles'])==2,'cycles must be two signed integers')
            cx,cy=[integer(x,'cycles',-min(256,size//4),min(256,size//4)) for x in p['cycles']];require(cx or cy,'Bands require a nonzero cycle vector')
            phase=number(p.get('phase',0),'phase',-1000,1000);x=centers(size,1);t=x[None,:]*cx+x[:,None]*cy+phase
            require(('warp' in p)==('warp_cycles' in p),'Specify warp and warp_cycles together')
            if 'warp' in p:t=t+number(p['warp_cycles'],'warp_cycles',-16,16)*(visit(p['warp'])-.5)
            a=.5+.5*np.cos(2*np.pi*t);desc.update(wavelength_m=tile_m/float(np.hypot(cx,cy)),cycles=[cx,cy],warped='warp' in p)
        elif kind=='remap':
            fields(p,('kind','field','input','output','curve'),('kind','field','input'));lo,hi=vec(p['input'],2,'input',0,1);require(lo<hi,'Remap input must increase');a=visit(p['field']);curve=p.get('curve','smooth');require(curve in ('smooth','linear'),'Unknown remap curve');out=vec(p.get('output',[0,1]),2,'output',0,1);t=smoothstep(lo,hi,a) if curve=='smooth' else np.clip((a-lo)/(hi-lo),0,1);a=out[0]+(out[1]-out[0])*t
        elif kind=='invert':
            fields(p,('kind','field'),('kind','field'));a=1-visit(p['field'])
        elif kind=='combine':
            fields(p,('kind','a','b','op','weight'),('kind','a','b','op'));a0,b=visit(p['a']),visit(p['b']);op=p['op'];require(op in ('add','subtract','multiply','min','max','mix'),'Unknown field operation');require(op=='mix' or 'weight' not in p,'weight only applies to mix')
            if op=='mix':
                w=p.get('weight',.5);w=visit(w) if isinstance(w,str) else number(w,'weight',0,1);a=a0*(1-w)+b*w
            else:a={'add':np.add,'subtract':np.subtract,'multiply':np.multiply,'min':np.minimum,'max':np.maximum}[op](a0,b)
        elif kind=='shared':
            # Reuse an actual physical field rather than regenerate a similar-looking mask.
            from .data_core import Field, load_field, surface_mask
            fields(p,('kind','name','file','license','axes','origin','span','range','boundary'),('kind','axes','origin','span','range'))
            require(('name' in p)!=('file' in p),'Choose exactly one shared field name or bundle metadata file')
            if 'name' in p:
                require(p['name'] in shared_fields,'Unknown shared field name');f=shared_fields[p['name']];source={'name':p['name']}
            else:
                require(isinstance(p.get('license'),str) and p['license'].strip(),'Shared field license required')
                metadata=ctx.input(p['file']);require(metadata.name=='field.json','Expected field.json')
                binary=ctx.input(str(PurePath(p['file']).with_name('field.bin')))
                require(binary.parent==metadata.parent and binary.name=='field.bin','Field bundle paths must share directory')
                f=load_field(metadata.parent);source={'file':p['file'],'metadata_sha256':sha(metadata),'data_sha256':sha(binary),'license':p['license']}
            require(isinstance(f,Field) and f.values.ndim==len(f.axes),'Shared material field must be scalar')
            axes=p['axes'];require(isinstance(axes,list) and len(axes)==len(f.axes) and set(axes)==set(f.axes),'Invalid shared sample axes')
            origin=np.asarray(vec(p['origin'],len(axes),'origin'));span=np.asarray(vec(p['span'],2,'span'));require(np.all(span!=0),'Nonzero row and column spans required')
            # First two axes are texture row/column; optional third axis stays fixed.
            t=(np.arange(size)+.5)/size;lo,hi=vec(p['range'],2,'range');boundary=p.get('boundary','nearest')
            a=np.empty((size,size),dtype=np.float32)
            for row in range(0,size,128):
                stop=min(row+128,size);q=np.broadcast_to(origin,(stop-row,size,len(axes))).copy()
                q[...,0]+=t[row:stop,None]*span[0];q[...,1]+=t[None,:]*span[1]
                a[row:stop]=surface_mask(f,q,low=lo,high=hi,points_axes=axes,boundary=boundary)
            desc.update(source=source,axes=axes,origin=origin.tolist(),span=span.tolist(),input_range=[lo,hi],unit=f.unit,boundary=boundary,periodicity='only if source and sampling domain are periodic')
        elif kind=='image':
            fields(p,('kind','file','license'),('kind','file','license'));a,source=read_scalar_image(ctx,p,size);desc['source']=source;desc['periodicity']='not guaranteed by input'
        else:raise ValueError('Unknown scalar field kind: '+str(kind))
        a=np.clip(np.asarray(a,dtype=np.float32),0,1);require(a.shape==(size,size) and np.isfinite(a).all(),'Invalid scalar field result')
        desc['range']=[float(a.min()),float(a.max())];desc['mean']=float(a.mean());values[name]=a;descriptions[name]=desc;active.remove(name);return a
    for name in spec:visit(name)
    return values, descriptions
