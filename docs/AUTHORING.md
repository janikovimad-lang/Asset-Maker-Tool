# Unified Authoring API

## Scope

## Python interface

```python
from amt.authoring import AuthoringProject, AssetBundle, capabilities, load_workflow

p = AuthoringProject('.') # explicit existing source directory
p.add({'id': 'surface', 'kind': 'material.detail',
       'params': {'style': 'painted_metal', 'size': 128}})
template = {
    'parameters': {'radius': {'type': 'number', 'default': .04}},
    'inputs': {'finish': 'material'},
    'assets': [
        {'id': 'ring', 'kind': 'model.pipe',
         'params': {'points': [[0, 0, 0], [0, .4, 0]],
                    'radius': {'$param': 'radius'}, 'wall': .005, 'bend_radius': .12, 'material': {'$input': 'finish'}}},
        {'id': 'compact', 'kind': 'model.optimize',
         'params': {'asset': {'$ref': 'ring'}}}
    ]
}
ids = p.instantiate('unit', template, parameters={'radius': .06},
                    inputs={'finish': 'surface'})
assert p.preflight([ids['compact']])['ready']
# A fresh output directory is required. Review results, not just the ready flag.
r = p.deliver('output/unit', [ids['compact']], quality_report_enabled=True)
bundle = AssetBundle('output/unit/build')
model = bundle.file(ids['compact'])
```

The `model.pipe` example uses explicit wall and bend radius, and the standard segment default. The explicit `input` port supplies the existing material asset. The output path is interpreted by the caller relative to cwd; **input** paths are always relative to `source_root`.

| Public operation | Contract |
|---|---|
| `capabilities(prefix=None)` | Detached catalog mapping, including `output_family` and detected `missing_backends`; no build. Prefix is a recipe-name prefix. |
| `AuthoringProject(source_root)` | Mutable draft bound to an existing source directory. No I/O output. Not thread-safe. |
| `AuthoringProject.from_manifest(file)` | Load a validated schema-1 manifest as a mutable draft. Canonical serialization may differ from original file bytes. |
| `add(asset)` | Add ordinary asset object, return its ID; checks structural fields, budget and ID uniqueness. Explicit `depends` are preserved, may refer forward. |
| `instantiate(prefix, template, *, parameters=None, inputs=None)` | Expand local graph, bind earlier external assets, return mapping local ID -> qualified ID; failure during expansion does not append any assets. Full recipe checks remain preflight/build-time. |
| `compile()` | Return immutable `ProjectDocument`, validates full graph. `data` returns a new dict on each read; `content` is UTF-8 bytes; `digest` is SHA-256 of those bytes. |
| `ProjectDocument.write(target)` | Atomically create a new ordinary manifest next to its original source root. Refuses overwrite or moving manifest to a different directory (input paths would change). |
| `preflight(ids=None)` | Existing selected closure and backend checks plus known dependency-family checks. |
| `build(target, ids=None)` | Existing atomic verified build; no implicit audit. |
| `deliver(target, ids=None, *, strict=False, include_dependencies=False, quality_report_enabled=False)` | Existing build/audit/package workflow; adds `compiled-project.json` outside selected ZIP. |
| `load_workflow(file)` | Read and compile data-only workflow JSON relative to the workflow file's parent. |
| `AssetBundle(root)` | Open verified build directory or unpacked selected ZIP. |
| `inventory()` | All tracked asset entries with ID, kind, output family, dependencies, sizes, hashes, metadata. |
| `asset(name)` | Detached single inventory entry. |
| `file(name, filename=None)` | Resolve a tracked filename, or metadata `file` when present. For material bundles and multi-take audio pass explicit filename. Reject unknown names, untracked paths and integrity failure. |

`ProjectDocument` is accepted by the existing `amt.project.plan/build` and `amt.delivery.preflight/deliver` functions, so the exact same engine executes file-backed and memory-backed requests. The compiled request SHA-256 is byte-identical to the saved file. It records the request, not the content of all external sources; existing recipe provenance and file hashes remain authoritative. There is no incremental cache. `AssetBundle` verifies on access; do not modify build directories or assume concurrency safety against external writers. Selected ZIPs can intentionally omit authoring dependencies. Do not copy entire build directories into a game by default.

## Workflow JSON schema 1 (separate from asset manifest schema 1)

Root: `schema: 1`, optional `templates` object (name -> template), required `steps` array (1..512). Two step forms: `{"asset": ordinary_asset}` or `{"use": template_name, "id": prefix, "parameters": {...}, "inputs": {...}}`. Templates are inline JSON data; no imports, expressions, recursion, loops or code execution. Unused templates are not expanded. A step instantiates a template or adds an ordinary asset. Total expanded asset count 1..512. IDs use original 64-character portable identifier contract; expansion uses `prefix--local_id`, no truncation and no case-insensitive collisions. Earlier raw steps may declare forward dependencies, but template input bindings must reference already declared assets. Internal references may refer to later template assets; cycles are rejected. The compiler does not change order of fields, unrelated literal strings, node names, clip names, relative files, geometry dimensions or seed values.

Template fields:

- `parameters`: optional map of name -> `{ "type": "number", "default": 1 }`; default optional, otherwise required. Types: `any`, `number`, `integer`, `boolean`, `string`, `object`, `array`. Booleans are not numbers. Unknown, missing or unused bindings are errors; types are not full recipe schemas.
- `inputs`: optional map name -> expected output family. `any`, `model`, `material`, `texture`, `audio`, `audio_takes`, `sprite`, `sprite_atlas`, `flipbook`, `fluid`. `audio` accepts compressed and take-based output; `audio_takes` only a bundle with WAV takes. Fluid is distinct from a generic flipbook despite its underlying audit metadata. `vfx.mesh` is a model. These are coarse declarations, not proof of compatible rig, alpha mode, map channels, tile size, clips or other details.
- `assets`: required array of ordinary assets. The `id` and `kind` are literal. Use exact single-key placeholders recursively within `params` values: `{"$param":"name"}` copies bound JSON data; `{"$ref":"local_id"}` resolves a local asset; `{"$input":"port"}` resolves an external binding. Both reference kinds add an explicit DAG dependency. Values substituted from `$param` are not recursively interpreted. Keys, literal strings, and IDs are not interpolated. For literal references use reference placeholders for namespace-sensitive links. `depends` optionally contains literal local IDs or explicit `$input` / `$ref` markers for ordering-only dependencies; repeated references in `params` deduplicate. `budget` supports `$param`, not asset references. All declared template parameters and input ports must be used. Referenced recipes must exist.

For example:

```json
{
  "schema": 1,
  "templates": {
    "panel": {
      "parameters": {"size": {"type": "array"}},
      "inputs": {"finish": "material"},
      "assets": [{"id": "body", "kind": "model.prop", "params": {
        "style": "crate", "size": {"$param": "size"},
        "material": {"$input": "finish"}
      }}]
    }
  },
  "steps": [
    {"asset": {"id": "steel_surface", "kind": "material.detail", "params": {"style": "rusted_steel", "size": 64}}},
    {"use": "panel", "id": "small", "parameters": {"size": [0.2, 0.3, 0.4]}, "inputs": {"finish": "steel_surface"}},
    {"use": "panel", "id": "large", "parameters": {"size": [0.6, 0.8, 1]}, "inputs": {"finish": "steel_surface"}}
  ]
}
```

## CLI

```sh
python -m amt capabilities --prefix fluid.
python -m amt workflow-plan examples/workflow.json --ids slow--flow fast--flow
python -m amt workflow-compile examples/workflow.json --out examples/compiled.json
python -m amt deliver examples/compiled.json --out output/plain --ids slow--flow fast--flow
python -m amt workflow-deliver examples/workflow.json --out output/workflow --ids slow--flow fast--flow --quality-report
python -m amt bundle-inspect output/workflow/build
```

`workflow-compile` prints the expanded manifest even when `--out` is omitted; with `--out` saves without replacing. `workflow-plan` prints preflight JSON and returns 1 for not-ready. `workflow-deliver` uses the ordinary delivery flags. The `compiled-project.json` in delivery is a record, not a relocated input directory: copy it back beside original sources or construct a `ProjectDocument` with the correct source root to rebuild. `bundle-inspect` prints verified actual metadata and file entries, not proposed outputs. Existing `quality-report`, `fluid-inspect`, `motion-inspect` and other specific diagnostics still work on the output.

## Preflight and dependency contracts

The shared preflight checks expected output families at recognized parameter positions, including model/rig/animation GLB links, composition material aliases and component imports, model material slots, organic parts, material layer sources, channel packing, liquid material inputs, and nested audio take sources. It rejects a declared material used where a model is required and a compressed audio file used where a WAV-take bundle is required. No arbitrary string scanning. A dependency may intentionally be only for ordering. Names and recipe-specific validation remain authoritative. This is a conservative structural check, not complete nested schema or source inspection. Some operations accept only local files (`model.lod`, `texture.optimize`, `audio.compress`, etc.); the new compiler does not silently convert them into dependency consumers. Author explicit source files with provenance using the existing recipe contracts. No automatic cross-family conversion.

## Integrated regression example

`examples/workflow.json` composes one shared material, two instances of a reusable module (static composition, optimization, fluid, channel packing, VFX, particles and audio), and one organic-to-rig-to-animation chain. It is an API demonstration derived partly from existing recipe examples, **not** the future independent generalization benchmark. Optional selective delivery skips the unused fast-variant VFX/audio/channel assets. All 22 expanded asset definitions can be inspected with `workflow-plan`; the distribution example selects nine outputs whose dependency closure has 17 assets. Material texture tangents and skin base-pose bounds remain REVIEW where applicable.
