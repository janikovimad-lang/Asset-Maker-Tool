"""Optional nested, reusable data-only components compiled to the existing manifest DAG."""
from copy import deepcopy
from .authoring import AuthoringProject, _json, _names, _typed
from .common import fields, ident, require
from .contracts import output_family


def _resolve(value, params, inputs, refs, dependencies, depth=0):
    require(depth <= 64, 'Component value nesting exceeds 64')
    if isinstance(value, dict):
        markers = set(value) & {'$param', '$input', '$ref'}
        if markers:
            require(len(value) == 1, 'Placeholder must be a single-key object')
            marker = next(iter(markers))
            table = {'$param': params, '$input': inputs, '$ref': refs}[marker]
            name = value[marker]
            require(isinstance(name, str) and name in table, f'Unknown {marker}: {name}')
            result = deepcopy(table[name])
            if marker != '$param' and result not in dependencies:
                dependencies.append(result)
            return result
        return {k: _resolve(v, params, inputs, refs, dependencies, depth+1) for k,v in value.items()}
    if isinstance(value, list):
        return [_resolve(v, params, inputs, refs, dependencies, depth+1) for v in value]
    return value


def _binding(value, params, inputs, refs):
    require(isinstance(value, dict) and set(value) in ({'$ref'}, {'$input'}), 'Port binding requires $ref or $input')
    return _resolve(value, params, inputs, refs, [])


def compile_components(source_root, data):
    """Return (AuthoringProject, output port -> asset ID) for a schema-2 workflow.

    Steps are explicit and sequential; component instances expose named outputs.
    No code execution, implicit imports, automatic recipe selection or engine logic.
    """
    data = _json(data)
    fields(data, ('schema','components','steps','outputs'), ('schema','steps'))
    require(type(data['schema']) is int and data['schema'] == 2, 'Expected component workflow schema 2')
    library = data.get('components', {})
    _names(library, 'components')
    project = AuthoringProject(source_root)
    kinds = {}
    count = 0

    def expand(steps, prefix, params, inputs, active):
        nonlocal count
        require(isinstance(steps,list) and 1 <= len(steps) <= 512, 'Expected 1..512 component steps')
        refs = {}; used = set()
        for step in steps:
            count += 1
            require(count <= 2048, 'Maximum 2048 expanded steps')
            require(isinstance(step,dict), 'Step must be an object')
            if 'asset' in step:
                fields(step, ('asset',), ('asset',))
                asset = step['asset']
                fields(asset, ('id','kind','params','depends','budget'), ('id','kind','params'))
                name = ident(asset['id'])
            else:
                fields(step, ('use','id','parameters','inputs'), ('use','id'))
                name = ident(step['id'])
            require(name.casefold() not in used, f'Duplicate component step: {name}')
            used.add(name.casefold())
            full = ident(f'{prefix}--{name}' if prefix else name)
            if 'asset' in step:
                deps = []
                args = _resolve(asset['params'], params, inputs, refs, deps)
                explicit = asset.get('depends', [])
                require(isinstance(explicit,list), 'depends must be an array')
                for ref in explicit:
                    if isinstance(ref,str): ref = {'$ref':ref}
                    target = _binding(ref,params,inputs,refs)
                    if target not in deps: deps.append(target)
                out = {'id':full,'kind':asset['kind'],'params':args,'depends':deps}
                if 'budget' in asset: out['budget'] = _resolve(asset['budget'],params,{}, {},[])
                project.add(out); kinds[full] = asset['kind']; refs[name] = full
                continue
            component = step['use']
            require(isinstance(component,str) and component in library, f'Unknown component: {component}')
            require(component not in active and len(active)<16, f'Recursive or too deep component: {component}')
            spec = library[component]
            fields(spec, ('parameters','inputs','steps','outputs'), ('steps','outputs'))
            declarations = spec.get('parameters',{}); ports = spec.get('inputs',{})
            values = _resolve(step.get('parameters',{}), params, {}, {}, [])
            bindings = step.get('inputs',{})
            for mapping,label in ((declarations,'parameters'),(ports,'inputs'),(values,'parameter bindings'),(bindings,'input bindings')): _names(mapping,label)
            require(set(values)<=set(declarations), 'Unknown component parameter')
            require(set(bindings)==set(ports), 'Component input bindings must match declared ports')
            for key,decl in declarations.items():
                fields(decl, ('type','default'), ('type',))
                if 'default' in decl: _typed(decl['default'],decl['type'],key)
                if key not in values:
                    require('default' in decl, f'Missing parameter: {key}')
                    values[key] = deepcopy(decl['default'])
                _typed(values[key],decl['type'],key)
            bound = {}
            for port,family in ports.items():
                require(family in ('any','model','material','audio','audio_takes','texture','sprite','sprite_atlas','flipbook','vfx_atlas','fluid'), f'Unknown input family: {family}')
                target = _binding(bindings[port],params,inputs,refs)
                actual = output_family(kinds[target])
                require(family=='any' or actual==family or (family=='audio' and actual=='audio_takes'), f'Input {port}: expected {family}, got {actual}')
                bound[port] = target
            local = expand(spec['steps'], full, values, bound, active+[component])
            outputs = spec['outputs']; _names(outputs,'outputs')
            require(outputs, 'Component must expose at least one output')
            for port,value in outputs.items():
                refs[f'{name}.{port}'] = _binding(value,values,bound,local)
        return refs

    refs = expand(data['steps'],'',{}, {},[])
    outputs = data.get('outputs',{}); _names(outputs,'outputs')
    exports = {k:_binding(v,{}, {},refs) for k,v in outputs.items()}
    project.compile()
    return project, exports
