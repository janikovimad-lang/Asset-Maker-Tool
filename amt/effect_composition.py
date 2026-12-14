"""Layered one-shot VFX and deterministic particle sprites, exported as standard atlases."""
import numpy as np
from PIL import Image
from .common import Recipe,fields,integer,number,require
from .vfx_artwork import dims,check,export
from .images import atlas
from .volume_render import rgba_image,linear_to_srgb,srgb_to_linear
from .effect_layers import PlanarLayer,VolumeLayer,empty,over,smooth
from .vfx_atlas_contract import _timeline, _role_specs, _describe_atlas


def config(p,n,seed,allow_volume):
    layers=p['layers'];require(isinstance(layers,list) and 1<=len(layers)<=12,'1..12 layers required')
    require(all(isinstance(x,dict) for x in layers),'Layers must be objects')
    require(sum(x.get('type')=='volume' for x in layers)<=2,'Maximum two volume layers')
    result=[]
    for i,layer in enumerate(layers):
        require(isinstance(layer,dict),'Layer must be object');kind=layer.get('type')
        require(kind=='planar' or (allow_volume and kind=='volume'),'Unsupported layer type')
        s=int(np.random.SeedSequence([seed,i]).generate_state(1)[0])
        result.append(PlanarLayer(layer,n,s) if kind=='planar' else VolumeLayer(layer,s))
    require(sum(isinstance(x,VolumeLayer) for x in result)<=2,'Maximum two volume layers')
    return result


def finish(layers,n,t,variation=(1.,0.),*,periodic=False,surface=False):
    acc=empty(n)
    for layer in layers:
        front=layer.render(t,n) if isinstance(layer,VolumeLayer) else layer.render(t,variation,periodic=periodic)
        acc=over(acc,front)
    rgb,a,e=acc
    # Guard the atlas border. Record its impact instead of hiding clipping.
    y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)];edge=smooth((1-np.maximum(abs(x),abs(y)))/.06)
    lost=float(np.sum(a*(1-edge))/max(float(a.sum()),1e-9))
    a=a*edge;rgb=rgb*edge[...,None];e=e*edge[...,None]
    # Preserve ordinary nonemissive color; compress only emission into remaining LDR headroom.
    beauty=rgb+np.maximum(0,a[...,None]-rgb)*(-np.expm1(-e/np.maximum(a[...,None],1e-6)))
    im=rgba_image(beauty,a,n);em=Image.fromarray(np.uint8(linear_to_srgb(-np.expm1(-e))*255+.5),'RGB')
    return (im,em,lost,rgba_image(rgb,a,n)) if surface else (im,em,lost)


def frame_metrics(im):
    a=np.asarray(im)[...,3];return {'alpha_mean':float(a.mean()/255),'alpha_peak':int(a.max()),'visible_pixels':int(np.count_nonzero(a>8))}


def publish(ctx,ims,ems,cols,pad,fps,emit,losses,seed,layers,extra,*,mode='one_shot',surfaces=None):
    metrics=[frame_metrics(im) for im in ims];require(any(m['visible_pixels'] for m in metrics),'Effect is entirely invisible')
    if fps is None:require(all(m['visible_pixels'] for m in metrics),'Invisible particle variant')
    metadata=export(ctx,ims,cols,pad,fps,mode=='periodic',{'effect_authoring':{'layers':layers,'edge_fade_loss':losses,'frame_metrics':metrics,**extra},'provenance':{'method':'offline layered planar artwork / approximate gas transport; linear premultiplied compositing','seed':seed}})
    if emit:
        out,_=atlas(ems,pad,cols);out.convert('RGB').save(ctx.output/'emission.png');metadata['views']={'front':{'file':'atlas.png','emission':'emission.png'}};metadata['emission_encoding']='LDR sRGB encoded isolated integrated emission; beauty includes emission, do not add blindly'
    images={'beauty':ims}
    if emit:images['emission']=ems
    if surfaces is not None:
        out,_=atlas(surfaces,pad,cols)
        out.save(ctx.output/'surface.png')
        images['surface']=surfaces
    timeline=_timeline(len(ims),fps,mode) if fps is not None else None
    metadata['atlas_contract']=_describe_atlas(metadata,_role_specs(emit,surfaces is not None),pad,cols,images,timeline)
    return metadata


def compose(ctx,p):
    fields(p,('layers','size','frames','columns','padding','seed','fps','duration','substeps','emission','playback','separate'),('layers',))
    n,c,pad,seed=dims(p);count=integer(p.get('frames',24),'frames',4,64);fps=number(p.get('fps',24),'fps',1,120);check(n,count,c,pad)
    duration=number(p.get('duration',1.5),'duration',.1,5);subs=integer(p.get('substeps',3),'substeps',1,12);emit=p.get('emission',False);require(type(emit)==bool,'emission must be boolean')
    mode=p.get('playback','one_shot')
    _timeline(count,fps,mode)
    separate=p.get('separate',False)
    require(type(separate) is bool and (not separate or emit),'separate requires emission: true')
    periodic=mode=='periodic'
    layers=config(p,n,seed,True)
    if periodic:
        for layer in layers:
            require(isinstance(layer,PlanarLayer),'Transported volume needs one_shot or finite_hold playback')
            require(abs(layer.spin/360-round(layer.spin/360))<1e-10,'Periodic spin needs full turns')
            require(layer.env[0,1]==layer.env[-1,1],'Periodic envelope endpoints must match')
    effort=sum(sum(len(u) for u, *_ in l.filament.paths) for l in layers
               if isinstance(l,PlanarLayer) and l.filament)
    require(n*n*count*effort<=350_000_000,'Filament work budget exceeded')
    vols=[l for l in layers if isinstance(l,VolumeLayer)];dt=duration/((count-1)*subs)
    require(not vols or dt<=.15,'Volume time step > .15; increase frames/substeps')
    require(sum(l.n**3 for l in vols)*count*subs<=180_000_000,'Volume work budget exceeded')
    require(n*n*count*len(layers)<=80_000_000,'Layer work budget exceeded')
    ims=[];ems=[];loss=[];surfaces=[] if separate else None
    for i in range(count):
        if i:
            for j in range(subs):
                for l in vols:l.step(dt,((i-1)+j/subs)/(count-1))
        sample=i/(count if periodic else count-1)
        im,em,ls,*split=finish(layers,n,sample,periodic=periodic,surface=separate)
        ims.append(im);loss.append(ls)
        if emit:ems.append(em)
        if separate:surfaces.append(split[0])
    return publish(ctx,ims,ems,c,pad,fps,emit,loss,seed,p['layers'],{'simulation_duration_art_units':duration,'playback_duration_s':count/fps,'substeps':subs,'composition_order':'back_to_front; screen-space, no shared depth'},mode=mode,surfaces=surfaces)


def particles(ctx,p):
    fields(p,('layers','size','variants','columns','padding','seed','scale_jitter','angle_jitter','emission'),('layers',))
    n,c,pad,seed=dims(p,128);count=integer(p.get('variants',8),'variants',1,32);check(n,count,c,pad)
    sj=number(p.get('scale_jitter',.12),'scale_jitter',0,.5);aj=number(p.get('angle_jitter',20),'angle_jitter',0,180);emit=p.get('emission',False);require(type(emit)==bool,'emission must be boolean')
    require(n*n*count*len(p['layers'])<=80_000_000 if isinstance(p['layers'],list) else False,'Layer work budget exceeded')
    rng=np.random.default_rng(seed);ims=[];ems=[];loss=[];variations=[]
    for i in range(count):
        # Shared per-layer scale and angle jitter; centers remain fixed, field seeds change fine detail.
        v=(float(rng.uniform(1-sj,1+sj)),float(rng.uniform(-aj,aj)));s=int(rng.integers(0,2**32,dtype=np.uint64));layers=config(p,n,s,False)
        effort=sum(sum(len(u) for u, *_ in l.filament.paths) for l in layers if l.filament)
        require(n*n*count*effort<=350_000_000,'Filament work budget exceeded')
        im,em,ls=finish(layers,n,0,v);ims.append(im);loss.append(ls);variations.append({'scale':v[0],'angle_deg':v[1],'field_seed':s})
        if emit:ems.append(em)
    return publish(ctx,ims,ems,c,pad,None,emit,loss,seed,p['layers'],{'variations':variations,'composition_order':'back_to_front; screen-space'})


def audit_effect(base,meta):
    e=meta['effect_authoring'];rects=meta.get('frames',meta.get('sprites'));expected=e['frame_metrics'];require(len(rects)==len(expected)==len(e['edge_fade_loss']),'Effect metrics count mismatch')
    warnings=[];actual=[];deltas=[];previous=None;first=None;emission_peaks=[]
    with Image.open(base/meta['file']) as im:
        for r,m in zip(rects,expected):
            x,y,w,h=r['xywh'];tile=im.crop((x,y,x+w,y+h));a=np.asarray(tile)[...,3];q=frame_metrics(tile);require(q==m,'Effect frame metric mismatch');require(not (a[0].any() or a[-1].any() or a[:,0].any() or a[:,-1].any()),'Nontransparent effect border');actual.append(q)
            if meta['type']=='flipbook':
                rgba=np.asarray(tile,dtype=np.float32)/255;pm=np.dstack((srgb_to_linear(rgba[...,:3])*rgba[...,3:],rgba[...,3]));
                if previous is not None:deltas.append(float(np.mean(abs(pm-previous))))
                if first is None:first=pm
                previous=pm
    if 'views' in meta:
        with Image.open(base/meta['views']['front']['emission']) as im:
            for r,m in zip(rects,actual):
                x,y,w,h=r['xywh'];rgb=np.asarray(im.crop((x,y,x+w,y+h)));peak=int(rgb.max());emission_peaks.append(peak)
                require(not (rgb[0].any() or rgb[-1].any() or rgb[:,0].any() or rgb[:,-1].any()),'Nonzero emission border')
                # Quantization of very faint alpha can round to zero even with faint emission.
                if m['alpha_peak']==0 and peak>24:warnings.append('Emission visible where quantized beauty alpha is zero; review blend convention')
    require(any(m['visible_pixels'] for m in actual),'Invisible effect')
    if meta['type']=='sprite_atlas':require(all(m['visible_pixels'] for m in actual),'Invisible particle variant')
    loss=e['edge_fade_loss'];require(all(isinstance(x,(int,float)) and 0<=x<=1 for x in loss),'Invalid edge fade diagnostics')
    if max(loss)>.025:warnings.append('Effect border fade removed >2.5% alpha mass in a frame; review framing')
    if meta['type']=='flipbook' and meta.get('atlas_contract',{}).get('timeline',{}).get('mode','one_shot')=='one_shot' and actual[-1]['alpha_peak']>16:warnings.append('One-shot final frame remains visible; review ending')
    result={'frame_metrics':actual,'peak_border_fade_loss':max(loss),'emission_peaks':emission_peaks}
    if deltas:result['temporal_delta']={'mean':float(np.mean(deltas)),'max':max(deltas),'adjacent':deltas,'interpretation':'Mean absolute premultiplied linear RGBA delta; not a perceptual quality score'}
    if deltas and meta.get('atlas_contract',{}).get('timeline',{}).get('mode')=='periodic':
        seam=float(np.mean(abs(previous-first)));mean=float(np.mean(deltas));ratio=seam/mean if mean>1e-8 else None
        result['temporal_delta'].update(seam=seam,seam_to_mean=ratio)
        if ratio is not None and ratio>3:warnings.append('Periodic seam delta exceeds three times mean interior delta; review loop motion')
    return result,warnings



RECIPES=[Recipe('vfx.compose','Layered offline planar and gas-volume one-shot artwork; RGBA atlas and optional isolated LDR emission.',{'layers':'1..12 ordered layers; max 2 volume','size':'32..512','frames':'4..64','columns':'1..32','padding':'1..16','seed':'uint32','fps':'1..120','duration':'.1..5 art units','substeps':'1..12','emission':'boolean','playback':'one_shot, periodic or finite_hold','separate':'export non-emissive surface pass'},compose),Recipe('particle.compose','Compose planar shaded sprite variants with independent seeded fields and optional isolated LDR emission.',{'layers':'1..12 ordered planar layers','size':'32..512','variants':'1..32','columns':'1..32','padding':'1..16','seed':'uint32','scale_jitter':'0..0.5','angle_jitter':'0..180 degrees','emission':'boolean'},particles)]
