"""Explicit optimization objectives; candidate selection remains an authoring decision."""
from pathlib import Path
import shutil, tempfile
from .common import require, number, integer, sha, json_read, json_write, Context, safe_relative
from .publication import fresh_preview, publish_directory, publish_file
from .quality_metrics import file_metrics, metric_changes
from .geometry_review import load_model, contact_sheet
from . import __version__

GOALS = ('bytes','triangles','texture_edge','animation_keys')


def compare_files(before, after, out=None):
    a,b=file_metrics(before),file_metrics(after)
    require(a['type']==b['type'] and a['type'] in ('model','audio','image'),'Comparable model, image or audio files required')
    result={'before':a,'after':b,'changes':metric_changes(a,b),'artistic_approval':'not assessed'}
    if a['type']=='model' and out is not None:
        try:
            _,_,x=load_model(before);_,_,y=load_model(after)
            result['silhouette']=contact_sheet(x,y,Path(out)/'geometry.png');result['preview']='geometry.png'
        except (ValueError,TypeError,KeyError,IndexError,OSError) as exc:
            result['preview_warning']=str(exc)
    if a['type']=='model' and (a['clips'] or b['clips']) and out is not None:
        try:
            from .geometry_review import compare_animation
            result['animation_review']=compare_animation(before,after,Path(out)/'animation.png');result['animation_preview']='animation.png'
        except (ValueError,TypeError,KeyError,IndexError,OSError) as exc:
            result['animation_preview_warning']=str(exc)
    if a['type'] in ('image','audio') and out is not None:
        try:
            from . import media_comparison
            fn=media_comparison.images if a['type']=='image' else media_comparison.audio
            result['media_review']=fn(before,after,Path(out)/'media.png');result['preview']='media.png'
        except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError,ImportError) as exc:
            result['preview_warning']=str(exc)
    return result


def assess(before, after, goal, maximum=None, constraints=None):
    value=after.get(goal); original=before.get(goal)
    require(original is not None,'Goal metric unavailable for source')
    changes=metric_changes(before,after); limits={**(constraints or {})}
    if maximum is not None: limits[goal]=min(maximum,limits.get(goal,maximum))
    checks={k:{'maximum':v,'actual':after.get(k),'met':after.get(k) is not None and after[k]<=v} for k,v in limits.items()}
    met=value is not None and value<=original and all(v['met'] for v in checks.values())
    return {'goal':goal,'before':original,'after':value,'improved':value is not None and value<original,'meets_constraints':met,'limits':checks,'changes':changes,'regressions':[k for k in GOALS if k in changes and changes[k]['delta']>0]}


def optimize_target(source, out, *, goal='bytes', maximum=None, max_bytes=None, max_triangles=None,
                    max_texture_edge=None, max_animation_keys=None, texture_size=None, role=None,
                    lod_ratio=None, rotation_tolerance=None, translation_tolerance=None, scale_tolerance=None,
                    audio_format='flac', vorbis_quality=None, license=None, previews=False, min_silhouette_iou=None):
    source=Path(source).resolve();out=fresh_preview(out);require(source.is_file(),'Missing source'); require(not source.is_relative_to(out),'Output must not contain source'); require(goal in GOALS,'Unknown goal')
    require(isinstance(license,str) and license.strip(),'Source license required')
    constraints={k:integer(v,k,0,2**53-1) for k,v in zip(GOALS,(max_bytes,max_triangles,max_texture_edge,max_animation_keys)) if v is not None}
    if maximum is not None:maximum=integer(maximum,'maximum',0,2**53-1)
    before=file_metrics(source);typ=before['type'];require(before.get(goal) is not None,'Requested goal is not measurable for source')
    require(all(before.get(k) is not None for k in constraints),'Constraint metric unavailable for source')
    require(typ in ('model','image','audio'),'Unsupported input')
    if min_silhouette_iou is not None:
        require(typ=='model','Silhouette threshold requires GLB'); min_silhouette_iou=number(min_silhouette_iou,'minimum silhouette IoU',0,1);previews=True
    require(typ!='audio' or source.suffix.lower()=='.wav','WAV source required for audio compression')
    require(typ=='model' or all(v is None for v in (lod_ratio,rotation_tolerance,translation_tolerance,scale_tolerance)), 'Geometry/animation options require GLB')
    require(typ in ('model','image') or texture_size is None,'Texture size requires GLB or PNG')
    require(role is None or typ=='image','Role is for standalone PNG only')
    require(texture_size is None or typ!='image' or role is not None,'Explicit texture role required for resizing')
    require(audio_format in ('flac','ogg'),'Invalid audio format')
    require(typ=='audio' or (audio_format=='flac' and vorbis_quality is None),'Audio options require WAV')
    require(audio_format=='ogg' or vorbis_quality is None,'Vorbis quality requires ogg')
    if texture_size is not None: texture_size=integer(texture_size,'texture size',16 if typ=='model' else 1,16384)
    if lod_ratio is not None: lod_ratio=number(lod_ratio,'lod ratio',.02,.95)
    tolerances={k:number(v,k,0,10 if k=='rotation_tol' else 1) for k,v in [('rotation_tol',rotation_tolerance),('translation_tol',translation_tolerance),('scale_tol',scale_tolerance)] if v is not None}
    out.parent.mkdir(parents=True,exist_ok=True);stage=Path(tempfile.mkdtemp(prefix='.amt-target-',dir=out.parent));rows=[]
    try:
        def candidate(name, suffix, operations, fn, loss):
            base=stage/name;base.mkdir();dest=base/('asset'+suffix)
            try:
                details=fn(dest);after=file_metrics(dest); decision=assess(before,after,goal,maximum,constraints)
                row={'id':name,'file':dest.relative_to(stage).as_posix(),'operations':operations,'loss_policy':loss,'metrics':after,'assessment':decision,'details':details,'status':'measured'}
                if previews:
                    comparison=compare_files(source,dest,base)
                    for key in ('preview','animation_preview'):
                        if key in comparison: comparison[key]=f'{name}/'+comparison[key]
                    row['comparison']=comparison
                if min_silhouette_iou is not None:
                    values=[v['iou'] for v in row.get('comparison',{}).get('silhouette',{}).get('views',[])]
                    actual=min(values) if len(values)==3 and all(v is not None for v in values) else None
                    ok=actual is not None and actual>=min_silhouette_iou
                    decision['silhouette_constraint']={'minimum':min_silhouette_iou,'actual_minimum':actual,'met':ok}
                    decision['meets_constraints']=decision['meets_constraints'] and ok
                rows.append(row)
            except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError,ImportError) as exc:
                shutil.rmtree(base);rows.append({'id':name,'operations':operations,'status':'failed','error':str(exc)})
        candidate('original',source.suffix.lower(),[],lambda d: shutil.copyfile(source,d) and {'source_copy':True},'unchanged')
        if typ=='model':
            from .glb_optimize import optimize
            candidate('compact','.glb',['model.optimize'],lambda d:optimize(source,d),'lossless core compaction')
            if texture_size is not None:
                candidate('textures','.glb',['model.optimize: resize embedded textures'],lambda d:optimize(source,d,max_texture_size=texture_size),'explicit lossy texture resize')
            if tolerances:
                candidate('animation','.glb',['animation.reduce'],lambda d:optimize(source,d,reduce_keys=True,**tolerances),'explicit local animation tolerances')
            if lod_ratio is not None:
                from .modeling_backend import lod
                def decimate(d):
                    with tempfile.TemporaryDirectory() as td:
                        meta=lod(Context(source.parent,Path(td),{}),{'source':source.name,'license':license,'ratios':[lod_ratio]}); raw=Path(td)/meta['lods'][1]['file']
                        report={'decimation':meta['lods'][1],'raw_decimated_bytes':raw.stat().st_size}
                        shutil.copyfile(raw,d)
                        return report
                # Run Blender only once; compact the measured candidate, if it exists.
                candidate('lod','.glb',['model.lod'],decimate,'explicit lossy geometry')
                raw=stage/'lod'/'asset.glb'
                if raw.is_file():candidate('lod-compact','.glb',['model.lod','model.optimize'],lambda d:optimize(raw,d),'explicit lossy geometry; lossless compaction')
        elif typ=='image':
            from .asset_optimize import texture
            def tex(d, resize=False):
                with tempfile.TemporaryDirectory() as td:
                    params={'source':source.name,'license':license,'role':role or 'data'}
                    if resize: params['max_size']=texture_size
                    meta=texture(Context(source.parent,Path(td),{}),params);shutil.copyfile(Path(td)/meta['file'],d);return meta
            candidate('compact','.png',['texture.optimize'],tex,'lossless pixels')
            if texture_size is not None: candidate('textures','.png',['texture.optimize: resize'],lambda d:tex(d,True),'explicit lossy resize')
        else:
            from .asset_optimize import audio
            def encode(d, fmt):
                with tempfile.TemporaryDirectory() as td:
                    params={'source':source.name,'license':license,'format':fmt}
                    if fmt=='ogg' and vorbis_quality is not None:params['quality']=vorbis_quality
                    meta=audio(Context(source.parent,Path(td),{}),params);shutil.copyfile(Path(td)/meta['file'],d);return meta
            candidate('flac','.flac',['audio.compress: FLAC'],lambda d:encode(d,'flac'),'lossless decoded PCM')
            if audio_format=='ogg':candidate('vorbis','.ogg',['audio.compress: Ogg Vorbis'],lambda d:encode(d,'ogg'),'explicit lossy codec')
        valid=[x for x in rows if x['status']=='measured' and x['assessment']['meets_constraints']]
        # Prefer actual improvement; break ties by bytes then stable order. No automatic selection.
        suggested=min(valid,key=lambda x:(x['metrics'][goal], x['metrics']['bytes'],x['id']!='original'))['id'] if valid else None
        result={'schema':1,'amt_version':__version__,'source':{'name':source.name,'license':license,'metrics':before},'goal':goal,'maximum':maximum,'constraints':constraints,'min_silhouette_iou':min_silhouette_iou,'candidates':rows,'suggested':suggested,'selection':None,'status':'candidate_available' if suggested else 'goal_unmet','limitations':['Suggestion is a numerical ranking only, not artistic approval. Candidate failures and side effects are retained. Lossy operations are opt-in. Files exclude metadata/report overhead.']}
        require(sha(source)==before['sha256'],'Source changed during optimization');json_write(stage/'optimization-report.json',result);publish_directory(stage,out);return {'directory':str(out),**result}
    finally:
        if stage.exists():shutil.rmtree(stage)


def record_selection(directory, candidate, reason, out):
    base=Path(directory).resolve();report=json_read(base/'optimization-report.json');require(isinstance(reason,str) and reason.strip(),'A selection reason is required')
    matches=[r for r in report['candidates'] if r['id']==candidate and r['status']=='measured'];require(len(matches)==1,'Unknown or failed candidate');r=matches[0];file=safe_relative(base,r['file']);require(sha(file)==r['metrics']['sha256'],'Candidate changed since measurement')
    dest=fresh_preview(out);require(dest.suffix.lower()=='.json','Selection output must be JSON');dest.parent.mkdir(parents=True,exist_ok=True)
    result={'schema':1,'candidate':candidate,'reason':reason,'file':r['file'],'sha256':r['metrics']['sha256'],'source_sha256':report['source']['metrics']['sha256'],'report_sha256':sha(base/'optimization-report.json'),'meets_constraints':r['assessment']['meets_constraints'],'artistic_approval':'not assessed'}
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        p=Path(td)/'selection.json';json_write(p,result);publish_file(p,dest)
    return result


def compare_assets(before,after,out):
    out=fresh_preview(out);out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.amt-compare-',dir=out.parent))
    try:
        result={'schema':1,'amt_version':__version__,**compare_files(before,after,stage)}
        json_write(stage/'comparison.json',result);publish_directory(stage,out);return {'directory':str(out),**result}
    finally:
        if stage.exists():shutil.rmtree(stage)
