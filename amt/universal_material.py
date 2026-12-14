"""General-purpose material construction from scalar fields and layers.
No preset material names, shader runtime, or engine-specific dependencies.
"""
from copy import deepcopy
import numpy as np
from PIL import Image
from .common import Recipe, fields, require, integer, number, vec, sha
from .material_fields import Surface, as_image, srgb_to_linear, linear_to_srgb, read_material, height_normal, normalized
from .surface_fields import evaluate_fields
from .detail_surfaces import _generate_detail
from .material_diagnostics import seam_metrics

ROLES=('basecolor','orm','normal','height','ao','roughness','metallic','emission')
DEFAULT_OUTPUTS=('basecolor','orm','normal','height')
CHANNELS={'ao':0,'roughness':1,'metallic':2}
SURFACE_KEYS=('color','roughness','metallic','ao','height_mm','emission','opacity')


def output_roles(value):
    require(isinstance(value,(tuple,list)) and all(isinstance(k,str) and k in ROLES for k in value),'Unknown material output role')
    require(len(value)==len(set(value)) and {'basecolor','orm'}<=set(value),'Outputs must uniquely include basecolor and orm')
    return [k for k in ROLES if k in value]


def field_value(values,name):
    require(isinstance(name,str) and name in values,'Unknown field: '+str(name));return values[name]


def scalar(spec, values, n, name, lo, hi):
    if isinstance(spec,dict):
        fields(spec,('field','range'),('field','range'));a,b=vec(spec['range'],2,name,lo,hi)
        return (a+(b-a)*field_value(values,spec['field'])).astype(np.float32)
    return np.full((n,n),number(spec,name,lo,hi),np.float32)


def color(spec, values, n):
    if isinstance(spec,dict):
        fields(spec,('field','low','high'),('field','low','high'));a=srgb_to_linear(np.array(vec(spec['low'],3,'color low',0,1),np.float32));b=srgb_to_linear(np.array(vec(spec['high'],3,'color high',0,1),np.float32));w=field_value(values,spec['field'])[...,None];return a*(1-w)+b*w
    a=srgb_to_linear(np.array(vec(spec,3,'color',0,1),np.float32));return np.broadcast_to(a,(n,n,3)).copy()


def inline_fields(spec,values,n,base=False):
    fields(spec,SURFACE_KEYS,('color',) if base else ());require(bool(spec),'Empty layer surface')
    if base:spec={'roughness':.65,'metallic':0,'ao':1,'height_mm':0,**spec}
    result={}
    for k,v in spec.items():
        result[k]=color(v,values,n) if k in ('color','emission') else scalar(v,values,n,k,-100 if k=='height_mm' else 0,100 if k=='height_mm' else 1)
    return result


def source_surface(ctx, name, n, tile, missing_height):
    require(isinstance(name,str),'Material dependency ID required')
    entry=ctx.dependency(name);m=entry['metadata'];require(m.get('type')=='material' and m.get('alpha_mode')=='OPAQUE','Opaque material dependency required')
    require(m['size'][0]==m['size'][1] and 'tile_m' in m,'Dependency requires square maps and explicit physical tile_m')
    source_tile=number(m['tile_m'],'source tile_m',.000001,1000);ratio=tile/source_tile;repeats=int(round(ratio))
    require(1<=repeats<=16 and abs(ratio-repeats)<1e-6 and n%repeats==0 and n//repeats>=16,'Source tile_m must divide output tile_m by an integer 1..16; output pixels must divide evenly (at least 16 per repeat)')
    require(missing_height in ('require','flat'),'missing_height must be require or flat')
    s,_=read_material(ctx,name,n//repeats)
    require(s.height is not None or missing_height=='flat','Dependency has no physical height; choose missing_height: flat explicitly or provide another source')
    def rep(a):return np.tile(a,(repeats,repeats,1) if a.ndim==3 else (repeats,repeats)).astype(np.float32)
    result={'color':rep(s.color),'roughness':rep(s.roughness),'metallic':rep(s.metallic),'ao':rep(s.ao),'height_mm':rep(s.height*1000) if s.height is not None else np.zeros((n,n),np.float32)}
    # Keep independently authored tangent detail; do not double-count relief already
    # represented by physical height. Known height-derived maps need no residual.
    derived=s.height is not None and (m.get('normal_from_height',False) or m.get('material_optimization',{}).get('normal_method')=='rebuilt from filtered physical height')
    if s.normal is not None and not derived:
        baseline=height_normal(s.height,source_tile,boundary=m.get('normal_boundary','grid-wrap')) if s.height is not None else np.broadcast_to([0,0,1],s.normal.shape)
        def slope(a):return a[...,:2]/np.maximum(a[...,2:],.05)
        residual=slope(s.normal)-slope(baseline)
        result['_normal_detail']=rep(residual)
    if 'emission' in m['maps']:
        path=ctx.output.parent/name/m['maps']['emission']
        with Image.open(path) as image:
            linear=srgb_to_linear(np.asarray(image.convert('RGB'),np.float32)/255)
        if linear.shape[:2]!=(n//repeats,n//repeats):
            target=(n//repeats,n//repeats)
            linear=np.stack([np.asarray(Image.fromarray(c).resize(target,Image.Resampling.BILINEAR))
                             for c in np.moveaxis(linear,-1,0)],axis=-1)
        result['emission']=rep(linear)
    return result,{'material':name,'source_tile_m':source_tile,'repeats':repeats,'height':'physical' if s.height is not None else 'explicitly flat','normal':'physical composite height plus independent tangent slope detail when available','files':{x['path']:x['sha256'] for x in entry['files']},'source_provenance':deepcopy(m.get('provenance',{})),'source_warnings':list(dict.fromkeys(m.get('surface_authoring',{}).get('warnings',[])+m.get('material_optimization',{}).get('warnings',[])))}


def layer_surface(ctx, spec, values,n,tile,base=False):
    require(('surface' in spec)!=('material' in spec),'Choose exactly one inline surface or material dependency')
    if 'surface' in spec:
        require('missing_height' not in spec,'missing_height only applies to material dependencies');return inline_fields(spec['surface'],values,n,base),{'surface':deepcopy(spec['surface'])}
    return source_surface(ctx,spec['material'],n,tile,spec.get('missing_height','require'))


def split_channels(directory,meta,roles):
    with Image.open(directory/meta['maps']['orm']) as orm:
        for role,channel in CHANNELS.items():
            if role in roles:
                filename=role+'.png';orm.getchannel(channel).save(directory/filename,optimize=True);meta['maps'][role]=filename;meta['color_space'][role]='linear'


def compose(ctx,p, *, shared_fields=None):
    fields(p,('base','fields','layers','size','tile_m','seed','outputs','save_masks','alpha_mode','alpha_cutoff'),('base','tile_m'))
    n=integer(p.get('size',512),'size',64,2048);tile=number(p['tile_m'],'tile_m',.01,100);seed=integer(p.get('seed',0),'seed',0,2**32-1)
    alpha_mode=p.get('alpha_mode','OPAQUE')
    require(alpha_mode in ('OPAQUE','MASK','BLEND'),'Bad alpha_mode')
    require('alpha_cutoff' not in p or alpha_mode=='MASK','alpha_cutoff applies only to MASK')
    cutoff=number(p.get('alpha_cutoff',.5),'alpha_cutoff',0,1)
    save_masks=p.get('save_masks',False);require(type(save_masks) is bool,'save_masks must be boolean')
    values,desc=evaluate_fields(ctx,p.get('fields',{}),n,tile,seed,shared_fields=shared_fields)
    base=p['base'];fields(base,('surface','material','missing_height','detail'))
    detail_height=None
    if 'detail' in base:
        require(set(base)=={'detail'},'Choose just one of base.detail, base.surface or base.material')
        detail=base['detail']
        fields(detail,('style','color','relief_mm','wear','cells'),('style',))
        foundation, _, settings, relief = _generate_detail({**detail,'size':n,'tile_m':tile,'seed':seed})
        detail_height=foundation.height
        current={'color':foundation.color,'roughness':foundation.roughness,'metallic':foundation.metallic,
                 'ao':foundation.ao,'height_mm':detail_height*1000}
        base_desc={'detail':deepcopy(detail),'relief_mm':relief,'source':settings}
    else:
        current,base_desc=layer_surface(ctx,base,values,n,tile,True)
    layers=p.get('layers',[]);require(isinstance(layers,list) and len(layers)<=16,'layers must be a list with at most 16 entries')
    normal_detail=current.pop('_normal_detail',None)
    records=[];masks=[];warnings=[]
    if any(v['kind']=='image' for v in desc.values()):warnings.append('Local scalar image fields: periodicity is not guaranteed')
    if any(v['kind']=='shared' for v in desc.values()):warnings.append('Shared scalar fields: periodicity is not guaranteed')
    if 'material' in base_desc:
        warnings.append('Imported material relief and tangent detail are recomposed; review source alignment and normal convention')
        if base_desc['height']=='explicitly flat':warnings.append('Missing source height explicitly replaced by flat physical relief')
        warnings.extend(base_desc['source_warnings'])
    for i,layer in enumerate(layers):
        fields(layer,('surface','material','missing_height','mask','opacity','height_mode'),('mask',));mask=layer['mask'];w=field_value(values,mask) if isinstance(mask,str) else np.full((n,n),number(mask,'mask',0,1),np.float32)
        opacity=number(layer.get('opacity',1),'opacity',0,1);w=w*opacity;mode=layer.get('height_mode','replace');require(mode in ('replace','add'),'height_mode must be replace or add')
        other,source=layer_surface(ctx,layer,values,n,tile);require('height_mode' not in layer or 'height_mm' in other,'height_mode requires an authored height channel')
        if 'material' in source:
            warnings.append('Imported material relief and tangent detail are recomposed; review source alignment and normal convention')
            if source['height']=='explicitly flat':warnings.append('Missing source height explicitly replaced by flat physical relief')
            warnings.extend(source['source_warnings'])
        detail=other.pop('_normal_detail',None)
        if 'height_mm' in other or detail is not None:
            if normal_detail is not None or detail is not None:
                before=normal_detail if normal_detail is not None else 0.
                incoming=detail if detail is not None else 0.
                normal_detail=(before if mode=='add' else before*(1-w[...,None]))+incoming*w[...,None]
        for k,a in other.items():
            weight=w[...,None] if k in ('color','emission') else w
            previous=current.get(k,1. if k=='opacity' else 0.)
            current[k]=previous+a*weight if k=='height_mm' and mode=='add' else previous*(1-weight)+a*weight
            if k=='height_mm':detail_height=None
        records.append({'index':i,'mask':mask,'opacity':opacity,'effective_coverage':float(w.mean()),'height_mode':mode,'changed_channels':list(other),'source':source})
        if save_masks:
            filename=f'mask_{i+1}.png';as_image(w).save(ctx.output/filename,optimize=True);masks.append(filename)
    require(all(np.isfinite(v).all() for v in current.values()),'Nonfinite composite field')
    has_emission='emission' in current
    alpha=current.get('opacity')
    require((alpha is None)==(alpha_mode=='OPAQUE'),
            'Author surface.opacity and choose MASK or BLEND together')
    default_roles=(*DEFAULT_OUTPUTS,'emission') if has_emission else DEFAULT_OUTPUTS
    roles=output_roles(p.get('outputs',default_roles))
    require(('emission' in roles)==has_emission,'Requested outputs and authored emission must agree')
    h=detail_height if detail_height is not None else current['height_mm']*.001
    normal_boundary='nearest' if any(v['kind']=='shared' and v['boundary']!='grid-wrap' for v in desc.values()) else 'grid-wrap'
    normal=height_normal(h,tile,boundary=normal_boundary) if 'normal' in roles else None
    if normal is not None and normal_detail is not None:
        slope=normal[...,:2]/np.maximum(normal[...,2:],1e-8)+normal_detail
        normal=normalized(np.concatenate((slope,np.ones((*h.shape,1))),axis=-1))
    s=Surface(current['color'],current['roughness'],current['metallic'],current['ao'],h,normal)
    meta=s.publish(ctx,tile,{'method':'authored scalar field and linear PBR layer composition','seed':seed,'base':base_desc,'layers':records},include_normal='normal' in roles,include_height='height' in roles,normal_from_height='normal' in roles and normal_detail is None,normal_boundary=normal_boundary,alpha=alpha,alpha_mode=alpha_mode,alpha_cutoff=cutoff)
    if 'normal' not in roles:meta['color_space'].pop('normal',None)
    if has_emission:
        as_image(linear_to_srgb(current['emission'])).save(ctx.output/'emission.png',optimize=True)
        meta['maps']['emission']='emission.png'
        meta['color_space']['emission']='sRGB'
    diagnostics={k:[float(a.min()),float(a.max())] for k,a in current.items()}
    seam_steps=seam_metrics(current)
    normal_tilt=None
    suggestions=[]
    constant=[k for k,(lo,hi) in diagnostics.items() if hi-lo<1e-6]
    if normal is not None:
        nz=normal[...,2]
        normal_tilt=float(np.degrees(np.arccos(np.clip(np.percentile(nz,5),0,1))))
        if normal_tilt>65:
            suggestions.append('Inspect steep relief under raking light. Reduce height or increase feature width if highlights break up.')
    if any(axis['ratio'] is not None and axis['ratio']>3
           for item in seam_steps.values() for axis in item.values()):
        suggestions.append('An edge step exceeds three times the mean interior step. Inspect repeated swatches for an unintended seam.')
    if 'height_mm' in constant:
        suggestions.append('Height is constant. Keep for a smooth surface or add relief on its own channel.')
    outside={k:float(np.mean((a<0)|(a>1))) for k,a in current.items()
             if k!='height_mm' and (a.min()<0 or a.max()>1)}
    if outside:
        suggestions.append('Some channel samples exceed the encoded 0..1 range. Inspect saturation and layer endpoints.')
    split_channels(ctx.output,meta,roles)
    meta.update(material_contract={'outputs':roles,'tile_m':tile,'height_encoding':'uint16 linear physical metres' if 'height' in roles else None},surface_authoring={'fields':desc,'layers':records,'height_range_mm':[float(h.min()*1000),float(h.max()*1000)],'texel_m':tile/n,'channel_ranges':diagnostics,'constant_channels':constant,'clipped_fraction':outside,'seam_steps':seam_steps,'normal_tilt_p95_deg':normal_tilt,'normal_boundary':normal_boundary,'independent_normal_detail':normal_detail is not None,'suggestions':suggestions,'warnings':list(dict.fromkeys(warnings)),'limitations':['Artistic PBR approximation; no measured BSDF, transmission or runtime shader graph.','Periodic field lattice; local image/dependency seams are not guaranteed.','Integer lattice scales are rounded; inspect effective_scale_m. Warped bands may introduce unresolved frequencies.','Height-derived normals and independent slope detail use a flat tile tangent frame; model UV scale and tangent basis remain target-dependent. Near-grazing or inverted normal detail is bounded.']},masks=masks)
    return meta


def dependency_issues(params,declared):
    issues=[];sources=[params.get('base')];layers=params.get('layers',[])
    if isinstance(layers,list):sources.extend(layers)
    for i,s in enumerate(sources):
        if not isinstance(s,dict):continue
        if 'material' in s and (not isinstance(s['material'],str) or s['material'] not in declared):issues.append(f'Material source {i} must name a declared dependency')
    return issues


RECIPES=[Recipe('material.compose','Compose physically scaled scalar fields and independently authored PBR channels into material layers with explicit output maps.',{'base':'inline surface, editable detail generator or declared opaque material dependency','fields':'named scalar DAG, up to 32 entries','layers':'up to 16 masked partial surfaces or material dependencies','size':'64..2048 square pixels','tile_m':'0.01..100 metres per repeat','seed':'uint32','outputs':'unique role list containing basecolor and orm','save_masks':'optional boolean','alpha_mode':'OPAQUE, MASK or BLEND','alpha_cutoff':'0..1 for MASK'},compose)]


def verify_material_contract(directory,meta):
    """Validate requested roles against actual PNG files; split channels must match ORM."""
    from pathlib import Path
    from .common import safe_relative
    directory=Path(directory);contract=meta['material_contract'];roles=output_roles(contract['outputs']);actual=set(meta['maps'])|({'height'} if 'height' in meta else set());require(actual==set(roles),'Material output contract mismatch')
    require(contract.get('tile_m')==meta.get('tile_m'),'Material physical tile contract mismatch')
    if meta.get('tile_m') is not None:number(meta['tile_m'],'tile_m',.000001,1000)
    info={};size=tuple(meta['size'])
    for role in roles:
        name=meta['height']['file'] if role=='height' else meta['maps'][role]
        with Image.open(safe_relative(directory,name)) as im:
            im.load();require(im.format=='PNG' and getattr(im,'n_frames',1)==1 and im.size==size,'Material map dimensions/format mismatch: '+role)
            mode=('I;16','I;16B','I;16L','I') if role=='height' else ('L',) if role in CHANNELS else ('RGB','RGBA') if role=='basecolor' else ('RGB',)
            require(im.mode in mode,'Material map mode mismatch: '+role);a=np.asarray(im)
            if role=='basecolor' and meta['alpha_mode'] in ('MASK','BLEND'):
                require(im.mode=='RGBA','Coverage requires RGBA basecolor')
            if role=='emission':
                require(meta['color_space'].get(role)=='sRGB','Emission map must be sRGB')
            if role=='height':
                h=meta['height'];require(h.get('encoding')=='uint16 linear' and contract.get('height_encoding')=='uint16 linear physical metres','Invalid physical height encoding');lo=number(h['min_m'],'height min_m');hi=number(h['max_m'],'height max_m');require(lo<=hi and a.min()>=0 and a.max()<=65535,'Invalid physical height range');info['decoded_height_range_m']=[lo+float(a.min())/65535*(hi-lo),lo+float(a.max())/65535*(hi-lo)]
            if role in CHANNELS:
                with Image.open(safe_relative(directory,meta['maps']['orm'])) as orm:require(np.array_equal(a,np.asarray(orm.getchannel(CHANNELS[role]))),'Separate map differs from packed ORM: '+role)
            info[role]={'file':name,'bytes':(directory/name).stat().st_size,'mode':im.mode}
    return {'outputs':roles,'size':list(size),'tile_m':meta.get('tile_m'),'maps':info}
