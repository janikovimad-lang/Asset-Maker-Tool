"""Model-local surface selectors, metre-scale UV charts and tangent frames."""
from collections import defaultdict
import hashlib

import numpy as np
from PIL import Image

from .common import fields, ident, number, require, sha, vec
from .geometry import Mesh


def _faces(mesh):
    p=mesh.positions[mesh.triangles].astype(float)
    cross=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    length=np.linalg.norm(cross,axis=1)
    return p,cross/length[:,None],length


def _edges(triangles, normals):
    """Match positional edges across intentional UV/normal splits."""
    _, ids=np.unique(np.round(triangles.reshape(-1,3),9),axis=0,return_inverse=True)
    links=defaultdict(list)
    for i, face in enumerate(ids.reshape(-1,3)):
        for a,b in zip(face,np.roll(face,-1)):
            links[tuple(sorted((a,b)))].append(i)
    sharp=np.full(len(triangles),-1.)
    for owners in links.values():
        if len(owners)==2:
            a,b=owners
            angle=np.degrees(np.arccos(np.clip(normals[a]@normals[b],-1,1)))
            sharp[[a,b]]=np.maximum(sharp[[a,b]],angle)
    return sharp


def _select_regions(ctx, mesh, original, regions):
    require(isinstance(regions,list) and len(regions)<=32,'regions must contain at most 32 selectors')
    if not regions:
        return original,[]
    triangles,normals,_=_faces(mesh)
    centers=triangles.mean(axis=1)
    labels=original.copy()
    records=[]
    sharp=None
    for region in regions:
        fields(region,('slot','from_slots','normal','height_m','edge_deg','mask'),
               ('slot',))
        slot=ident(region['slot'])
        require(len(region)>1 and slot not in labels,'Region needs a selector and a new slot: '+slot)
        keep=np.ones(len(labels),dtype=bool)
        if 'from_slots' in region:
            source=region['from_slots']
            require(isinstance(source,list) and source and all(isinstance(s,str) and s in labels for s in source),
                    'Region from_slots contains an unknown slot')
            keep &= np.isin(labels,source)
        if 'normal' in region:
            direction=region['normal']
            fields(direction,('axis','angle_deg'),('axis','angle_deg'))
            axis=np.array(vec(direction['axis'],3,'region normal axis',-1,1))
            length=np.linalg.norm(axis)
            require(length>1e-8,'Region axis must be nonzero')
            keep &= normals@(axis/length)>=np.cos(np.deg2rad(number(direction['angle_deg'],'angle_deg',0,180)))-1e-10
        if 'height_m' in region:
            lo,hi=vec(region['height_m'],2,'region height_m',-10000,10000)
            require(lo<=hi,'Region height_m must increase')
            keep &= (centers[:,1]>=lo) & (centers[:,1]<=hi)
        if 'edge_deg' in region:
            if sharp is None:
                sharp=_edges(triangles,normals)
            keep &= sharp>=number(region['edge_deg'],'edge_deg',0,180)
        record={'selector':region}
        if 'mask' in region:
            m=region['mask']
            fields(m,('file','license','threshold','wrap'),('file','license'))
            require(isinstance(m['license'],str) and m['license'].strip(),'Mask license is required')
            path=ctx.input(m['file'])
            with Image.open(path) as im:
                require(im.mode in ('L','I;16','I;16L','I;16B') and max(im.size)<=4096
                        and getattr(im,'n_frames',1)==1,'Region mask requires a single grayscale PNG <=4096px')
                require(im.format=='PNG','Region mask must be PNG')
                pixels=np.asarray(im,dtype=float)/(255 if im.mode=='L' else 65535)
            uv=mesh.uv[mesh.triangles].mean(axis=1)
            wrap=m.get('wrap','clamp')
            require(wrap in ('clamp','repeat'),'Unknown region mask wrapping')
            uv=uv%1 if wrap=='repeat' else np.clip(uv,0,1)
            height,width=pixels.shape
            x=np.minimum((uv[:,0]*width).astype(int),width-1)
            y=np.minimum((uv[:,1]*height).astype(int),height-1)
            keep &= pixels[y,x]>=number(m.get('threshold',.5),'mask threshold',0,1)
            record['mask_sha256']=sha(path)
        require(keep.any(),'Region selected no triangles: '+slot)
        labels[keep]=slot
        records.append(dict(record,slot=slot,triangles=int(keep.sum())))
    return labels,records


def _charts(mesh, subset, spec, tile):
    spec={} if spec is None else spec
    fields(spec,('mode','axes','tile_m','scale','offset','rotation_deg'))
    mode=spec.get('mode','existing')
    require(mode in ('existing','planar','box'),'Unknown UV chart mode')
    require(('axes' in spec)==(mode=='planar'),'UV axes is required only for planar mode')
    require('tile_m' not in spec or mode!='existing','tile_m applies to metric projection')
    faces=mesh.triangles[subset]
    p=mesh.positions.astype(float)
    n=mesh.normals.astype(float)
    if mode=='existing':
        indices,inverse=np.unique(faces,return_inverse=True)
        uv=mesh.uv[indices].astype(float)
    else:
        metric=spec.get('tile_m',tile)
        require(metric is not None,'Metric UV needs tile_m or a material dependency with tile_m')
        metric=number(metric,'UV tile_m',.0001,1000)
        if mode=='planar':
            axes=spec['axes']
            require(isinstance(axes,str) and len(axes)==2 and len(set(axes))==2
                    and set(axes)<=set('xyz'),'UV axes needs two different axes')
            uv_axes=['xyz'.index(c) for c in axes]
            indices,inverse=np.unique(faces,return_inverse=True)
            uv=p[indices][:,uv_axes]/metric
        else:
            q=p[faces]
            norm=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
            axis=np.abs(norm).argmax(axis=1)
            orientation=(norm[np.arange(len(axis)),axis]<0).astype(int)
            key=np.stack((faces,np.broadcast_to((axis*2+orientation)[:,None],faces.shape)),axis=-1)
            pairs,inverse=np.unique(key.reshape(-1,2),axis=0,return_inverse=True)
            indices,chart=pairs.T
            a,b=(chart//2+1)%3,(chart//2+2)%3
            uv=np.column_stack((p[indices,np.where(chart%2,b,a)],p[indices,np.where(chart%2,a,b)]))/metric
    scale=vec(spec.get('scale',[1,1]),2,'UV scale',-1000,1000)
    require(min(abs(x) for x in scale)>1e-6,'Zero UV scale')
    angle=np.deg2rad(number(spec.get('rotation_deg',0),'UV rotation_deg',-360,360))
    c,s=np.cos(angle),np.sin(angle)
    uv=(uv*scale)@np.array([[c,s],[-s,c]])+vec(spec.get('offset',[0,0]),2,'UV offset',-10000,10000)
    # Derive from the same precision stored in GLB.
    return Mesh(p[indices],n[indices],uv.astype('float32').astype(float),inverse.reshape(faces.shape))


def _tangent(mesh):
    p=mesh.positions[mesh.triangles]
    a,b=p[:,1]-p[:,0],p[:,2]-p[:,0]
    uv=mesh.uv[mesh.triangles]
    d,e=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]
    det=d[:,0]*e[:,1]-d[:,1]*e[:,0]
    require(np.all(np.abs(det)>1e-12),'Normal-mapped slot has degenerate UV triangles; change the UV chart')
    face_t=(a*e[:,1,None]-b*d[:,1,None])/det[:,None]
    face_b=(b*d[:,0,None]-a*e[:,0,None])/det[:,None]
    face_t/=np.linalg.norm(face_t,axis=1)[:,None]
    face_b/=np.linalg.norm(face_b,axis=1)[:,None]
    normal=mesh.normals[mesh.triangles]
    handed=np.einsum('ijk,ik->ij',np.cross(normal,face_t[:,None,:]),face_b)
    pairs, inverse=np.unique(np.stack((mesh.triangles,np.where(handed<0,-1,1)),axis=-1).reshape(-1,2),
                            axis=0,return_inverse=True)
    corners=inverse.reshape(mesh.triangles.shape)
    idx,sign=pairs.T
    result=np.zeros((len(idx),3))
    for corner in range(3):
        left=p[:,(corner+1)%3]-p[:,corner]
        right=p[:,(corner+2)%3]-p[:,corner]
        cosine=np.einsum('ij,ij->i',left,right)/(np.linalg.norm(left,axis=1)*np.linalg.norm(right,axis=1))
        weight=np.arccos(np.clip(cosine,-1,1))
        np.add.at(result,corners[:,corner],face_t*weight[:,None])
    n=mesh.normals[idx]
    t=result-n*np.einsum('ij,ij->i',n,result)[:,None]
    length=np.linalg.norm(t,axis=1)
    require(np.all(length>1e-9),'Degenerate vertex tangent; split the UV chart or use a different projection')
    return Mesh(mesh.positions[idx],n,mesh.uv[idx],corners),np.column_stack((t/length[:,None],sign))


def _uv_metrics(pos, uv, faces, size=None):
    if size:
        uv=uv*np.asarray(size)
    area=np.linalg.norm(np.cross(pos[faces[:,1]]-pos[faces[:,0]],pos[faces[:,2]]-pos[faces[:,0]]),axis=1)
    d=uv[faces[:,1]]-uv[faces[:,0]]
    e=uv[faces[:,2]]-uv[faces[:,0]]
    tex_area=np.abs(d[:,0]*e[:,1]-d[:,1]*e[:,0])
    # Area-equivalent density, not a directional stretch estimate.
    return {'degenerate_uv_triangles':int(np.count_nonzero(tex_area<=1e-12)),
            'texels_per_m':float(np.sqrt(tex_area.sum()/area.sum())) if size else None}


def _geometry_hash(pos, normals, uv, indices, tangent):
    digest=hashlib.sha256()
    for data,dtype in ((pos,'<f4'),(normals,'<f4'),(uv,'<f4'),(indices.reshape(-1),'<u4'),(tangent,'<f4')):
        if data is not None:
            arr=np.ascontiguousarray(data,dtype=dtype)
            digest.update(str(arr.shape).encode())
            digest.update(arr.tobytes())
    return digest.hexdigest()
