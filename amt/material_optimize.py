"""Optimize a complete coherent PBR map set rather than independent images."""
from copy import deepcopy
import shutil
import numpy as np
from PIL import Image
from .common import Recipe, fields, require, integer, json_write
from .asset_optimize import resize_image
from .material_fields import height_normal, as_image
from .universal_material import output_roles, split_channels, CHANNELS, ROLES


def actual_roles(meta):
    return [k for k in ROLES if k in meta['maps'] or (k=='height' and 'height' in meta)]


def role_paths(meta):
    return {**meta['maps'], **({'height':meta['height']['file']} if 'height' in meta else {})}


def copy_or_compact(src,dst):
    """Keep the original if recompression is not smaller, or metadata exists."""
    with Image.open(src) as im:
        im.load()
        if im.info:shutil.copyfile(src,dst);return
        im.save(dst,optimize=True)
        if dst.stat().st_size>=src.stat().st_size:shutil.copyfile(src,dst)
        with Image.open(dst) as check:
            require(check.mode==im.mode and np.array_equal(np.asarray(check),np.asarray(im)),'Lossless map compaction changed pixels')


def optimize_material(ctx,p):
    fields(p,('material','max_size','outputs'),('material',))
    name=p['material'];require(isinstance(name,str),'Material dependency ID required');entry=ctx.dependency(name);m=entry['metadata'];require(m.get('type')=='material','Material dependency required')
    base=ctx.output.parent/name;source_roles=actual_roles(m);roles=output_roles(p.get('outputs',source_roles));require(set(roles)<=set(source_roles)|set(CHANNELS),'Requested output map does not exist in source; only ORM channels can be extracted')
    old_size=tuple(m['size']);cap=integer(p.get('max_size',max(old_size)),'max_size',16,4096);factor=min(1.,cap/max(old_size));size=tuple(max(1,round(x*factor)) for x in old_size);resized=size!=old_size
    source_paths=role_paths(m);out={'type':'material','maps':{},'size':list(size),'color_space':{},'orm_channels':deepcopy(m['orm_channels']),'alpha_mode':m['alpha_mode'],'alpha_cutoff':m.get('alpha_cutoff',.5),'provenance':{'method':'coherent PBR map optimization','source':name,'source_provenance':deepcopy(m.get('provenance',{})),'source_files':{f['path']:f['sha256'] for f in entry['files']}}}
    if 'tile_m' in m:out['tile_m']=m['tile_m']
    h=None;warnings=list(dict.fromkeys(m.get('surface_authoring',{}).get('warnings',[])+m.get('material_optimization',{}).get('warnings',[])))
    if 'height' in roles or ('normal' in roles and m.get('normal_from_height') and 'height' in source_roles and resized):
        info=deepcopy(m['height']);src=base/info['file']
        with Image.open(src) as im:
            require(im.mode in ('I;16','I;16B','I;16L','I'),'Physical height must be 16-bit grayscale');a=np.asarray(im,dtype=np.float32);require(a.min()>=0 and a.max()<=65535,'Invalid height sample range')
            if resized:a=np.asarray(Image.fromarray(a/65535).resize(size,Image.Resampling.BOX),dtype=np.float32);a=np.uint16(np.clip(a,0,1)*65535+.5)
            else:a=a.astype(np.uint16)
        h=a.astype(np.float32)/65535*(info['max_m']-info['min_m'])+info['min_m']
        if 'height' in roles:
            dst=ctx.output/'height.png'
            if resized:Image.fromarray(a).save(dst,optimize=True)
            else:copy_or_compact(src,dst)
            info['file']='height.png';out['height']=info
    normal_method='not requested'
    for role in ('basecolor','orm','normal','emission'):
        if role not in roles:continue
        src=base/source_paths[role];dst=ctx.output/(role+'.png')
        if role=='normal' and resized and m.get('normal_from_height') and h is not None:
            require(size[0]==size[1] and 'tile_m' in out,'Physical height normal rebuild requires square physical tile');as_image(height_normal(h,out['tile_m'],boundary=m.get('normal_boundary','grid-wrap'))*.5+.5).save(dst,optimize=True);normal_method='rebuilt from filtered physical height';out['normal_from_height']=True
        elif resized:
            with Image.open(src) as im:
                require(not im.info,'Resizing maps with ancillary PNG metadata is unsupported');resize_image(im,size,'color' if role in ('basecolor','emission') else 'normal' if role=='normal' else 'data').save(dst,optimize=True)
            if role=='normal':
                normal_method='filtered and renormalized source vectors'
                if m.get('normal_from_height'):warnings.append('Physical height unavailable for normal rebuild; normal vectors filtered instead')
        else:
            copy_or_compact(src,dst)
            if role=='normal':
                normal_method='pixel exact';out['normal_from_height']=bool(m.get('normal_from_height',False))
        out['maps'][role]=dst.name;out['color_space'][role]=m['color_space'][role]
    split_channels(ctx.output,out,roles)
    out['material_contract']={'outputs':roles,'tile_m':out.get('tile_m'),'height_encoding':'uint16 linear physical metres' if 'height' in roles else None}
    from .universal_material import verify_material_contract
    verify_material_contract(ctx.output,out)
    new_paths=role_paths(out);metrics=[]
    for role in ROLES:
        if role not in source_paths and role not in new_paths:continue
        old=base/source_paths[role] if role in source_paths else None;new=ctx.output/new_paths[role] if role in new_paths else None
        exact=None
        if old is not None and new is not None and not resized:
            with Image.open(old) as a, Image.open(new) as b:exact=bool(a.mode==b.mode and np.array_equal(np.asarray(a),np.asarray(b)))
            require(exact,'Lossless optimization changed '+role)
        metrics.append({'role':role,'before_bytes':old.stat().st_size if old else None,'after_bytes':new.stat().st_size if new else None,'pixel_exact':exact})
    before=sum(x['before_bytes'] or 0 for x in metrics);after=sum(x['after_bytes'] or 0 for x in metrics)
    report={'source_material':name,'before_size':list(old_size),'after_size':list(size),'before_map_bytes':before,'after_map_bytes':after,'delta_map_bytes':after-before,'maps':metrics,'resized':resized,'normal_method':normal_method,'physical_height_encoding_preserved':'height' in roles,'removed_roles':[r for r in source_roles if r not in roles],'added_roles':[r for r in roles if r not in source_roles],'warnings':warnings,'limitations':['Bytes count map files only, not metadata or discarded authoring masks. Resize is lossy; no artistic approval.','Height samples filtered in linear encoding; original physical encoding endpoints preserved, not re-normalized.','No automatic GPU compression or mipmap packaging.']}
    json_write(ctx.output/'optimization.json',report);out['report']='optimization.json';out['material_optimization']=report
    return out


RECIPES=[Recipe('material.optimize','Optimize a complete material map bundle coherently; preserve physical height scale and report per-map before/after metrics.',{'material':'declared material dependency','max_size':'16..4096 maximum edge; no upscaling','outputs':'optional explicit map roles; only existing maps or ORM channel extraction'},optimize_material)]
