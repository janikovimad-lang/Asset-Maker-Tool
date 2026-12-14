"""Reproducible selected-asset authoring workflow; never ships the AMT runtime."""
from pathlib import Path
import shutil, tempfile
from .preflight_checks import _analyze
from .common import require, json_write, sha
from .project import plan, build, package, selected_order, ProjectDocument
from .registry import available
from .catalog import parameter_issues
from .quality import audit
from . import __version__
from .publication import publish_directory


def preflight(file, ids=None):
    _, order, reg=plan(file)
    requested,order=selected_order(order,ids)
    from .contracts import dependency_contract_issues, output_family
    kinds={a['id']:a['kind'] for a in order}
    entries=[]
    for a in order:
        issues=parameter_issues(a['kind'],a['params'])
        # Only unambiguous top-level model dependency links are checked here.
        for key in ('asset','motion_asset'):
            if key in a['params'] and a['kind'].split('.')[0] in ('model','rig','animation'):
                val=a['params'][key]
                if not isinstance(val,str) or val not in a.get('depends',[]): issues.append(f'{key} must name a declared dependency')
        if a['kind']=='model.compose':
            from .composition import dependency_issues
            issues.extend(dependency_issues(a['params'],a.get('depends',[])))
        if a['kind']=='model.organic':
            from .organic_authoring import dependency_issues
            issues.extend(dependency_issues(a['params'],a.get('depends',[])))
        if a['kind']=='material.compose':
            from .universal_material import dependency_issues
            issues.extend(dependency_issues(a['params'],a.get('depends',[])))
        if a['kind']=='fluid.compose' and 'material_asset' in a['params']:
            if a['params']['material_asset'] not in a.get('depends',[]):issues.append('material_asset must name a declared dependency')
        if a['kind']=='material.optimize' and 'material' in a['params']:
            if a['params']['material'] not in a.get('depends',[]):issues.append('material must name a declared dependency')
        if a['kind'] in ('audio.compose','audio.loudness'):
            from .audio_composition import dependency_issues
            issues.extend(dependency_issues(a['params'],a.get('depends',[])))
        contract_issues=dependency_contract_issues(a,kinds)
        diagnostics,estimates=_analyze(a['kind'],a['params'])
        issues=list(dict.fromkeys(issues+contract_issues+[f"{d['path']}: {d['message']}" for d in diagnostics]))
        required=reg[a['kind']].optional
        if a['kind']=='model.organic' and a['params'].get('fusion'):
            required=(*required,'blender_executable')
        missing=[m for m in required if not available(m)]
        entries.append({'id':a['id'],'kind':a['kind'],'depends':a.get('depends',[]),'output_family':output_family(a['kind']),'issues':issues,'diagnostics':diagnostics,'estimates':estimates,'missing_backends':missing})
    return {'ready':not any(e['issues'] or e['missing_backends'] for e in entries),'selected':requested,'build_order':entries,'limitations':['Checks top-level keys, common conditional requirements, declared dependency families at known reference positions and detected backends. Estimates cover organic input geometry across all LODs and scalar field texels for composed materials. Source contents, remaining nested constraints, final output budgets, compatibility and quality are deferred to build/audit.']}


def deliver(file,target,ids=None,strict=False,include_dependencies=False, *, quality_report_enabled=False):
    """Publish an atomic directory: authoring build + QA + selected ZIP + report."""
    target=Path(target).absolute();require(not target.exists() and not target.is_symlink(),'Output already exists; choose a fresh directory')
    compiled=isinstance(file,ProjectDocument)
    file=file if compiled else ProjectDocument.from_file(file)
    pf=preflight(file,ids)
    require(pf['ready'], 'Preflight failed: '+str([x for x in pf['build_order'] if x['issues'] or x['missing_backends']]))
    target.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix='.amt-deliver-',dir=target.parent))
    try:
        profile=[]
        manifest=build(file,temp/'build',selected_ids=pf['selected'],profile=profile)
        qa=audit(temp/'build'); require(qa['summary']['error']==0,'Technical audit failed: '+str([a['id'] for a in qa['assets'] if a['status']=='error']))
        require(not strict or qa['summary']['review']==0,'Strict delivery rejected technical review warnings')
        ids_out=[a['id'] for a in manifest['assets']] if include_dependencies else pf['selected']
        pkg=package(temp/'build',temp/'assets.zip',ids_out)
        json_write(temp/'audit.json',qa)
        report={'amt_version':__version__,'project_sha256':manifest['project_sha256'],'preflight':pf,'build_profile':profile,'audit':qa['summary'],'strict':strict,'package':{'file':'assets.zip','ids':ids_out,'bytes':pkg['bytes'],'sha256':sha(temp/'assets.zip')},'artistic_approval':'not assessed','limitations':['Technical delivery, not artistic approval. Review previews, listen to audio and verify import in the chosen target. The build directory contains authoring intermediates; assets.zip contains only requested complete assets unless dependencies were explicitly included.']}
        if compiled:
            (temp/'compiled-project.json').write_bytes(file.content)
            report['compiled_project']='compiled-project.json'
            report['compiled_project_note']='Snapshot only; local source paths remain relative to the original source directory.'
        if quality_report_enabled:
            from .production_review import quality_report
            quality_report(temp/'build',temp/'quality')
            report['quality_report']='quality/quality-report.json'
        json_write(temp/'delivery.json',report)
        publish_directory(temp,target)
        return {'directory':str(target.resolve()),**report}
    finally:
        if temp.exists():shutil.rmtree(temp)
