"""Read-only technical QA. Integrity is not an artistic approval."""
from pathlib import Path
import numpy as np
from PIL import Image
from .common import require, json_read, AssetError
from .project import verify
from .glb import inspect


def audit(root):
    root = Path(root).resolve()
    integrity = verify(root)
    results = []
    for asset in json_read(root / 'manifest.json')['assets']:
        base = root / 'assets' / asset['id']
        meta = asset['metadata']
        files = {f['path'] for f in asset['files']}
        checks, warnings, errors = [], [], []
        def output(name):
            require(isinstance(name, str) and name in files, f'Unlisted output reference: {name}')
            return base / name
        def image_info(name):
            with Image.open(output(name)) as im:
                im.load()
                return {'size': list(im.size), 'mode': im.mode}
        def check_bounds(actual, expected):
            for k in ('min','max','size','center'):
                require(np.allclose(actual[k], expected[k], rtol=2e-6, atol=2e-6), f'Model bounds mismatch: {k}')
        try:
            kind = meta['type']
            if kind == 'model':
                actual = inspect(output(meta['file']))
                check_bounds(actual['bounds'], meta['bounds'])
                for key in ('scene_triangles','vertices','skins','clips'):
                    if key in meta.get('metrics', {}):
                        require(actual[key] == meta['metrics'][key], f'Model metric mismatch: {key}')
                if 'cad_source_bounds' in meta:
                    expected = meta['cad_source_bounds']
                    for key in ('min','max'):
                        require(np.allclose(actual['bounds'][key], expected[key], rtol=0, atol=max(expected['tolerance_m']*2, 2e-6)), 'CAD source bounds mismatch: '+key)
                checks.append({'model': actual})
                if 'composition' in meta:
                    from .composition import audit_composition
                    checks.append({'composition':audit_composition(output(meta['file']),meta['composition'])})
                if 'material_layout' in meta:
                    from .glb import read
                    from .surface_binding import _records
                    surface_doc,blob=read(output(meta['file']))
                    layout=meta['material_layout']
                    _records(surface_doc,blob,layout['node'],layout['slots'],{})
                    checks.append({'solid_material_slots_audited':len(layout['slots'])})
                if 'organic_authoring' in meta:
                    from .organic_authoring import audit_organic
                    checks.append({'organic_authoring':audit_organic(base,meta)})
                if 'solid_authoring' in meta:
                    history=meta['solid_authoring']['operations']
                    for op in history:
                        if not op['volume_changed']:warnings.append(f"Solid Boolean operation {op['index']} has no measured volume change; review intended result")
                    if meta['solid_authoring']['tessellation']['flat_normal_fallback_triangles']:
                        warnings.append('CAD tessellation used local flat-normal fallback; review shading')
                warnings.extend(actual['warnings'])
                previous = None
                for lod in meta.get('lods', []):
                    m = inspect(output(lod['file']))
                    check_bounds(m['bounds'], lod['bounds'])
                    require(m['scene_triangles'] == lod['triangles'], 'LOD triangle count mismatch')
                    require(previous is None or m['scene_triangles'] < previous, 'LOD triangle count does not decrease')
                    previous = m['scene_triangles']
                if 'motion_contract' in meta:
                    from .motion_quality import review_motion
                    c=meta['motion_contract'];r=review_motion(output(meta['file']),c['clip'],c['checks'],c['samples'],c['nodes'])
                    checks.append({'motion_contract':r['checks']})
                    if not r['passed']:
                        require(not c['strict'],'Strict motion contract failed')
                        warnings.append('Sampled motion contract failed; review trajectory/contact limits')
                if 'hierarchical_binding' in meta:
                    from .animation_review import world
                    from .glb import read
                    from .animation_tools import names
                    d,_=read(output(meta['file']));m=world(d);lookup=names(d);c=meta['hierarchical_binding']
                    require(all(n in lookup and np.allclose(m[lookup[n]],f,atol=2e-6,rtol=2e-6) for n,f in zip(c['joint_names'],c['world_frames'])),'Hierarchical rig joint frame mismatch')
                    parents={j:i for i,n in enumerate(d['nodes']) for j in n.get('children',[])}
                    require(all(parents.get(lookup[n])==(None if par<0 else lookup[c['joint_names'][par]]) for n,par in zip(c['joint_names'],c['parents'])),'Hierarchical rig parent mismatch')
                    checks.append({'hierarchical_joint_frames':len(c['joint_names'])})
                if actual['skins']:
                    from .character_assets import audit as skin_audit
                    checks.append({'skin': skin_audit(output(meta['file']))['max_weight_sum_error']})
            elif kind == 'material':
                require({'basecolor','orm'} <= set(meta['maps']), 'Missing PBR maps')
                for role, name in meta['maps'].items():
                    info = image_info(name)
                    require(info['size'] == meta['size'], f'Material map size mismatch: {role}')
                    if role in ('orm','normal'):
                        require(info['mode'] == 'RGB', f'{role} must be RGB')
                    if role == 'normal':
                        with Image.open(output(name)) as im:
                            n = np.asarray(im, dtype=np.float32)/127.5-1
                            err = float(np.max(np.abs(np.linalg.norm(n,axis=-1)-1)))
                            checks.append({'normal_max_length_error':err})
                            if err > .03: warnings.append('Nonunit normal map vectors')
                    checks.append({role: info})
                if 'height' in meta:
                    info = image_info(meta['height']['file'])
                    require(info['size']==meta['size'] and info['mode'] in ('I;16','I'), 'Height map mismatch')
                for name in meta.get('masks', []):
                    require(image_info(name)['size']==meta['size'], 'Mask size mismatch')
                if 'material_contract' in meta:
                    from .universal_material import verify_material_contract
                    checks.append({'material_contract':verify_material_contract(base,meta)})
                    warnings.extend(meta.get('surface_authoring',{}).get('warnings',[]))
                    warnings.extend(meta.get('material_optimization',{}).get('warnings',[]))
            elif kind in ('flipbook','sprite_atlas','sprite','texture'):
                info = image_info(meta['file'])
                expected = meta.get('size', meta.get('after_size'))
                require(expected is None or info['size']==expected, 'Image dimensions mismatch')
                checks.append({'image':info})
                if kind in ('flipbook','sprite_atlas'):
                    rects = meta.get('frames', meta.get('sprites', []))
                    require(rects, 'Empty atlas')
                    require(info['mode']=='RGBA', 'Atlas must be RGBA')
                    w,h=info['size']; used=[]
                    for rect in rects:
                        x,y,rw,rh=rect['xywh']
                        require(all(type(v) is int for v in (x,y,rw,rh)) and x>=0 and y>=0 and rw>0 and rh>0 and x+rw<=w and y+rh<=h,'Atlas rectangle outside image')
                        require(not any(x<a+c and x+rw>a and y<b+d and y+rh>b for a,b,c,d in used), 'Overlapping atlas rectangles')
                        if 'uv_top_left' in rect:
                            require(np.allclose(rect['uv_top_left'], [x/w,y/h,(x+rw)/w,(y+rh)/h], rtol=0, atol=1e-7), 'Atlas UV mismatch')
                        used.append((x,y,rw,rh))
                    for view in meta.get('views',{}).values():
                        require(image_info(view['file']) == info, 'Alternate view mismatch')
                        if 'emission' in view:
                            em=image_info(view['emission']);require(em['size']==info['size'] and em['mode']=='RGB','Emission map mismatch')
                    checks.append({'atlas_rectangles':len(used)})
                    if 'fluid_authoring' in meta:
                        from .fluid_authoring import audit_fluid
                        details, notes = audit_fluid(base,meta,output)
                        checks.append({'fluid_authoring':details}); warnings.extend(notes)
                    if 'atlas_contract' in meta:
                        from .vfx_atlas_contract import _audit_atlas
                        details,notes=_audit_atlas(base,meta)
                        checks.append({'vfx_atlas':details});warnings.extend(notes)
                    if 'effect_authoring' in meta:
                        from .effect_composition import audit_effect
                        details, notes = audit_effect(base,meta)
                        checks.append({'effect_authoring':details}); warnings.extend(notes)
            elif kind == 'audio':
                from scipy.io import wavfile
                takes = meta.get('takes', []) or [{'file':meta['file']}]
                stem_files={stem['file']:stem for group in meta.get('stems',[]) for stem in group['stems']}
                takes=[*takes,*stem_files.values()]
                for take in takes:
                    p=output(take['file'])
                    if p.suffix.lower() != '.wav':
                        # Stream actual decoded samples; do not infer PCM equality or SNR
                        # from a self-contained export without the original source.
                        if p.suffix.lower() not in ('.flac','.ogg'):
                            warnings.append('Unsupported compressed audio: integrity only'); continue
                        try: import soundfile as sf
                        except ImportError:
                            warnings.append('Compressed audio: optional libsndfile decoder unavailable; integrity only')
                        else:
                            try:
                                with sf.SoundFile(p) as stream:
                                    require(stream.format==('FLAC' if p.suffix.lower()=='.flac' else 'OGG'), 'Compressed audio container mismatch')
                                    require(p.suffix.lower()!='.ogg' or stream.subtype=='VORBIS','Expected Ogg Vorbis')
                                    require(stream.channels in (1,2) and stream.samplerate>0,'Invalid compressed audio format')
                                    count=0;peak=0.
                                    for block in stream.blocks(blocksize=65536,dtype='float64',always_2d=True):
                                        require(np.isfinite(block).all(),'Nonfinite compressed audio samples');count+=len(block);peak=max(peak,float(np.max(np.abs(block))))
                                    require(count>0 and count==stream.frames,'Compressed audio decoded frame mismatch')
                                    require(count==meta.get('decoded_frames',count) and count==meta.get('frames',count) and stream.channels==meta.get('channels',stream.channels) and stream.samplerate==meta.get('sample_rate',stream.samplerate),'Compressed audio metadata mismatch')
                                    if p.suffix.lower()=='.flac' and 'bits' in meta:require(stream.subtype==f"PCM_{meta['bits']}",'FLAC bit depth mismatch')
                                    checks.append({'audio':p.name,'rate':stream.samplerate,'channels':stream.channels,'frames':count,'peak':peak,'decoder':'libsndfile','source_pcm_comparison':'not repeated'})
                            except RuntimeError as e:raise AssetError(f'Compressed audio decode failed: {e}') from e
                        if meta.get('decoder_warning'): warnings.append(meta['decoder_warning'])
                        continue
                    rate, samples=wavfile.read(p)
                    require(len(samples)>0 and np.isfinite(samples).all(), 'Invalid audio samples')
                    channels=1 if samples.ndim==1 else samples.shape[1]
                    require(channels in (1,2), 'Invalid channel count')
                    require(take.get('channels',channels)==channels and meta.get('rate',rate)==rate, 'Audio metadata mismatch')
                    if take['file'] in stem_files:
                        import wave
                        with wave.open(str(p),'rb') as wav:require(wav.getsampwidth()*8==take['bits'] and len(samples)==take['frames'],'Audio stem frame/bit depth mismatch')
                    if 'duration_s' in take:
                        require(abs(len(samples)/rate-take['duration_s']) <= 1/rate, 'Audio duration mismatch')
                    if samples.dtype.kind=='i':
                        peak=float(np.max(np.abs(samples.astype(float))))/float(2**(samples.dtype.itemsize*8-1))
                    else: peak=float(np.max(np.abs(samples)))
                    if peak>=1: warnings.append(f'Full-scale samples: {p.name}')
                    check={'audio':p.name,'rate':rate,'channels':channels,'frames':len(samples),'peak':peak}
                    if 'loudness' in take:
                        from .audio_loudness import loudness
                        from .audio_dsp import read_source, metrics
                        import wave
                        with wave.open(str(p),'rb') as wav:require(wav.getsampwidth()*8==take['bits'],'Audio PCM bit-depth mismatch')
                        decoded=read_source(p);actual=loudness(decoded);contract=take['loudness'];m=metrics(decoded,meta.get('loop',False));expected=contract['output_loudness']['integrated_lufs'];value=actual['integrated_lufs']
                        require((expected is None and value is None) or (expected is not None and value is not None and abs(expected-value)<.001),'Measured loudness mismatch')
                        require(m['estimated_true_peak_dbtp']<=contract['peak_ceiling_dbtp']+.001,'Audio peak ceiling exceeded')
                        target=contract['target_lufs'];reached=None if target is None else value is not None and abs(value-target)<=contract['tolerance_lu']
                        require(reached==contract['target_reached'],'Loudness target status mismatch')
                        if reached is False:warnings.append(f'Loudness target not reached: {p.name}; peak ceiling preserved')
                        check.update(loudness=actual,estimated_true_peak_dbtp=m['estimated_true_peak_dbtp'],target_reached=reached)
                    checks.append(check)
            else: warnings.append(f'No type-specific QA for {kind}')
            if 'report' in meta: output(meta['report'])
        except (AssetError, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError, RuntimeError) as e:
            errors.append(str(e))
        results.append({'id':asset['id'],'kind':asset['kind'],'status':'error' if errors else 'review' if warnings else 'pass','errors':errors,'warnings':warnings,'checks':checks,'artistic_approval':'not assessed'})
    return {'integrity':integrity,'assets':results,'summary':{s:sum(r['status']==s for r in results) for s in ('pass','review','error')},'limitations':['Technical QA only; not full glTF conformance, PBR rendering, listening or target-engine validation.']}
