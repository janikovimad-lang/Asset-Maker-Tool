"""Opt-in role handoff for JavaScript, WebGL, WebGPU and Godot. Never edits a game."""
from importlib.resources import files
from pathlib import Path
import shutil
import tempfile
from . import __version__
from .common import fields, ident, json_read, json_write, require, sha, safe_relative
from .project import verify
from .contracts import output_family
from .export_contract import _describe_export
from .publication import fresh_preview, publish_directory

_TARGETS = ('javascript','webgl','webgpu','godot')
_SHADERS={'webgl':'amt_bridge.glsl','webgpu':'amt_bridge.wgsl','godot':'amt_bridge.gdshaderinc'}
_HELPERS = {'godot':'amt_bridge.gd','javascript':'amt_bridge.mjs','webgl':'amt_bridge.mjs','webgpu':'amt_bridge.mjs'}


def _intent(role, target):
    fmt = role['format']
    if fmt == 'PNG':
        space = role.get('color_space') or ''
        transfer = 'srgb' if space.lower() == 'srgb' else 'linear' if space.lower().startswith('linear') else 'unspecified'
        bits = role['bits_per_channel']
        result = {'transfer':transfer, 'preserve_bits':bits, 'origin':'top_left',
                  'alpha':role.get('alpha'), 'atlas':bool(role.get('rects')),
                  'mipmaps':'caller_decides; prevent cross-tile bleed' if role.get('rects') else 'caller_decides'}
        if bits != 8 or transfer == 'unspecified':
            result['upload'] = 'explicit decoder/format required; do not silently quantize or color-convert'
        elif target == 'webgpu':
            result['rgba8_format'] = 'rgba8unorm-srgb' if transfer=='srgb' else 'rgba8unorm'
        elif target == 'webgl':
            result['rgba8_internal_format'] = 'SRGB8_ALPHA8' if transfer=='srgb' else 'RGBA8'
        elif target == 'godot':
            result['shader_sampler_hint'] = 'source_color' if transfer=='srgb' else None
        return result
    if fmt in ('WAV','OGG','FLAC'):
        return {'decode':'caller-selected audio decoder', 'loop_metadata':role.get('loop'),
                'note':'Check target codec support; preserve source sample rate and loop points or convert explicitly.'}
    if fmt == 'GLB':
        return {'decode':'glTF 2.0 loader selected by caller','note':'Keep units, coordinate basis, pivots, anchors and clips; target import is not verified.'}
    return {'decode':'JSON data; application defines behavior'}


def plan_bridge(directory, target, *, ids=None, bindings=None):
    """Resolve explicit named roles with one bundle verification; no disk writes.

    bindings = {alias: {asset: ID, roles: [role names] (optional)}}.
    Omitted roles means all exported roles; IDs select all roles by asset ID.
    """
    require(target in _TARGETS, f'Unsupported target: {target}; choose {", ".join(_TARGETS)}')
    root = Path(directory).resolve(); verify(root)
    source_digest = sha(root/'manifest.json')
    manifest = json_read(root/'manifest.json')
    byid = {a['id']:a for a in manifest['assets']}
    require(ids is None or bindings is None, 'Choose IDs or named bindings, not both')
    if bindings is None:
        selected = list(byid) if ids is None else ids
        require(isinstance(selected,(list,tuple)) and selected and all(isinstance(x,str) for x in selected) and len(set(selected))==len(selected), 'Select unique asset IDs')
        bindings = {x:{'asset':x} for x in selected}
    require(isinstance(bindings,dict) and 1 <= len(bindings) <= 512, 'Expected 1..512 named bindings')
    require(all(isinstance(x,str) for x in bindings) and len({x.casefold() for x in bindings})==len(bindings),'Duplicate binding name')
    assets = {}; cache = {}; payloads = {}
    for alias, selection in bindings.items():
        ident(alias); fields(selection,('asset','roles'),('asset',))
        name = selection['asset']; require(isinstance(name,str) and name in byid, f'Unknown asset: {name}')
        source = byid[name]; selected = selection.get('roles')
        if selected is not None:
            require(isinstance(selected,list) and selected and all(isinstance(x,str) for x in selected) and len(set(selected))==len(selected),'Select unique role names')
        # Inspect only requested roles so an optional OGG decoder is not required for unrelated payloads.
        keys = selected if selected is not None else [None]
        roles = {}; summary = None
        for key in keys:
            if (name,key) not in cache:
                cache[name,key] = _describe_export(root,{**source,'family':output_family(source['kind'])},role=key)
            summary = cache[name,key]
            for k, spec in summary['roles'].items():
                relative = f'assets/{name}/{spec["file"]}'
                tracked = next(f for f in source['files'] if f['path']==spec['file'])
                payloads[relative] = {'sha256':tracked['sha256'],'bytes':tracked['bytes']}
                roles[k] = {**spec,'path':relative,'sha256':tracked['sha256'],'intent':_intent(spec,target)}
        assets[alias] = {k:summary[k] for k in ('asset','kind','family','depends','provenance','derived','tile_m')}
        # Preserve asset-specific spatial details without creating scene or gameplay policy.
        assets[alias]['details'] = {k:source['metadata'][k] for k in ('bounds','collider_suggestion','sockets','surface_anchors','origin','units','up','front','handedness','loop','limitations') if k in source['metadata']}
        assets[alias]['roles'] = roles
    require(source_digest==sha(root/'manifest.json'),'Source manifest changed during planning')
    return {'schema':1,'amt_version':__version__,'target':target,'source_manifest_sha256':source_digest,
            'engine_verified':False,'helper':_HELPERS[target], 'assets':assets,'payloads':payloads,
            'payload_bytes':sum(x['bytes'] for x in payloads.values()),
            'notes':['Only selected role files are copied; dependency IDs are informational, not automatically bundled.',
                     'No game code, import settings, shaders, rendering or runtime behavior is imposed.',
                     'Check actual engine decoding, GPU precision, shader compilation, and visual/audio result.']}


def export_bridge(directory, out, target, *, ids=None, bindings=None, portable_scalars=False, runtime=None):
    """Publish a standalone selected-role handoff and optional helper, without overwriting."""
    require(type(portable_scalars) is bool,'portable_scalars must be bool')
    root = Path(directory).resolve(); destination = fresh_preview(out)
    require(not destination.is_relative_to(root),'Bridge output must be outside source build')
    if isinstance(target,(tuple,list)):
        from .runtime import _targets
        _targets(target)
        destination.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            stage=Path(tmp)/"bundle"
            batch=dict(schema=1,targets={},source_manifest_sha256=sha(root/"manifest.json"))
            for platform in target:
                single=export_bridge(root,stage/platform,platform,ids=ids,bindings=bindings,
                                     portable_scalars=portable_scalars,runtime=runtime)
                require(single["source_manifest_sha256"]==batch["source_manifest_sha256"],"Source changed during export")
                batch["targets"][platform]=sha(stage/platform/"bridge.json")
                if runtime is not None and "runtime_sha256" not in batch:
                    batch.update(runtime_sha256=single["runtime"]["sha256"],bytes_per_buffer=single["runtime"]["bytes"])
            json_write(stage/"platforms.json",batch)
            verify_bridge(stage)
            publish_directory(stage,destination)
        return {**batch,"directory":str(destination)}
    report = plan_bridge(root,target,ids=ids,bindings=bindings)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.amt-bridge-',dir=destination.parent) as tmp:
        stage = Path(tmp)/'handoff'; stage.mkdir()
        for relative, expected in report['payloads'].items():
            source = safe_relative(root,relative); path = stage/relative
            path.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(source,path)
            require(path.stat().st_size==expected['bytes'] and sha(path)==expected['sha256'],f'Payload changed: {relative}')
        helper = report['helper']
        (stage/helper).write_bytes(files('amt').joinpath('bridge_helpers',helper).read_bytes())
        report['helper_sha256'] = sha(stage/helper)
        report['auxiliary']={}
        if target in _SHADERS:
            shader=_SHADERS[target];(stage/shader).write_bytes(files('amt').joinpath('bridge_helpers',shader).read_bytes());report['auxiliary'][shader]=sha(stage/shader)
        if portable_scalars:
            from .bridge_data import pack_scalar16
            for asset in report['assets'].values():
                for spec in asset['roles'].values():
                    if spec.get('format')!='PNG' or spec.get('bits_per_channel')!=16 or spec.get('decoder_mode') not in ('I;16','I'):continue
                    relative='portable/'+spec['path'];packed=stage/relative
                    if not packed.exists():
                        packed.parent.mkdir(parents=True,exist_ok=True);pack_scalar16(stage/spec['path'],packed);report['auxiliary'][relative]=sha(packed)
                    spec['portable_scalar']={'format':'PNG','color_space':'linear','intent':{**_intent({'format':'PNG','color_space':'linear','bits_per_channel':8,'rects':spec.get('rects')},target),'mipmaps':False},'path':relative,'sha256':report['auxiliary'][relative],'bytes':packed.stat().st_size,'encoding':'uint16 high R low G','transfer':'linear','size_px':spec['size_px'],'bits_per_channel':8,'original_bits':16,'mipmaps':False,'compression':'lossless; no sRGB conversion','scale':spec.get('scale'),'offset':spec.get('offset')}
        if runtime is not None:
            from .runtime import _pack

            report['runtime']=_pack(stage,runtime)
        json_write(stage/'bridge.json',report)
        verify_bridge(stage)
        publish_directory(stage,destination)
    return {**report,'directory':str(destination)}


def verify_bridge(directory):
    """Verify role paths, payloads and helper hashes against a handoff manifest."""
    root = Path(directory).resolve()
    if (root/"platforms.json").is_file() and not (root/"bridge.json").exists():
        from .runtime import _verify_platforms
        batch=_verify_platforms(root)
        return dict(valid=True,targets=sorted(batch["targets"]),engine_verified=False)
    report = json_read(root/'bridge.json')
    require(type(report['schema']) is int and report['schema']==1 and report['target'] in _TARGETS,'Unsupported bridge manifest')
    require(report['helper']==_HELPERS[report['target']], 'Unexpected helper')
    helper = safe_relative(root,report['helper']); require(sha(helper)==report['helper_sha256'],'Helper integrity mismatch')
    for relative,digest in report.get('auxiliary',{}).items():require(sha(safe_relative(root,relative))==digest,'Auxiliary integrity mismatch: '+relative)
    if 'runtime' in report:
        spec=report['runtime']
        require(spec['schema']==1 and spec['path']=='runtime.bin','Invalid runtime metadata')
        binary=safe_relative(root,spec['path'])
        require(binary.stat().st_size==spec['bytes'] and sha(binary)==spec['sha256'],'Runtime integrity mismatch')
        def check(value):
            if isinstance(value,dict) and '$array' in value:
                import math
                shape=value['shape'];offset=value['offset']
                require(value['$array'] in ('<f4','<i4','<u4') and isinstance(shape,list) and all(type(d)==int and d>=0 for d in shape) and type(offset)==int and offset>=0 and offset%4==0 and offset+4*math.prod(shape)<=spec['bytes'],'Invalid binary span')
            elif isinstance(value,(list,dict)):
                for child in (value.values() if isinstance(value,dict) else value):check(child)
        check(spec['data'])
    referenced = set()
    for alias, asset in report['assets'].items():
        ident(alias); ident(asset['asset'])
        for spec in asset['roles'].values():
            path = spec['path']; name = spec['file']
            require(isinstance(name,str) and name not in ('','.','..') and not any(c in name for c in '/\\:'),'Invalid payload filename')
            require(path==f'assets/{asset["asset"]}/{name}' and path in report['payloads'],'Untracked role path')
            require(spec['sha256']==report['payloads'][path]['sha256'] and spec['bytes']==report['payloads'][path]['bytes'],'Role integrity metadata mismatch')
            if 'portable_scalar' in spec:
                packed=spec['portable_scalar'];require(packed['path']=='portable/'+path and report['auxiliary'].get(packed['path'])==packed['sha256'] and safe_relative(root,packed['path']).stat().st_size==packed['bytes'],'Portable scalar integrity mismatch')
            referenced.add(path)
    require(referenced==set(report['payloads']),'Unexpected payload inventory')
    for relative, expected in report['payloads'].items():
        path = safe_relative(root,relative)
        require(path.stat().st_size==expected['bytes'] and sha(path)==expected['sha256'],f'Payload integrity mismatch: {relative}')
    require(report['payload_bytes']==sum(x['bytes'] for x in report['payloads'].values()),'Payload byte total mismatch')
    return {'valid':True,'target':report['target'],'assets':len(report['assets']),'files':len(referenced),'engine_verified':False}
