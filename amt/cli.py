"""Small AI-facing CLI, JSON responses; no implicit network or installation."""
import argparse, json, sys, importlib.util, shutil, platform
from wave import Error as WaveError
from pathlib import Path
from . import __version__
from .registry import recipes, available
from .common import AssetError, require
from .project import plan, build, verify, package

def main(argv=None):
    p = argparse.ArgumentParser(prog='amt', description='Offline engine-neutral asset authoring')
    p.add_argument('--version', action='version', version=__version__)
    sub = p.add_subparsers(dest='command', required=True)
    overview = sub.add_parser('overview', help='Discover recipes and commands by purpose or parameter')
    overview.add_argument('--query', help='Case-insensitive English terms, parameter or recipe name')
    overview.add_argument('--operations', action='store_true', help='Search Python operations only, without recipe inventory')
    overview.add_argument('--limit',type=int,default=20,help='Maximum Python operation search results')
    listing = sub.add_parser('list')
    listing.add_argument('--prefix', help='Filter recipe name prefix')
    listing.add_argument('--available', action='store_true', help='Only recipes with detected backends')
    qa = sub.add_parser('audit')
    qa.add_argument('directory')
    d = sub.add_parser('describe')
    d.add_argument('kind')
    d.add_argument('--brief', action='store_true', help='Only original parameter hints')
    c = sub.add_parser('catalog', help='Detailed machine-readable recipe reference')
    c.add_argument('--prefix')
    pf = sub.add_parser('preflight', help='Check selected manifest structure and backend availability')
    pf.add_argument('project')
    pf.add_argument('--ids', nargs='+')
    delivery = sub.add_parser('deliver', help='Build, audit and package selected assets')
    delivery.add_argument('project')
    delivery.add_argument('--out', required=True)
    delivery.add_argument('--ids', nargs='+')
    delivery.add_argument('--strict', action='store_true')
    delivery.add_argument('--include-dependencies', action='store_true')
    delivery.add_argument('--quality-report', action='store_true', help='Include technical review and previews outside final ZIP')
    qr = sub.add_parser('quality-report', help='Unified technical metrics and review previews')
    qr.add_argument('directory'); qr.add_argument('--out', required=True); qr.add_argument('--ids', nargs='+')
    qr.add_argument('--no-previews', action='store_true'); qr.add_argument('--animation-samples', type=int, default=17)
    opt = sub.add_parser('optimize-target', help='Measure candidate variants against an explicit optimization goal')
    opt.add_argument('file'); opt.add_argument('--out', required=True); opt.add_argument('--license', required=True)
    opt.add_argument('--goal', choices=('bytes','triangles','texture_edge','animation_keys'), required=True)
    for flag in ('maximum','max-bytes','max-triangles','max-texture-edge','max-animation-keys','texture-size'):
        opt.add_argument('--'+flag, type=int)
    for flag in ('lod-ratio','rotation-tolerance','translation-tolerance','scale-tolerance','vorbis-quality'):
        opt.add_argument('--'+flag, type=float)
    opt.add_argument('--role', choices=('color','normal','data'));opt.add_argument('--audio-format', choices=('flac','ogg'), default='flac')
    opt.add_argument('--previews',action='store_true');opt.add_argument('--min-silhouette-iou',type=float)
    compare = sub.add_parser('compare-assets', help='Compare two existing files without changing them')
    compare.add_argument('before'); compare.add_argument('after');compare.add_argument('--out',required=True)
    select = sub.add_parser('select-variant', help='Record an explicit selection and rationale')
    select.add_argument('directory');select.add_argument('candidate');select.add_argument('--reason',required=True);select.add_argument('--out',required=True)
    caps=sub.add_parser('capabilities',help='Recipe catalog with declared output families and available backends');caps.add_argument('--prefix')
    wc=sub.add_parser('workflow-compile',help='Expand reusable data-only templates to schema-1 manifest');wc.add_argument('workflow');wc.add_argument('--out')
    wp=sub.add_parser('workflow-plan',help='Expand workflow and preflight selected dependency closure');wp.add_argument('workflow');wp.add_argument('--ids',nargs='+')
    wd=sub.add_parser('workflow-deliver',help='Expand and deliver with existing atomic pipeline');wd.add_argument('workflow');wd.add_argument('--out',required=True);wd.add_argument('--ids',nargs='+');wd.add_argument('--strict',action='store_true');wd.add_argument('--include-dependencies',action='store_true');wd.add_argument('--quality-report',action='store_true')
    bi=sub.add_parser('bundle-inspect',help='Verified inventory of tracked asset files');bi.add_argument('directory')
    ac=sub.add_parser('asset-contract',help='Inspect verified on-disk roles and optionally sample a PNG frame or GLB clip')
    ac.add_argument('directory');ac.add_argument('asset');ac.add_argument('--role')
    ac.add_argument('--frame',type=int);ac.add_argument('--texel',type=int,nargs=2,metavar=('X','Y'));ac.add_argument('--clip')
    bridge = sub.add_parser('bridge', help='Plan or export selected role files for JavaScript, WebGL, WebGPU or Godot')
    bridge.add_argument('directory'); bridge.add_argument('--target', required=True, action='append', choices=('javascript','webgl','webgpu','godot')); bridge.add_argument('--out'); bridge.add_argument('--ids', nargs='+'); bridge.add_argument('--bindings', help='JSON alias to asset/roles mapping'); bridge.add_argument('--portable-scalars', action='store_true', help='Also export lossless RG packed 16-bit scalar maps (requires --out)')
    bridge.add_argument('--cache',help='Include a reactions.export directory in the runtime payload')
    bv = sub.add_parser('bridge-verify', help='Check exported bridge payload integrity'); bv.add_argument('directory')
    sub.add_parser('doctor')
    oi = sub.add_parser('optimization-inventory')
    oi.add_argument('directory')
    a = sub.add_parser('plan')
    a.add_argument('project')
    b = sub.add_parser('build')
    b.add_argument('project')
    b.add_argument('--out', required=True)
    v = sub.add_parser('verify')
    v.add_argument('directory')
    k = sub.add_parser('pack')
    k.add_argument('directory')
    k.add_argument('--out', required=True)
    k.add_argument('--ids', nargs='+', required=True)
    ci = sub.add_parser('character-inspect')
    ci.add_argument('file')
    ci.add_argument('--joints', nargs='*', default=[])
    ci.add_argument('--clips', nargs='*', default=[])
    ar = sub.add_parser('animation-inspect')
    ar.add_argument('file')
    ar.add_argument('--clip', help='Unique clip name or #index (zero-based)')
    ar.add_argument('--samples', type=int, default=17)
    mr = sub.add_parser('motion-inspect', help='Sample existing clip trajectories and optional motion limits')
    mr.add_argument('file');mr.add_argument('--clip',required=True);mr.add_argument('--nodes',nargs='*',default=[]);mr.add_argument('--samples',type=int,default=61);mr.add_argument('--checks',help='Local JSON array of motion checks');mr.add_argument('--strict',action='store_true')
    fi = sub.add_parser('fluid-inspect',help='Inspect exported liquid maps, mesh and integration contract');fi.add_argument('directory')
    g = sub.add_parser('inspect')
    g.add_argument('file')
    r = sub.add_parser('review')
    r.add_argument('directory')
    r.add_argument('--out', required=True)
    r2 = sub.add_parser('render')
    r2.add_argument('file')
    r2.add_argument('--out', required=True)
    r2.add_argument('--blender')
    r2.add_argument('--resolution', type=int, default=720)
    r2.add_argument('--samples', type=int, default=24)
    mp = sub.add_parser('material-preview')
    mp.add_argument('directory')
    mp.add_argument('--out', required=True)
    mp.add_argument('--blender')
    mp.add_argument('--resolution', type=int, default=384)
    mp.add_argument('--samples', type=int, default=16)
    mp.add_argument('--shape', choices=('sphere','plane'), default='sphere')
    mp.add_argument('--repeats', type=int, default=1)
    mp.add_argument('--light-angle', type=float, default=0)
    vp = sub.add_parser('vfx-preview')
    vp.add_argument('directory')
    vp.add_argument('--out', required=True)
    vp.add_argument('--background', choices=('dark','light','checker'), default='dark')
    vp.add_argument('--view', choices=('front','side','back'))
    vp.add_argument('--channel',choices=('beauty','alpha','emission','surface','split'),default='beauty')
    ai = sub.add_parser('audio-inspect')
    ai.add_argument('file')
    ai.add_argument('--loop', action='store_true')
    ac = sub.add_parser('audio-compare')
    ac.add_argument('first')
    ac.add_argument('second')
    ac.add_argument('--loop',action='store_true')
    ap = sub.add_parser('audio-preview')
    ap.add_argument('file')
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
    a2 = sub.add_parser('blender')
    a2.add_argument('--script', required=True)
    a2.add_argument('--out', required=True)
    a2.add_argument('--blender')
    from . import foley_cli
    foley_cli.register(sub)
    from . import studio_cli
    diag = sub.add_parser('diagnose',description='Review an asset, parameter mapping or catalogue coverage')
    diag.add_argument('path',nargs='?')
    diag.add_argument('--kind',default='auto')
    diag.add_argument('--reference')
    diag.add_argument('--loop',action='store_true')
    diag.add_argument('--detail',action='store_true')
    diag.add_argument('--coverage',action='store_true')
    diag.add_argument('--operation')
    diag.add_argument('--params')
    studio_cli.register(sub)
    args = p.parse_args(argv)
    try:
        if args.command in ('geometry','material','particles','events','destruction','layout','runtime','find'):
            print(json.dumps(studio_cli.run(args),separators=(',',':'),ensure_ascii=False))
            return 0
        if args.command == 'audio':
            print(json.dumps(foley_cli.run(args),separators=(',',':'),ensure_ascii=False))
            return 0
        if args.command == 'diagnose':
            from . import diagnostics
            if args.coverage:
                result=diagnostics.coverage()
                if not args.detail:result.pop("modules",None)
            elif args.params is not None:
                require(args.operation,'Supply --operation with --params')
                result=diagnostics.validate(args.operation,json.loads(args.params))
            else:
                require(args.path,'Supply an asset path, --coverage or --operation and --params')
                result=diagnostics.inspect(args.path,kind=args.kind,reference=args.reference,loop=args.loop,detail=args.detail,operation=args.operation)
            print(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False))
            return 0 if result.get('ok',True) else 1
        if args.command == 'overview':
            from .discovery import _overview, search_operations
            if args.operations:result=search_operations(args.query,limit=args.limit)
            else:
                result = _overview(sub.choices, args.query)
                if args.query:result['python_operations']=search_operations(args.query,limit=args.limit)
        elif args.command == 'list':
            result = [{'kind': v.name, 'summary': v.summary, 'optional_backends': v.optional} for v in recipes().values() if (not args.prefix or v.name.startswith(args.prefix)) and (not args.available or all(available(m) for m in v.optional))]
        elif args.command == 'audit':
            from .quality import audit
            result = audit(args.directory)
            if result['summary']['error']:
                print(json.dumps(result, indent=2, ensure_ascii=False))
                return 1
        elif args.command == 'describe':
            reg = recipes()
            if args.kind.startswith(('cli.','dsp.','gd.','js.','glsl.','wgsl.','gdshader.','recipe.')):
                from .discovery import contract
                result=contract(args.kind)
            elif args.kind in reg:
                rec = reg[args.kind]
                result = {'kind': rec.name, 'summary': rec.summary, 'params': rec.params, 'optional_backends': rec.optional}
                if not args.brief:
                    from .catalog import guide
                    result.update(guide(rec.name))
            else:
                require('.' in args.kind,'Unknown recipe or Python operation')
                from .discovery import describe_operation
                result=describe_operation(args.kind,brief=args.brief)
        elif args.command == 'catalog':
            from .catalog import catalog
            result = catalog(args.prefix)
        elif args.command == 'preflight':
            from .delivery import preflight
            result = preflight(args.project, args.ids)
            if not result['ready']:
                print(json.dumps(result, indent=2, ensure_ascii=False))
                return 1
        elif args.command == 'deliver':
            from .delivery import deliver
            result = deliver(args.project, args.out, args.ids, args.strict, args.include_dependencies, quality_report_enabled=args.quality_report)
        elif args.command == 'quality-report':
            from .production_review import quality_report
            result = quality_report(args.directory,args.out,previews=not args.no_previews,animation_samples=args.animation_samples,ids=args.ids)
            if result['qa_summary']['error']:
                print(json.dumps(result,indent=2,ensure_ascii=False));return 1
        elif args.command == 'optimize-target':
            from .target_optimization import optimize_target
            result = optimize_target(args.file,args.out,**{k:v for k,v in vars(args).items() if k not in ('command','file','out')})
            if result['status']=='goal_unmet':
                print(json.dumps(result,indent=2,ensure_ascii=False));return 1
        elif args.command == 'compare-assets':
            from .target_optimization import compare_assets
            result=compare_assets(args.before,args.after,args.out)
        elif args.command == 'select-variant':
            from .target_optimization import record_selection
            result=record_selection(args.directory,args.candidate,args.reason,args.out)
        elif args.command == 'capabilities':
            from .authoring import capabilities
            result=capabilities(args.prefix)
        elif args.command in ('workflow-compile','workflow-plan','workflow-deliver'):
            from .authoring import load_workflow
            wf=load_workflow(args.workflow)
            if args.command=='workflow-compile':
                doc=wf.compile()
                if args.out:doc.write(args.out)
                result=doc.data
            elif args.command=='workflow-plan':
                result=wf.preflight(args.ids)
                if not result['ready']:
                    print(json.dumps(result,indent=2,ensure_ascii=False));return 1
            else:result=wf.deliver(args.out,args.ids,strict=args.strict,include_dependencies=args.include_dependencies,quality_report_enabled=args.quality_report)
        elif args.command=='bundle-inspect':
            from .authoring import AssetBundle
            result=AssetBundle(args.directory).inventory()
        elif args.command=='asset-contract':
            from .authoring import AssetBundle
            result=AssetBundle(args.directory).contract(args.asset,role=args.role,frame=args.frame,texel=args.texel,clip=args.clip)
        elif args.command == 'bridge':
            from .integration import plan_bridge, export_bridge
            from .common import json_read
            bindings = json_read(args.bindings) if args.bindings else None
            opts = dict(ids=args.ids, bindings=bindings)
            require(not args.portable_scalars or args.out,'--portable-scalars requires --out')
            if args.cache:
                from .runtime import read_cache
                require(args.out,'--cache requires --out')
                opts['runtime']=read_cache(args.cache)
            require(len(set(args.target))==len(args.target),'Duplicate target')
            target=args.target[0] if len(args.target)==1 else args.target
            if args.out:
                result=export_bridge(args.directory,args.out,target,portable_scalars=args.portable_scalars,**opts)
            elif isinstance(target,list):
                result={t:plan_bridge(args.directory,t,**opts) for t in target}
            else:
                result=plan_bridge(args.directory,target,**opts)
        elif args.command == 'bridge-verify':
            from .integration import verify_bridge
            result = verify_bridge(args.directory)
        elif args.command == 'doctor':
            result = {'version': __version__, 'python': sys.version.split()[0], 'platform': platform.platform(), 'required': {m: importlib.util.find_spec(m) is not None for m in ('numpy', 'PIL', 'scipy')}, 'optional': {m: importlib.util.find_spec(m) is not None for m in ('cadquery', 'trimesh', 'soundfile')}, 'blender_available': available('blender_executable'), 'ffmpeg_available': available('ffmpeg_executable'), 'network': 'not used by AMT'}
        elif args.command == 'optimization-inventory':
            from .optimization_review import inventory
            result = inventory(args.directory)
        elif args.command == 'plan':
            _, order, reg = plan(args.project)
            result = [{'id': a['id'], 'kind': a['kind'], 'depends': a.get('depends', []), 'missing_optional': [m for m in reg[a['kind']].optional if not available(m)]} for a in order]
        elif args.command == 'build':
            result = build(args.project, args.out)
            result = {'output': str(Path(args.out).resolve()), 'assets': [{'id': a['id'], 'kind': a['kind'], 'bytes': a['bytes']} for a in result['assets']]}
        elif args.command == 'verify':
            result = verify(args.directory)
        elif args.command == 'pack':
            result = package(args.directory, args.out, args.ids)
        elif args.command == 'character-inspect':
            from .character_assets import audit
            result = audit(args.file, args.joints, args.clips)
        elif args.command == 'animation-inspect':
            from .animation_review import inspect_animation
            result = inspect_animation(args.file, args.clip, args.samples)
        elif args.command == 'motion-inspect':
            from .motion_quality import review_motion
            from .common import json_read
            result=review_motion(args.file,args.clip,json_read(args.checks) if args.checks else [],args.samples,args.nodes)
            if args.strict and not result['passed']:
                print(json.dumps(result,indent=2,ensure_ascii=False));return 1
        elif args.command == 'fluid-inspect':
            from .fluid_authoring import inspect_fluid
            result=inspect_fluid(args.directory)
        elif args.command == 'inspect':
            from .glb import inspect
            result = inspect(args.file)
        elif args.command == 'render':
            from .blender_backend import render
            result = render(args.file, args.out, args.blender, args.resolution, args.samples)
        elif args.command == 'material-preview':
            from .material_preview import render_material
            result = render_material(args.directory, args.out, args.blender, args.resolution, args.samples,
                                     shape=args.shape, repeats=args.repeats, light_angle=args.light_angle)
        elif args.command == 'vfx-preview':
            from .vfx_preview import preview
            result = preview(args.directory, args.out, args.background, args.view, channel=args.channel)
        elif args.command == 'audio-inspect':
            from .audio_review import inspect_audio
            result = inspect_audio(args.file, args.loop)
        elif args.command == 'audio-compare':
            from .audio_review import _compare
            result = _compare(args.first,args.second,args.loop)
        elif args.command == 'audio-preview':
            from .audio_review import preview
            result = preview(args.file, args.out, args.loop)
        elif args.command == 'blender':
            from .blender_backend import author
            result = author(args.script, args.out, args.blender)
        elif args.command == 'review':
            from .review import review
            result = review(args.directory, args.out)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (AssetError, WaveError, EOFError, OSError, ValueError, TypeError, KeyError, IndexError, ImportError, AttributeError, OverflowError, RecursionError) as e:
        print(json.dumps({'error': str(e)}, ensure_ascii=False), file=sys.stderr)
        return 1
