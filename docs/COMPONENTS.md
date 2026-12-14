# Components, ports and role export

## Nested components

A schema-2 workflow is an optional data-only way to share parameterized, multi-level authoring logic. It is compiled to the same ordinary schema-1 manifest used by AMT's existing build, dependency validation, audit and delivery. A component can contain arbitrary existing recipes and other components. Unlike a fixed preset it can expose custom input/output names and accept shared assets. For custom algorithms, write Python and use AMT's documented functions rather than extending the declarative syntax.

- Root: `schema: 2`, `components` (named definitions), `steps` (ordered instances/recipes), optional `outputs`.
- Definition: `parameters` (typed declarations with optional defaults), `inputs` (named output-family ports), `steps`, `outputs` (named references). Parameter types are `any`, `number`, `integer`, `string`, `boolean`, `object`, `array`. Input families are `any`, `model`, `material`, `audio`, `audio_takes`, `texture`, `sprite`, `sprite_atlas`, `flipbook`, `vfx_atlas`, `fluid`. An `audio` port may receive audio takes. Family checks are conservative and do not replace recipe-specific checks.
- A step is either `{"asset":{"id":"...","kind":"...","params":{...}}}` or `{"id":"...","use":"componentName","parameters":{...},"inputs":{...}}`. Nested component parameters may forward `$param` values; asset inputs are bound explicitly via `$ref` or `$input`.
- `$param` inserts JSON data; `$input` resolves a bound asset ID; `$ref` resolves an earlier local recipe name or an earlier component's `step.output` alias. Reference placeholders are single-key objects. References in asset parameters become declared dependencies. Explicit `depends` accepts earlier local names or `$ref`/`$input` objects. No string interpolation, implicit file access, eval or code execution.
- Output references point to earlier local assets, nested outputs, or input ports. Instance IDs are prefixed with `--`, remain ordinary AMT IDs, and are limited to 64 characters. Step names are unique case-insensitively. Recursion, forward references, missing bindings and type mismatches are rejected. Expansion is bounded by 16 component levels, 2048 steps and 512 actual assets.
- Paths in recipes are relative to the workflow source directory, exactly as with schema 1. No automatic import of component files; Python may explicitly load and merge local JSON definitions.

Run the complete tested sample from the AMT root:

```sh
python -m amt workflow-plan examples/components.json
python -m amt workflow-deliver examples/components.json --out output/components
python -m amt bridge output/components/build --target webgpu --bindings examples/bridge_bindings.json --out output/webgpu
python -m amt bridge-verify output/webgpu
```

The sample builds a material, two differently sized rocks sharing the material, a smoke atlas and two sound takes. It is intentionally an example, not a new game-specific recipe. Replace its steps, parameters and ports freely. All existing schema-1 commands still work. `workflow-compile` returns an ordinary manifest (not the extra root alias map).

Python gives full access to the named outputs and supports programmatic variation:

```python
from pathlib import Path
import json
from amt.components import compile_components
from amt.integration import export_bridge

source = Path('examples')
workflow = json.loads((source / 'components.json').read_text())
workflow['steps'][1]['parameters']['size'] = [0.7, 0.6, 0.4]
project, ports = compile_components(source, workflow)
project.deliver('output/custom')
export_bridge('output/custom/build', 'output/custom-godot', 'godot',
              bindings={'my_model': {'asset': ports['body'], 'roles': ['model']}})
```

## Optional bridge

`bridge` is a read-only planning command without `--out`. With `--out` it publishes a fresh standalone directory with `bridge.json`, selected original payloads and an optional consumer helper. Use `--ids` for whole assets, `--bindings` for named asset/role selection, or omit both to select all. The original verified build is not modified. The bridge never edits a game project, overwrites output, installs an engine or downloads dependencies. There is no runtime Python requirement.

A bindings JSON file is a map such as:

```json
{
  "my_surface": {"asset":"surface","roles":["basecolor","normal","orm"]},
  "my_rock": {"asset":"small--body--mesh","roles":["model"]}
}
```

Alias names are caller-owned, so integration code may remain unchanged when the selected asset changes. Files are copied once even when multiple aliases reference them. Role metadata is read from existing `asset-contract` definitions and actual output files, not guessed from filenames. It includes coordinate conventions, selected model clip metadata, material transfer/alpha/precision, channel meanings, atlas pixel rectangles and time modes, audio duration, source provenance and byte/hash integrity. Model anchors and sockets are preserved when present. Source dependency IDs are informational: the bridge copies only selected role files; it does not guess which other assets your runtime needs. Choose all needed roles explicitly. OGG inspection uses the existing optional soundfile backend. `bridge-verify` checks integrity, not authenticity or compatibility.

### JavaScript / WebGL / WebGPU

All three web targets include `amt_bridge.mjs` as plain ES modules. No framework, renderer, GLTF loader or scene graph is imposed. Serve the exported directory over your project's local HTTP server (browser fetch typically cannot read local `file:` URLs). The helpers include:

- `role(manifest,binding,name)` and `roleURL(manifestURL,spec)` for stable references, `fetchRole(...,{verify:true})` for byte-count and optional SHA-256 checks (Web Crypto requires a secure context, e.g. localhost).
- `atlasFrame(spec,time)` for actual sample times, one-shot hide, finite hold, periodic wrap and interpolation weights; `atlasUV` for top-left texel-center addressing and optional repeated local coordinates. Interpolation policy and blending are the caller's choice. Periodic metadata alone does not prove a visually seamless asset.
- `decodeScalar`, `decodeSigned`, `srgbToLinear` for explicit decode math; use `spec.channels` to decide swizzle, `spec.scale`/`offset` for metric fields. Do not double-convert sRGB.
- `textureFormat`, `uploadWebGL2`, `uploadWebGPU` for explicitly decoded straight, unflipped RGBA8 bytes. Upload helpers do not decode images; pick a decoder that preserves the required channels and transfer. They create no mipmaps. WebGL helper sets linear/clamp defaults and restores texture binding/unpack state. WebGPU leaves sampler choice to caller. GPU errors, limits, usage and texture lifetime remain caller responsibilities. A texture containing normal/data/height is not an sRGB color texture.
- For 16-bit PNG or unspecified transfer the automatic RGBA8 helper refuses to choose a format. Preserve the native samples with an explicit decoder and format, or deliberately create a separate measured lower-precision variant. Do not send height through an ordinary canvas conversion. For scalar PNG authoring/independent CPU decoding see `examples/fluid_decode.py`; it is not a GPU importer.

```js
import { role, roleURL, atlasFrame, atlasUV } from './amt_bridge.mjs';
const manifestURL = new URL('./bridge.json', import.meta.url);
const manifest = await (await fetch(manifestURL)).json();
const effect = role(manifest, 'smoke', 'beauty');
const imageURL = roleURL(manifestURL, effect);
const frame = atlasFrame(effect, 0.1);
const uv = atlasUV(effect, frame.index, 0.5, 0.5);
// Your image loader, renderer, shader and particle system use these values.
```

### Godot

The optional `amt_bridge.gd` is a plain Godot 4 `RefCounted` script. Copy the handoff folder into your chosen project location, not over unrelated files. Use `preload` to call helpers, load the appropriate resources using Godot's ordinary import pipeline, and write your own scenes and shaders. For structured runtime data see [Godot 4](BRIDGE.md#godot-4). Include `bridge.json` and, when present, `runtime.bin` in export filters if your exported project reads it at runtime. The script does not add autoloads or modify project.godot. It offers `read_manifest`, `role`, `role_path`, `atlas_frame`, `atlas_uv`, `decode_scalar`. In shader code use `source_color` only for sRGB roles; inspect actual imported precision separately, particularly for 16-bit scalar maps. Godot may require format-aware custom import or conversion. The bridge does not create TRES, TSCN or runtime particles, does not choose physics/LOD/collision policy, and cannot guarantee that an imported texture retains source precision.

```gdscript
const AMT = preload("res://my_bridge/amt_bridge.gd")
const MANIFEST = "res://my_bridge/bridge.json"

func example():
    var info := AMT.read_manifest(MANIFEST)
    var spec := AMT.role(info, "my_rock", "model")
    var scene = load(AMT.role_path(MANIFEST, spec))
    # Decide yourself whether/how to instantiate and attach the imported scene.
```

[Typed arrays and JavaScript functions](BRIDGE.md)
