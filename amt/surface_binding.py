"""Portable per-slot GLB binding, audit evidence and controlled derived maps."""
from copy import deepcopy
from io import BytesIO
import hashlib
import json

import numpy as np
from PIL import Image

from .character_assets import accessor
from .common import fields, ident, require
from .models import DEFAULTS, material
from .surface_layout import _charts, _geometry_hash, _tangent, _uv_metrics

_MAP_KEYS=(('basecolor','baseColorTexture',True),('orm','metallicRoughnessTexture',True),
           ('ao','occlusionTexture',False),('normal','normalTexture',False),('emission','emissiveTexture',False))


def _binding(ctx, value, aliases):
    if isinstance(value,str):
        value=aliases.get(value,value)
    opts={}
    if isinstance(value,dict) and 'source' in value:
        fields(value,('source','name','color','roughness','metallic','normal_strength',
                      'ao_strength','emissive_factor','require_maps'),('source',))
        source=ident(value['source'])
        opts={k:v for k,v in value.items() if k not in ('source','require_maps')}
        require_maps=value.get('require_maps',[])
        require(isinstance(require_maps,list) and all(k in ('basecolor','orm','normal','emission') for k in require_maps),
                'Unknown required map; allowed roles are basecolor, orm, normal, emission')
        spec=material(ctx,source)
        require(source not in DEFAULTS,'A source binding requires a declared material asset')
        require(all(k in spec for k in require_maps),'Required material maps missing: '+source)
        for setting, role in (('normal_strength','normal'),('ao_strength','orm')):
            require(setting not in opts or role in spec,f'{setting} requires the {role} map')
        value=source
    elif isinstance(value,dict):
        fields(value,('name','color','roughness','metallic','emissive_factor','double_sided'))
        spec=dict(value)
    else:
        spec=material(ctx,value)
    source_info=None
    if isinstance(value,str) and value not in DEFAULTS:
        dep=ctx.dependency(value)
        meta=dep['metadata']
        source_info={'dependency':value,'kind':dep.get('kind'),'tile_m':meta.get('tile_m'),
                     'original_maps':{role:next(f['sha256'] for f in dep['files'] if f['path']==file)
                                      for role,file in meta['maps'].items() if role in spec},
                     'provenance':deepcopy(meta.get('provenance',{}))}
    spec.update(opts)
    require('name' not in spec or isinstance(spec['name'],str) and spec['name'].strip(),
            'Material name must be nonempty text')
    require('double_sided' not in spec or isinstance(spec['double_sided'],bool),
            'double_sided must be boolean')
    return spec,source_info


def _image_info(doc, blob, tex, cache):
    idx=doc['textures'][tex]['source']
    if idx not in cache:
        image=doc['images'][idx]
        require('bufferView' in image,'Surface audit requires embedded image data')
        view=doc['bufferViews'][image['bufferView']]
        start=view.get('byteOffset',0)
        data=blob[start:start+view['byteLength']]
        with Image.open(BytesIO(data)) as im:
            cache[idx]={'sha256':hashlib.sha256(data).hexdigest(),'size':list(im.size),'mode':im.mode}
    return cache[idx],idx


def _appearance(doc, blob, identifier, cache):
    m=doc['materials'][identifier]
    factors={k:v for k,v in m.items() if k not in ('name','extras')}
    factors['pbrMetallicRoughness']=dict(factors.get('pbrMetallicRoughness',{}))
    maps={}
    images={}
    for role,key,pbr in _MAP_KEYS:
        entry=factors['pbrMetallicRoughness'] if pbr else factors
        if key in entry:
            ref=entry[key]
            maps[role],images[role]=_image_info(doc,blob,ref['index'],cache)
            entry[key]={k:v for k,v in ref.items() if k!='index'}
    return factors,maps,images


def _write_layout(writer, name, mesh, labels, bindings, charts):
    """Reuse exact slot geometry across differently finished instances."""
    prims=[]
    slots={}
    geometry=getattr(writer,'_slot_geometry_cache',None)
    if geometry is None:
        geometry=writer._slot_geometry_cache={}
    images=getattr(writer,'_slot_image_cache',None)
    if images is None:
        images=writer._slot_image_cache={}
    for slot,(spec,source) in sorted(bindings.items()):
        selected=labels==slot
        chart=charts.get(slot,charts.get('*'))
        sub=_charts(mesh,selected,chart,source['tile_m'] if source else None)
        tangents=None
        if 'normal' in spec:
            sub,tangents=_tangent(sub)
        sub.validate()
        signature=_geometry_hash(sub.positions,sub.normals,sub.uv,sub.triangles,tangents)
        key=signature
        if key not in geometry:
            attrs={'POSITION':writer.accessor(sub.positions,'position',34962),
                   'NORMAL':writer.accessor(sub.normals,'normal',34962),
                   'TEXCOORD_0':writer.accessor(sub.uv,'uv',34962)}
            if tangents is not None:
                attrs['TANGENT']=writer.accessor(tangents,'tangent',34962)
            indices=writer.accessor(sub.triangles.ravel(),'indices',34963)
            geometry[key]=attrs,indices
        attrs,indices=geometry[key]
        mid=writer.material(spec)
        factors,maps,_=_appearance(writer.doc,writer.data,mid,images)
        primary=next((m['size'] for role,m in maps.items() if role!='ao'),None)
        metrics=_uv_metrics(sub.positions,sub.uv,sub.triangles,primary)
        require(not maps or not metrics['degenerate_uv_triangles'],'Textured slot has degenerate UV triangles: '+slot)
        slots[slot]={'material':mid,'appearance':factors,'maps':maps,'source':source,
                     'geometry_sha256':signature,'uv':metrics,'tangents':tangents is not None}
        prims.append({'attributes':attrs,'indices':indices,'material':mid,'mode':4,'extras':{'amt_slot':slot}})
    key=('surface_layout',json.dumps(prims,sort_keys=True))
    if key not in writer.mesh_cache:
        writer.doc['meshes'].append({'name':name,'primitives':prims})
        writer.mesh_cache[key]=len(writer.doc['meshes'])-1
    return writer.mesh_cache[key],slots


def _surface_signature(record, source=False):
    maps={role:m['sha256'] for role,m in record['maps'].items()}
    if source:
        for role,chain in record.get('resized_maps',{}).items():
            maps[role]=chain[0]['before_sha256']
    return {'appearance':record['appearance'],'maps':maps}


def _slot(layouts, ref):
    require(isinstance(ref,list) and len(ref)==2 and all(isinstance(s,str) for s in ref)
            and ref[1] in layouts.get(ref[0],{}),'Unknown material check part or slot')
    return layouts[ref[0]][ref[1]]


def _reference_checks(ctx, specs):
    result=[]
    for c in specs:
        if c['kind']!='material_matches':
            result.append(c)
            continue
        fields(c,('kind','a','b','reference','compare'),('kind','a','b','reference'))
        mode=c.get('compare','source')
        require(mode in ('source','embedded'),'Material comparison must use source or embedded maps')
        dep=ctx.dependency(ident(c['reference']))
        meta=dep['metadata']
        require(meta.get('type')=='model' and 'composition' in meta,
                'material_matches needs a declared model.compose reference')
        layouts={k:v['material_surfaces'] for k,v in meta['composition']['parts'].items()
                 if 'material_surfaces' in v}
        expected=_surface_signature(_slot(layouts,c['b']),mode=='source')
        model_hash=next(f['sha256'] for f in dep['files'] if f['path']==meta['file'])
        result.append(dict(c,expected=expected,reference_glb_sha256=model_hash))
    return result


def _finish_checks(specs, layouts):
    for c in specs:
        if c['kind']=='material_distinct':
            fields(c,('kind','a','b'),('kind','a','b'))
            require(_surface_signature(_slot(layouts,c['a']))!=_surface_signature(_slot(layouts,c['b'])),
                    f'Material slots have identical exported appearance: {c["a"]} and {c["b"]}')
        else:
            require(_surface_signature(_slot(layouts,c['a']),c.get('compare','source')=='source')==c['expected'],
                    f'Material slot differs from {c["reference"]}: {c["a"]}')


def _records(doc, blob, node, records, images, *, changed=None):
    prims=doc['meshes'][doc['nodes'][node]['mesh']]['primitives']
    by_slot={p.get('extras',{}).get('amt_slot'):p for p in prims}
    require(set(by_slot)==set(records) and len(prims)==len(records),'Exported material slot identity changed')
    for slot, info in records.items():
        p=by_slot[slot]
        actual_factors, actual_maps, _=_appearance(doc,blob,p['material'],images)
        require(actual_factors==info['appearance'] and set(actual_maps)==set(info['maps']),
                'Exported PBR factors or map roles changed: '+slot)
        for role,old in info['maps'].items():
            new=actual_maps[role]
            require(old==new or changed is not None and (old['sha256'],new['sha256']) in changed,
                    'Embedded image changed without an authorized resize: '+slot+'.'+role)
        if info['source']:
            for role,digest in info['source']['original_maps'].items():
                require(role in actual_maps and (digest==actual_maps[role]['sha256']
                        or (role in info.get('resized_maps',{}) and
                            actual_maps[role]['sha256']==info['resized_maps'][role][-1]['after_sha256'])
                        or changed is not None and (info['maps'][role]['sha256'],actual_maps[role]['sha256']) in changed),
                        'Material source provenance mismatch: '+slot+'.'+role)
        a=p['attributes']
        require({'POSITION','NORMAL','TEXCOORD_0'}<=a.keys(),'Missing slot attributes: '+slot)
        pos,n,uv=(accessor(doc,blob,a[k]).astype(float) for k in ('POSITION','NORMAL','TEXCOORD_0'))
        faces=accessor(doc,blob,p['indices']).reshape(-1,3)
        tangent=accessor(doc,blob,a['TANGENT']) if 'TANGENT' in a else None
        require((tangent is not None)==info['tangents'],'Tangent frame missing: '+slot)
        if tangent is not None:
            require(np.allclose(np.linalg.norm(tangent[:,:3],axis=1),1,atol=2e-6)
                    and np.allclose(np.sum(tangent[:,:3]*n,axis=1),0,atol=2e-6)
                    and np.all(np.abs(tangent[:,3])==1),'Invalid tangent frame: '+slot)
        require(_geometry_hash(pos,n,uv,faces,tangent)==info['geometry_sha256'],
                'Exported UV or slot geometry changed: '+slot)
        if changed is None:
            require(p['material']==info['material'],'Material assignment changed: '+slot)
        else:
            info['material']=p['material']
            for role,new in actual_maps.items():
                old=info['maps'][role]
                if old!=new:
                    info.setdefault('resized_maps',{}).setdefault(role,[]).append({
                        'before_sha256':old['sha256'],'after_sha256':new['sha256'],
                        'before_size':old['size'],'after_size':new['size']})
            info['maps']=actual_maps
            primary=next((m['size'] for role,m in actual_maps.items() if role!='ao'),None)
            info['uv']=_uv_metrics(pos,uv,faces,primary)
