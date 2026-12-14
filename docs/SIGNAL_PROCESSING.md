# Composable operations

## Discover only the necessary capability

```sh
python -m amt overview --operations --query "obstacle" --limit 6
python -m amt overview --operations --query "FM" --limit 5
python -m amt describe amt.audio_graph.render_graph
python -m amt describe amt.liquid_fields.particle_step --brief
python -m amt describe fluid.compose
```

## Audio: optional modular signal graph

```python
from amt.audio_graph import render_graph, export_stems
from amt.audio_loudness import master_buffer
nodes = {
    'mod': {'op':'oscillator','params':{'hz':6}},
    'voice': {'op':'oscillator','inputs':['mod'],'params':{'hz':110,'fm_hz':40}},
    'body': {'op':'synth','params':{'type':'modal','design':{'material':'steel'}}},
    'mix': {'op':'mix','inputs':['voice','body'],'params':{'gains_db':[-12,-3]}},
}
result = render_graph(nodes, ['voice','body','mix'], duration=1.5, seed=2)
export_stems('output/stems', {'voice':result['voice']*10**(-12/20),
                            'body':result['body']*10**(-3/20)}, fade_ms=5)
pcm, report = master_buffer(result['mix'], {'peak_db':-2})
```

13 node operations: input (existing buffers), synth (existing modal/noise/harmonic/burst/contact), oscillator (optional FM), gain, multiply (AM), envelope, filter, DSP (existing EQ/dynamics), mix, delay, distortion, pan and convolve. Shared 48 kHz timeline, mono/stereo, finite DAG with memoized branches, stable per-node random seeds, bounded duration/sample budget. Graph does not replace `audio.compose`; no realtime feedback graph, live audio or artistic quality guarantee. Delay provides bounded feedback taps. Distortion is not oversampled. The convolve input must be a mono impulse response aligned to the timeline; input fit `pad_trim` can prepare shorter recordings. Existing `audio_dsp.read_source` supplies WAV audio. Manage provenance for custom Python sources yourself.

Existing recipe `audio.compose` accepts `"export_stems": true`. For each take it writes aligned PCM24 WAVs (including leading/trailing silence, gain and pan); common gain prevents clipping and preserves relative balance. `stems` metadata states the common gain and files; export roles `stem_1_<layer>` etc. Stems reconstruct the **pre-master** mix within PCM quantization after shared linear fade/crossfade/gain; independent mastering, compression or nonlinear bus processing is not reversible by summing stems. `export_stems` also accepts arbitrary named same-shape buffers directly. Do not normalize individual stems. Technical audit is not listening approval.

## Fluid improvements

Existing `fluid.compose` path recipes now export spatially and temporally variable flow fields instead of constant normalized downstream vectors. Local variation depends on speed, kinematic viscosity, turbulence, cohesion and seed. The mean longitudinal speed is authored; scale is read from existing flow metadata. This is a periodic **artistic velocity field**; it is not a measured CFD solution or exact advection of all artwork maps. Old built constant-flow assets remain auditable.

`pool` optional fields:

- `obstacles_uv`: list of up to 32 solid polygons in normalized UV coordinates, 3..64 vertices each. Mask blocks transport between cells. Obstacles are static.
- `bed_m`: finite size×size elevation grid in metres, added to existing slope. Height atlas encodes *depth above bed*, not absolute surface elevation. Caller adds terrain height and chooses mesh.
- `spill_policy`: `local` preserves old behavior; `redistribute` offers over-depth liquid to adjacent unblocked capacity before overflow. Work bounded. Volume ledger counts injection, drainage, overflow and retained volume. Pool is a diffusion-based height cache, not an inertial shallow-water wave solver.

Independent Python operations `path_velocity`, `particle_step`, `deposit_particles` permit custom approaches. `particle_step` transports 2D/3D parcels in a caller-supplied vector Field with repulsion, local velocity averaging, bounded substeps and sliding against static grid obstacles. It is not calibrated SPH, does not account for finite collision radii, dynamic obstacles or feedback from particles to fluid; caller may deposit particle weights with `deposit_particles` and implement further behavior.

## Shared data core, material and VFX

`amt.data_core.Field` stores immutable finite scalar grids or component-last vector grids, 2D/3D, explicit axis names, first-sample-center origin, positive grid spacing and unit. Sample in world coordinates ordered by axes, obtain gradient, smooth, use semi-Lagrangian advection, and pass between custom operations. `surface_mask` samples the same field on geometry and texture grids. `displace_vertices` uses a field and caller-selected vertex directions. Caller still defines all material channels, physical meaning, topology and UV.

`GasGrid.step(dt, injection, force=..., density_source=..., heat_source=...)` optionally accepts custom force and source arrays on the existing gas grid, velocity component-first and spatial axes depth/down/right. Convert component-last fields with `np.moveaxis`; solver coordinates and units are its own artistic coordinate space. These sources add per unit solver time. `crossfade_frames` provides complementary seam blending for arbitrary equal-layout temporal arrays; it shortens the sequence, cannot turn physically discontinuous geometry into a physically periodic simulation, and does not normalize normals or convert color space automatically.

`export_field` writes `field.json` and little-endian contiguous `field.bin`. Default float64 preserves Field values; opt-in float32 conversion reports maximum absolute error. `load_field` verifies shape and SHA-256. No pickled objects. JS `decodeField`/`fetchField` and Godot `read_field` consume the same format (copy the optional helper file). No runtime library requirement.

## Bridge: fewer manual conversions, still optional

```sh
python -m amt bridge output/build --target godot --ids liquid --out output/liquid-godot --portable-scalars
python -m amt bridge-verify output/liquid-godot
```

Only JavaScript, WebGL, WebGPU and Godot. Export always retains selected original files. `--portable-scalars` additionally packs selected grayscale 16-bit PNG roles into linear RGBA8 high byte R, low byte G, with a tracked `portable_scalar` contract. The original source and full 16-bit integer value are preserved. No sRGB transform, lossy GPU compression or mipmaps for packed data. Bilinear samples decode as `(65280*R+255*G)/65535` using normalized **linear** R/G, without rounding each byte; then apply role scale/offset. Exact integers are preserved at texel centers. Normalized linear interpolation is also preserved by the linear decoding formula. Configure actual engine import appropriately. `portable_scalar` can be passed directly to existing JS upload helpers with decoded RGBA8 bytes.

Metadata-derived `shader_parameters` (Python/GDScript) and `shaderParameters` (JS) expose atlas size, actual rectangles, timeline and decode constants without hardcoded frame counts or tiles. JS additionally provides manifest and raw field decoding. Optional stateless GLSL, WGSL and Godot shader include helpers implement atlas UV, scalar, packed16 and velocity decoding. Use existing `atlasFrame`/`atlas_frame` to choose current and next frames with mix from actual timeline metadata; caller supplies shader uniforms and interpolates. No material, shader binding or render architecture policy. No changes to target game files. Original payload and auxiliary files are verified by hash. No Godot or GPU runtime compiler was available for final visual integration tests; JS data decoding was tested with Node. 

## Practical example and limitations

```sh
python -m examples.composable output/composable
```

One arbitrary spatial field controls a material mask, geometry displacement and a liquid bed. The sample writes raw typed fields, depth and packed PNG, custom audio graph stems, and a report.
