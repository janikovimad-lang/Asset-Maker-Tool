"""Format-independent metadata and decoded-sample checks for layered VFX atlases."""
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

from .common import require, safe_relative
from .volume_render import srgb_to_linear


def _timeline(count, fps, mode):
    require(mode in ('one_shot','periodic','finite_hold'),'Invalid VFX playback mode')
    return {'mode':mode,'frame_interval_s':1/fps,'duration_s':count/fps,
            'after_last':{'one_shot':'hide','periodic':'wrap','finite_hold':'hold'}[mode],
            'sample_domain':'[0,1)' if mode=='periodic' else '[0,1]'}


def _role_specs(emit, split):
    roles={'beauty':{'file':'atlas.png','mode':'RGBA','rgb':'sRGB','alpha':'straight linear',
                     'includes_emission':True}}
    if emit:
        roles['emission']={'file':'emission.png','mode':'RGB','rgb':'sRGB','alpha':None,
                           'encoding':'1-exp(-integrated linear emission)','blend_hint':'additive over surface'}
    if split:
        roles['surface']={'file':'surface.png','mode':'RGBA','rgb':'sRGB','alpha':'straight linear',
                          'includes_emission':False,'blend_hint':'source-over'}
    return roles


def _tile_digest(im):
    return hashlib.sha256(im.tobytes()).hexdigest()


def _describe_atlas(meta, roles, padding, columns, images, timeline):
    rects=meta.get('frames',meta.get('sprites'))
    return {'schema':1,'roles':roles,'padding':padding,'columns':columns,'rows':(len(rects)+columns-1)//columns,
            'tile_size':rects[0]['xywh'][2:],'timeline':timeline,
            'tile_sha256':{role:[_tile_digest(im) for im in frames] for role,frames in images.items()}}


def _decode_pass(tile):
    v=np.asarray(tile,dtype=np.float32)/255
    rgb=srgb_to_linear(v[...,:3])
    return np.dstack((rgb*v[...,3:],v[...,3])) if tile.mode=='RGBA' else rgb


def _delta_report(frames, periodic):
    first=previous=None
    deltas=[]
    for tile in frames:
        p=_decode_pass(tile)
        if previous is None:first=p
        else:deltas.append(float(np.abs(p-previous).mean()))
        previous=p
    if not deltas:
        return None
    typical=float(np.median(deltas))
    result={'adjacent_median':typical,'adjacent_mean':float(np.mean(deltas)),
            'adjacent_max':max(deltas)}
    if periodic:
        seam=float(np.abs(first-previous).mean())
        result.update(seam=seam,seam_over_median=seam/typical if typical>1e-9 else None,
                      review=seam>max(3*typical,1.25*max(deltas),.0002))
    return result


def _audit_atlas(base, meta):
    base=Path(base)
    c=meta['atlas_contract']
    require(c['schema']==1 and c['roles']==_role_specs('emission' in c['roles'],'surface' in c['roles']),
            'Invalid VFX atlas roles')
    require(c['roles']['beauty']['file']==meta['file'],'Atlas beauty role mismatch')
    rects=meta.get('frames',meta.get('sprites'));n=len(rects)
    w,h=c['tile_size'];pad=c['padding'];cols=c['columns'];rows=c['rows']
    require(all(type(x) is int and x>0 for x in (w,h,pad,cols,rows)) and rows==(n+cols-1)//cols,
            'Invalid VFX atlas layout')
    require(meta['size']==[(w+2*pad)*cols,(h+2*pad)*rows],'Atlas dimension contract mismatch')
    timeline=c['timeline']
    if meta['type']=='flipbook':
        require(timeline is not None and timeline==_timeline(n,meta['fps'],timeline['mode'])
                and meta.get('loop')==(timeline['mode']=='periodic'),'VFX timeline mismatch')
    else:
        require(timeline is None,'Sprite variations cannot have a timeline')
    if 'emission' in c['roles']:
        view=meta.get('views',{}).get('front',{})
        require(view.get('file')==meta['file'] and view.get('emission')==c['roles']['emission']['file'],
                'Emission role and front view disagree')
    require(set(c['tile_sha256'])==set(c['roles']) and all(len(x)==n for x in c['tile_sha256'].values()),
            'Missing VFX tile checksums')
    periodic=timeline is not None and timeline['mode']=='periodic'
    measurements={}
    for role,desc in c['roles'].items():
        tiles=[]
        with Image.open(safe_relative(base,desc['file'])) as im:
            require(im.format=='PNG' and im.mode==desc['mode'] and list(im.size)==meta['size'],
                    'Incorrect atlas format for '+role)
            for i,r in enumerate(rects):
                expected=[i%cols*(w+2*pad)+pad,i//cols*(h+2*pad)+pad,w,h]
                require(r['index']==i and r['xywh']==expected,'VFX frame coordinates mismatch')
                x,y,_,_=expected
                aw,ah=im.size
                uv=[x/aw,y/ah,(x+w)/aw,(y+h)/ah]
                require(np.allclose(uv,r['uv_top_left'],atol=1e-8,rtol=0),'VFX atlas UV mismatch')
                tile=im.crop((x,y,x+w,y+h))
                require(_tile_digest(tile)==c['tile_sha256'][role][i],'VFX role tile checksum mismatch')
                inset=np.asarray(im.crop((x-pad,y-pad,x+w+pad,y+h+pad)))
                expected_gutter=np.pad(np.asarray(tile),((pad,pad),(pad,pad),(0,0)),mode='edge')
                require(np.array_equal(inset,expected_gutter),'VFX atlas gutter mismatch')
                tiles.append(tile)
        if timeline is not None:
            measurements[role]=_delta_report(tiles,periodic)
    warnings=['Periodic '+k+' seam exceeds normal frame changes' for k,v in measurements.items()
              if v and v.get('review')]
    return {'roles':list(c['roles']),'timeline':timeline,'decoded_temporal':measurements},warnings
