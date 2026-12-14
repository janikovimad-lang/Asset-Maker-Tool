"""One read-only, relocatable technical review of a verified AMT build."""
from pathlib import Path
import shutil, tempfile
import numpy as np
from PIL import Image, ImageDraw
from .common import require, json_read, json_write, sha
from .publication import fresh_preview, publish_directory
from .quality import audit
from .quality_metrics import file_metrics, metric_changes
from .geometry_review import load_model, contact_sheet, pose_sheet
from . import __version__


def timeline(base, meta, out):
    with Image.open(base/meta['file']) as im:
        data=[]
        for i,r in enumerate(meta['frames']):
            x,y,w,h=r['xywh'];a=np.asarray(im.crop((x,y,x+w,y+h)).convert('RGBA'))[:,:,3]/255
            data.append({'index':i,'time_s':i/meta['fps'],'alpha_mean':float(a.mean()),'coverage_alpha_gt_0_1':float((a>.1).mean()),'max_alpha':float(a.max())})
    w,h=720,230;sheet=Image.new('RGB',(w,h),'#101820');d=ImageDraw.Draw(sheet);d.text((12,8),'Flipbook alpha timeline | coverage > 0.1 / mean alpha',fill='white');d.rectangle((45,30,w-20,h-34),outline='#6d8190')
    for key,color in [('coverage_alpha_gt_0_1','#64b9d1'),('alpha_mean','#e4b36b')]:
        pts=[(45+i*(w-65)/max(1,len(data)-1),h-34-r[key]*(h-64)) for i,r in enumerate(data)];d.line(pts,fill=color,width=2)
    d.text((45,h-25),'0 s',fill='white');d.text((w-105,h-25),f'{len(data)/meta["fps"]:.3f} s',fill='white');sheet.save(out)
    return {'fps':meta['fps'],'duration_s':len(data)/meta['fps'],'frames':data,'limitations':['Alpha statistics are not brightness, artistic quality or temporal coherence.']}


def quality_report(root,out,*,previews=True,animation_samples=17,ids=None):
    root=Path(root).resolve();out=fresh_preview(out);require(not out.is_relative_to(root) and not root.is_relative_to(out),'Choose report outside build')
    from .common import integer
    animation_samples=integer(animation_samples,'animation_samples',2,121)
    qa=audit(root);manifest=json_read(root/'manifest.json');byqa={a['id']:a for a in qa['assets']}
    requested=[a['id'] for a in manifest['assets']] if ids is None else list(ids)
    require(requested and len(set(requested))==len(requested) and set(requested)<=set(byqa),'Invalid review selection')
    out.parent.mkdir(parents=True,exist_ok=True);stage=Path(tempfile.mkdtemp(prefix='.amt-quality-',dir=out.parent));results=[]
    try:
        if previews and not qa['summary']['error']:
            from .review import review
            # Existing contact sheets are separate from all published asset files.
            review(root,stage/'images',ids=requested)
        for asset in manifest['assets']:
            name=asset['id']
            if name not in requested:continue
            meta=asset['metadata'];base=root/'assets'/name;dest=stage/'previews'/name;dest.mkdir(parents=True);files=[];warnings=[];links={};details={}
            def attempt(label,fn):
                try:return fn()
                except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError,ImportError,AttributeError) as exc:
                    warnings.append({'operation':label,'message':str(exc)});return None
            def link(key,p):
                if p.is_file(): links[key]=p.relative_to(stage).as_posix()
            for f in asset['files']:
                p=base/f['path'];metrics=attempt(f['path'],lambda p=p:file_metrics(p))
                if metrics and metrics.get('metric_warning'): warnings.append({'operation':f['path'],'message':metrics['metric_warning']})
                files.append({'path':f['path'],'bytes':f['bytes'],'sha256':f['sha256'],'metrics':metrics})
            if byqa[name]['status']!='error':
                if meta['type']=='model':
                    p=base/meta['file'];model=attempt('model geometry',lambda:load_model(p)) if previews else None
                    if model is not None:
                        q=dest/'geometry.png';details['geometry']=attempt('geometry preview',lambda:contact_sheet(model[2],model[2],q));link('geometry',q)
                        for level in meta.get('lods',[]):
                            if level['file']==meta['file']:continue
                            k=f'lod{level["level"]}';q=dest/(k+'.png');other=base/level['file']
                            details[k]=attempt(k,lambda:contact_sheet(model[2],load_model(other)[2],q));link(k,q)
                    from .glb import read
                    d=attempt('animation metadata',lambda:read(p)[0])
                    if d and d.get('animations'):
                        from .animation_review import inspect_animation
                        details['animation']=attempt('animation inspection',lambda:inspect_animation(p,samples=animation_samples))
                        if previews:
                            q=dest/'poses.png';details['poses']=attempt('pose preview',lambda:pose_sheet(p,q));link('poses',q)
                    if 'motion_contract' in meta:
                        from .motion_quality import review_motion,trajectory_preview,motion_preview
                        c=meta['motion_contract'];r=attempt('motion contract',lambda:review_motion(p,c['clip'],c['checks'],c['samples'],c['nodes']));details['motion_contract']=r
                        if r and previews and r['trajectories']:
                            q=dest/'trajectory.png';attempt('trajectory preview',lambda:trajectory_preview(r,q));link('trajectory',q)
                        if r and previews:
                            q=dest/'motion.gif';details['motion_preview']=attempt('motion GIF',lambda:motion_preview(p,c['clip'],q,c['nodes']));link('motion',q)
                if meta['type']=='material':
                    details['maps']=meta.get('maps',{})
                    details['height']=meta.get('height')
                    if previews:
                        from .material_diagnostics import surface_preview
                        q=dest/'surface.png';details['surface_preview']=attempt('CPU material preview',lambda:surface_preview(base,meta,q));link('surface',q)
                        if asset['kind']=='material.optimize':
                            src=next((x for x in manifest['assets'] if x['id']==meta['material_optimization']['source_material']),None)
                            if src is not None:
                                from .material_diagnostics import comparison_preview
                                q=dest/'before_after.png';details['material_before_after']=attempt('material before/after',lambda:comparison_preview(root/'assets'/src['id'],src['metadata'],base,meta,q));link('material_before_after',q)
                if previews and meta['type'] in ('material','texture','sprite','sprite_atlas','flipbook'):
                    link('contact_sheet',stage/'images'/f'{name}.png')
                if meta['type']=='flipbook':
                    if previews:
                        from .vfx_preview import preview
                        for bg in ('dark','light'):
                            q=dest/(bg+'.gif');attempt('flipbook '+bg,lambda:preview(base,q,bg));link(bg,q)
                        roles=meta.get('atlas_contract',{}).get('roles',{})
                        if 'emission' in roles:
                            for role in ('alpha','emission',*(['split'] if 'surface' in roles else [])):
                                q=dest/(role+'.gif')
                                attempt('flipbook '+role,lambda:preview(base,q,channel=role))
                                link(role,q)
                        q=dest/'timeline.png';details['timeline']=attempt('alpha timeline',lambda:timeline(base,meta,q));link('timeline',q)
                if previews and 'fluid_authoring' in meta:
                    from .fluid_review import render_preview
                    q=dest/'liquid.gif';details['fluid_preview']=attempt('liquid mesh and atlas preview',lambda:render_preview(base,meta,q));link('liquid',q)
                if previews and 'effect_authoring' in meta and 'views' in meta:
                    def emission_sheet():
                        rects=meta.get('frames',meta.get('sprites')); chosen=np.linspace(0,len(rects)-1,min(12,len(rects)),dtype=int)
                        sheet=Image.new('RGB',(6*132,((len(chosen)+5)//6)*152),'#151b22');draw=ImageDraw.Draw(sheet)
                        with Image.open(base/meta['views']['front']['emission']) as im:
                            for j,k in enumerate(chosen):
                                x,y,w,h=rects[int(k)]['xywh'];tile=im.crop((x,y,x+w,y+h));tile.thumbnail((128,128));pos=(j%6*132+2,j//6*152+2);sheet.paste(tile,pos);draw.text((pos[0],pos[1]+130),f'Frame {k}',fill='white')
                        sheet.save(dest/'emission.png');return {'sampled_indices':chosen.tolist(),'encoding':meta['emission_encoding']}
                    details['emission_preview']=attempt('isolated emission preview',emission_sheet);link('emission',dest/'emission.png')
                if meta['type']=='audio':
                    from .audio_review import inspect_audio,preview
                    for n,t in enumerate(meta.get('takes',[]) or [{'file':meta['file']}]):
                        p=base/t['file']
                        if p.suffix.lower()!='.wav':continue
                        loop=bool(t.get('loop',meta.get('loop',False)));key=f'audio_{n}'
                        details[key]=attempt(key,lambda:inspect_audio(p,loop));
                        if details[key]:details[key].pop('file',None)
                        if previews:
                            q=dest/(key+'.png');attempt(key+' preview',lambda:preview(p,q,loop));link(key,q)
                if meta.get('report'):
                    details['authoring_report']=attempt('authoring report',lambda:json_read(base/meta['report']))
                # Explicit same-build model provenance comparisons, never infer from filenames.
                if asset['kind'] in ('model.optimize','animation.reduce') and len(asset['depends'])==1:
                    src=next((x for x in manifest['assets'] if x['id']==asset['depends'][0]),None)
                    if src and src['metadata']['type']=='model':
                        source= root/'assets'/src['id']/src['metadata']['file'];target=base/meta['file']
                        def comparison():
                            from .target_optimization import compare_files
                            comparison_dir=dest/'comparison'
                            if previews:comparison_dir.mkdir()
                            r=compare_files(source,target,comparison_dir if previews else None)
                            if 'preview' in r:link('before_after',comparison_dir/r['preview']);r['preview']=links['before_after']
                            if 'animation_preview' in r:link('before_after_poses',comparison_dir/r['animation_preview']);r['animation_preview']=links['before_after_poses']
                            for key in ('preview_warning','animation_preview_warning'):
                                if key in r: warnings.append({'operation':'before_after','message':r[key]})
                            return r
                        details['before_after']=attempt('before/after',comparison)
            results.append({'id':name,'recipe':asset['kind'],'type':meta['type'],'dependencies':asset['depends'],'total_bytes':asset['bytes'],'files':files,'metadata':meta,'qa':byqa[name],'details':details,'previews':links,'review_warnings':warnings})
        report={'schema':1,'amt_version':__version__,'build_manifest_sha256':sha(root/'manifest.json'),'selected':requested,'integrity':qa['integrity'],'qa_summary':qa['summary'],'review_summary':{'assets':len(results),'with_review_warnings':sum(bool(a['review_warnings']) for a in results),'preview_files':sum(len(a['previews']) for a in results)},'assets':results,'artistic_approval':'not assessed','limitations':['Technical audit does not certify artistic quality or engine import. Orthographic wireframes are not PBR renders. Animation checks sample discrete poses; no listening performed. File metrics are measured independently where supported.']}
        json_write(stage/'quality-report.json',report)
        lines=['# AMT production review','',f'Build manifest SHA-256: `{report["build_manifest_sha256"]}`','',f'Technical QA (full build): {qa["summary"]}','', 'Technical review only. No artistic approval. See `quality-report.json` for actual metrics and warnings.','']
        for a in results:
            lines += [f'## {a["id"]} — {a["recipe"]}',f'{a["total_bytes"]:,} bytes (all asset files); QA: {a["qa"]["status"].upper()}','']
            for key, path in a['previews'].items():lines.append(f'- [{key}]({path})')
            for w in a['qa']['warnings']+a['qa']['errors']:lines.append(f'- QA: {w}')
            for w in a['review_warnings']:lines.append(f'- Review unavailable: {w["operation"]}: {w["message"]}')
            lines.append('')
        (stage/'index.md').write_text('\n'.join(lines),encoding='utf-8');publish_directory(stage,out);return {'directory':str(out),**report}
    finally:
        if stage.exists():shutil.rmtree(stage)
