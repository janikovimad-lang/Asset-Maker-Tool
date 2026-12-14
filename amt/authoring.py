"""Unified offline authoring facade and explicit reusable manifest templates.

All expansion is data-only. Existing recipe implementations, DAG, audit and
publication remain authoritative. No evaluation, engine code or implicit files.
"""
from copy import deepcopy
from pathlib import Path
import json
from .common import require, fields, ident, json_read, AssetError
from .project import ProjectDocument, plan, build, verify, validate_asset
from .delivery import preflight, deliver
from .catalog import catalog
from .registry import recipes, available
from .contracts import output_family


def _json(value):
    try:
        return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))
    except (ValueError, TypeError, RecursionError) as e:
        raise AssetError(f'Expected finite JSON data: {e}') from e


def _names(mapping, label):
    require(isinstance(mapping, dict), f'{label} must be an object')
    for key in mapping: ident(key)
    require(len({k.casefold() for k in mapping}) == len(mapping), f'Duplicate {label} name')


def _typed(value, kind, name):
    types = {'any': lambda v: True, 'number': lambda v: type(v) in (int, float),
             'integer': lambda v: type(v) is int, 'string': lambda v: isinstance(v, str),
             'boolean': lambda v: type(v) is bool, 'object': lambda v: isinstance(v, dict),
             'array': lambda v: isinstance(v, list)}
    require(isinstance(kind,str) and kind in types, f'Unknown parameter type: {kind}')
    require(types[kind](value), f'Parameter {name} requires {kind}')


def _expand(value, parameters, local, inputs, refs, used, depth=0):
    require(depth <= 64, 'Template nesting exceeds 64')
    if isinstance(value, dict):
        markers = set(value) & {'$param', '$ref', '$input'}
        if markers:
            require(len(value)==1, 'Placeholder must be a single-key object')
            marker = next(iter(markers)); name = value[marker]
            require(isinstance(name,str), 'Placeholder name must be a string')
            if marker == '$param':
                require(name in parameters, f'Unknown parameter: {name}')
                used.add(('parameter', name)); return deepcopy(parameters[name])
            table = local if marker == '$ref' else inputs
            require(name in table, f'Unknown {marker}: {name}')
            ref = table[name]
            if ref not in refs: refs.append(ref)
            if marker == '$input': used.add(('input', name))
            return ref
        return {k:_expand(v,parameters,local,inputs,refs,used,depth+1) for k,v in value.items()}
    if isinstance(value,list):
        return [_expand(v,parameters,local,inputs,refs,used,depth+1) for v in value]
    return value


class AuthoringProject:
    """Mutable draft; compile returns a detached, validated manifest snapshot."""
    def __init__(self, source_root):
        self.source_root = Path(source_root).resolve()
        require(self.source_root.is_dir(), 'Source root must exist')
        self._assets = []

    @classmethod
    def from_manifest(cls, file):
        file=ProjectDocument.from_file(file); obj=cls(file.parent)
        plan(file)
        obj._assets=file.data['assets']
        return obj

    def _append(self, assets):
        all_assets=self._assets+assets
        require(len(all_assets)<=512, 'Maximum 512 expanded assets')
        names=[ident(a['id']).casefold() for a in all_assets]
        require(len(names)==len(set(names)), 'Duplicate expanded asset ID (case-insensitive)')
        # Validate structure before mutating; raw additions may refer to later steps.
        reg=recipes()
        for a in assets:validate_asset(a,reg)
        self._assets=all_assets

    def add(self, asset):
        """Add ordinary schema-1 asset; return its ID. No implicit rewriting."""
        asset=_json(asset)
        fields(asset,('id','kind','params','depends','budget'),('id','kind','params'))
        self._append([asset]); return asset['id']

    def instantiate(self, prefix, template, *, parameters=None, inputs=None):
        """Instantiate a local graph. External ports bind to already declared assets."""
        ident(prefix); template=_json(template)
        fields(template,('parameters','inputs','assets'),('assets',))
        declarations=template.get('parameters',{}); ports=template.get('inputs',{})
        _names(declarations,'parameters');_names(ports,'inputs')
        values=_json({} if parameters is None else parameters); bound=_json({} if inputs is None else inputs)
        _names(values,'bindings');_names(bound,'input bindings')
        require(set(values)<=set(declarations),'Unknown parameter binding: '+str(sorted(set(values)-set(declarations))))
        require(set(bound)==set(ports),'Input bindings must match declared ports exactly')
        for name,spec in declarations.items():
            fields(spec,('type','default'),('type',))
            if 'default' in spec: _typed(spec['default'],spec['type'],name)
            if name not in values:
                require('default' in spec,f'Missing parameter: {name}');values[name]=deepcopy(spec['default'])
            _typed(values[name],spec['type'],name)
        known={a['id']:a['kind'] for a in self._assets}
        for name,family in ports.items():
            require(isinstance(family,str) and family in ('any','model','material','audio','audio_takes','texture','sprite','sprite_atlas','flipbook','fluid'),f'Unknown port family: {family}')
            ref=bound[name];require(isinstance(ref,str) and ref in known,f'Input {name} must name an earlier asset')
            actual=output_family(known[ref]);require(family=='any' or actual==family or (family=='audio' and actual=='audio_takes'),f'Input {name}: expected {family}, got {actual}')
        assets=template['assets']; require(isinstance(assets,list) and 1<=len(assets)<=512,'Template requires 1..512 assets')
        local={}
        for a in assets:
            fields(a,('id','kind','params','depends','budget'),('id','kind','params'))
            name=ident(a['id']); require(name not in local,'Duplicate template asset ID')
            local[name]=ident(f'{prefix}--{name}')
        require(len({x.casefold() for x in local})==len(local),'Duplicate template asset ID (case-insensitive)')
        result=[];used=set()
        for a in assets:
            refs=[]; p=_expand(a['params'],values,local,bound,refs,used)
            # Explicit ordering-only dependencies are local IDs, or $input/$ref objects.
            deps=a.get('depends',[]);require(isinstance(deps,list),'Template depends must be list')
            explicit=[]
            for d in deps:
                if isinstance(d,str):
                    require(d in local,f'Unknown local dependency: {d}');ref=local[d]
                else:
                    require(isinstance(d,dict) and set(d) in ({'$ref'},{'$input'}),'Template dependency must be local ID or reference')
                    ref=_expand(d,values,local,bound,refs,used)
                require(ref not in explicit,'Duplicate explicit dependency');explicit.append(ref)
            b={'id':local[a['id']],'kind':a['kind'],'params':p,'depends':list(dict.fromkeys(explicit+refs))}
            if 'budget' in a:
                b['budget']=_expand(a['budget'],values,{}, {}, [],used)
            result.append(b)
        require(used=={('parameter',n) for n in values}|{('input',n) for n in bound},'Unused template parameter or input')
        # Validate the local DAG even if unrelated raw additions have forward references.
        edges={a['id']:[d for d in a['depends'] if d in local.values()] for a in result}
        done=set();active=set()
        def visit(n):
            require(n not in active,f'Template dependency cycle: {n}')
            if n in done:return
            active.add(n)
            for d in edges[n]:visit(d)
            active.remove(n);done.add(n)
        for n in edges:visit(n)
        self._append(result);return dict(local)

    def compile(self):
        doc=ProjectDocument(self.source_root,{'schema':1,'assets':self._assets})
        plan(doc);return doc

    def preflight(self, ids=None):return preflight(self.compile(),ids)
    def build(self, target, ids=None):return build(self.compile(),target,selected_ids=ids)
    def deliver(self,target,ids=None,*,strict=False,include_dependencies=False,quality_report_enabled=False):
        return deliver(self.compile(),target,ids,strict,include_dependencies,quality_report_enabled=quality_report_enabled)


def load_workflow(file):
    """Load schema-1 templates or schema-2 nested components relative to the file."""
    file=Path(file).resolve(); data=json_read(file)
    if isinstance(data,dict) and type(data.get('schema')) is int and data['schema']==2:
        from .components import compile_components
        return compile_components(file.parent,data)[0]
    fields(data,('schema','templates','steps'),('schema','steps'))
    require(type(data['schema']) is int and data['schema']==1,'Expected workflow schema 1')
    templates=data.get('templates',{});_names(templates,'templates')
    steps=data['steps'];require(isinstance(steps,list) and 1<=len(steps)<=512,'1..512 workflow steps required')
    project=AuthoringProject(file.parent)
    for step in steps:
        require(isinstance(step,dict),'Workflow step must be object')
        if 'asset' in step:
            fields(step,('asset',),('asset',));project.add(step['asset'])
        else:
            fields(step,('use','id','parameters','inputs'),('use','id'))
            name=step['use'];require(isinstance(name,str) and name in templates,f'Unknown template: {name}')
            project.instantiate(step['id'],templates[name],parameters=step.get('parameters'),inputs=step.get('inputs'))
    project.compile();return project


def capabilities(prefix=None):
    """Machine-readable discovery; family is not a full compatibility guarantee."""
    reg=recipes();return {k:{**v,'output_family':output_family(k),'missing_backends':[b for b in reg[k].optional if not available(b)]} for k,v in catalog(prefix).items()}


class AssetBundle:
    """Verified output access; paths are limited to tracked files.

    Verify on open and before each file access; not a sandbox for concurrent writers.
    """
    def __init__(self, root):
        self.root=Path(root).resolve();self._read()

    def _read(self):
        verify(self.root);return json_read(self.root/'manifest.json')

    def inventory(self):
        data=self._read();return [{'id':a['id'],'kind':a['kind'],'family':output_family(a['kind']),'depends':a.get('depends',[]),'bytes':a['bytes'],'files':deepcopy(a['files']),'metadata':deepcopy(a['metadata'])} for a in data['assets']]

    def asset(self, name):
        for a in self.inventory():
            if a['id']==name:return a
        raise AssetError(f'Unknown output asset: {name}')

    def contract(self, name, *, role=None, frame=None, texel=None, clip=None):
        """Inspect decoded export roles or a selected PNG texel / GLB clip."""
        from .export_contract import _describe_export
        return _describe_export(self.root, self.asset(name), role=role, frame=frame, texel=texel, clip=clip)

    def file(self,name,filename=None):
        a=self.asset(name); filename=a['metadata'].get('file') if filename is None else filename
        require(isinstance(filename,str) and filename in {f['path'] for f in a['files']},'Choose a tracked output filename')
        return self.root/'assets'/name/filename
