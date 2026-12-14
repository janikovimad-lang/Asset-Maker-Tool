# Bridge for JavaScript, WebGL, WebGPU and Godot

The target selects the helper files. All four platforms share bridge.json and runtime.bin. Use runtime.export for live Python values and integration.export_bridge to include asset roles.

## JavaScript, WebGL and WebGPU

```python
from amt import runtime, layout, particles, foley
from amt.events import Curve

zone = layout.Box((0,0,0), (6,3,4))
p = particles.ParticleSet([[0,1,0]], velocity=[0,-1,0])
frames, events = particles.simulate(p, .5)
runtime.export("handoff", {
    "zone": zone,
    "frames": runtime.particles(frames),
    "events": events,
    "gain": Curve([[0,0],[.1,1],[.5,0]]),
    "sound": foley.contact("wood","concrete")
}, target="webgl")
```

Run `python -m amt bridge-verify handoff`. Serve the directory over HTTP and import its module.

```js
import {fetchRuntime, particleFrame, attach, mixLayers, sampleTrack} from './handoff/amt_bridge.mjs'
const data = await fetchRuntime('./handoff/bridge.json', {verify:true})
const frame = particleFrame(data.frames, 0)
const item = attach(data.zone, [1,.6,.1], 'inner_left')
const pcm = mixLayers(data.sound)
const level = sampleTrack(data.gain, .12)
```

Fetch verification needs Web Crypto. Keep the binary beside its manifest and check server access rules.

## Godot 4

Create the following export inside the project root.

```python
from amt import runtime, geometry, particles, foley, fracture

p = particles.ParticleSet([[0,1,0]], velocity=[0,-1,0])
frames, events = particles.simulate(p, .5)
data = {
    "body": geometry.box([1, 1, 1]),
    "sound": foley.contact("wood", "concrete"),
    "particles": runtime.particles(frames),
    "events": events,
    "graph": fracture.Support({0: [0,0,0], 1: [0,1,0]}, [(0,1,.4)], [0]),
}
runtime.export("handoff", data, target="godot")
```

Verify the folder and include handoff/bridge.json and handoff/runtime.bin in the export preset. Resolve the helper from your project.

```gdscript
extends MeshInstance3D
const AMT = preload("res://handoff/amt_bridge.gd")

func _ready() -> void:
    var data := AMT.read_runtime("res://handoff/bridge.json")
    if data.is_empty():
        push_error("AMT data unavailable")
        return
    var surface := ArrayMesh.new()
    surface.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, AMT.mesh_arrays(data.body))
    mesh = surface
    $AudioStreamPlayer3D.stream = AMT.audio_stream(data.sound)
    $AudioStreamPlayer3D.play()
    var frame := AMT.particle_frame(data.particles, 0)
    var state := AMT.load_bonds(data.graph, .5)
    print(frame.count, state.broken, state.groups)
```

For existing builds, pass runtime data to integration.export_bridge. The receiving game owns its scene, materials and rendering policy.

| Godot helper | Behaviour |
|---|---|
| read_runtime / decode_runtime | Accept a manifest path or a Dictionary and PackedByteArray. Default SHA-256 verification assumes a trusted manifest. A mismatch or invalid span returns an empty dictionary. |
| mesh_arrays | Positions, normals, UVs and indices for one surface. The second argument controls winding conversion. |
| mix_layers / audio_stream | Linear gains by layer name. Return float samples or a 16-bit WAV stream clipped to ±1. |
| particle_frame | Copy the channels, count and time of a frame. Invalid indices return an empty dictionary. |
| sample_track / events_between | Step or linear interpolation and events in [start, end). |
| support_groups / load_bonds | Identify supported groups and mutate damage with scalar or per-link loads. Use integer or string IDs. |
| local_to_world | Transform a point using box centre, rotation and optional pivot. |

## Transfer format

Schema 1 stores optional runtime metadata in bridge.json. Arrays in runtime.bin use four-byte alignment, little-endian values and C order. JavaScript decodes shape and a flat Float32Array, Int32Array or Uint32Array. Keep coordinates local for precision. Dictionary keys become strings. The $array key is reserved. Unsafe integer scalars travel as text. Export evaluated data or declarative rules instead of Python callbacks.

- Sound carries mono 48 kHz layers and a specification. mixLayers applies linear gains without limiting.
- Mesh, SurfaceMesh, Field and Surface preserve channels available on the input. Pass selection.faces as a separate mask.
- Use sampleTrack and eventsBetween for curves and event streams. particleFrame exposes channel views with contiguous XYZ triplets.
- Piece carries geometry, cut IDs and slots. supportGroups reads connectivity. loadBonds updates damage in place and returns new failures and groups.
- Volume stores changed indices, distance, damage, material and cut values plus dirty keys. The application supplies the base. Export mesh(key) separately to transfer a finished surface.

## JavaScript runtime

attach follows layout.attach face conventions. chooseLayout tries alternatives in order and backtracks on overlaps. Supply the search budget, blocked boxes and an accept callback returning true for valid placements. Define zone, access and preference rules in the host. namedRandom is deterministic but differs from Python PCG64. Transfer a resolved scene or ordered alternatives for exact replay.

uploadChannelGL accepts vertex or index buffers. uploadChannelGPU uses mappedAtCreation. Pass decoded channels with values. Check shader storage alignment, especially vec3 stride. GLSL and WGSL include amt_particle_center and amt_damage. The application releases GPU resources. Try `python -m amt find "js particles"`.

## Multiple targets from one build

```sh
python -m amt bridge build --target godot --target webgpu
python -m amt bridge build --target godot --target webgpu --out handoff
python -m amt bridge-verify handoff
python -m amt diagnose handoff
```

Start from a built directory. Without --out the command returns a plan per target. With --out it publishes the batch after all targets pass verification. Repeat --target with javascript, webgl, webgpu or godot. The selection, cache and --portable-scalars options apply to all targets. A single target places bridge.json directly in the output folder.

In Python, integration.export_bridge also accepts a target list. Deploy any subfolder independently. Keep platforms.json for batch checks. See [runtime export](ASSEMBLY-BRIDGE.md) for data without an asset manifest.
