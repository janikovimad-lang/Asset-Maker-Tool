"""Manifest-level organic authoring. Independent materials, nested branches and shared LOD design."""
import numpy as np
from .common import Recipe, fields, require, number, integer, vec, ident
from .organic_geometry import Curve, Profile, sweep, ribbon, stable_rng, attach_frame
from .model_output import publish_parts
from .glb import read
from .organic_fusion import _fused_levels, _topology
from .preflight_checks import _organic_resolutions, _organic_cost, _organic_limits


def organic(ctx,p):
    fields(p,('parts','seed','lod_count','origin','fusion','budget','instance_repeats','anchors'),('parts',))
    seed=integer(p.get('seed',0),'seed',0,2**32-1);lod=integer(p.get('lod_count',0),'lod_count',0,2)
    specs=p['parts'];require(isinstance(specs,list) and 1<=len(specs)<=128,'1..128 part definitions required')
    part_limit,triangle_limit,vertex_limit=_organic_limits(p)
    sharing=p.get('instance_repeats',False)
    require(type(sharing) is bool,'instance_repeats must be boolean')
    fusion_args=p.get('fusion',[])
    require(isinstance(fusion_args,list),'fusion must be an array')
    fused_names={k for group in fusion_args if isinstance(group,dict) and isinstance(group.get('parts'),list)
                 for k in group['parts'] if isinstance(k,str)}
    instances={}
    vertex_cost=0
    prepared={};definition_names=set();levels=[[] for _ in range(lod+1)];records={};double=[];budget=0
    for spec in specs:
        fields(spec,('name','kind','path','profile','frame_reference','steps','sides','across','ridges','camber','edge_wave','material','materials','attach','repeat'),('name','kind','path','profile'))
        name=ident(spec['name']);require(name not in definition_names,'Duplicate organic definition name');definition_names.add(name);kind=spec['kind'];require(kind in ('sweep','ribbon'),'Unknown organic surface kind')
        require(not ('material' in spec and 'materials' in spec),'Choose material or materials')
        mats=spec.get('materials',[spec.get('material',{'name':'organic','color':[.22,.35,.13,1],'roughness':.8})]);require(isinstance(mats,list) and 1<=len(mats)<=16,'1..16 materials required')
        path=spec['path'];require(isinstance(path,list) and 2<=len(path)<=64,'Path needs 2..64 points');path=np.asarray([vec(x,3,'path',-1000,1000) for x in path]);ref=np.asarray(vec(spec.get('frame_reference',[1,0,0]),3,'frame_reference'))
        profile=Profile(spec['profile'],2 if kind=='sweep' else 1,'profile')
        steps=integer(spec.get('steps',32),'steps',8,256)
        ridges=None;camber=0;edge=(0,1)
        if kind=='sweep':
            require(not set(spec)&{'across','camber','edge_wave'},'Ribbon parameters on sweep')
            width=integer(spec.get('sides',24),'sides',8,256)
            if 'ridges' in spec:
                r=spec['ridges'];fields(r,('count','depth','twist_turns','end_fade'),('count','depth'));ridges=(integer(r['count'],'ridge count',1,32),number(r['depth'],'ridge depth',0,.35),number(r.get('twist_turns',0),'twist',-2,2),number(r.get('end_fade',.15),'end fade',0,.5));require(width>=ridges[0]*8 and steps>=max(8,int(abs(ridges[2])*ridges[0]*8)), 'Ridges under-resolved')
        else:
            require(not set(spec)&{'sides','ridges'},'Sweep parameters on ribbon');width=integer(spec.get('across',4),'across',2,32);camber=number(spec.get('camber',.15),'camber',-1,1)
            if 'edge_wave' in spec:
                e=spec['edge_wave'];fields(e,('amplitude','cycles'),('amplitude','cycles'));edge=(number(e['amplitude'],'amplitude',0,.4),integer(e['cycles'],'cycles',1,32));require(steps>=edge[1]*8,'Edge wave under-resolved')
        attach=spec.get('attach');repeat=spec.get('repeat');count=1
        if repeat is not None:
            require(attach is not None,'Repeat requires attachment');fields(repeat,('count','range','angle_step','angle_jitter','scale_jitter'),('count','range'));count=integer(repeat['count'],'count',2,min(512,max(128,part_limit)));start,end=vec(repeat['range'],2,'range',0,1);require(start<end,'Repeat range must increase');angle_step=number(repeat.get('angle_step',137.508),'angle_step',-360,360);aj=number(repeat.get('angle_jitter',0),'angle_jitter',0,90);sj=number(repeat.get('scale_jitter',0),'scale_jitter',0,.5)
        if attach is not None:
            fields(attach,('parent','t','angle','surface_fraction'),('parent',));parent=ident(attach['parent']);require(parent in prepared and prepared[parent] is not None,'Parent must be earlier named sweep instance');require(np.linalg.norm(path[0])<1e-9,'Attached path must start at local origin');frac=number(attach.get('surface_fraction',.8),'surface_fraction',0,1);angle=number(attach.get('angle',0),'angle',-360,360)
            if repeat is None:t0=number(attach.get('t',.5),'t',0,1)
            else:require('t' not in attach,'Use repeat range instead of attach.t')
        require(len(records)+count<=part_limit,'Organic expanded part budget exceeded')
        resolutions=list(_organic_resolutions(kind,steps,width,lod,ridges,edge))
        triangle_cost,part_vertices=_organic_cost(kind,resolutions,count)
        budget+=triangle_cost
        vertex_cost+=part_vertices
        require(budget<=triangle_limit and vertex_cost<=vertex_limit,'Organic input exceeds configured triangle or vertex budget')
        cached=None
        for j in range(count):
            key=name if repeat is None else f'{name}_{j:03d}';ident(key);require(key not in records,'Duplicate organic part name');rng=stable_rng(seed,key);scale=1.;offset=np.zeros(3);rot=np.eye(3);link=None
            if attach is not None:
                t=t0 if repeat is None else start+(end-start)*j/(count-1);ang=angle if repeat is None else angle+j*angle_step+rng.uniform(-aj,aj);scale=1 if repeat is None else 1+rng.uniform(-sj,sj);offset,rot=attach_frame(prepared[parent],t,ang,frac);link={'parent':parent,'t':t,'angle_deg':ang,'surface_fraction':frac,'anchor_authored_m':offset.tolist()}
            curve=Curve(path*scale@rot.T+offset,ref@rot.T);pr=Profile((np.column_stack([profile.keys,profile(profile.keys)*scale])).tolist(),2 if kind=='sweep' else 1,'scaled profile');prepared[key]=(curve,pr,ridges) if kind=='sweep' else None
            mi=int(rng.integers(len(mats))) if len(mats)>1 else 0;mat=mats[mi];records[key]={'kind':kind,'attachment':link,'scale':scale,'material_variant':mi,'path_length_m':curve.length,'start_authored_m':curve.spline(0).tolist(),'resolutions':[list(x) for x in resolutions]}
            if kind=='sweep' and p.get('fusion'):
                records[key]['minimum_radius_m']=float(pr(pr.keys).min())
            if kind=='ribbon':double.append(key)
            if sharing and repeat is not None and key not in fused_names:
                if cached is None:
                    local=Curve(path,ref)
                    cached=[sweep(local,profile,st,wi,ridges) if kind=='sweep' else
                            ribbon(local,profile,st,wi,camber,edge) for st,wi in resolutions]
                instances[key]={'rotation':rot,'scale':scale}
                records[key]['instanced_definition']=name
                for i,mesh in enumerate(cached):
                    levels[i].append((key,mesh,mat,offset.tolist()))
            else:
                for i,(st,wi) in enumerate(resolutions):
                    mesh=sweep(curve,pr,st,wi,ridges) if kind=='sweep' else ribbon(curve,pr,st,wi,camber,edge)
                    levels[i].append((key,mesh,mat,[0,0,0]))
    levels,groups=_fused_levels(levels,fusion_args,records,triangle_limit,vertex_limit)
    output_triangles=sum(len(m.triangles) for level in levels for _,m,_,_ in level)
    output_vertices=sum(len(m.positions) for level in levels for _,m,_,_ in level)
    require(output_triangles<=triangle_limit and output_vertices<=vertex_limit,
            'Organic output exceeds configured triangle or vertex budget')
    # Same world origin for all LODs, retained in the authoring record.
    def world_points(name,m,t):
        data=instances.get(name)
        return m.positions@data['rotation'].T*data['scale']+t if data else m.positions
    origin=p.get('origin','ground');points=np.concatenate([world_points(k,m,t) for k,m,_,t in levels[0]]);lo=points.min(0);hi=points.max(0);shift=np.zeros(3) if origin=='authored' else -(lo+hi)/2
    if origin=='ground':shift[1]=-lo[1]
    from .organic_anchors import _anchors
    mounting = {'surface_anchors': _anchors(p['anchors'], levels[0], records, instances, shift)} if 'anchors' in p else {}
    return publish_parts(ctx,p,levels,extra={**mounting,'organic_authoring':{'seed':seed,'parts':records,'triangle_budget':budget,'output_triangles':output_triangles,'input_vertices':vertex_cost,'output_vertices':output_vertices,'instanced_parts':len(instances),'limits':{'parts':part_limit,'triangles':triangle_limit,'vertices':vertex_limit},**({'fusion':groups} if groups else {}),'origin_shift_m':shift.tolist(),'attachment_mode':'parent curve frames with explicit voxel fusion groups' if groups else 'parent curve frame; overlapping components, not welded','limitations':['Static geometry. Members outside fusion groups remain independent surfaces. Fusion regenerates topology and can alter fine silhouette detail. Ribbons have zero thickness. Arc length and frames are sampled approximations.']}},double_sided_parts=double,tangent_parts=groups,instances=instances)


def dependency_issues(params,declared):
    """Check explicit material dependencies without opening input files."""
    from .models import DEFAULTS
    parts=params.get('parts')
    if not isinstance(parts,list):return ['Organic parts must be a list']
    issues=[]
    for part in parts:
        if not isinstance(part,dict):issues.append('Organic part must be an object');continue
        mats=part.get('materials',[part.get('material')])
        if not isinstance(mats,list):issues.append('Organic materials must be a list');continue
        for m in mats:
            if isinstance(m,str) and m not in DEFAULTS and m not in declared:issues.append(f'Material {m} must name a declared dependency or preset')
    return issues


def audit_organic(base,meta):
    from .character_assets import accessor
    author=meta['organic_authoring'];expected=author['parts'];shift=np.asarray(author['origin_shift_m']);results=[];reference={}
    fusion=author.get('fusion',{})
    claimed={k for group in fusion.values() for k in group['members']}
    expected={k:v for k,v in expected.items() if k not in claimed}
    for lod in meta['lods']:
        doc,blob=read(base/lod['file']);nodes={n['name']:n for n in doc['nodes'] if 'mesh' in n};require(set(nodes)==set(expected)|set(fusion),'Organic part set mismatch')
        closed=0
        from .animation_review import world
        matrices=world(doc)
        node_ids={n['name']:i for i,n in enumerate(doc['nodes']) if 'mesh' in n}
        for name,part in expected.items():
            node=nodes[name];prims=doc['meshes'][node['mesh']]['primitives'];require(len(prims)==1,'Organic primitive layout mismatch');prim=prims[0];st,wi=part['resolutions'][lod['level']];tri=2*st*wi+(2*wi if part['kind']=='sweep' else 0)
            ids=accessor(doc,blob,prim['indices']).reshape(-1,3);require(len(ids)==tri,'Organic part triangle count mismatch: '+name)
            positions=accessor(doc,blob,prim['attributes']['POSITION']);mat=doc['materials'][prim['material']]
            if lod['level']==0:reference[name]=mat
            else:require(reference[name]==mat,'Organic material changed between LODs: '+name)
            if part['kind']=='ribbon':
                require(mat.get('doubleSided') is True,'Ribbon must be double-sided');anchor=(positions[0]+positions[wi])*.5
            else:
                # UV/cap splits are intentional. Weld exact exported positions for topology QA.
                _,remap=np.unique(positions,axis=0,return_inverse=True);f=remap[ids];edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);_,counts=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
                require(np.all(counts==2),'Sweep is not a closed edge-manifold after welding: '+name);closed+=1
                anchor=positions[(st+1)*(wi+1)]
            if 'instanced_definition' in part:
                matrix=matrices[node_ids[name]]
                anchor=matrix[:3,:3]@anchor+matrix[:3,3]-shift
            else:
                require(np.allclose(node.get('translation',[0,0,0]),shift,atol=2e-6,rtol=0),'Organic LOD origin mismatch')
            require(np.allclose(anchor,part['start_authored_m'],atol=2e-6,rtol=2e-6),'Organic start anchor mismatch: '+name)
            if part['attachment'] is not None:require(np.allclose(anchor,part['attachment']['anchor_authored_m'],atol=2e-6,rtol=2e-6),'Organic branch anchor mismatch: '+name)
        for name,group in fusion.items():
            node=nodes[name]
            prim=doc['meshes'][node['mesh']]['primitives'][0]
            ids=accessor(doc,blob,prim['indices']).reshape(-1,3)
            positions=accessor(doc,blob,prim['attributes']['POSITION'])
            current=_topology(positions,ids)
            expected_report=group['levels'][lod['level']]
            require(len(ids)==expected_report['triangles'] and current['euler_characteristic']==expected_report['euler_characteristic'],
                    'Exported fusion topology differs: '+name)
            require(np.allclose(node.get('translation',[0,0,0]),shift,atol=2e-6,rtol=0),'Fused LOD origin mismatch')
        results.append({'level':lod['level'],'parts':len(nodes),'closed_sweeps':closed,'fused_groups':len(fusion),'triangles':lod['triangles']})
    return {'levels':results,'junctions':'selected groups closed and connected' if fusion else 'not welded; intersections not certified'}


RECIPES=[Recipe('model.organic','Compose curved sweeps, integral ridges, thin ribbons and deterministic branches with static LOD.',{'parts':'Ordered organic surface definitions; see nested contracts','seed':'uint32','lod_count':'0..2','origin':'ground/center/authored','fusion':'optional bounded Blender voxel groups','budget':'expanded part, vertex and triangle limits','instance_repeats':'share local geometry across repeated components','anchors':'Named sweep surface UV mounting points'},organic)]
