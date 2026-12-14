"""Offline texture and audio optimization with explicit quality contracts."""
from pathlib import Path
import shutil, subprocess, tempfile
import numpy as np
from PIL import Image
from scipy.io import wavfile
from .common import Recipe, fields, require, integer, number, sha, json_write
from .rigging import source as model_source
from .glb_optimize import optimize
from .material_fields import srgb_to_linear, linear_to_srgb


def glb_recipe(ctx,p,reduce=False):
    fields(p,('source','asset','license','credit','translation_tolerance_m','scale_tolerance','rotation_tolerance_deg') if reduce else ('source','asset','license','credit','max_texture_size'))
    src,prov=model_source(ctx,p)
    report=optimize(src,ctx.output/'model.glb',reduce_keys=reduce,translation_tol=number(p.get('translation_tolerance_m',0),'translation tolerance',0,1),scale_tol=number(p.get('scale_tolerance',0),'scale tolerance',0,1),rotation_tol=number(p.get('rotation_tolerance_deg',0),'rotation tolerance',0,10),max_texture_size=integer(p['max_texture_size'],'max texture size',16,16384) if 'max_texture_size' in p else None)
    json_write(ctx.output/'optimization.json',report)
    meta=ctx.dependency(p['asset'])['metadata'] if 'asset' in p else {}
    spatial={k:meta[k] for k in ('units','up','front','handedness','origin','anchors','mount_points','sockets','collider_suggestion','pivot') if k in meta}
    changed={(im['before_sha256'],im['after_sha256']) for im in report['image_changes'] if im['status']=='resized'}
    if 'material_layout' in meta:
        from copy import deepcopy
        from .glb import read
        from .surface_binding import _records
        layout=deepcopy(meta['material_layout'])
        after,blob=read(ctx.output/'model.glb')
        _records(after,blob,layout['node'],layout['slots'],{},changed=changed)
        spatial['material_layout']=layout
    # Core optimizer preserves node and primitive order but may deduplicate materials.
    # Keep authored assembly metadata usable, remapping material IDs to actual export.
    if 'composition' in meta:
        from copy import deepcopy
        from .glb import read
        from .composition import audit_composition
        from .surface_binding import _records
        c=deepcopy(meta['composition']);before,_=read(src);after,blob=read(ctx.output/'model.glb'); images={}
        for part in c['parts'].values():
            if 'material_slots' not in part:continue
            j=part['node'];aa=before['meshes'][before['nodes'][j]['mesh']]['primitives'];bb=after['meshes'][after['nodes'][j]['mesh']]['primitives'];require(len(aa)==len(bb),'Optimization changed component primitive layout')
            mapping={a['material']:b['material'] for a,b in zip(aa,bb)};part['material_slots']={k:mapping[v] for k,v in part['material_slots'].items()}
            if 'material_surfaces' in part:
                _records(after,blob,j,part['material_surfaces'],images,changed=changed)
        audit_composition(ctx.output/'model.glb',c);spatial['composition']=c
    if 'motion_contract' in meta:
        from .motion_quality import review_motion
        c=meta['motion_contract'];r=review_motion(ctx.output/'model.glb',c['clip'],c['checks'],c['samples'],c['nodes'])
        require(not c['strict'] or r['passed'],'Optimization violates strict motion contract')
        spatial['motion_contract']=c
        report['motion_checks_after']=r['checks'];json_write(ctx.output/'optimization.json',report)
    for k in ('cad_source_bounds','solid_authoring','hierarchical_binding'):
        if k in meta:spatial[k]=meta[k]
    return {'type':'model','file':'model.glb','metrics':report['metrics'],'bounds':report['metrics']['bounds'],'origin':'preserved','provenance':prov,'report':'optimization.json','rest_pose_only':True,**spatial}


def reduce_recipe(ctx,p): return glb_recipe(ctx,p,True)


def file_source(ctx,p):
    require(isinstance(p['license'],str) and p['license'].strip(),'Source license required')
    src=ctx.input(p['source']);return src,{'file':p['source'],'license':p['license'],'sha256':sha(src)}


def resize_float(a,shape):
    return np.stack([np.asarray(Image.fromarray(a[:,:,i].astype(np.float32)).resize(shape,Image.Resampling.LANCZOS)) for i in range(a.shape[-1])],axis=-1)


def resize_image(im,shape,role):
    a=np.asarray(im,dtype=np.float32)/255
    if a.ndim==2:a=a[...,None]
    if role=='color':
        require(im.mode in ('RGB','RGBA'),'Color resize requires RGB/RGBA')
        rgb=srgb_to_linear(a[...,:3]); alpha=a[...,3:4] if im.mode=='RGBA' else np.ones_like(rgb[...,:1]); v=resize_float(np.concatenate((rgb*alpha,alpha),axis=-1),shape); al=np.clip(v[...,3:4],0,1); rgb=np.divide(v[...,:3],al,out=np.zeros_like(v[...,:3]),where=al>1e-6); rgb=linear_to_srgb(np.clip(rgb,0,1)); a=np.concatenate((rgb,al),axis=-1) if im.mode=='RGBA' else rgb
    elif role=='normal':
        require(im.mode=='RGB','Normal resize requires RGB XYZ data'); v=resize_float(a*2-1,shape); length=np.linalg.norm(v,axis=-1,keepdims=True); v=np.divide(v,length,out=np.broadcast_to([0.,0.,1.],v.shape).copy(),where=length>1e-6); a=(v+1)*.5
    else: a=resize_float(a,shape)
    result=np.uint8(np.round(np.clip(a,0,1)*255));return Image.fromarray(result[:,:,0] if im.mode=='L' else result)


def texture(ctx,p):
    fields(p,('source','license','max_size','role'),('source','license'));src,prov=file_source(ctx,p);require(src.suffix.lower()=='.png','PNG input required'); role=p.get('role','data');require(role in ('data','normal','color'),'Unknown texture role')
    out=ctx.output/'texture.png'
    with src.open('rb') as stream:
        header = stream.read(26)
    require(len(header) == 26 and header[12:16] == b'IHDR', 'Expected PNG IHDR')
    source_depth = header[24]
    with Image.open(src) as im:
        require(im.format=='PNG' and getattr(im,'n_frames',1)==1 and im.mode in ('RGB','RGBA','L','I;16'),'Single-frame RGB/RGBA/L/16-bit grayscale PNG required');im.load(); original=np.asarray(im).copy(); old_size=im.size
        cap=integer(p.get('max_size',max(im.size)),'max_size',1,16384); factor=min(1.,cap/max(im.size)); size=tuple(max(1,round(n*factor)) for n in im.size)
        resized=size!=im.size
        if resized:
            require(source_depth == 8,'Resizing requires an 8-bit source; use original precision or explicitly convert externally');require(not im.info,'Resize requires plain PNG without color profile or ancillary metadata'); result=resize_image(im,size,role)
        else: result=im
        # Preserve metadata exactly by copying source whenever ancillary metadata is present.
        fallback=False
        if not resized and (im.info or source_depth != 8): shutil.copyfile(src,out);fallback=True
        else:
            result.save(out,format='PNG',optimize=True)
            if not resized and out.stat().st_size>=src.stat().st_size:shutil.copyfile(src,out);fallback=True
        with Image.open(out) as check:
            require(check.size==size and check.mode==im.mode,'Texture mode or size changed unexpectedly')
            same=not resized and np.array_equal(np.asarray(check),original);require(resized or same,'Lossless texture changed pixels')
    report={'before_bytes':src.stat().st_size,'after_bytes':out.stat().st_size,'before_size':list(old_size),'after_size':list(size),'role':role,'resized':resized,'pixel_exact':same,'fallback_original':fallback}
    json_write(ctx.output/'optimization.json',report);return {'type':'texture','file':'texture.png','provenance':prov,'report':'optimization.json',**report}


def ffmpeg(args):
    exe=shutil.which('ffmpeg');require(exe,'Optional FFmpeg executable not found')
    r=subprocess.run([exe,'-nostdin','-hide_banner','-loglevel','error','-y',*map(str,args)],capture_output=True,timeout=120)
    require(r.returncode==0,'FFmpeg failed: '+r.stderr.decode(errors='replace')[-1500:]);return r


def audio(ctx,p):
    fields(p,('source','license','format','quality','min_snr_db'),('source','license'));src,prov=file_source(ctx,p);require(src.suffix.lower()=='.wav','WAV source required')
    kind=p.get('format','flac');require(kind in ('flac','ogg'),'FLAC or Ogg Vorbis required');rate,raw=wavfile.read(src);require(raw.dtype in (np.int16,np.int32) and 1<=raw.ndim<=2 and len(raw)>0 and (raw.ndim==1 or raw.shape[1] in (1,2)),'Mono/stereo PCM16 or PCM24 WAV required')
    # scipy reads PCM24 left-aligned into int32. Verify RIFF sample format via Python wave.
    import wave
    with wave.open(str(src),'rb') as f: bits=f.getsampwidth()*8; require(bits in (16,24),'Only PCM16 and PCM24 supported')
    require(8000<=rate<=192000,'Unsupported sample rate');out=ctx.output/('audio.'+kind)
    args=['-i',src,'-map','0:a:0','-map_metadata','-1']
    if kind=='flac':
        require('quality' not in p and 'min_snr_db' not in p,'Lossless FLAC does not accept lossy quality parameters');args+=['-c:a','flac','-compression_level','8','-sample_fmt','s16' if bits==16 else 's32']
    else:args+=['-c:a','libvorbis','-q:a',number(p.get('quality',5),'Vorbis quality',0,10)]
    ffmpeg([*args,out]);
    with tempfile.TemporaryDirectory() as td:
        dec=Path(td)/'decoded.wav';ffmpeg(['-i',out,'-c:a','pcm_s16le' if bits==16 else 'pcm_s24le',dec]);rr,decoded=wavfile.read(dec)
    ffmpeg_frames=len(decoded);decoder='ffmpeg';decoder_warning=None
    if kind=='ogg' and (rr!=rate or decoded.shape!=raw.shape):
        # Independent decode, never pad/truncate PCM silently.
        try: import soundfile as sf
        except ImportError as e:
            raise ValueError('Vorbis FFmpeg decode length mismatch; install optional soundfile to verify with libsndfile or use FLAC') from e
        decoded,rr=sf.read(out,dtype='int16' if bits==16 else 'int32')
        decoder='libsndfile';decoder_warning=f'FFmpeg decoded {ffmpeg_frames} samples/channel; source and libsndfile have {len(raw)}. Target decoder compatibility must be checked; prefer FLAC if exact FFmpeg playback length is required.'
    require(rr==rate and decoded.shape==raw.shape,'Decoded audio length or channel count mismatch')
    exact=bool(np.array_equal(raw,decoded)); divisor=float(2**(15 if bits==16 else 31)); x=raw.astype(float)/divisor;y=decoded.astype(float)/divisor; noise=float(np.mean((x-y)**2));power=float(np.mean(x*x));snr=None if noise==0 else float(10*np.log10(max(power,1e-30)/noise));
    if kind=='flac':require(exact,'FLAC decoded PCM differs from source')
    else:require(snr is None or snr>=number(p.get('min_snr_db',15),'minimum SNR',0,100),'Decoded Ogg SNR below threshold')
    report={'before_bytes':src.stat().st_size,'after_bytes':out.stat().st_size,'format':kind,'sample_rate':int(rate),'frames':len(raw),'channels':1 if raw.ndim==1 else raw.shape[1],'bits':bits,'decoded_pcm_exact':exact,'snr_db':snr,'verification_decoder':decoder,'ffmpeg_decoded_frames':ffmpeg_frames,'decoded_frames':len(decoded),'decoder_warning':decoder_warning,'edge_error_rms':{'start':float(np.sqrt(np.mean((x[:min(256,len(x))]-y[:min(256,len(y))])**2))),'end':float(np.sqrt(np.mean((x[-min(256,len(x)):]-y[-min(256,len(y)):])**2)))},'decoded_peak':float(np.max(abs(y))),'decoded_clipped_samples':int(np.count_nonzero(abs(y)>=1-1/divisor)),'limitations':['SNR is not perceived quality; decoded PCM clipping is not true-peak measurement. Loop metadata is not transferred.']}
    json_write(ctx.output/'optimization.json',report);return {'type':'audio','file':out.name,'provenance':prov,'report':'optimization.json',**report}


RECIPES=[Recipe('model.optimize','Conservative core GLB compaction, deduplication and exact index narrowing.',{'source/asset':'GLB','license':'required for local source','max_texture_size':'optional lossy embedded image edge; skipped images reported'},glb_recipe),Recipe('animation.reduce','Compact GLB and reduce linear TRS keys with explicit local error bounds; preserve STEP changes.',{'source/asset':'GLB','translation_tolerance_m':'0..1, default 0','scale_tolerance':'0..1, default 0','rotation_tolerance_deg':'0..10, default 0; sampled angular error'},reduce_recipe),Recipe('texture.optimize','Lossless PNG optimization or explicit role-aware downsampling.',{'source':'PNG','license':'required','max_size':'optional maximum edge','role':'color/normal/data'},texture),Recipe('audio.compress','Encode PCM WAV as verified FLAC or opt-in Ogg Vorbis.',{'source':'PCM WAV','license':'required','format':'flac/ogg','quality':'Vorbis 0..10','min_snr_db':'Vorbis threshold'},audio,('ffmpeg_executable',))]
