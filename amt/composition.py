"""Declarative static component authoring. Engine-neutral, no runtime constraints."""
from dataclasses import dataclass
from copy import deepcopy
import numpy as np
from scipy.spatial.transform import Rotation
from .common import Recipe, fields, require, vec, number, integer, ident
from .geometry import rotation_xyz
from .models import material
from .glb import Writer, inspect
from .composition_geometry import primitive, write_surfaces, StaticAsset
from .loft_geometry import _guide
from .surface_layout import _select_regions
from .surface_binding import _binding, _write_layout, _records, _finish_checks, _reference_checks
from .assembly_clearance import _clearance
from .assembly_surface import _frame, _unit, _surface_grid, _budgeted, _glb_triangles, _project, _probe

MAX_PARTS=512
MAX_TRIANGLES=1_000_000


def pose(position=(0,0,0), rotation=(0,0,0)):
    m=np.eye(4);m[:3,:3]=rotation_xyz(list(rotation));m[:3,3]=vec(list(position),3,'position',-10000,10000);return m


def _authored_frame(spec):
    fields(spec, ('position','rotation','up','forward'), ('position',))
    if 'up' in spec or 'forward' in spec:
        require('up' in spec and 'forward' in spec and 'rotation' not in spec,
                'Use rotation or both up and forward to orient a frame')
        position=vec(spec['position'],3,'frame position',-10000,10000)
        return _frame(position,_unit(spec['up'],'up'),_unit(spec['forward'],'forward'))
    return pose(spec['position'],spec.get('rotation',[0,0,0]))


def sockets(data):
    require(isinstance(data,dict) and len(data)<=128,'Sockets must be an object (max 128)')
    out={}
    for k,v in data.items():
        ident(k);out[k]=_authored_frame(v)
    return out


def point_bounds(points, matrix):
    p=points@matrix[:3,:3].T+matrix[:3,3];return np.stack([p.min(0),p.max(0)])


def expand_parts(parts):
    """Explicit repeats in parent frame; only a single part, never its subtree."""
    require(isinstance(parts,list) and 1<=len(parts)<=MAX_PARTS,'1..512 parts required')
    out={}
    def insert(n,p,m):
        ident(n);require(n.casefold() not in {x.casefold() for x in out},'Duplicate part name');require(len(out)<MAX_PARTS,'Expanded part limit exceeded');out[n]=(p,m)
    for raw in parts:
        fields(raw,('name','definition','parent','position','rotation','attach','material','slots','sockets','repeat','uv'),('name',))
        p=deepcopy(raw);n=ident(p.pop('name'));m=pose(p.pop('position',[0,0,0]),p.pop('rotation',[0,0,0]));repeat=p.pop('repeat',None)
        require(not ('parent' in p and 'attach' in p),'Choose parent or attach, not both')
        if repeat is None:
            insert(n,p,m)
            continue
        require(isinstance(repeat,dict),'repeat must be an object')
        finishes=repeat.pop('finishes',None)
        if finishes is not None:
            require(isinstance(finishes,list) and 1<=len(finishes)<=128,'Repeat needs 1..128 finishes')
            for finish in finishes:
                fields(finish,('material','slots'))
                require('slots' not in finish or isinstance(finish['slots'],dict),'Finish slots must be an object')
            require(isinstance(p.get('slots',{}),dict),'Part slots must be an object')
        def variant(entry,i):
            if finishes is None:
                return entry
            finish=finishes[i%len(finishes)]
            return {**entry,**finish,'slots':{**entry.get('slots',{}),**finish.get('slots',{})}}
        mode=repeat.get('mode')
        if mode=='surface':
            attach=p.get('attach')
            require('definition' in p and isinstance(attach,dict) and isinstance(attach.get('surface'),dict),
                    'Surface repeat requires a geometry part and attach.surface')
            projection=attach['surface']
            require(('points' in repeat)!=('origin' in projection),
                    'Give explicit repeat points or a grid with attach.surface.origin')
            for i,origin in enumerate(_surface_grid(repeat,projection.get('origin'))):
                placement=deepcopy(p)
                placement['attach']['surface']['origin']=origin
                insert(n if i==0 else f'{n}_{i}',variant(placement,i),m)
            continue
        require('attach' not in p and 'definition' in p,'This repeat mode requires a geometry part without attach')
        if mode=='linear':
            fields(repeat,('mode','count','step'),('mode','count','step'));step=np.array(vec(repeat['step'],3,'step',-10000,10000));require(np.linalg.norm(step)>0,'Zero repeat step')
            def delta(i):q=np.eye(4);q[:3,3]=step*i;return q
        elif mode=='radial':
            fields(repeat,('mode','count','center','axis','step_degrees'),('mode','count','center','axis'));center=np.array(vec(repeat['center'],3,'center'));axis=np.array(vec(repeat['axis'],3,'axis'));require(np.linalg.norm(axis)>1e-8,'Zero repeat axis');axis/=np.linalg.norm(axis)
            count=integer(repeat['count'],'count',2,128);angle=number(repeat.get('step_degrees',360/count),'step_degrees',-360,360);require(abs(angle)>1e-6 and abs(angle)*(count-1)<360-1e-7,'Radial pattern must not duplicate a full turn')
            def delta(i):
                q=np.eye(4);q[:3,:3]=Rotation.from_rotvec(axis*np.deg2rad(i*angle)).as_matrix();q[:3,3]=center-q[:3,:3]@center;return q
        elif mode=='path':
            fields(repeat, ('mode','count','points','reference','orient'), ('mode','count','points'))
            count=integer(repeat['count'],'count',2,128)
            orient=repeat.get('orient',True)
            require(type(orient) is bool,'Path repeat orient must be boolean')
            guide=_guide({k:repeat[k] for k in ('points','reference') if k in repeat})
            position, tangent, axis_x, neg_z=guide.frame(guide.sample(count-1))
            frames=np.stack([axis_x,tangent,-neg_z],axis=2)
            def delta(i):
                matrix=np.eye(4)
                matrix[:3,3]=position[i]
                if orient:
                    matrix[:3,:3]=frames[i]
                return matrix
        else:raise ValueError('Unknown repeat mode')
        count=integer(repeat['count'],'count',2,128)
        insert(n,variant(p,0),delta(0)@m if mode=='path' else m)
        for i in range(1,count):insert(f'{n}_{i}',variant(p,i),delta(i)@m)
    return out


def _mount(target, source, offset, align):
    if align=='frame':
        return target @ offset @ np.linalg.inv(source)
    result=offset.copy()
    result[:3,3]=(target @ offset)[:3,3]-result[:3,:3] @ source[:3,3]
    return result


def _attachment(spec, name, anchors, offset, query):
    fields(spec, ('part','socket','frame','surface','own_socket','own_frame','align'), ('part',))
    parent=ident(spec['part'])
    require(parent in anchors,'Unknown attachment target: '+parent)
    target_keys={'socket','frame','surface'} & spec.keys()
    require(len(target_keys)==1,'Choose one target socket, frame or surface')
    require(not {'own_socket','own_frame'} <= spec.keys(),'Choose one own mounting frame')
    align=spec.get('align','frame')
    require(align in ('frame','keep'),'Attachment align must be frame or keep')
    source=np.eye(4)
    if 'own_socket' in spec:
        key=ident(spec['own_socket'])
        require(key in anchors[name],'Unknown own attachment socket')
        source=anchors[name][key]
    elif 'own_frame' in spec:
        source=_authored_frame(spec['own_frame'])

    hit=None
    if 'socket' in spec:
        key=ident(spec['socket'])
        require(key in anchors[parent],'Unknown target attachment socket')
        target=anchors[parent][key]
    elif 'frame' in spec:
        target=_authored_frame(spec['frame'])
    else:
        require(query is not None,'Surface attachment requires target geometry')
        target,hit,travel=_project(query(parent),spec['surface'])

    record={'spec':deepcopy(spec),'authored_offset':offset.tolist(),'target_frame_local':target.tolist()}
    if hit is not None:
        record.update(hit_local=hit.tolist(),ray_travel_m=travel)
    return parent,_mount(target,source,offset,align),record


def local_transforms(parts, anchors, *, query=None, placements=None):
    """Compute parent-local rigid transforms from sockets, frames or projected surfaces."""
    parents={};local={};world={};active=set()
    def visit(name):
        if name in world:return world[name]
        require(name in parts,'Unknown parent or attachment target: '+str(name));require(name not in active,'Component hierarchy cycle');active.add(name)
        p,m=parts[name];parent=p.get('parent')
        if parent is not None:parent=ident(parent)
        if 'attach' in p:
            spec=p['attach']
            parent,m,record=_attachment(spec,name,anchors,m,query)
            if placements is not None and (set(spec)!={'part','socket','own_socket'}):
                placements[name]=record
        parents[name]=parent;local[name]=m;world[name]=m if parent is None else visit(parent)@m
        active.remove(name);return world[name]
    for name in parts:visit(name)
    return parents,local,world


def spatial_checks(specs,bounds,frames,*,world=None,query=None,triangles=None):
    require(isinstance(specs,list) and len(specs)<=256,'Checks must be a list (max 256)');results=[]
    clearance_cache={}
    for i,c in enumerate(specs):
        require(isinstance(c,dict),'Check must be object');kind=c.get('kind')
        if kind=='socket_distance':
            fields(c,('kind','a','b','maximum'),('kind','a','b','maximum'))
            def lookup(ref):
                require(isinstance(ref,list) and len(ref)==2 and ref[0] in frames and ref[1] in frames[ref[0]],'Unknown socket in check');return frames[ref[0]][ref[1]][:3,3]
            value=float(np.linalg.norm(lookup(c['a'])-lookup(c['b'])));limit=number(c['maximum'],'maximum',0);passed=value<=limit+1e-9;unit='m'
        elif kind in ('aabb_clearance','aabb_overlap'):
            limit_key='minimum' if kind=='aabb_clearance' else 'maximum';fields(c,('kind','a','b',limit_key),('kind','a','b',limit_key));a,b=c['a'],c['b'];require(a!=b and a in bounds and b in bounds,'Unknown or identical geometry parts in AABB check')
            aa,bb=bounds[a],bounds[b];lo=np.maximum(aa[0],bb[0]);hi=np.minimum(aa[1],bb[1]);limit=number(c[limit_key],limit_key,0)
            if kind=='aabb_clearance':value=float(np.linalg.norm(np.maximum(lo-hi,0)));passed=value+1e-9>=limit;unit='m'
            else:value=float(np.prod(np.maximum(hi-lo,0)));passed=value<=limit+1e-12;unit='m3'
        elif kind=='mesh_clearance':
            require(world is not None and triangles is not None,'Mesh clearance requires actual geometry')
            value,passed=_clearance(c,triangles,world,clearance_cache)
            limit=c['range_m'];unit='m'
        elif kind in ('surface_gap','surface_distance'):
            require(world is not None and query is not None,'Surface probe requires target geometry')
            value,passed=_probe(c,frames,world,query)
            limit=c['range_m'];unit='m'
        else:raise ValueError('Unknown spatial check: '+str(kind))
        require(passed,f'Spatial check {i} ({kind}) failed: {value:.9g} vs {limit}')
        results.append({'index':i,**c,'value':value,'unit':unit,'passed':True})
    return results


def compose(ctx,p):
    fields(p,('definitions','parts','materials','origin','checks'),('definitions','parts'))
    definitions=p['definitions'];require(isinstance(definitions,dict) and 1<=len(definitions)<=128,'1..128 definitions required')
    aliases=p.get('materials',{});require(isinstance(aliases,dict) and len(aliases)<=128,'Materials must be an object (max 128)')
    for key in aliases:ident(key)
    def resolve(value):return material(ctx,aliases.get(value,value) if isinstance(value,str) else value)
    parts=expand_parts(p['parts']);used={q['definition'] for q,_ in parts.values() if 'definition' in q};require(used and used<=definitions.keys(),'Unknown or missing geometry definition')
    shapes={};assets={};anchors={};definition_anchors={};writer=Writer();definition_meta={}
    raw_checks=p.get('checks',[])
    require(isinstance(raw_checks,list) and len(raw_checks)<=256 and all(isinstance(c,dict) for c in raw_checks),
            'Checks must contain at most 256 objects')
    finish_kinds={'material_distinct','material_matches'}
    finish_checks=_reference_checks(ctx,[c for c in raw_checks if c.get('kind') in finish_kinds])
    touched={x[0] for c in finish_checks for x in (
             [c.get('a'),c.get('b')] if c['kind']=='material_distinct' else [c.get('a')])
             if isinstance(x,list) and len(x)==2 and isinstance(x[0],str)}
    for key,d in definitions.items():
        ident(key);fields(d,('geometry','material','slots','sockets','regions','uv'),('geometry',));require(isinstance(d['geometry'],dict),'Geometry must be object')
        if key not in used:continue
        spec=d['geometry'];definition_anchors[key]=sockets(d.get('sockets',{}))
        if spec.get('shape')=='asset':
            fields(spec,('shape','asset'),('shape','asset'));dep=ident(spec['asset']);meta=ctx.dependency(dep)['metadata'];require(meta.get('type')=='model','Model dependency required');require(not d.keys() & {'material','slots','regions','uv'},'Imported asset surfaces and UVs are preserved; override unsupported')
            if dep not in assets:assets[dep]=StaticAsset(ctx.output.parent/dep/meta['file'])
            shapes[key]=assets[dep];definition_meta[key]={'shape':'asset','asset':dep,'scene_triangles':assets[dep].metrics['scene_triangles']}
        else:
            shape=shapes[key]=primitive(spec)
            shape.slots,records=_select_regions(ctx,shape.mesh,shape.slots,d.get('regions',[]))
            authored=definition_anchors[key]
            require(not ({n.casefold() for n in authored} & {n.casefold() for n in shape.sockets}),
                    f'Definition {key}: duplicate explicit and generated loft sockets')
            authored.update(sockets(shape.sockets))
            require(len(authored)<=128, f'Definition {key}: maximum 128 sockets')
            definition_meta[key]={'shape':spec['shape'],'triangles':len(shape.mesh.triangles),'slots':sorted(set(shape.slots)),**({'regions':records} if records else {})}
    total=0;point_count=0;node_count=len(parts)
    for name,(part,_) in parts.items():
        key=part.get('definition');anchors[name]=dict(definition_anchors.get(key,{}));anchors[name].update(sockets(part.get('sockets',{})))
        if not key:require(not {'material','slots','uv'} & part.keys(),'Group node cannot have materials or UV charts');continue
        shape=shapes[key]
        if isinstance(shape,StaticAsset):
            require(not {'material','slots','uv'} & part.keys(),'Imported asset surfaces and UVs are preserved; override unsupported');total+=shape.metrics['scene_triangles'];point_count+=len(shape.points);node_count+=len(shape.world)
        else:total+=len(shape.mesh.triangles);point_count+=len(shape.mesh.positions)
    node_count+=sum(len(a) for a in anchors.values())
    require(total<=MAX_TRIANGLES and point_count<=3_000_000 and node_count<=4096,'Composition geometry/node budget exceeded')
    def triangles(name):
        definition=parts[name][0].get('definition')
        require(definition is not None,'Surface target must have its own geometry: '+name)
        shape=shapes[definition]
        if isinstance(shape,StaticAsset):
            nodes=[i for i in shape.world if 'mesh' in shape.doc['nodes'][i]]
            return _glb_triangles(shape.doc,shape.blob,shape.world,nodes)
        return shape.mesh.positions[shape.mesh.triangles]

    placements={}
    query=_budgeted(triangles)
    parents,local,world=local_transforms(parts,anchors,query=query,placements=placements);bounds={};frames={}
    for name,(part,_) in parts.items():
        frames[name]={k:world[name]@v for k,v in anchors[name].items()}
        if 'definition' in part:
            shape=shapes[part['definition']];bounds[name]=point_bounds(shape.points if isinstance(shape,StaticAsset) else shape.mesh.positions,world[name])
    check_results=spatial_checks([c for c in raw_checks if c.get('kind') not in finish_kinds],bounds,frames,world=world,query=query,triangles=triangles)
    lo=np.min([b[0] for b in bounds.values()],axis=0);hi=np.max([b[1] for b in bounds.values()],axis=0)
    origin=p.get('origin','ground');require(origin in ('authored','center','ground'),'Invalid origin');shift=np.zeros(3) if origin=='authored' else -(lo+hi)/2
    if origin=='ground':shift[1]=-lo[1]
    nodes={};meta_parts={};imported={}
    for name,(part,_) in parts.items():
        m=local[name];t=m[:3,3]+(shift if parents[name] is None else 0);node={'name':name,'translation':t.tolist(),'rotation':Rotation.from_matrix(m[:3,:3]).as_quat().tolist()};nodes[name]=len(writer.doc['nodes']);writer.doc['nodes'].append(node)
        meta_parts[name]={'definition':part.get('definition'),'parent':parents[name],'node':nodes[name],'local_translation':t.tolist(),'world_translation':(world[name][:3,3]+shift).tolist(),'world_rotation_xyzw':Rotation.from_matrix(world[name][:3,:3]).as_quat().tolist()}
        if name in bounds:meta_parts[name]['bounds']={'min':(bounds[name][0]+shift).tolist(),'max':(bounds[name][1]+shift).tolist()}
        if 'definition' not in part:continue
        key=part['definition'];shape=shapes[key];d=definitions[key]
        if isinstance(shape,StaticAsset):
            dep=d['geometry']['asset']
            if dep not in imported:imported[dep]=shape.register(writer)
            node['children']=shape.instantiate(writer,imported[dep],name)
            meta_parts[name]['source_asset']=dep
            meta_parts[name]['geometry_nodes']=[i for i in range(len(writer.doc['nodes'])-len(shape.world),len(writer.doc['nodes'])) if 'mesh' in writer.doc['nodes'][i]]
        else:
            overrides={}
            for item in (d.get('slots',{}),part.get('slots',{})):
                require(isinstance(item,dict) and set(item)<=set(shape.slots),'Unknown material slot');overrides.update(item)
            base=part.get('material',d.get('material','steel'))
            values={s:overrides.get(s,base) for s in sorted(set(shape.slots))}
            resolved=[aliases.get(v,v) if isinstance(v,str) else v for v in values.values()]
            authored = name in touched or 'regions' in d or 'uv' in d or 'uv' in part or any(
                isinstance(v,dict) and {'source','emissive_factor','double_sided'} & v.keys() for v in resolved)
            if authored:
                charts={}
                for item in (d.get('uv',{}),part.get('uv',{})):
                    require(isinstance(item,dict) and set(item)<=set(values)|{'*'},'Unknown UV chart slot')
                    charts.update(item)
                bindings={slot:_binding(ctx,v,aliases) for slot,v in values.items()}
                node['mesh'],layout=_write_layout(writer,key,shape.mesh,shape.slots,bindings,charts)
                mapping={slot:info['material'] for slot,info in layout.items()}
                meta_parts[name]['material_surfaces']=layout
            else:
                mats={slot:resolve(v) for slot,v in values.items()}
                node['mesh'],mapping=write_surfaces(writer,key,shape,mats)
            meta_parts[name]['material_slots']=mapping
            meta_parts[name]['geometry_nodes']=[nodes[name]]
    for name,parent in parents.items():
        i=nodes[name]
        if parent is None:writer.doc['scenes'][0]['nodes'].append(i)
        else:writer.doc['nodes'][nodes[parent]].setdefault('children',[]).append(i)
    # Marker nodes export the exact socket frame as well as readable metadata.
    marker_nodes={}
    for name,local_anchors in anchors.items():
        marker_nodes[name]={}
        for k,frame in local_anchors.items():
            index=len(writer.doc['nodes']);marker_nodes[name][k]=index
            writer.doc['nodes'].append({'name':f'{name}::socket::{k}','translation':frame[:3,3].tolist(),'rotation':Rotation.from_matrix(frame[:3,:3]).as_quat().tolist(),'extras':{'amt_socket':k,'amt_part':name}})
            writer.doc['nodes'][nodes[name]].setdefault('children',[]).append(index)
    _finish_checks(finish_checks,{k:v['material_surfaces'] for k,v in meta_parts.items()
                                  if 'material_surfaces' in v})
    writer.write(ctx.output/'model.glb');m=inspect(ctx.output/'model.glb');require(m['scene_triangles']==total,'Composed triangle accounting mismatch');require(np.allclose(m['bounds']['min'],lo+shift,rtol=2e-6,atol=2e-6) and np.allclose(m['bounds']['max'],hi+shift,rtol=2e-6,atol=2e-6),'Composed bounds mismatch')
    socket_frames={name:{k:{'position':(v[:3,3]+shift).tolist(),'rotation_xyzw':Rotation.from_matrix(v[:3,:3]).as_quat().tolist(),'node':marker_nodes[name][k]} for k,v in anchors_world.items()} for name,anchors_world in frames.items() if anchors_world}
    return {'type':'model','file':'model.glb','units':'m','up':'+Y','front':'+Z','origin':origin,'bounds':m['bounds'],'metrics':m,'rest_pose_only':True,'composition':{'definitions':definition_meta,'parts':meta_parts,'socket_frames':socket_frames,'checks':check_results,**({'material_checks':finish_checks} if finish_checks else {}),**({'placements':placements} if placements else {}),'instanced_scene_triangles':total,'unique_meshes':len(writer.doc['meshes']),'limitations':['Static authored geometry. AABB checks are bounding-box estimates, not exact intersection or collision tests. Attachments are baked rigid frames, not physics joints. Imported core GLB materials and UVs preserved, not re-authored.']}}


def audit_composition(path,meta):
    """Re-read exported hierarchy, surface bindings, bounds and socket transforms."""
    from .glb import read
    from .character_assets import accessor
    from .animation_review import world as node_world
    d,b=read(path);nodes=d['nodes'];w=node_world(d);parts=meta['parts'];parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])};bounds={};frames={}
    images={}
    for name,p in parts.items():
        i=p['node'];require(i in w and nodes[i]['name']==name,'Component node mismatch: '+name)
        expected=parts[p['parent']]['node'] if p['parent'] is not None else None
        require(parents.get(i)==expected,'Component parent mismatch: '+name)
        require(np.allclose(w[i][:3,3],p['world_translation'],atol=2e-6,rtol=0),'Component translation mismatch: '+name)
        require(np.allclose(w[i][:3,:3],Rotation.from_quat(p['world_rotation_xyzw']).as_matrix(),atol=2e-6,rtol=0),'Component orientation mismatch: '+name)
        pts=[]
        for j in p.get('geometry_nodes',[]):
            require(j in w and 'mesh' in nodes[j],'Missing component geometry node')
            for prim in d['meshes'][nodes[j]['mesh']]['primitives']:
                x=accessor(d,b,prim['attributes']['POSITION']).astype(float);pts.append(x@w[j][:3,:3].T+w[j][:3,3])
        if pts:
            x=np.concatenate(pts);bounds[name]=np.stack([x.min(0),x.max(0)]);q=p['bounds'];require(np.allclose(bounds[name],[q['min'],q['max']],atol=2e-6,rtol=2e-6),'Component bounds mismatch: '+name)
        if 'material_slots' in p:
            actual={q['material'] for q in d['meshes'][nodes[i]['mesh']]['primitives']};require(actual==set(p['material_slots'].values()),'Component material binding mismatch: '+name)
        if 'material_surfaces' in p:
            _records(d,b,i,p['material_surfaces'],images)
    _finish_checks(meta.get('material_checks',[]),{k:v['material_surfaces'] for k,v in parts.items()
                                                  if 'material_surfaces' in v})
    for name,sockets in meta['socket_frames'].items():
        frames[name]={}
        for k,s in sockets.items():
            i=s['node'];require(i in w and parents.get(i)==parts[name]['node'] and nodes[i].get('extras',{}).get('amt_socket')==k,'Socket marker mismatch')
            require(np.allclose(w[i][:3,3],s['position'],atol=2e-6,rtol=0),'Socket position mismatch')
            require(np.allclose(w[i][:3,:3],Rotation.from_quat(s['rotation_xyzw']).as_matrix(),atol=2e-6,rtol=0),'Socket orientation mismatch');frames[name][k]=w[i]
    component_world={name:w[p['node']] for name,p in parts.items()}
    local_frames={name:{k:np.linalg.inv(component_world[name])@v for k,v in frames.get(name,{}).items()}
                  for name in parts}
    def triangles(name):
        inverse=np.linalg.inv(component_world[name])
        indices=parts[name].get('geometry_nodes',[])
        return _glb_triangles(d,b,{i:inverse@w[i] for i in indices},indices)

    query=_budgeted(triangles)
    for name,record in meta.get('placements',{}).items():
        spec=record['spec']
        parent,expected,measured=_attachment(spec,name,local_frames,np.asarray(record['authored_offset']),query)
        actual=np.linalg.inv(component_world[parent]) @ component_world[name]
        require(parts[name]['parent']==parent and np.allclose(actual,expected,atol=2e-6,rtol=0),
                'Exported attachment alignment differs: '+name)
        if 'hit_local' in record:
            require(np.allclose(record['hit_local'],measured['hit_local'],atol=2e-6,rtol=0),
                    'Exported surface hit differs: '+name)
    # Compare measured check values to authored values, allowing float32 geometry rounding.
    clearance_cache={}
    for c in meta['checks']:
        kind=c['kind']
        if kind=='socket_distance':value=float(np.linalg.norm(frames[c['a'][0]][c['a'][1]][:3,3]-frames[c['b'][0]][c['b'][1]][:3,3]))
        elif kind in ('surface_gap','surface_distance','mesh_clearance'):
            spec={k:v for k,v in c.items() if k not in ('index','value','unit','passed')}
            if kind=='mesh_clearance':
                value,_=_clearance(spec,triangles,component_world,clearance_cache)
            else:
                value,_=_probe(spec,frames,component_world,query)
        else:
            aa,bb=bounds[c['a']],bounds[c['b']];lo=np.maximum(aa[0],bb[0]);hi=np.minimum(aa[1],bb[1]);value=float(np.linalg.norm(np.maximum(lo-hi,0))) if kind=='aabb_clearance' else float(np.prod(np.maximum(hi-lo,0)))
        require(np.isclose(value,c['value'],atol=2e-6 if kind!='aabb_overlap' else 2e-9,rtol=2e-6),'Exported spatial check measurement differs')
    return {'parts':len(parts),'socket_markers':sum(len(v) for v in frames.values()),'spatial_checks':len(meta['checks']),**({'material_slots_audited':sum(len(v.get('material_surfaces',{})) for v in parts.values())} if images or any('material_surfaces' in v for v in parts.values()) else {}),**({'attachments_remeasured':len(meta['placements'])} if meta.get('placements') else {}),'unique_meshes':len(d['meshes']),'limitations':['Re-measured exported transforms, applicable triangle probes and AABBs. Checks have local scope.']}


def dependency_issues(params,declared):
    """Structural preflight for nested references; no asset files opened."""
    from .models import DEFAULTS
    definitions=params.get('definitions');parts=params.get('parts');aliases=params.get('materials',{})
    if not isinstance(definitions,dict) or not isinstance(parts,list) or not isinstance(aliases,dict):return ['definitions/materials must be objects and parts a list']
    issues=[]
    def mat(v):
        if isinstance(v,str):v=aliases.get(v,v)
        if isinstance(v,dict) and 'source' in v:
            if not isinstance(v['source'],str) or v['source'] not in declared:
                issues.append('Material source must name a declared material dependency')
            return
        if isinstance(v,str) and v not in DEFAULTS and v not in declared:issues.append(f'Material {v} must name a declared dependency or preset')
    used=set()
    for p in parts:
        if not isinstance(p,dict):issues.append('Part must be an object');continue
        key=p.get('definition')
        if key is not None:
            if not isinstance(key,str) or key not in definitions:issues.append('Unknown part definition: '+str(key));continue
            used.add(key)
        repeat=p.get('repeat')
        variants=repeat.get('finishes',[]) if isinstance(repeat,dict) else []
        for config in [p,*variants] if isinstance(variants,list) else [p]:
            if isinstance(config,dict):
                if 'material' in config:mat(config['material'])
                if isinstance(config.get('slots'),dict):
                    for v in config['slots'].values():mat(v)
    for key in sorted(used):
        d=definitions[key]
        if not isinstance(d,dict) or not isinstance(d.get('geometry'),dict):issues.append(f'Definition {key} needs geometry object');continue
        g=d['geometry']
        if g.get('shape')=='asset' and (not isinstance(g.get('asset'),str) or g['asset'] not in declared):issues.append(f'Definition {key} must name a declared model dependency')
        if 'material' in d:mat(d['material'])
        if isinstance(d.get('slots'),dict):
            for v in d['slots'].values():mat(v)
    return list(dict.fromkeys(issues))


RECIPES=[Recipe('model.compose','Compose reusable geometry and static GLB components with hierarchy, oriented sockets, surface materials, patterns and explicit spatial checks.',{'definitions':'named geometry, materials and local socket definitions','parts':'named component instances or groups, optional parent/attach/repeat','materials':'optional named material aliases','origin':'ground/center/authored','checks':'optional socket, AABB, triangle and material assertions'},compose)]
