"""Opt-in bounded remeshing with explicit topology and appearance changes."""
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .blender_backend import executable, run
from .common import fields, ident, integer, number, require
from .models import DEFAULTS
from .geometry import Mesh
from .surface_layout import _charts

_GRID_LIMIT=12_000_000


def _topology(pos, triangles):
    _,remap=np.unique(pos,axis=0,return_inverse=True)
    f=remap[triangles]
    pairs=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
    edges,ix,counts=np.unique(np.sort(pairs,axis=1),axis=0,return_inverse=True,return_counts=True)
    require(np.all(counts==2) and np.all(np.bincount(ix,weights=np.where(pairs[:,0]<pairs[:,1],1,-1))==0),
            'Fused surface is not consistently oriented and closed')
    n=int(remap.max()+1)
    graph=coo_matrix((np.ones(len(edges),dtype=bool),(edges[:,0],edges[:,1])),shape=(n,n)).tocsr()
    components=connected_components(graph,directed=False,return_labels=False)
    require(components==1,f'Fusion produced {components} separate islands; check overlap and voxel size')
    return {'connected_components':int(components),'closed_edge_manifold':True,
            'euler_characteristic':n-len(edges)+len(f),'unique_positions':n}


def _remesh(meshes, voxel, smooth, tile):
    positions=np.concatenate([m.positions for m in meshes])
    lo,hi=positions.min(0),positions.max(0)
    grid=np.ceil((hi-lo)/voxel).astype(int)+9
    require(int(np.prod(grid,dtype=np.int64))<=_GRID_LIMIT,
            'Fusion voxel budget exceeded; use a larger voxel_m or smaller group')
    offset=np.cumsum([0]+[len(m.positions) for m in meshes[:-1]])
    faces=np.concatenate([m.triangles+k for m,k in zip(meshes,offset)])
    center=(lo+hi)*.5
    with TemporaryDirectory(prefix='amt-organic-') as td:
        source=Path(td)/'source.npz';target=Path(td)/'result.npz'
        np.savez(source,positions=(positions-center).astype('<f4'),triangles=faces.astype('<i4'))
        run([executable(),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1',
             '--python',Path(__file__).with_name('organic_fusion_bridge.py'),'--',source,target,voxel,smooth])
        require(target.is_file(),'Blender produced no fusion mesh')
        with np.load(target,allow_pickle=False) as result:
            pos=result['positions'].astype(float)+center
            f=result['triangles']
    require(0<len(f)<=650_000,'Fusion exceeded triangle limit')
    cross=np.cross(pos[f[:,1]]-pos[f[:,0]],pos[f[:,2]]-pos[f[:,0]])
    normals=np.zeros_like(pos)
    for i in range(3):
        np.add.at(normals,f[:,i],cross)
    lengths=np.linalg.norm(normals,axis=1)
    require(np.all(lengths>1e-12),'Fusion produced a degenerate surface')
    topo=_topology(pos,f)
    delta=float(np.max(abs(np.stack((pos.min(0)-lo,pos.max(0)-hi)))))
    require(delta<=4*voxel,'Fusion changed exterior bounds by more than four voxels')
    mesh=Mesh(pos,normals/lengths[:,None],np.zeros((len(pos),2)),f).validate()
    if tile is not None:
        mesh=_charts(mesh,np.ones(len(f),bool),{'mode':'box','tile_m':tile},None).validate()
    return mesh,{**topo,'triangles':len(f),'source_triangles':len(faces),'voxel_m':voxel,
                 'dense_grid_estimate':int(np.prod(grid)),'max_bounds_delta_m':delta}


def _fused_levels(levels, specs, logical, triangle_limit, vertex_limit):
    require(isinstance(specs,list) and len(specs)<=8,'fusion accepts at most eight groups')
    output=[list(level) for level in levels]
    groups={}
    claimed=set()
    for spec in specs:
        fields(spec,('name','parts','voxel_m','smooth_steps','material','tile_m'),
               ('name','parts','voxel_m','material'))
        name=ident(spec['name'])
        members=spec['parts']
        require(name not in logical and name not in groups,'Fusion name conflicts with another part or group')
        require(isinstance(members,list) and 2<=len(members)<=128 and all(isinstance(k,str) for k in members)
                and len(set(members))==len(members),'Fusion needs 2..128 unique expanded sweep names')
        require(not claimed.intersection(members) and all(k in logical and logical[k]['kind']=='sweep' for k in members),
                'Each fusion member must be an unclaimed sweep; ribbons must remain separate')
        voxel=number(spec['voxel_m'],'voxel_m',.0005,10)
        iterations=integer(spec.get('smooth_steps',2),'smooth_steps',0,8)
        tile=number(spec['tile_m'],'tile_m',.001,1000) if 'tile_m' in spec else None
        require(not isinstance(spec['material'],str) or spec['material'] in DEFAULTS or tile is not None,
                'Fused material dependencies need tile_m for new metric UV charts')
        records=[]
        for i,level in enumerate(output):
            meshes=[m for k,m,_,_ in level if k in members]
            step=voxel*2**i
            require(all(logical[k]['minimum_radius_m']>=2*step for k in members),
                    'Fusion under-resolved: each sweep radius must span at least two voxels at all LODs')
            mesh,report=_remesh(meshes,step,iterations,tile)
            records.append(report)
            output[i]=[x for x in level if x[0] not in members]+[(name,mesh,spec['material'],[0,0,0])]
            require(sum(len(m.triangles) for group in output for _,m,_,_ in group)<=triangle_limit
                    and sum(len(m.positions) for group in output for _,m,_,_ in group)<=vertex_limit,
                    'Fused output exceeds configured geometry budget')
        claimed.update(members)
        groups[name]={'members':members,'levels':records,'tile_m':tile,'smooth_steps':iterations,
                      'old_uv_retained':False,'old_material_slots_retained':False,
                      'uv':'new box projection' if tile is not None else 'unmapped'}
    return output,groups
