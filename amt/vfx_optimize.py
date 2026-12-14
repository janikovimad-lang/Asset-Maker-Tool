"""Role-aware optimization for a synchronized AMT atlas."""
from copy import deepcopy
from pathlib import Path

import numpy as np
from PIL import Image

from .asset_optimize import resize_image
from .common import Recipe, fields, ident, integer, require, safe_relative
from .effect_composition import frame_metrics
from .images import atlas
from .vfx_artwork import check
from .vfx_atlas_contract import _audit_atlas, _decode_pass, _describe_atlas


def _optimize(ctx,p):
    fields(p,('asset','max_tile_size','columns','padding'),('asset',))
    name=ident(p['asset'])
    dep=ctx.dependency(name)
    old=dep['metadata']
    require(old.get('type') in ('flipbook','sprite_atlas') and 'atlas_contract' in old,
            'vfx.optimize needs an AMT layered atlas with a role contract')
    source=ctx.output.parent/name
    _audit_atlas(source,old)
    m=deepcopy(old)
    contract=old['atlas_contract']
    w,h=contract['tile_size']
    require(w==h,'Atlas optimization needs square tiles')
    n=min(w,integer(p.get('max_tile_size',w),'max_tile_size',16,512))
    cols=integer(p.get('columns',contract['columns']),'columns',1,32)
    pad=integer(p.get('padding',contract['padding']),'padding',1,16)
    key='frames' if old['type']=='flipbook' else 'sprites'
    check(n,len(old[key]),cols,pad)
    images={}
    summaries={}
    for role,info in contract['roles'].items():
        tiles=[]
        errors=[]
        path=safe_relative(source,info['file'])
        dest=ctx.output/info['file']
        with Image.open(path) as im:
            for r in old[key]:
                x,y,w,h=r['xywh']
                original=im.crop((x,y,x+w,y+h))
                tile=original
                if n<w:
                    tile=resize_image(original,(n,n),'color')
                    a=np.asarray(tile).copy()
                    # Layered atlases guarantee a zero outer edge for both alpha and light.
                    a[0]=a[-1]=0
                    a[:,0]=a[:,-1]=0
                    tile=Image.fromarray(a)
                    expanded=resize_image(tile,(w,h),'color')
                    errors.append(float(np.abs(_decode_pass(expanded)-_decode_pass(original)).mean()))
                tiles.append(tile)
        packed,rects=atlas(tiles,pad,cols)
        packed.convert(info['mode']).save(dest,optimize=True)
        images[role]=tiles
        summaries[role]={'before_bytes':path.stat().st_size,'after_bytes':dest.stat().st_size,
                         'decoded_linear_mae':float(np.mean(errors)) if errors else 0.,
                         'pixel_exact':n==w}
    m['size']=list(packed.size)
    m[key]=[{**old_r,**new_r} for old_r,new_r in zip(old[key],rects)]
    m['atlas_contract']=_describe_atlas(m,contract['roles'],pad,cols,images,contract['timeline'])
    if 'effect_authoring' in m:
        m['effect_authoring']['frame_metrics']=[frame_metrics(tile) for tile in images['beauty']]
    m['optimization']={'asset':name,'source_tile':contract['tile_size'],'tile':[n,n],'roles':summaries,
                       'source_files':{f['path']:f['sha256'] for f in dep['files']},
                       'total_before_bytes':sum(x['before_bytes'] for x in summaries.values()),
                       'total_after_bytes':sum(x['after_bytes'] for x in summaries.values())}
    _audit_atlas(ctx.output,m)
    return m


RECIPES=[Recipe('vfx.optimize','Repack synchronized VFX passes, with optional per-tile role-aware resizing.',
                {'asset':'declared layered VFX or particle atlas','max_tile_size':'16..512, no upscaling',
                 'columns':'optional 1..32','padding':'optional 1..16 pixels'},_optimize)]
