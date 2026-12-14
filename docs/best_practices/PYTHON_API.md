# Python API

Use `python -m amt describe amt.geometry.box` for details. Internal helpers can require build context.

## acoustics

- [`amt.acoustics.timeline`](../../amt/acoustics.py#L110) · `timeline(source, *, reference=None, steps=12, loop=False)` — Measure spectral evolution, stable tones, waveform repetition and optional seam and reference differences.

## advanced_models

- [`amt.advanced_models.architecture`](../../amt/advanced_models.py#L36) · `architecture(ctx, p)` — Build via manifest recipe model.architecture. advanced models.architecture
- [`amt.advanced_models.gear`](../../amt/advanced_models.py#L23) · `gear(ctx, p)` — Build via manifest recipe model.gear. advanced models.gear
- [`amt.advanced_models.profile`](../../amt/advanced_models.py#L9) · `profile(ctx, p)` — Build via manifest recipe model.profile. advanced models.profile

## animation_ik

- [`amt.animation_ik.ik`](../../amt/animation_ik.py#L15) · `ik(ctx, p)` — Build via manifest recipe animation.ik. animation ik.ik
- [`amt.animation_ik.solve`](../../amt/animation_ik.py#L11) · `solve(a, b, c, target, pole)` — Use nondegenerate direct two-segment geometry and reachable target/pole; returned rotations refer to supplied rest vectors; inspect elbow orientation and singularities.

## animation_review

- [`amt.animation_review.deformed`](../../amt/animation_review.py#L31) · `deformed(doc, blob, matrices, *, only_nodes=None)` — Evaluate supported CPU skin deformation from world matrices; no guarantee of target GPU or morph behavior; inspect actual surfaces.
- [`amt.animation_review.inspect_animation`](../../amt/animation_review.py#L50) · `inspect_animation(path, clip_name=None, samples=17)` — Choose unique clip or index and adequate samples; supports limited TRS evaluation, not all morph/cubic; sample real deformation and loop.
- [`amt.animation_review.poses`](../../amt/animation_review.py#L23) · `poses(doc, blob, name, times)` — Sample supported clip at explicit times, not arbitrary morph/cubic; review boundary and fast-motion samples.
- [`amt.animation_review.world`](../../amt/animation_review.py#L9) · `world(doc, overrides=None)` — Evaluate node hierarchy with compatible overrides; use actual rest/animated TRS and check matrix convention; not engine scene physics.

## animation_tools

- [`amt.animation_tools.append`](../../amt/animation_tools.py#L53) · `append(w, name, channels)` — Add uniquely named clip with validated channels to existing writer; preserve source clips and inspect produced GLB.
- [`amt.animation_tools.author`](../../amt/animation_tools.py#L65) · `author(ctx, p)` — Build via manifest recipe animation.author. animation tools.author
- [`amt.animation_tools.bake`](../../amt/animation_tools.py#L79) · `bake(ctx, p)` — Build via manifest recipe animation.bake. animation tools.bake
- [`amt.animation_tools.clip`](../../amt/animation_tools.py#L23) · `clip(doc, name)` — Select unique clip by name or #index, especially duplicate/unnamed clips; verify selected duration and tracks.
- [`amt.animation_tools.continuous`](../../amt/animation_tools.py#L46) · `continuous(q)` — Maintain quaternion sign continuity across samples; preserve actual rotations, don't confuse sign flip with full rotation path.
- [`amt.animation_tools.names`](../../amt/animation_tools.py#L10) · `names(doc)` — Use unique named nodes as lookup; ambiguous names are not safe track or rig targets; inspect actual GLB names.
- [`amt.animation_tools.output`](../../amt/animation_tools.py#L61) · `output(ctx, w, prov, extra)` — animation tools.output Inspect the contract and source before composing.
- [`amt.animation_tools.retarget`](../../amt/animation_tools.py#L91) · `retarget(ctx, p)` — Build via manifest recipe animation.retarget. animation tools.retarget
- [`amt.animation_tools.rotation`](../../amt/animation_tools.py#L19) · `rotation(q)` — Interpret normalized glTF XYZW quaternion in correct frame; don't use Euler degrees or WXYZ order; test known orientations.
- [`amt.animation_tools.sample`](../../amt/animation_tools.py#L38) · `sample(t, v, method, path, at)` — Evaluate supported track at selected times with proper path/interpolation; don't linearly interpolate quaternions yourself; verify time bounds and STEP behavior.
- [`amt.animation_tools.tracks`](../../amt/animation_tools.py#L30) · `tracks(doc, blob, a)` — Read supported local TRS track arrays from compatible clip; handle interpolation restrictions, not a generic morph/cubic evaluator.

## asset_optimize

- [`amt.asset_optimize.audio`](../../amt/asset_optimize.py#L112) · `audio(ctx, p)` — Build via manifest recipe audio.compress. asset optimize.audio
- [`amt.asset_optimize.ffmpeg`](../../amt/asset_optimize.py#L106) · `ffmpeg(args)` — asset optimize.ffmpeg Inspect the contract and source before composing.
- [`amt.asset_optimize.file_source`](../../amt/asset_optimize.py#L58) · `file_source(ctx, p)` — asset optimize.file source Inspect the contract and source before composing.
- [`amt.asset_optimize.glb_recipe`](../../amt/asset_optimize.py#L13) · `glb_recipe(ctx, p, reduce=False)` — Build via manifest recipe model.optimize. asset optimize.glb recipe
- [`amt.asset_optimize.reduce_recipe`](../../amt/asset_optimize.py#L55) · `reduce_recipe(ctx, p)` — Build via manifest recipe animation.reduce. asset optimize.reduce recipe
- [`amt.asset_optimize.resize_float`](../../amt/asset_optimize.py#L63) · `resize_float(a, shape)` — asset optimize.resize float Inspect the contract and source before composing.
- [`amt.asset_optimize.resize_image`](../../amt/asset_optimize.py#L67) · `resize_image(im, shape, role)` — asset optimize.resize image Inspect the contract and source before composing.
- [`amt.asset_optimize.texture`](../../amt/asset_optimize.py#L79) · `texture(ctx, p)` — Build via manifest recipe texture.optimize. asset optimize.texture

## atelier

- [`amt.atelier.Selection`](../../amt/atelier.py#L70) · `Selection(mesh: amt.geometry.Mesh, faces: numpy.ndarray, vertices: numpy.ndarray, edges: numpy.ndarray) -> None` — atelier.Selection Inspect the contract and source before composing.
- [`amt.atelier.Selection.boundary`](../../amt/atelier.py#L76) · `Selection.boundary(self)` — Ordered perimeter loops, with no duplicated closing vertex. See docs/MODELING.md.
- [`amt.atelier.Selection.combine`](../../amt/atelier.py#L102) · `Selection.combine(self, other=None, op='union')` — Boolean operations on face and vertex masks. See docs/MODELING.md.
- [`amt.atelier.Selection.grow`](../../amt/atelier.py#L116) · `Selection.grow(self, distance)` — Positive expands, negative erodes on the welded edge graph. See docs/MODELING.md.
- [`amt.atelier.Selection.weights`](../../amt/atelier.py#L128) · `Selection.weights(self, radius=0)` — Soft geodesic falloff in metres, suitable for masks and protected edits. See docs/MODELING.md.
- [`amt.atelier.add_to`](../../amt/atelier.py#L643) · `add_to(writer, name, mesh, material)` — Append one named mesh to a GLB Writer with automatic tangent splitting for normals. See docs/MODELING.md.
- [`amt.atelier.bridge`](../../amt/atelier.py#L431) · `bridge(first, second)` — Join matching ordered rings by a strip, preserving the first ring direction. See docs/MODELING.md.
- [`amt.atelier.chains`](../../amt/atelier.py#L577) · `chains(segments)` — Stitch unordered segments into open or closed polylines, splitting at junctions. See docs/MODELING.md.
- [`amt.atelier.deform`](../../amt/atelier.py#L332) · `deform(mesh, mode, amount, weights=None, protect=None, axis=(0, 1, 0), origin=None, seed=0, scale=0.1)` — Local non-destructive edit. Welding preserves seams. Protected points stay fixed. See docs/MODELING.md.
- [`amt.atelier.distance`](../../amt/atelier.py#L254) · `distance(points, segments)` — Exact Euclidean distance to a nonempty collection of 3D segments. See docs/MODELING.md.
- [`amt.atelier.field`](../../amt/atelier.py#L198) · `field(mesh, kind, axis=(0, 1, 0), target=None, selection=None)` — Per-vertex scalar samples. Distances use metres and curvature uses signed degrees. See docs/MODELING.md.
- [`amt.atelier.geometry_spec`](../../amt/atelier.py#L628) · `geometry_spec(mesh, slots=None)` — Encode mesh as an inline model.compose geometry including optional face slot names. See docs/MODELING.md.
- [`amt.atelier.intersection`](../../amt/atelier.py#L517) · `intersection(mesh, target)` — Return noncoplanar triangle intersection segments between two meshes. See docs/MODELING.md.
- [`amt.atelier.merge`](../../amt/atelier.py#L309) · `merge(meshes)` — Combine buffers retaining authored normals, topology and UV seams. See docs/MODELING.md.
- [`amt.atelier.panel`](../../amt/atelier.py#L455) · `panel(selection, inset=0, depth=0, bevel=0, segments=3)` — Extrude planar regions with holes. Inset and bevel require one convex loop. See docs/GEOMETRY.md.
- [`amt.atelier.path`](../../amt/atelier.py#L267) · `path(mesh, start, end)` — Shortest edge path between two nearest vertices, crossing duplicated UV seams. See docs/MODELING.md.
- [`amt.atelier.section`](../../amt/atelier.py#L279) · `section(mesh, point, normal)` — Slice triangles with a plane. Return segment pairs, skipping coplanar faces. See docs/MODELING.md.
- [`amt.atelier.select`](../../amt/atelier.py#L152) · `select(mesh, normal=None, tolerance=10, near=None, radius=None, axis=None, interval=None, angle=None, mask=None, slots=None, slot=None)` — Choose faces, vertex neighbourhoods or signed dihedral edges. Face filters intersect. See docs/MODELING.md.
- [`amt.atelier.shell`](../../amt/atelier.py#L506) · `shell(mesh, thickness)` — Thicken an open oriented mesh inward and close its boundary loops. See docs/MODELING.md.
- [`amt.atelier.split`](../../amt/atelier.py#L323) · `split(selection)` — Extract a compact independent mesh of selected triangles. See docs/MODELING.md.
- [`amt.atelier.transition`](../../amt/atelier.py#L604) · `transition(first, second, count=32)` — Resample two closed profiles by length and align cyclic starts before bridging. See docs/MODELING.md.
- [`amt.atelier.trim`](../../amt/atelier.py#L549) · `trim(mesh, point, normal)` — Clip to positive half-space, interpolating UVs. Cut ends stay open. See docs/MODELING.md.

## audio

- [`amt.audio.impact`](../../amt/audio.py#L74) · `impact(ctx, p)` — Build via manifest recipe audio.impact. audio.impact
- [`amt.audio.load`](../../amt/audio.py#L9) · `load(path)` — audio.load Inspect the contract and source before composing.
- [`amt.audio.normalize`](../../amt/audio.py#L23) · `normalize(a, db)` — audio.normalize Inspect the contract and source before composing.
- [`amt.audio.output`](../../amt/audio.py#L28) · `output(ctx, name, a, db)` — audio.output Inspect the contract and source before composing.
- [`amt.audio.prepare`](../../amt/audio.py#L35) · `prepare(ctx, p)` — Build via manifest recipe audio.prepare. audio.prepare

## audio_authoring

- [`amt.audio_authoring.generate_environment`](../../amt/audio_authoring.py#L31) · `generate_environment(ctx, p)` — Build via manifest recipe audio.environment. audio authoring.generate environment
- [`amt.audio_authoring.generate_event`](../../amt/audio_authoring.py#L16) · `generate_event(ctx, p)` — Build via manifest recipe audio.event. audio authoring.generate event
- [`amt.audio_authoring.generate_machine`](../../amt/audio_authoring.py#L24) · `generate_machine(ctx, p)` — Build via manifest recipe audio.machine. audio authoring.generate machine
- [`amt.audio_authoring.master`](../../amt/audio_authoring.py#L81) · `master(ctx, p)` — Build via manifest recipe audio.master. audio authoring.master
- [`amt.audio_authoring.mix`](../../amt/audio_authoring.py#L54) · `mix(ctx, p)` — Build via manifest recipe audio.mix. audio authoring.mix
- [`amt.audio_authoring.options`](../../amt/audio_authoring.py#L9) · `options(p, default_duration, maximum=30)` — audio authoring.options Inspect the contract and source before composing.
- [`amt.audio_authoring.result`](../../amt/audio_authoring.py#L13) · `result(takes, loop, provenance)` — audio authoring.result Inspect the contract and source before composing.
- [`amt.audio_authoring.source`](../../amt/audio_authoring.py#L41) · `source(ctx, p)` — Resolve explicit licensed local WAV or declared WAV-take dependency; respect one-based take index/trim and inherited provenance; no compressed input conversion.
- [`amt.audio_authoring.variations`](../../amt/audio_authoring.py#L67) · `variations(ctx, p)` — Build via manifest recipe audio.variations. audio authoring.variations

## audio_composition

- [`amt.audio_composition.bounds`](../../amt/audio_composition.py#L21) · `bounds(p, default, shift=1)` — audio composition.bounds Inspect the contract and source before composing.
- [`amt.audio_composition.compose`](../../amt/audio_composition.py#L78) · `compose(ctx, p)` — Recipe adapter for layered sound; use managed audio.compose for provenance, limits and takes; listen to decoded result.
- [`amt.audio_composition.curve`](../../amt/audio_composition.py#L12) · `curve(keys, n, name, lo=0, hi=1)` — Use normalized layer-relative envelope keys and finite amplitudes; inspect endpoints and avoid abrupt gain jumps.
- [`amt.audio_composition.dependency_issues`](../../amt/audio_composition.py#L67) · `dependency_issues(p, depends)` — audio composition.dependency issues Inspect the contract and source before composing.
- [`amt.audio_composition.loudness_master`](../../amt/audio_composition.py#L120) · `loudness_master(ctx, p)` — Recipe adapter for WAV mastering; use audio.loudness with explicit source and peak ceiling; verify decoded metrics.
- [`amt.audio_composition.synthesize`](../../amt/audio_composition.py#L26) · `synthesize(p, n, rng, shift)` — Synthesize one validated layer using explicit RNG and sample budget; inspect standalone signal before master; prefer recipe for mixed asset.

## audio_dsp

- [`amt.audio_dsp.as_audio`](../../amt/audio_dsp.py#L12) · `as_audio(a)` — Normalize supported array layout for DSP, preserve mono/stereo channels; validate finite values and actual sample rate separately.
- [`amt.audio_dsp.band_noise`](../../amt/audio_dsp.py#L39) · `band_noise(rng, n, lo, hi)` — Use RNG and valid band below Nyquist for noise layer; spectral shaping not brick-wall; audition the result at matched level.
- [`amt.audio_dsp.crossfade_loop`](../../amt/audio_dsp.py#L32) · `crossfade_loop(a, ms)` — Use overlap shorter than half clip; output length shrinks, update runtime loop duration; listen across several repeats.
- [`amt.audio_dsp.db`](../../amt/audio_dsp.py#L68) · `db(x)` — audio dsp.db Inspect the contract and source before composing.
- [`amt.audio_dsp.envelope`](../../amt/audio_dsp.py#L20) · `envelope(a, e)` — Apply controlled amplitude shape across signal frames; choose endpoints to preserve intended attack/decay, compare actual waveform.
- [`amt.audio_dsp.fade`](../../amt/audio_dsp.py#L24) · `fade(a, ms=5)` — Choose brief fade to suppress clicks without erasing transient; inspect signal and listen.
- [`amt.audio_dsp.metrics`](../../amt/audio_dsp.py#L71) · `metrics(a, loop=False)` — Compute waveform and spectral metrics including estimated true peak.
- [`amt.audio_dsp.peak_estimate`](../../amt/audio_dsp.py#L63) · `peak_estimate(a, loop=False)` — Estimate peak using oversampling, pass intended loop behavior; not a certified true-peak meter; check final quantized audio.
- [`amt.audio_dsp.peaking`](../../amt/audio_dsp.py#L79) · `peaking(freq, gain, q)` — Design parametric EQ with intended frequency/gain/Q; avoid unnecessary extreme boosts and check peak after filtering.
- [`amt.audio_dsp.periodic_noise`](../../amt/audio_dsp.py#L44) · `periodic_noise(rng, n, lo, hi, slope=0.0)` — Use periodic shaped noise for loopable beds; verify decoded loop endpoints and perceived repetition after processing.
- [`amt.audio_dsp.pitch`](../../amt/audio_dsp.py#L51) · `pitch(a, semitones)` — Resample pitch deliberately; duration changes, reserve tail space; compare timbre and aliasing at extremes.
- [`amt.audio_dsp.process`](../../amt/audio_dsp.py#L84) · `process(a, p, loop=False)` — Offline EQ, compressor and optional level control; explicit settings and no runtime.
- [`amt.audio_dsp.read_source`](../../amt/audio_dsp.py#L129) · `read_source(path)` — Load bounded WAV audio into normalized 48 kHz floating-point samples.
- [`amt.audio_dsp.stereo`](../../amt/audio_dsp.py#L56) · `stereo(a, pan=0.0)` — Pan mono equal-power or balance stereo source; check mono compatibility and output peak; not spatial acoustics.
- [`amt.audio_dsp.write_take`](../../amt/audio_dsp.py#L113) · `write_take(ctx, name, a, master=None, loop=False, fade_ms=5)` — audio dsp.write take Inspect the contract and source before composing.

## audio_graph

- [`amt.audio_graph.export_stems`](../../amt/audio_graph.py#L73) · `export_stems(directory, stems, *, loop_crossfade_ms=0, fade_ms=0)` — Export aligned PCM24 layers with common gain and no per-layer normalization.
- [`amt.audio_graph.render_graph`](../../amt/audio_graph.py#L13) · `render_graph(nodes, outputs, *, duration, seed=0, inputs=None)` — Render named reusable DAG branches using AMT synthesis and offline DSP at 48 kHz.

## audio_loudness

- [`amt.audio_loudness.loudness`](../../amt/audio_loudness.py#L13) · `loudness(a)` — Measure 48 kHz mono/stereo normalized signal; integrated unavailable under 400 ms/below gate; not certified meter; cross-check independent decoder.
- [`amt.audio_loudness.master_buffer`](../../amt/audio_loudness.py#L38) · `master_buffer(a, p, loop=False, fade_ms=5)` — Apply optional DSP and peak-constrained mastering at 48 kHz; not an artistic approval.
- [`amt.audio_loudness.mastering_options`](../../amt/audio_loudness.py#L28) · `mastering_options(p)` — audio loudness.mastering options Inspect the contract and source before composing.
- [`amt.audio_loudness.write_master`](../../amt/audio_loudness.py#L58) · `write_master(ctx, name, a, p, loop=False, fade_ms=5)` — Write mastered PCM via matching bit-depth contract; verify decoded samples and headers; use fresh controlled path and preserve original.

## audio_review

- [`amt.audio_review.inspect_audio`](../../amt/audio_review.py#L15) · `inspect_audio(path, loop=False)` — Measure decoded WAV with intended loop flag; interpret estimated peak and unavailable LUFS correctly; listening required.
- [`amt.audio_review.preview`](../../amt/audio_review.py#L20) · `preview(path, out, loop=False)` — Generate waveform/spectrogram at controlled new path; no subjective audio quality inference; listen to actual WAV.

## audio_synthesis

- [`amt.audio_synthesis.add_burst`](../../amt/audio_synthesis.py#L42) · `add_burst(a, rng, start, material, strength, size, duration=0.24)` — Add a deliberately timed short material event to a buffer; keep offset and tail within intended clip; listen for clutter or clipping.
- [`amt.audio_synthesis.environment`](../../amt/audio_synthesis.py#L97) · `environment(rng, n, style)` — audio synthesis.environment Inspect the contract and source before composing.
- [`amt.audio_synthesis.event`](../../amt/audio_synthesis.py#L47) · `event(rng, n, style, material, intensity, size)` — audio synthesis.event Inspect the contract and source before composing.
- [`amt.audio_synthesis.machine`](../../amt/audio_synthesis.py#L77) · `machine(rng, n, style, rpm, load, mode)` — audio synthesis.machine Inspect the contract and source before composing.
- [`amt.audio_synthesis.modal_hit`](../../amt/audio_synthesis.py#L29) · `modal_hit(rng, n, material, intensity, size)` — Use material-themed impact including contact noise, not pure modal resonance; choose audio.compose modal for independent control and listen for unintended noise.

## authoring

- [`amt.authoring.AssetBundle`](../../amt/authoring.py#L187) · `AssetBundle(root)` — Open a verified build or unpacked bundle; do not mutate tracked files concurrently; inspect inventory before file access.
- [`amt.authoring.AssetBundle.asset`](../../amt/authoring.py#L201) · `asset(name)` — Retrieve one verified detached entry by actual ID; inspect metadata instead of inferring filenames.
- [`amt.authoring.AssetBundle.contract`](../../amt/authoring.py#L206) · `contract(name, *, role=None, frame=None, texel=None, clip=None)` — Inspect tracked output roles, coordinate metadata and frame or texel details when preparing assets for import.
- [`amt.authoring.AssetBundle.file`](../../amt/authoring.py#L211) · `file(name, filename=None)` — Resolve tracked file; give explicit filename for map/take bundles; never treat arbitrary path as tracked file; handle missing or corrupt data as error.
- [`amt.authoring.AssetBundle.inventory`](../../amt/authoring.py#L198) · `inventory()` — Get detached tracked entries, not proposed output; check file roles and hashes, not just nominal IDs.
- [`amt.authoring.AuthoringProject`](../../amt/authoring.py#L62) · `AuthoringProject(source_root)` — Use mutable local draft for reusable asset graphs, not runtime; bind one existing source root, don't share mutable instance across threads; compile before delivery.
- [`amt.authoring.AuthoringProject.add`](../../amt/authoring.py#L86) · `add(asset)` — Add ordinary asset with unique portable ID; forward dependencies allowed but graph must resolve on compile; use declared depends, not magic name scanning.
- [`amt.authoring.AuthoringProject.build`](../../amt/authoring.py#L155) · `build(target, ids=None)` — Build selected closure in new target; use deliver if audit/pack required; audit and review result explicitly.
- [`amt.authoring.AuthoringProject.compile`](../../amt/authoring.py#L150) · `compile()` — Freeze draft to immutable ProjectDocument and validate DAG; compile is not recipe build; review exact bytes and source root.
- [`amt.authoring.AuthoringProject.deliver`](../../amt/authoring.py#L156) · `deliver(target, ids=None, *, strict=False, include_dependencies=False, quality_report_enabled=False)` — Atomic build/audit/package; use explicit final IDs, optional strict and quality report; review compiled manifest and selected ZIP, not just status.
- [`amt.authoring.AuthoringProject.from_manifest`](../../amt/authoring.py#L70) · `from_manifest(file)` — Import manifest for editing, not byte-preserving provenance; canonical serialization may change; compare compiled data.
- [`amt.authoring.AuthoringProject.instantiate`](../../amt/authoring.py#L92) · `instantiate(prefix, template, *, parameters=None, inputs=None)` — Expand data-only template with explicit prefix, typed params and already-declared inputs; no recursive evaluation or auto-conversion; check returned ID map.
- [`amt.authoring.AuthoringProject.preflight`](../../amt/authoring.py#L154) · `preflight(ids=None)` — Validate selected closure and known family/backend constraints; not full nested/source validation; inspect ready and issues before real build.
- [`amt.authoring.capabilities`](../../amt/authoring.py#L182) · `capabilities(prefix=None)` — Discover family/backend metadata by prefix; do not infer actual compatibility or working backend from detection; inspect returned contract before build.
- [`amt.authoring.load_workflow`](../../amt/authoring.py#L160) · `load_workflow(file)` — Load data-only JSON from stable source directory; use template references rather than interpolated strings; preflight expanded IDs.

## blender_backend

- [`amt.blender_backend.author`](../../amt/blender_backend.py#L59) · `author(script, target, blender=None)` — Run trusted local Blender script to produce custom asset; preserve source and licenses, inspect actual output; no untrusted script execution.
- [`amt.blender_backend.bridge`](../../amt/blender_backend.py#L23) · `bridge()` — blender backend.bridge Inspect the contract and source before composing.
- [`amt.blender_backend.build`](../../amt/blender_backend.py#L26) · `build(ctx, p)` — Build via manifest recipe model.blend. blender backend.build
- [`amt.blender_backend.executable`](../../amt/blender_backend.py#L8) · `executable(explicit=None)` — Resolve local trusted executable, optionally explicit path; detection not successful execution; do not download implicitly.
- [`amt.blender_backend.render`](../../amt/blender_backend.py#L41) · `render(source, target, blender=None, resolution=720, samples=24)` — Render supported model at controlled fresh path with local Blender; start moderate resolution/samples; compare target rendering separately.
- [`amt.blender_backend.run`](../../amt/blender_backend.py#L15) · `run(command, timeout=240)` — blender backend.run Inspect the contract and source before composing.

## blender_bridge

- [`amt.blender_bridge.export`](../../amt/blender_bridge.py#L19) · `export(target, objects, animations)` — blender bridge.export Inspect the contract and source before composing.
- [`amt.blender_bridge.render`](../../amt/blender_bridge.py#L36) · `render(source, target, resolution=720, samples=24)` — blender bridge.render Inspect the contract and source before composing.
- [`amt.blender_bridge.render_with_fallback`](../../amt/blender_bridge.py#L7) · `render_with_fallback(scene)` — blender bridge.render with fallback Inspect the contract and source before composing.

## bridge_data

- [`amt.bridge_data.pack_scalar16`](../../amt/bridge_data.py#L19) · `pack_scalar16(source, destination)` — Lossless high-R low-G 16-bit scalar encoding in linear RGBA8 PNG.
- [`amt.bridge_data.shader_parameters`](../../amt/bridge_data.py#L8) · `shader_parameters(spec)` — Extract uniform-ready atlas rectangles and decode constants from metadata.

## cad

- [`amt.cad.build`](../../amt/cad.py#L7) · `build(ctx, p)` — Build via manifest recipe model.step. cad.build

## catalog

- [`amt.catalog.catalog`](../../amt/catalog.py#L16) · `catalog(prefix=None)` — Filter by literal prefix to reduce context; catalog is reference, not validation of arbitrary parameter values.
- [`amt.catalog.guide`](../../amt/catalog.py#L12) · `guide(kind)` — Get detached targeted recipe contract; example fixture licenses are placeholders, replace with real provenance; read nested contracts and best practices.
- [`amt.catalog.parameter_issues`](../../amt/catalog.py#L19) · `parameter_issues(kind, params)` — Use for structural key/conditional checks; no complete numeric or nested validation; use recipe build for definitive errors.

## character_assets

- [`amt.character_assets.accessor`](../../amt/character_assets.py#L10) · `accessor(doc, blob, i)` — Read a validated core accessor with known semantics; don't trust arbitrary unsupported GLB; inspect document and verify shape/type.
- [`amt.character_assets.accessory`](../../amt/character_assets.py#L91) · `accessory(ctx, p)` — Build via manifest recipe model.accessory_fit. character assets.accessory
- [`amt.character_assets.audit`](../../amt/character_assets.py#L18) · `audit(path, required_joints=(), required_clips=())` — Inspect existing supported skinned GLB and required names; no repair/anatomical validation; verify actual poses/import separately.
- [`amt.character_assets.intake`](../../amt/character_assets.py#L61) · `intake(ctx, p)` — Build via manifest recipe character.audit. character assets.intake
- [`amt.character_assets.morph`](../../amt/character_assets.py#L69) · `morph(ctx, p)` — Build via manifest recipe character.morph. character assets.morph
- [`amt.character_assets.similarity`](../../amt/character_assets.py#L81) · `similarity(source, target, allow_scale=True)` — Use paired non-collinear 3D landmarks in compatible metre frames; optional uniform scale; residual not proof of no intersection.

## cli

- [`amt.cli.main`](../../amt/cli.py#L10) · `main(argv=None)` — cli.main Inspect the contract and source before composing.

## common

- [`amt.common.AssetError`](../../amt/common.py#L6) · `AssetError()` — Treat as a controlled authoring/validation failure, preserve diagnostic text, and rebuild fresh after fixing cause. Do not mask failures or publish partial outputs.
- [`amt.common.Context`](../../amt/common.py#L83) · `Context(source, output, built)` — Managed recipe adapter context; normally supplied by build, not constructed by end users. Preserve source root, output directory and built dependencies.
- [`amt.common.Context.dependency`](../../amt/common.py#L91) · `dependency(name)` — Access already-built explicitly declared dependency; check actual metadata and expected family; not arbitrary project lookup.
- [`amt.common.Context.input`](../../amt/common.py#L88) · `input(path)` — Resolve a local input from recipe source root, not cwd; use real source license; no implicit downloading or conversion.
- [`amt.common.Recipe`](../../amt/common.py#L96) · `Recipe(name, summary, params, build, optional=())` — Registry declaration for an adapter, not general runtime generator API; keep exact contract and tests aligned if extending toolkit.
- [`amt.common.fields`](../../amt/common.py#L64) · `fields(obj, allowed, required=())` — Reject unsupported keys and absent required fields at adapter boundary; nested semantics still need dedicated validation.
- [`amt.common.ident`](../../amt/common.py#L69) · `ident(x)` — Use portable identifier validation for authored asset/part names; validate case-insensitive uniqueness separately in collection.
- [`amt.common.integer`](../../amt/common.py#L56) · `integer(x, name, lo, hi)` — Validate actual integral count within deliberate limits; avoid silently casting floats or booleans to counts.
- [`amt.common.json_decode`](../../amt/common.py#L13) · `json_decode(raw)` — Parse finite strict JSON input and reject invalid numbers; use existing reader rather than permissive json.loads for external manifest data.
- [`amt.common.json_read`](../../amt/common.py#L34) · `json_read(path)` — Read local JSON with existing finite-value validation; keep source stable; for manifests use ProjectDocument snapshot when provenance matters.
- [`amt.common.json_write`](../../amt/common.py#L37) · `json_write(path, data)` — Serialize finite JSON to a controlled authoring path; do not overwrite verified build metadata; use managed publication when atomic behavior matters.
- [`amt.common.number`](../../amt/common.py#L47) · `number(x, name, lo=None, hi=None)` — Validate finite numeric value and explicit bounds; keep booleans distinct from numbers and units documented.
- [`amt.common.require`](../../amt/common.py#L9) · `require(condition, message)` — Use for explicit invariant validation with useful error text in custom authoring; not a substitute for testing the actual output.
- [`amt.common.safe_relative`](../../amt/common.py#L74) · `safe_relative(root, path)` — Resolve source or tracked path within explicit root; reject escape/symlink problems; keep sources stable against concurrent mutation.
- [`amt.common.sha`](../../amt/common.py#L40) · `sha(path)` — Measure actual file SHA-256 for provenance/integrity; not proof of quality, license or complete input cache identity.
- [`amt.common.vec`](../../amt/common.py#L60) · `vec(x, n, name, lo=None, hi=None)` — Validate a finite vector with correct dimensionality and optional component limits; choose world/local and metre/degree units first.

## components

- [`amt.components.compile_components`](../../amt/components.py#L33) · `compile_components(source_root, data)` — Compile nested data-only component instances with typed input ports and named outputs into a standard validated DAG. The returned aliases are explicit, not runtime objects.

## composition

- [`amt.composition.audit_composition`](../../amt/composition.py#L324) · `audit_composition(path, meta)` — Reinspect actual exported hierarchy and material links against metadata; verify build integrity separately; not artistic approval.
- [`amt.composition.compose`](../../amt/composition.py#L206) · `compose(ctx, p)` — Build via manifest recipe model.compose. composition.compose
- [`amt.composition.dependency_issues`](../../amt/composition.py#L391) · `dependency_issues(params, declared)` — Structural preflight for nested references; no asset files opened.
- [`amt.composition.expand_parts`](../../amt/composition.py#L47) · `expand_parts(parts)` — Expand authored repeats with deterministic names and limits; inspect duplicates and counts before exporting.
- [`amt.composition.local_transforms`](../../amt/composition.py#L158) · `local_transforms(parts, anchors, *, query=None, placements=None)` — Resolve parent-local and attachment transforms; inspect world socket alignment; no runtime constraints.
- [`amt.composition.point_bounds`](../../amt/composition.py#L43) · `point_bounds(points, matrix)` — Compute bounding box from actual points; use for coarse spatial checks, not exact collision or mass center.
- [`amt.composition.pose`](../../amt/composition.py#L21) · `pose(position=(0, 0, 0), rotation=(0, 0, 0))` — Use explicit pose with local translation and rotation; verify coordinate convention and handedness; no automatic collision solving.
- [`amt.composition.sockets`](../../amt/composition.py#L35) · `sockets(data)` — Validate named local rigid frames; use explicit rotation and translation, verify attachment alignment after origin shifts.
- [`amt.composition.spatial_checks`](../../amt/composition.py#L177) · `spatial_checks(specs, bounds, frames, *, world=None, query=None, triangles=None)` — Use AABB and socket measurements as conservative geometric checks; not exact collisions; choose meaningful tolerances.

## composition_geometry

- [`amt.composition_geometry.StaticAsset`](../../amt/composition_geometry.py#L122) · `StaticAsset(path)` — Reuse only supported static core GLB; reject skin/animation/morph/camera or unsupported accessors; preserve source material and origin.
- [`amt.composition_geometry.StaticAsset.instantiate`](../../amt/composition_geometry.py#L166) · `instantiate(w, mesh_offset, name)` — Instantiate registered static dependency nodes with valid mesh offset and name; do not re-register data per identical instance; verify world bounds.
- [`amt.composition_geometry.StaticAsset.register`](../../amt/composition_geometry.py#L146) · `register(w)` — Register imported buffers/materials once for compatible Writer; keep returned offsets tied to that writer; inspect embedded images.
- [`amt.composition_geometry.SurfaceMesh`](../../amt/composition_geometry.py#L17) · `SurfaceMesh(mesh, slots, sockets=field(default_factory=dict))` — Pair validated mesh with one material-slot label per triangle; choose slot identity before export; split hard edges/UVs at geometry level. Optional local sockets are available on generated loft sections.
- [`amt.composition_geometry.primitive`](../../amt/composition_geometry.py#L23) · `primitive(p)` — Build supported reusable geometry from exact definition; choose slot assignments and UV convention; prefer recipe for full validation/publication.
- [`amt.composition_geometry.write_surfaces`](../../amt/composition_geometry.py#L90) · `write_surfaces(writer, name, surface, materials)` — Register validated mesh and complete slot-to-material mapping in Writer, reuse compatible geometry buffers; inspect actual primitives and materials.

## contracts

- [`amt.contracts.dependency_contract_issues`](../../amt/contracts.py#L22) · `dependency_contract_issues(a, kinds)` — Check known reference positions rather than scanning all strings; explicit dependencies and actual recipe checks still required.
- [`amt.contracts.output_family`](../../amt/contracts.py#L9) · `output_family(kind)` — Use coarse declared family to route dependencies; never treat it as proof of skin, clip, UV, map role or codec compatibility.

## custom_mesh

- [`amt.custom_mesh.custom`](../../amt/custom_mesh.py#L39) · `custom(ctx, p)` — Build via manifest recipe model.mesh. custom mesh.custom
- [`amt.custom_mesh.mesh_from_arrays`](../../amt/custom_mesh.py#L9) · `mesh_from_arrays(p, f, uv, n=None)` — Convert triangle data with matching UV and optional normals; use split vertices for hard edges; validate winding and imported silhouette.
- [`amt.custom_mesh.publish`](../../amt/custom_mesh.py#L25) · `publish(ctx, p, mesh, extra=None)` — custom mesh.publish Inspect the contract and source before composing.
- [`amt.custom_mesh.terrain`](../../amt/custom_mesh.py#L48) · `terrain(ctx, p)` — Build via manifest recipe model.terrain. custom mesh.terrain

## data_core

- [`amt.data_core.Field`](../../amt/data_core.py#L8) · `Field(values, origin, spacing, axes, unit='1')` — Immutable finite scalar/component-last grid; explicit origin, spacing, axes and unit.
- [`amt.data_core.Field.advect`](../../amt/data_core.py#L69) · `advect(velocity, dt, *, boundary='nearest', method='euler')` — Semi-Lagrangian field transport; not conservative; explicit timestep and boundary.
- [`amt.data_core.Field.gradient`](../../amt/data_core.py#L54) · `gradient(*, boundary='nearest')` — Finite-difference gradient, component order follows axes.
- [`amt.data_core.Field.positions`](../../amt/data_core.py#L66) · `positions()` — World-space sample center positions in declared axis order.
- [`amt.data_core.Field.sample`](../../amt/data_core.py#L32) · `sample(points, *, boundary='nearest', points_axes=None, order=1)` — Interpolated samples at world-space positions; axis order follows field.
- [`amt.data_core.Field.smooth`](../../amt/data_core.py#L60) · `smooth(radius, *, boundary='nearest')` — Gaussian smooth with radius in grid coordinate units, preserving component axes.
- [`amt.data_core.Field.with_values`](../../amt/data_core.py#L28) · `with_values(values, unit=None)` — Reuse spatial grid with replacement data, including scalar/vector conversions.
- [`amt.data_core.crossfade_frames`](../../amt/data_core.py#L116) · `crossfade_frames(frames, overlap)` — Crossfade a finite sequence seam with complementary weights; color space and normal normalization are caller responsibility.
- [`amt.data_core.displace_vertices`](../../amt/data_core.py#L85) · `displace_vertices(positions, directions, field, *, scale=1.0, points_axes=None, boundary='nearest')` — Displace mesh vertices in caller-selected directions; does not change topology.
- [`amt.data_core.export_field`](../../amt/data_core.py#L92) · `export_field(directory, field, *, dtype='float64')` — Export typed little-endian field data plus shape, axes, units and integrity metadata; explicit precision.
- [`amt.data_core.load_field`](../../amt/data_core.py#L105) · `load_field(directory)` — Validate and decode an exchanged field without arbitrary object deserialization.
- [`amt.data_core.surface_mask`](../../amt/data_core.py#L79) · `surface_mask(field, positions, *, low=0.0, high=1.0, points_axes=None, boundary='nearest')` — Map shared spatial field to mesh vertex or texture masks.

## delivery

- [`amt.delivery.deliver`](../../amt/delivery.py#L54) · `deliver(file, target, ids=None, strict=False, include_dependencies=False, *, quality_report_enabled=False)` — Atomic authoring publication from stable inputs; strict rejects REVIEW; optional QA outside ZIP; inspect report and actual asset files.
- [`amt.delivery.preflight`](../../amt/delivery.py#L14) · `preflight(file, ids=None)` — Use fast structural/backend/family checks on selected IDs; no proof of actual recipe compatibility; run real delivery.

## detail_surfaces

- [`amt.detail_surfaces.cells`](../../amt/detail_surfaces.py#L14) · `cells(rng, x, y, count)` — Periodic jittered cell field with first/second closest distances.
- [`amt.detail_surfaces.detail`](../../amt/detail_surfaces.py#L84) · `detail(ctx, p)` — Build via manifest recipe material.detail. detail surfaces.detail

## diagnostics

- [`amt.diagnostics.coverage`](../../amt/diagnostics.py#L20) · `coverage()` — Audit contracts against the inventory and count indexed operations by module and namespace.
- [`amt.diagnostics.inspect`](../../amt/diagnostics.py#L393) · `inspect(value, *, kind='auto', reference=None, loop=False, links=(), joints=(), size=96, detail=False, operation=None)` — Review a value, a decoded buffer, a file, an assembly or a published directory. Report issues without editing inputs.
- [`amt.diagnostics.validate`](../../amt/diagnostics.py#L92) · `validate(operation, params)` — Preflight named arguments across Python, recipes, CLI, DSP and native helpers. Checks depend on declared constraints.

## discovery

- [`amt.discovery.connect`](../../amt/discovery.py#L664) · `connect(source, target, *, max_steps=3)` — Find a short typed candidate chain. Shared families do not imply argument or shape compatibility.
- [`amt.discovery.contract`](../../amt/discovery.py#L377) · `contract(name)` — Retrieve a Python, recipe, CLI, DSP or native helper contract by its search identifier.
- [`amt.discovery.describe_operation`](../../amt/discovery.py#L70) · `describe_operation(name, *, brief=False)` — Describe a documented operation by its fully qualified Python name without importing it.
- [`amt.discovery.search`](../../amt/discovery.py#L527) · `search(query, *, limit=5)` — Rank catalogue IDs by intent. Intersect kind:, module:, in:, out: and param: filters. A suggestion indicates a spelling fallback.
- [`amt.discovery.search_operations`](../../amt/discovery.py#L124) · `search_operations(query=None, *, limit=20)` — Search documented operation names, signatures, purposes and annotated data types.

## effect_art

- [`amt.effect_art.cinematic`](../../amt/effect_art.py#L56) · `cinematic(ctx, p)` — Build via manifest recipe vfx.coherent. effect art.cinematic
- [`amt.effect_art.effect`](../../amt/effect_art.py#L17) · `effect(kind, n, t, noise, phase, loop=False)` — effect art.effect Inspect the contract and source before composing.
- [`amt.effect_art.particles`](../../amt/effect_art.py#L66) · `particles(ctx, p)` — Build via manifest recipe particle.atlas. effect art.particles
- [`amt.effect_art.rgba`](../../amt/effect_art.py#L14) · `rgba(rgb, alpha)` — effect art.rgba Inspect the contract and source before composing.
- [`amt.effect_art.texture`](../../amt/effect_art.py#L8) · `texture(rng, n)` — effect art.texture Inspect the contract and source before composing.

## effect_composition

- [`amt.effect_composition.audit_effect`](../../amt/effect_composition.py#L114) · `audit_effect(base, meta)` — Inspect actual synchronized effect atlases and metadata; not real target blending/HDR or visual quality approval.
- [`amt.effect_composition.compose`](../../amt/effect_composition.py#L63) · `compose(ctx, p)` — Build via manifest recipe vfx.compose. effect composition.compose
- [`amt.effect_composition.config`](../../amt/effect_composition.py#L12) · `config(p, n, seed, allow_volume)` — effect composition.config Inspect the contract and source before composing.
- [`amt.effect_composition.finish`](../../amt/effect_composition.py#L26) · `finish(layers, n, t, variation=(1.0, 0.0), *, periodic=False, surface=False)` — effect composition.finish Inspect the contract and source before composing.
- [`amt.effect_composition.frame_metrics`](../../amt/effect_composition.py#L42) · `frame_metrics(im)` — Read actual frame/alpha/emission diagnostics; interpret temporal changes descriptively, not as artistic scores; use actual playback.
- [`amt.effect_composition.particles`](../../amt/effect_composition.py#L98) · `particles(ctx, p)` — Build via manifest recipe particle.compose. effect composition.particles
- [`amt.effect_composition.publish`](../../amt/effect_composition.py#L46) · `publish(ctx, ims, ems, cols, pad, fps, emit, losses, seed, layers, extra, *, mode='one_shot', surfaces=None)` — effect composition.publish Inspect the contract and source before composing.

## effect_layers

- [`amt.effect_layers.PlanarLayer`](../../amt/effect_layers.py#L39) · `PlanarLayer(p, n, seed)` — Create validated normalized 2D layer with fixed seed; inspect silhouette at target size before adding noise and emission.
- [`amt.effect_layers.PlanarLayer.render`](../../amt/effect_layers.py#L62) · `render(t, variation=(1.0, 0.0), *, periodic=False)` — Evaluate layer at normalized time and chosen variation; preserve continuous noise phase, not independent frame seeds; use coherent blend.
- [`amt.effect_layers.VolumeLayer`](../../amt/effect_layers.py#L106) · `VolumeLayer(p, seed)` — Create bounded offline gas layer with validated injection and units; avoid claiming calibrated fluid dynamics; inspect memory/time.
- [`amt.effect_layers.VolumeLayer.render`](../../amt/effect_layers.py#L141) · `render(t, n)` — Render front orthographic state at normalized time and output size; no shared depth or HDR; inspect alpha and borders.
- [`amt.effect_layers.VolumeLayer.step`](../../amt/effect_layers.py#L122) · `step(dt, t, *, force=None, density_source=None, heat_source=None, transport='midpoint')` — Advance existing state sequentially with appropriate positive timestep and normalized injection time; do not evaluate out of sequence.
- [`amt.effect_layers.curve`](../../amt/effect_layers.py#L14) · `curve(keys, name)` — Validate normalized time keys covering 0..1; avoid abrupt unintended jumps and choose correct layer-specific envelope.
- [`amt.effect_layers.empty`](../../amt/effect_layers.py#L30) · `empty(n)` — effect layers.empty Inspect the contract and source before composing.
- [`amt.effect_layers.over`](../../amt/effect_layers.py#L24) · `over(back, front)` — Combine premultiplied linear layer buffers in declared order; avoid mixing straight alpha or gamma-space values; check emission composition.
- [`amt.effect_layers.smooth`](../../amt/effect_layers.py#L10) · `smooth(x)` — effect layers.smooth Inspect the contract and source before composing.
- [`amt.effect_layers.value`](../../amt/effect_layers.py#L20) · `value(keys, t)` — Sample validated curve at normalized time; use one coherent time domain for all synchronized effect layers.

## events

- [`amt.events.Curve`](../../amt/events.py#L170) · `Curve(keys, mode='linear')` — Sampled scalar or vector track. Keys are rows of time followed by channels. See docs/PARTICLES.md.
- [`amt.events.Curve.__call__`](../../amt/events.py#L187) · `Curve.__call__(self, time)` — Evaluate at one or more times with clamped ends. See docs/PARTICLES.md.
- [`amt.events.Curve.combine`](../../amt/events.py#L260) · `Curve.combine(self, other, op=<ufunc 'add'>)` — Evaluate both curves at their union of knots and combine values. See docs/PARTICLES.md.
- [`amt.events.Curve.edit`](../../amt/events.py#L198) · `Curve.edit(self, op, value=None, seed=0)` — Transform keys using delay, stretch, reverse, scale, noise, power, resample, smooth, derivative, integral, loop or a callback. See docs/PARTICLES.md.
- [`amt.events.Curve.remap`](../../amt/events.py#L248) · `Curve.remap(self, low, high, bounds=None)` — Clamp and map the input range into new limits, per channel. See docs/PARTICLES.md.
- [`amt.events.Curve.triggers`](../../amt/events.py#L265) · `Curve.triggers(self, level, kind='trigger')` — Find upward threshold crossings, interpolating continuous keys. See docs/PARTICLES.md.
- [`amt.events.Event`](../../amt/events.py#L36) · `Event(time, kind='event', position=None, intensity=1.0, **attributes)` — JSON-compatible event. Optional world-space XYZ data and caller-defined attributes. See docs/PARTICLES.md.
- [`amt.events.EventStream`](../../amt/events.py#L53) · `EventStream(rows=())` — Chronologically sorted events with stable order for equal timestamps. See docs/PARTICLES.md.
- [`amt.events.EventStream.cluster`](../../amt/events.py#L71) · `EventStream.cluster(self, window=0.025, radius=None, by=('kind',), limit=None)` — Group by anchored time window and optional spatial radius. Preserve summed intensity. See docs/PARTICLES.md.
- [`amt.events.EventStream.curve`](../../amt/events.py#L137) · `EventStream.curve(self, duration, window=0.02, attribute='intensity', aggregation='sum')` — Bin events to a scalar Track. density reports occurrences per second. See docs/PARTICLES.md.
- [`amt.events.EventStream.filter`](../../amt/events.py#L61) · `EventStream.filter(self, kind=None, where=None, start=0, end=inf)` — Select by kind, predicate or half-open interval. See docs/PARTICLES.md.
- [`amt.events.Timeline`](../../amt/events.py#L11) · `Timeline(duration: float, fps: float = 60, audio_rate: int = 48000) -> None` — Independent visual and audio clocks with half-open intervals. See docs/PARTICLES.md.
- [`amt.events.Timeline.frame`](../../amt/events.py#L27) · `Timeline.frame(self, time)` — Frame containing the instant. End time is exclusive. See docs/PARTICLES.md.
- [`amt.events.Timeline.sample`](../../amt/events.py#L23) · `Timeline.sample(self, time)` — Nearest sample, without quantizing to a video frame. See docs/PARTICLES.md.
- [`amt.events.Timeline.times`](../../amt/events.py#L31) · `Timeline.times(self)` — Video frame start times in seconds. See docs/PARTICLES.md.

## fluid_authoring

- [`amt.fluid_authoring.audit_fluid`](../../amt/fluid_authoring.py#L94) · `audit_fluid(base, meta, output)` — fluid authoring.audit fluid Inspect the contract and source before composing.
- [`amt.fluid_authoring.compose`](../../amt/fluid_authoring.py#L29) · `compose(ctx, p)` — Recipe adapter for offline maps/cache and integration; prefer fluid.compose for validation and publication; engine remains responsible for actual shader.
- [`amt.fluid_authoring.depth_atlas`](../../amt/fluid_authoring.py#L18) · `depth_atlas(out, heights, cols, pad, scale)` — Encode linear uint16 pool depth/ripple with explicit scale semantics; preserve frame rectangles, decode actual exported values to validate volume.
- [`amt.fluid_authoring.inspect_fluid`](../../amt/fluid_authoring.py#L88) · `inspect_fluid(directory)` — Reopen actual fluid asset data and ledger; not file hash verification or visual refraction; audit build separately.
- [`amt.fluid_authoring.pool_mesh`](../../amt/fluid_authoring.py#L25) · `pool_mesh(extent)` — Generate the static pool proxy for integration; do not claim final deforming water surface from proxy alone; use decoded height on adequate tessellation.
- [`amt.fluid_authoring.save_atlas`](../../amt/fluid_authoring.py#L14) · `save_atlas(out, images, cols, pad, mode)` — fluid authoring.save atlas Inspect the contract and source before composing.

## fluid_motion

- [`amt.fluid_motion.droplets`](../../amt/fluid_motion.py#L131) · `droplets(p, physical, seed, origin, *, period=None)` — Generate deterministic advisory samples from explicit source/sink or XYZ; not actual coupled droplet motion or volume; test target emitter.
- [`amt.fluid_motion.path_mesh`](../../amt/fluid_motion.py#L15) · `path_mesh(mode, p, physical)` — Create prescribed surface or ballistic jet with authored cross section; no terrain collisions or physical breakup; check frames/geometry.
- [`amt.fluid_motion.pool_config`](../../amt/fluid_motion.py#L52) · `pool_config(p, n)` — Validate finite pool boundary, capacity, grid and source/drain support; check units and geometry before simulate_pool.
- [`amt.fluid_motion.properties`](../../amt/fluid_motion.py#L10) · `properties(p)` — Validate artist-controlled fluid properties independently of runtime engine.
- [`amt.fluid_motion.simulate_pool`](../../amt/fluid_motion.py#L87) · `simulate_pool(p, physical, n, frames, duration)` — Conservative offline height diffusion with static obstacles, bed elevations and optional local overflow redistribution.

## fluid_review

- [`amt.fluid_review.normalized`](../../amt/fluid_review.py#L12) · `normalized(x)` — fluid review.normalized Inspect the contract and source before composing.
- [`amt.fluid_review.raster`](../../amt/fluid_review.py#L16) · `raster(path, mode, w=420, h=320)` — fluid review.raster Inspect the contract and source before composing.
- [`amt.fluid_review.render_preview`](../../amt/fluid_review.py#L36) · `render_preview(base, meta, out)` — Produce diagnostic mesh/atlas playback; no actual refraction or engine lighting/collision. Review target shader separately.

## fluid_surface

- [`amt.fluid_surface.appearance`](../../amt/fluid_surface.py#L7) · `appearance(p)` — Validate independent visual style; keep sRGB colors and linear data distinct; no built-in runtime shader.
- [`amt.fluid_surface.surface_frame`](../../amt/fluid_surface.py#L18) · `surface_frame(n, phase, style, seed, *, pool=False, wet=None, depth=None, source=None, depth_spacing=None)` — Create synchronized color/normal/mask artwork at shared phase; use consistent seed and material maps; verify linear data vs sRGB and atlas frame alignment.
- [`amt.fluid_surface.u8`](../../amt/fluid_surface.py#L15) · `u8(a)` — fluid surface.u8 Inspect the contract and source before composing.

## foley

- [`amt.foley.Body`](../../amt/foley.py#L28) · `Body(material: str, form: str = 'solid', size: float = 1.0, thickness: float = 0.02, support: str = 'free', wear: float = 0.0, roughness: float = 0.45, fill: float = 0.0, hollow: bool = False, damping: float = 1.0, modes: tuple = ()) -> None` — foley.Body Inspect the contract and source before composing.
- [`amt.foley.Sound`](../../amt/foley.py#L111) · `Sound(layers: dict, spec: dict = <factory>) -> None` — foley.Sound Inspect the contract and source before composing.
- [`amt.foley.Sound.add`](../../amt/foley.py#L118) · `Sound.add(self, name, buffer)` — foley.Sound.add Inspect the contract and source before composing.
- [`amt.foley.Sound.decay`](../../amt/foley.py#L136) · `Sound.decay(self, name, seconds)` — foley.Sound.decay Inspect the contract and source before composing.
- [`amt.foley.Sound.gain`](../../amt/foley.py#L132) · `Sound.gain(self, name, db)` — foley.Sound.gain Inspect the contract and source before composing.
- [`amt.foley.Sound.mix`](../../amt/foley.py#L115) · `Sound.mix(self)` — foley.Sound.mix Inspect the contract and source before composing.
- [`amt.foley.Sound.remove`](../../amt/foley.py#L127) · `Sound.remove(self, name)` — foley.Sound.remove Inspect the contract and source before composing.
- [`amt.foley.body`](../../amt/foley.py#L73) · `body(material, **properties)` — Material name + optional Body fields, or an existing Body / dictionary. See amt.foley and docs/FOLEY.md.
- [`amt.foley.body_from_model`](../../amt/foley.py#L82) · `body_from_model(model, material=None, **overrides)` — Infer dimensions from Mesh.positions or metadata with dimensions in metres. See amt.foley and docs/FOLEY.md.
- [`amt.foley.contact`](../../amt/foley.py#L217) · `contact(a, b, action='impact', force=0.75, angle=0, duration=1.2, seed=0, secondary=True, position=None, friction=None, contact_ms=None, resonance=1.0, brightness=1.0)` — Render two objects into editable layers. Angle in degrees from the normal. See amt.foley and docs/FOLEY.md.
- [`amt.foley.detail`](../../amt/foley.py#L174) · `detail(buffer, kind, amount=0.1, seed=0)` — Transform any mono buffer. Use result - input for a separate residual layer. See amt.foley and docs/FOLEY.md.
- [`amt.foley.from_field`](../../amt/foley.py#L420) · `from_field(a, b, field, points, axes, seed=0, **options)` — Map scalar field values at contact coordinates to force. See amt.foley and docs/FOLEY.md.
- [`amt.foley.sequence`](../../amt/foley.py#L433) · `sequence(events, duration)` — Align (time_s, Sound or mono array) pairs to animation markers, retaining layers. See amt.foley and docs/FOLEY.md.
- [`amt.foley.vary`](../../amt/foley.py#L388) · `vary(sound, count=4, force=None, consistency=0.85, seed=0)` — Rerender the original contact specification with linked variations. See amt.foley and docs/FOLEY.md.

## foley_cli

- [`amt.foley_cli.register`](../../amt/foley_cli.py#L8) · `register(sub)` — foley cli.register Inspect the contract and source before composing.
- [`amt.foley_cli.run`](../../amt/foley_cli.py#L20) · `run(args)` — foley cli.run Inspect the contract and source before composing.

## foley_export

- [`amt.foley_export.batch`](../../amt/foley_export.py#L53) · `batch(source, targets, actions, forces, out, variants=1, seed=0, normalize='group', peak_db=-2, reference=None, **options)` — Cartesian product to a fresh folder. Relative dynamics preserved by default. See amt.foley and docs/FOLEY.md.
- [`amt.foley_export.export`](../../amt/foley_export.py#L26) · `export(sound, path, peak_db=-2, normalize='individual', reference=None)` — Write one new mono PCM16 file. Reference mode uses a common reference peak. See amt.foley and docs/FOLEY.md.

## foley_reference

- [`amt.foley_reference.analyze`](../../amt/foley_reference.py#L26) · `analyze(source)` — WAV, Sound or 48 kHz array to JSON-compatible spectrum and envelope. See amt.foley and docs/FOLEY.md.
- [`amt.foley_reference.match`](../../amt/foley_reference.py#L68) · `match(sound, reference, strength=0.75, parts=('spectrum', 'envelope'))` — Bounded spectral and envelope transfer. Returns a mono render. See amt.foley and docs/FOLEY.md.
- [`amt.foley_reference.search`](../../amt/foley_reference.py#L119) · `search(sound, reference, vary=None, trials=32, keep=3, seed=0, score=None)` — Return top candidates with render and parameters. Trial zero is baseline. See amt.foley and docs/FOLEY.md.

## forces

- [`amt.forces.bake`](../../amt/forces.py#L62) · `bake(spec, low, high, shape)` — Sample an inclusive XYZ box to a ZYX Field with XYZ components for texture upload.
- [`amt.forces.cache`](../../amt/forces.py#L120) · `cache(spec, positions, velocities, duration, *, fps=30, substeps=1)` — Bake fixed population particles with compact offsets and XYZ positions, omitting unused channels.
- [`amt.forces.evaluate`](../../amt/forces.py#L37) · `evaluate(spec, points)` — Sample a portable expression at N×3 points. Return N×3 accelerations.
- [`amt.forces.field`](../../amt/forces.py#L9) · `field(*terms)` — Compose uniform, radial and vortex acceleration terms. Negative radial strength attracts.
- [`amt.forces.shader`](../../amt/forces.py#L78) · `shader(spec, language='godot')` — Emit a pure amt_force(p) function for Godot, GLSL or WGSL shaders.

## fracture

- [`amt.fracture.Piece`](../../amt/fracture.py#L102) · `Piece(mesh: amt.geometry.Mesh, slots: numpy.ndarray, cuts: numpy.ndarray) -> None` — Closed geometry with per-face material labels and provenance for every cut. See docs/DESTRUCTION.md.
- [`amt.fracture.Piece.measure`](../../amt/fracture.py#L116) · `Piece.measure(self, density=1)` — Return signed-volume-based volume, mass and centroid for an oriented closed part. See docs/DESTRUCTION.md.
- [`amt.fracture.Piece.region`](../../amt/fracture.py#L109) · `Piece.region(self, cut=None)` — Select all inner faces or one numbered cut for emission and material authoring. See docs/DESTRUCTION.md.
- [`amt.fracture.Piece.spec`](../../amt/fracture.py#L129) · `Piece.spec(self)` — Produce model.compose geometry including original and newly exposed slots. See docs/DESTRUCTION.md.
- [`amt.fracture.Support`](../../amt/fracture.py#L331) · `Support(centers, links, anchors)` — Weighted connectivity for arbitrary authored parts. No implicit dynamics. See docs/DESTRUCTION.md.
- [`amt.fracture.Support.groups`](../../amt/fracture.py#L359) · `Support.groups(self)` — Return connected components and their current anchor status, including isolated nodes. See docs/DESTRUCTION.md.
- [`amt.fracture.Support.load`](../../amt/fracture.py#L385) · `Support.load(self, values, time=0)` — Apply scalar, per-bond or callback loads. Emit only new breaks and losses of support. See docs/DESTRUCTION.md.
- [`amt.fracture.accumulate`](../../amt/fracture.py#L30) · `accumulate(previous, load, resistance=1, protect=0)` — Accumulate normalized damage. Return new state and a mask of first threshold crossings. See docs/DESTRUCTION.md.
- [`amt.fracture.balance`](../../amt/fracture.py#L531) · `balance(source, parts, density=1, *, densities=None, removed=(0, 0), tolerance=1e-05)` — Check volume and mass balance of closed pieces, allowing explicit removed m³ and kg.
- [`amt.fracture.bonds`](../../amt/fracture.py#L300) · `bonds(parts, strength=1)` — Infer shared cut interfaces from one partition. Capacity equals shared area times strength. See docs/DESTRUCTION.md.
- [`amt.fracture.combine`](../../amt/fracture.py#L420) · `combine(points, fields, weights=None)` — Sum weighted XYZ vectors from grids, point callbacks or arrays in a shared frame.
- [`amt.fracture.deform`](../../amt/fracture.py#L69) · `deform(mesh, weights, displacement, protect=None)` — Apply scalar normal displacement or XYZ vectors with optional protected vertices. See docs/DESTRUCTION.md.
- [`amt.fracture.influence`](../../amt/fracture.py#L12) · `influence(points, path, radius, falloff=None)` — Evaluate a radial point or swept polyline weight at arbitrary world samples. See docs/DESTRUCTION.md.
- [`amt.fracture.partition`](../../amt/fracture.py#L261) · `partition(source, seeds, inside='inside', tile=0.2)` — Voronoi partition of a convex solid by supplied XYZ sites. Empty cells omitted. See docs/DESTRUCTION.md.
- [`amt.fracture.piece`](../../amt/fracture.py#L136) · `piece(mesh, slots=None)` — Validate watertight oriented input after welding UV seams and preserve exterior slots. See docs/DESTRUCTION.md.
- [`amt.fracture.propagate`](../../amt/fracture.py#L602) · `propagate(support, loads, *, exposure=1, time=0)` — Apply one exposure to Support then redistribute forces after breaks, charging only increases in demand.
- [`amt.fracture.split`](../../amt/fracture.py#L219) · `split(source, point, normal, inside='inside', tile=0.2, time=0, intensity=1)` — Split a closed part by a plane. Return positive part, negative part and a fracture stream. See docs/DESTRUCTION.md.
- [`amt.fracture.stress`](../../amt/fracture.py#L558) · `stress(support, loads)` — Solve an anchored vector spring graph. Report bond forces, utilization and unsupported components without mutation.
- [`amt.fracture.transfer`](../../amt/fracture.py#L452) · `transfer(rest, deformed, parts, *, attributes=None, interior=None)` — Map rest-space pieces through a vertex deformation. Return new Pieces and parallel face attribute dictionaries.

## geometry

- [`amt.geometry.Mesh`](../../amt/geometry.py#L7) · `Mesh(positions, normals, uv, triangles)` — Construct aligned positions/normals/UV/triangles; split vertices at hard edges/UV seams; validate before any writer call.
- [`amt.geometry.Mesh.moved`](../../amt/geometry.py#L24) · `moved(offset)` — Use explicit translation in same metre frame; preserve original and recompute bounds; do not shift twice after origin handling.
- [`amt.geometry.Mesh.rotated`](../../amt/geometry.py#L27) · `rotated(rotation)` — Use proper rotation matrix for positions/normals; avoid treating scale or shear as rotation; validate transformed normals and winding.
- [`amt.geometry.Mesh.validate`](../../amt/geometry.py#L13) · `validate()` — Check finite geometry, valid indices and orientation; not manifold/self-intersection guarantee; inspect silhouette and topology separately.
- [`amt.geometry.box`](../../amt/geometry.py#L30) · `box(size, bevel=0.0, segments=3, tile_m=None)` — Use actual XYZ sizes and moderate bevel/segments; tile_m where suitable; inspect bevel relative to smallest dimension and face UVs.
- [`amt.geometry.cylinder`](../../amt/geometry.py#L112) · `cylinder(radius, height, segments=48)` — Set radius and height, choose segments based on silhouette; Y axis; verify caps, normals and actual bounds.
- [`amt.geometry.lathe`](../../amt/geometry.py#L77) · `lathe(profile, segments=48)` — Use simple closed radius/Y profile with appropriate winding; avoid self intersections or degenerate radii; check seam and end geometry.
- [`amt.geometry.pipe`](../../amt/geometry.py#L151) · `pipe(points, radius, wall, bend_radius, segments=32)` — Use well-separated route points, valid wall and bend radius; increase segments only if needed; inspect bore, bends and self intersections.
- [`amt.geometry.rotation_xyz`](../../amt/geometry.py#L117) · `rotation_xyz(deg)` — Use intended XYZ degrees, not radians or world-space Euler assumption; test known axes before composing transform.
- [`amt.geometry.rounded_path`](../../amt/geometry.py#L124) · `rounded_path(points, radius, steps=12)` — Round path where enough straight span exists; avoid reversal/coincident points; inspect bend continuity and extent.

## geometry_review

- [`amt.geometry_review.compare_animation`](../../amt/geometry_review.py#L80) · `compare_animation(before, after, out)` — Compare sampled matching clip poses at normalized times; no proof of equal duration or continuous motion; inspect timing and contact separately.
- [`amt.geometry_review.contact_sheet`](../../amt/geometry_review.py#L47) · `contact_sheet(before, after, out, size=256)` — Compare source/candidate at common world scale; silhouette IoU is view-specific, not exact topology, material or artistic equivalence.
- [`amt.geometry_review.frame`](../../amt/geometry_review.py#L38) · `frame(tris, view, center, span, size=256)` — geometry review.frame Inspect the contract and source before composing.
- [`amt.geometry_review.load_model`](../../amt/geometry_review.py#L30) · `load_model(path)` — Use supported ordinary triangle GLB and known sample budgets; no PBR/morph/extensions; inspect unsupported review warnings.
- [`amt.geometry_review.pose_sheet`](../../amt/geometry_review.py#L64) · `pose_sheet(path, out)` — Review sampled supported clip poses, not continuous animation guarantee; compare with real playback.
- [`amt.geometry_review.triangles`](../../amt/geometry_review.py#L14) · `triangles(doc, blob, matrices)` — geometry review.triangles Inspect the contract and source before composing.

## glb

- [`amt.glb.Writer`](../../amt/glb.py#L8) · `Writer()` — Use fresh writer for custom offline geometry; validate every mesh and material, keep data aligned; inspect exported GLB after write.
- [`amt.glb.Writer.accessor`](../../amt/glb.py#L27) · `accessor(array, kind, target=None)` — Use typed finite arrays and matching glTF accessor kind; check counts, min/max and actual vertex/index interpretation after export.
- [`amt.glb.Writer.add`](../../amt/glb.py#L84) · `add(name, mesh, material, translation=(0, 0, 0), *, tangents=None)` — Add validated mesh with stable name and intended translation; writer not general physics/scene builder; check vertex winding and actual bounds.
- [`amt.glb.Writer.material`](../../amt/glb.py#L51) · `material(spec)` — Supply supported material spec with linear factors and correct texture slots; don't pass scalar map as numeric factor; inspect material bindings.
- [`amt.glb.Writer.texture`](../../amt/glb.py#L37) · `texture(path)` — Embed compatible local image; track license outside raw writer; verify actual color/data roles at material assignment.
- [`amt.glb.Writer.translation_clip`](../../amt/glb.py#L107) · `translation_clip(name, node, times, positions)` — Author simple node translation with increasing times and matched vectors; use animation.author for richer tracks; inspect clip and endpoints.
- [`amt.glb.Writer.view`](../../amt/glb.py#L17) · `view(data, target=None)` — Add raw binary buffer view only when implementing custom GLB payloads; supply correct alignment/target, not arbitrary external paths; validate final extents.
- [`amt.glb.Writer.write`](../../amt/glb.py#L113) · `write(path)` — Write custom GLB to controlled authoring path, don't use to bypass build publication protections; inspect file and use model.import for managed delivery.
- [`amt.glb.inspect`](../../amt/glb.py#L145) · `inspect(path)` — Inspect self-contained supported core GLB and actual scene counts; bounds are base pose, not animated swept volume; use independent importer for target.
- [`amt.glb.read`](../../amt/glb.py#L125) · `read(path)` — Read supported GLB document/blob for inspection; read alone not semantic validation; run inspect before trusting content.

## glb_optimize

- [`amt.glb_optimize.access_refs`](../../amt/glb_optimize.py#L25) · `access_refs(d)` — Mutable (container, key) reference slots for the core schema.
- [`amt.glb_optimize.compact_views`](../../amt/glb_optimize.py#L66) · `compact_views(d, data)` — glb optimize.compact views Inspect the contract and source before composing.
- [`amt.glb_optimize.core_only`](../../amt/glb_optimize.py#L11) · `core_only(doc)` — glb optimize.core only Inspect the contract and source before composing.
- [`amt.glb_optimize.material_texture_refs`](../../amt/glb_optimize.py#L41) · `material_texture_refs(d)` — glb optimize.material texture refs Inspect the contract and source before composing.
- [`amt.glb_optimize.optimize`](../../amt/glb_optimize.py#L177) · `optimize(src, dst, *, reduce_keys=False, translation_tol=0.0, scale_tol=0.0, rotation_tol=0.0, max_texture_size=None)` — Use core GLB; default compaction before opt-in texture/animation changes; preserve source and verify actual metrics, contract and target import.
- [`amt.glb_optimize.reduce_linear`](../../amt/glb_optimize.py#L84) · `reduce_linear(t, v, tolerance)` — Piecewise-linear simplification. Original sample residual bounds the continuous segment error.
- [`amt.glb_optimize.reduce_rotation`](../../amt/glb_optimize.py#L100) · `reduce_rotation(t, v, tolerance_deg)` — Opt-in angular simplification; check keys and quarter points, not a continuous bound.
- [`amt.glb_optimize.remap`](../../amt/glb_optimize.py#L49) · `remap(d, name, slots, prune=True)` — Prune unreferenced items and deduplicate exact JSON descriptors only.
- [`amt.glb_optimize.resize_embedded`](../../amt/glb_optimize.py#L146) · `resize_embedded(w, maximum)` — Explicit opt-in: resize only recognized, single-role, plain embedded PNG/JPEG images.
- [`amt.glb_optimize.simplify_animation`](../../amt/glb_optimize.py#L118) · `simplify_animation(w, translation_tol, scale_tol, rotation_tol)` — glb optimize.simplify animation Inspect the contract and source before composing.

## godot

- [`amt.godot.assembly`](../../amt/godot.py#L165) · `assembly(parts, *, parents=None, transforms=None, materials=None)` — Prepare a named Godot hierarchy with shared Mesh resources, local affine transforms and optional PBR bindings.
- [`amt.godot.check_pack`](../../amt/godot.py#L129) · `check_pack(project, directory, pack, *, godot='godot')` — Mount a trusted PCK in an empty headless project. Check direct hashes or imported resource targets.
- [`amt.godot.convert`](../../amt/godot.py#L10) · `convert(values, source, target, kind='point')` — Convert XYZ points, vectors or inverse-transpose normals between two local-to-world affine matrices.
- [`amt.godot.preflight`](../../amt/godot.py#L49) · `preflight(project, directory, preset=None)` — Check Bridge integrity and estimate export coverage without editing Godot presets.
- [`amt.godot.publish`](../../amt/godot.py#L229) · `publish(directory, *, parts=None, parents=None, transforms=None, materials=None, forces=None, grid=None, cache=None, extra=None)` — Export a Godot Bridge bundle from meshes, a portable force, a ZYX vector field, particle cache and named extras.

## hard_surface

- [`amt.hard_surface.industrial`](../../amt/hard_surface.py#L6) · `industrial(ctx, p)` — Build via manifest recipe model.industrial. hard surface.industrial

## hierarchical_rig

- [`amt.hierarchical_rig.hierarchy`](../../amt/hierarchical_rig.py#L28) · `hierarchy(ctx, p)` — Recipe adapter for oriented skeleton; prefer rig.hierarchy to enforce source restrictions and managed export; inspect rest pose and weights.
- [`amt.hierarchical_rig.joint_frames`](../../amt/hierarchical_rig.py#L12) · `joint_frames(joints)` — Create oriented joint frames from explicit parent-first world rest definitions; verify local matrices and bind pose, not automatic anatomy.
- [`amt.hierarchical_rig.normalize`](../../amt/hierarchical_rig.py#L24) · `normalize(x)` — hierarchical rig.normalize Inspect the contract and source before composing.

## images

- [`amt.images.atlas`](../../amt/images.py#L7) · `atlas(frames, padding, columns)` — Pack same-size RGBA tiles with padding and explicit columns; preserve returned rects and order; avoid global mip bleed.
- [`amt.images.flipbook`](../../amt/images.py#L64) · `flipbook(ctx, p)` — Build via manifest recipe vfx.flipbook. images.flipbook
- [`amt.images.make_frame`](../../amt/images.py#L25) · `make_frame(kind, size, t, rng)` — images.make frame Inspect the contract and source before composing.
- [`amt.images.sprite`](../../amt/images.py#L97) · `sprite(ctx, p)` — Build via manifest recipe image.sprite. images.sprite
- [`amt.images.sprite_atlas`](../../amt/images.py#L126) · `sprite_atlas(ctx, p)` — Build via manifest recipe image.atlas. images.sprite atlas

## importers

- [`amt.importers.character`](../../amt/importers.py#L19) · `character(ctx, p)` — Build via manifest recipe character.prepare. importers.character
- [`amt.importers.prepare`](../../amt/importers.py#L6) · `prepare(ctx, p)` — Build via manifest recipe model.import. importers.prepare

## incremental

- [`amt.incremental.fingerprint`](../../amt/incremental.py#L11) · `fingerprint(value)` — Fingerprint a file Path, bytes, numeric ndarray or finite JSON value by content.
- [`amt.incremental.plan`](../../amt/incremental.py#L34) · `plan(inputs, tasks, previous=None, *, missing=())` — Predict affected outputs in build order from source values and task (version, dependencies) pairs.
- [`amt.incremental.update`](../../amt/incremental.py#L61) · `update(inputs, tasks, builders, cache, previous=None)` — Run dirty callbacks against a staged cache. Publish only after all callbacks succeed.

## integration

- [`amt.integration.export_bridge`](../../amt/integration.py#L94) · `export_bridge(directory, out, target, *, ids=None, bindings=None, portable_scalars=False, runtime=None)` — Export selected roles to a fresh directory. Pass one platform string or a sequence for an atomic bundle with a platforms.json index.
- [`amt.integration.plan_bridge`](../../amt/integration.py#L44) · `plan_bridge(directory, target, *, ids=None, bindings=None)` — Inspect selected tracked role metadata and plan handoff without writing files.
- [`amt.integration.verify_bridge`](../../amt/integration.py#L150) · `verify_bridge(directory)` — Check one bridge.json or all platforms.json targets including helper, shader, role and binary payload hashes.

## joinery

- [`amt.joinery.apply_fixes`](../../amt/joinery.py#L306) · `apply_fixes(parts, approved, tolerance=0.0002)` — Apply only selected seat or flush proposals to a copy. Reject unresolved joints. See docs/MODELING.md.
- [`amt.joinery.between`](../../amt/joinery.py#L151) · `between(start, end, profile)` — Extrude a closed 2D outline precisely between endpoints in metres. See docs/MODELING.md.
- [`amt.joinery.contact`](../../amt/joinery.py#L56) · `contact(source, target, direction=(0, -1, 0), region=None, samples=256, tolerance=0.0002, gap=0)` — Signed directed clearance. Missed rays count as unsupported. Positive gaps mean air. See docs/MODELING.md.
- [`amt.joinery.diagnose`](../../amt/joinery.py#L285) · `diagnose(parts, links, tolerance=0.0002)` — Report only failed author-declared joints. Never modify geometry. See docs/MODELING.md.
- [`amt.joinery.fit`](../../amt/joinery.py#L84) · `fit(source, target, direction=(0, -1, 0), region=None, mode='seat', gap=0, samples=256, tolerance=0.0002)` — Propose an independent mesh by translation, rigid flush alignment or conforming vertices. See docs/MODELING.md.
- [`amt.joinery.fit_inside`](../../amt/joinery.py#L136) · `fit_inside(mesh, low, high, clearance=0, uniform=True)` — Center and scale inside an axis-aligned envelope, with per-side clearance. See docs/MODELING.md.
- [`amt.joinery.frames`](../../amt/joinery.py#L163) · `frames(points, count, closed=False, up=None)` — Equidistant rigid frames along a polyline. Local +Y follows the tangent. See docs/MODELING.md.
- [`amt.joinery.gap_map`](../../amt/joinery.py#L300) · `gap_map(points, target, direction=(0, -1, 0))` — Signed metre gaps for a baked contact patch. NaN marks unsupported pixels. See docs/MODELING.md.
- [`amt.joinery.repeat`](../../amt/joinery.py#L232) · `repeat(parts, placements, prefix='copy', overrides=None)` — Expand a complete model.compose subtree, preserving internal attachments and sockets. See docs/MODELING.md.
- [`amt.joinery.sweep`](../../amt/joinery.py#L208) · `sweep(points, profile, closed=False, up=None, caps=True)` — Sweep arbitrary polygon sections along exact path knots, with parallel transport. See docs/MODELING.md.

## layout

- [`amt.layout.Box`](../../amt/layout.py#L63) · `Box(low: tuple, high: tuple, asset: str = '', turn: int = 0, relation: str = '', parent: str = '') -> None` — World bounds in metres, optionally carrying an asset identifier and a Y quarter turn. See docs/LAYOUT.md.
- [`amt.layout.Box.center`](../../amt/layout.py#L90) · `Box.center(self)` — Return the XYZ midpoint. See docs/LAYOUT.md.
- [`amt.layout.Box.contains`](../../amt/layout.py#L94) · `Box.contains(self, other)` — Test full containment including boundary contact. See docs/LAYOUT.md.
- [`amt.layout.Box.overlaps`](../../amt/layout.py#L101) · `Box.overlaps(self, other)` — Test positive 3D overlap. Flush face contacts are allowed. See docs/LAYOUT.md.
- [`amt.layout.Box.place`](../../amt/layout.py#L110) · `Box.place(self, mesh)` — Rotate a matching Mesh about Y and translate its actual bounds to this placement. See docs/LAYOUT.md.
- [`amt.layout.Box.size`](../../amt/layout.py#L86) · `Box.size(self)` — Return world XYZ extents. See docs/LAYOUT.md.
- [`amt.layout.adjacent`](../../amt/layout.py#L148) · `adjacent(zones, width=0)` — List pairs of side-adjacent zones with enough shared horizontal span and height overlap. See docs/LAYOUT.md.
- [`amt.layout.against`](../../amt/layout.py#L218) · `against(target, size, face='front', **options)` — Mount on a vertical wall, facing outward. Use uv=(u,0) for floor alignment. See docs/LAYOUT.md.
- [`amt.layout.along`](../../amt/layout.py#L237) · `along(target, size, count, face='front', v=0, **options)` — Space a row along a wall or support without overlapping footprints. See docs/LAYOUT.md.
- [`amt.layout.attach`](../../amt/layout.py#L162) · `attach(target, size, face='top', uv=(0.5, 0.5), gap=0, asset='', turn=None, parent='')` — Place on top, hang under a ceiling or mount against a wall at normalized face coordinates. See docs/LAYOUT.md.
- [`amt.layout.bounds`](../../amt/layout.py#L123) · `bounds(mesh, asset='')` — Extract an axis-aligned planning proxy from a solid mesh. See docs/LAYOUT.md.
- [`amt.layout.divide`](../../amt/layout.py#L128) · `divide(zone, axis, ratios, gap=0)` — Split a region proportionally along x, y or z with optional space between children. See docs/LAYOUT.md.
- [`amt.layout.fingerprint`](../../amt/layout.py#L448) · `fingerprint(scene, precision=4)` — Hash the asset layout without the seed, input order or decision trace. See docs/LAYOUT.md.
- [`amt.layout.on`](../../amt/layout.py#L208) · `on(target, size, **options)` — Rest an object on a support or tabletop. See docs/LAYOUT.md.
- [`amt.layout.reachable`](../../amt/layout.py#L282) · `reachable(zone, start, end, obstacles, width, height)` — Check an XZ passage on a flat floor for an upright square footprint using rectangle boundaries. See docs/LAYOUT.md.
- [`amt.layout.sites`](../../amt/layout.py#L248) · `sites(target, size, face='top', grid=(3, 3), **options)` — Yield alternative contact placements including corners and edges. Skip oversize variants. See docs/LAYOUT.md.
- [`amt.layout.solve`](../../amt/layout.py#L329) · `solve(tasks, seed=0, zone=None, blocked=(), fixed=None, check=None, score=None, accept=None, budget=10000, exclude=())` — Search ordered candidate factories with backtracking, hard rules, local preferences and replay metadata. See docs/LAYOUT.md.
- [`amt.layout.stream`](../../amt/layout.py#L36) · `stream(seed, *names)` — Open a repeatable PCG64 random stream for one named decision. See docs/LAYOUT.md.
- [`amt.layout.subseed`](../../amt/layout.py#L31) · `subseed(seed, *names)` — Derive a stable independent 128-bit seed from JSON labels. See docs/LAYOUT.md.
- [`amt.layout.under`](../../amt/layout.py#L213) · `under(target, size, **options)` — Hang an object flush under a ceiling or shelf. See docs/LAYOUT.md.
- [`amt.layout.visible`](../../amt/layout.py#L261) · `visible(start, end, obstacles)` — Test a line segment against solid boxes. Touching a box blocks visibility. See docs/LAYOUT.md.
- [`amt.layout.weighted`](../../amt/layout.py#L41) · `weighted(items, weights, rng)` — Order variants without replacement by relative weight. Zero excludes a variant. See docs/LAYOUT.md.

## liquid_fields

- [`amt.liquid_fields.deposit_particles`](../../amt/liquid_fields.py#L51) · `deposit_particles(positions, field, *, weights=None)` — Conservative nearest-cell deposition of parcel weights on a shared grid.
- [`amt.liquid_fields.particle_step`](../../amt/liquid_fields.py#L20) · `particle_step(positions, velocities, field, dt, *, obstacles=None, radius=0.02, separation=1.0, viscosity=0.25, follow=1.0)` — Advance particle parcels with optional static obstacle grid, repulsion and local velocity averaging.
- [`amt.liquid_fields.path_velocity`](../../amt/liquid_fields.py#L8) · `path_velocity(size, phase, physical, seed=0)` — Periodic UV local velocity in metres per second, dependent on fluid properties.

## lookdev

- [`amt.lookdev.assembly`](../../amt/lookdev.py#L319) · `assembly(parts, links=(), *, views=((0, 0, 1), (1, 0, 0), (0.8, 0.55, 1)), size=96, tolerance=0.0002)` — Inspect declared directional joints and part visibility with the same camera and z-buffer as Lookdev.
- [`amt.lookdev.render`](../../amt/lookdev.py#L256) · `render(source, out=None, views=((0.8, 0.55, 1),), size=384, mode='beauty', focus=None, zoom=1)` — Preview a static opaque GLB, Mesh or list of (Mesh, material) pairs in perspective. See docs/MODELING.md.

## material_bake

- [`amt.material_bake.bake_ao`](../../amt/material_bake.py#L10) · `bake_ao(ctx, p)` — Build via manifest recipe texture.bake_ao. material bake.bake ao

## material_blender_bridge

- [`amt.material_blender_bridge.ao`](../../amt/material_blender_bridge.py#L24) · `ao(dest, p)` — material blender bridge.ao Inspect the contract and source before composing.
- [`amt.material_blender_bridge.clear`](../../amt/material_blender_bridge.py#L20) · `clear()` — material blender bridge.clear Inspect the contract and source before composing.
- [`amt.material_blender_bridge.render_with_fallback`](../../amt/material_blender_bridge.py#L8) · `render_with_fallback(scene)` — material blender bridge.render with fallback
- [`amt.material_blender_bridge.swatch`](../../amt/material_blender_bridge.py#L38) · `swatch(dest, p)` — material blender bridge.swatch Inspect the contract and source before composing.

## material_composite

- [`amt.material_composite.layered`](../../amt/material_composite.py#L65) · `layered(ctx, p)` — Build via manifest recipe material.layered. material composite.layered
- [`amt.material_composite.mask_field`](../../amt/material_composite.py#L54) · `mask_field(ctx, p, n)` — Select uniform, noise or licensed image mask deliberately, maintain normalized scalar semantics and intended coverage; inspect scale and boundary transitions.
- [`amt.material_composite.photo`](../../amt/material_composite.py#L32) · `photo(ctx, p)` — Build via manifest recipe material.photo. material composite.photo
- [`amt.material_composite.read_square`](../../amt/material_composite.py#L13) · `read_square(ctx, file, n, mode)` — material composite.read square Inspect the contract and source before composing.
- [`amt.material_composite.seamless`](../../amt/material_composite.py#L20) · `seamless(a, fraction)` — Shift seam to center, blend with original in a cross-shaped band.
- [`amt.material_composite.size`](../../amt/material_composite.py#L9) · `size(p)` — material composite.size Inspect the contract and source before composing.

## material_diagnostics

- [`amt.material_diagnostics.comparison_preview`](../../amt/material_diagnostics.py#L76) · `comparison_preview(source, source_meta, target, target_meta, out, size=224)` — Compare source and candidate diagnostic lighting at common scale; not target IBL, displacement or quality certification.
- [`amt.material_diagnostics.load_maps`](../../amt/material_diagnostics.py#L9) · `load_maps(base, meta)` — material diagnostics.load maps Inspect the contract and source before composing.
- [`amt.material_diagnostics.sample`](../../amt/material_diagnostics.py#L36) · `sample(a, u, v)` — material diagnostics.sample Inspect the contract and source before composing.
- [`amt.material_diagnostics.seam_metrics`](../../amt/material_diagnostics.py#L23) · `seam_metrics(maps)` — Compare adjacent edge and interior differences; descriptive not proof of seamless tile; inspect actual repeated render.
- [`amt.material_diagnostics.shade`](../../amt/material_diagnostics.py#L40) · `shade(rgb, orm, n)` — material diagnostics.shade Inspect the contract and source before composing.
- [`amt.material_diagnostics.surface_preview`](../../amt/material_diagnostics.py#L53) · `surface_preview(base, meta, out, size=288)` — Generate CPU diagnostic sphere from actual opaque maps; fresh output; not IBL or target lighting; inspect tiling separately.

## material_fields

- [`amt.material_fields.Surface`](../../amt/material_fields.py#L60) · `Surface(color, roughness, metallic, ao, height=None, normal=None)` — Represent aligned linear color and scalar material fields, optional physical height/normal; preserve shared shape, units and role semantics.
- [`amt.material_fields.Surface.publish`](../../amt/material_fields.py#L68) · `publish(ctx, tile, provenance, *, include_normal=True, include_height=True, alpha=None, alpha_mode='OPAQUE', alpha_cutoff=0.5, **extra)` — Publish validated material fields using managed Context and explicit tile scale/provenance; height is auxiliary, not auto-displacement; audit exported maps.
- [`amt.material_fields.as_image`](../../amt/material_fields.py#L48) · `as_image(a)` — material fields.as image Inspect the contract and source before composing.
- [`amt.material_fields.height_normal`](../../amt/material_fields.py#L37) · `height_normal(h, tile, *, boundary='grid-wrap')` — Use physical height in metres and physical tile dimension, wrapped derivatives; inspect normal +Y orientation and source seams.
- [`amt.material_fields.linear_to_srgb`](../../amt/material_fields.py#L18) · `linear_to_srgb(v)` — Encode linear color for final color texture only; preserve data channels in linear space and inspect clipping.
- [`amt.material_fields.normalized`](../../amt/material_fields.py#L33) · `normalized(a)` — material fields.normalized Inspect the contract and source before composing.
- [`amt.material_fields.periodic_noise`](../../amt/material_fields.py#L28) · `periodic_noise(rng, n, sy, sx=None)` — material fields.periodic noise Inspect the contract and source before composing.
- [`amt.material_fields.read_material`](../../amt/material_fields.py#L89) · `read_material(ctx, name, n)` — Resolve declared material from Context at required size; check tile compatibility and physical height availability before blending.
- [`amt.material_fields.save_height`](../../amt/material_fields.py#L52) · `save_height(path, h)` — Save physical linear uint16 height and keep returned encoding endpoints; don't use as sRGB or lose metadata.
- [`amt.material_fields.smoothstep`](../../amt/material_fields.py#L23) · `smoothstep(lo, hi, v)` — material fields.smoothstep Inspect the contract and source before composing.
- [`amt.material_fields.srgb_to_linear`](../../amt/material_fields.py#L13) · `srgb_to_linear(v)` — Decode normalized sRGB color before blending; don't gamma-convert ORM, normal, masks or height as color.

## material_optimize

- [`amt.material_optimize.actual_roles`](../../amt/material_optimize.py#L12) · `actual_roles(meta)` — material optimize.actual roles Inspect the contract and source before composing.
- [`amt.material_optimize.copy_or_compact`](../../amt/material_optimize.py#L20) · `copy_or_compact(src, dst)` — Keep the original if recompression is not smaller, or metadata exists.
- [`amt.material_optimize.optimize_material`](../../amt/material_optimize.py#L31) · `optimize_material(ctx, p)` — Recipe adapter for coherent map processing; keep role and physical encoding contract; prefer material.optimize for managed delivery.
- [`amt.material_optimize.role_paths`](../../amt/material_optimize.py#L16) · `role_paths(meta)` — material optimize.role paths Inspect the contract and source before composing.

## material_preview

- [`amt.material_preview.render_material`](../../amt/material_preview.py#L9) · `render_material(source, target, blender=None, resolution=384, samples=16, *, shape='sphere', repeats=1, light_angle=0)` — Use a real material directory and a fresh output outside the managed build. Compare sphere and plane using identical UV repeats and lighting.

## materials

- [`amt.materials.img`](../../amt/materials.py#L7) · `img(path, mode, size)` — materials.img Inspect the contract and source before composing.
- [`amt.materials.maps`](../../amt/materials.py#L29) · `maps(ctx, base, rough, metal, ao, normal, alpha='OPAQUE', cutoff=0.5)` — materials.maps Inspect the contract and source before composing.
- [`amt.materials.normal_from_height`](../../amt/materials.py#L21) · `normal_from_height(height, strength)` — Use aligned scalar height and deliberate relative strength; not calibrated physical relief; material_fields.height_normal for metric height.
- [`amt.materials.procedural`](../../amt/materials.py#L66) · `procedural(ctx, p)` — Build via manifest recipe material.procedural. materials.procedural
- [`amt.materials.renormalize_normal`](../../amt/materials.py#L12) · `renormalize_normal(im)` — Renormalize filtered tangent-space normal image; verify convention and vector direction; do not treat as ordinary color.
- [`amt.materials.save`](../../amt/materials.py#L18) · `save(im, path)` — materials.save Inspect the contract and source before composing.
- [`amt.materials.source`](../../amt/materials.py#L38) · `source(ctx, p)` — Build via manifest recipe material.pbr. materials.source

## media_comparison

- [`amt.media_comparison.audio`](../../amt/media_comparison.py#L37) · `audio(before, after, out)` — media comparison.audio Inspect the contract and source before composing.
- [`amt.media_comparison.audio_data`](../../amt/media_comparison.py#L26) · `audio_data(path)` — media comparison.audio data Inspect the contract and source before composing.
- [`amt.media_comparison.images`](../../amt/media_comparison.py#L8) · `images(before, after, out)` — media comparison.images Inspect the contract and source before composing.

## mesh_tools

- [`amt.mesh_tools.annulus`](../../amt/mesh_tools.py#L55) · `annulus(outer, inner, height, tile=1)` — Use compatible outer/inner loops for closed ring, inspect winding and wall thickness; use CAD for general Boolean holes.
- [`amt.mesh_tools.prism`](../../amt/mesh_tools.py#L39) · `prism(poly, height, tile=1)` — Extrude simple profile at actual height and tile scale; check end caps and side UVs; not CAD Boolean solver.
- [`amt.mesh_tools.triangulate`](../../amt/mesh_tools.py#L10) · `triangulate(poly)` — Supply simple planar polygon in intended order, reject self-intersecting or degenerate input; check generated winding.

## model_output

- [`amt.model_output.publish_parts`](../../amt/model_output.py#L8) · `publish_parts(ctx, params, levels, sockets=None, extra=None, double_sided_parts=(), tangent_parts=(), instances=None)` — levels: list of lists of (name, Mesh, material spec, local translation).

## modeling_backend

- [`amt.modeling_backend.boolean`](../../amt/modeling_backend.py#L25) · `boolean(ctx, p)` — Build via manifest recipe model.boolean. modeling backend.boolean
- [`amt.modeling_backend.lod`](../../amt/modeling_backend.py#L40) · `lod(ctx, p)` — Build via manifest recipe model.lod. modeling backend.lod
- [`amt.modeling_backend.normal_bake`](../../amt/modeling_backend.py#L54) · `normal_bake(ctx, p)` — Build via manifest recipe texture.bake_normal. modeling backend.normal bake
- [`amt.modeling_backend.primitive`](../../amt/modeling_backend.py#L14) · `primitive(p)` — modeling backend.primitive Inspect the contract and source before composing.
- [`amt.modeling_backend.source`](../../amt/modeling_backend.py#L36) · `source(ctx, p, key='source')` — modeling backend.source Inspect the contract and source before composing.

## modeling_bridge

- [`amt.modeling_bridge.activate`](../../amt/modeling_bridge.py#L9) · `activate(o)` — modeling bridge.activate Inspect the contract and source before composing.
- [`amt.modeling_bridge.boolean`](../../amt/modeling_bridge.py#L25) · `boolean(dest, p)` — modeling bridge.boolean Inspect the contract and source before composing.
- [`amt.modeling_bridge.clear`](../../amt/modeling_bridge.py#L12) · `clear()` — modeling bridge.clear Inspect the contract and source before composing.
- [`amt.modeling_bridge.export`](../../amt/modeling_bridge.py#L22) · `export(path, selected=False)` — modeling bridge.export Inspect the contract and source before composing.
- [`amt.modeling_bridge.lod`](../../amt/modeling_bridge.py#L44) · `lod(dest, p)` — modeling bridge.lod Inspect the contract and source before composing.
- [`amt.modeling_bridge.normal_bake`](../../amt/modeling_bridge.py#L52) · `normal_bake(dest, p)` — modeling bridge.normal bake Inspect the contract and source before composing.
- [`amt.modeling_bridge.primitive`](../../amt/modeling_bridge.py#L15) · `primitive(p)` — modeling bridge.primitive Inspect the contract and source before composing.

## models

- [`amt.models.assembly`](../../amt/models.py#L29) · `assembly(ctx, p)` — Build via manifest recipe model.assembly. models.assembly
- [`amt.models.b`](../../amt/models.py#L23) · `b(name, size, pos, mat, bevel=0.004)` — models.b Inspect the contract and source before composing.
- [`amt.models.c`](../../amt/models.py#L26) · `c(name, r, h, pos, mat)` — models.c Inspect the contract and source before composing.
- [`amt.models.material`](../../amt/models.py#L8) · `material(ctx, value)` — models.material Inspect the contract and source before composing.
- [`amt.models.part`](../../amt/models.py#L20) · `part(name, shape, position, mat, **kw)` — models.part Inspect the contract and source before composing.
- [`amt.models.pipe`](../../amt/models.py#L147) · `pipe(ctx, p)` — Build via manifest recipe model.pipe. models.pipe
- [`amt.models.prop`](../../amt/models.py#L94) · `prop(ctx, p)` — Build via manifest recipe model.prop. models.prop

## motion_authoring

- [`amt.motion_authoring.blend`](../../amt/motion_authoring.py#L21) · `blend(current, target, base, weight, path, mode)` — Blend compatible TRS sample arrays using correct weight/path/mode; additive rotation rest-relative, positive scale; inspect transition endpoints.
- [`amt.motion_authoring.compose`](../../amt/motion_authoring.py#L38) · `compose(ctx, p)` — Recipe adapter for baked local TRS layers; prefer animation.compose; check masks, transition edges and source clip support.
- [`amt.motion_authoring.constrain`](../../amt/motion_authoring.py#L57) · `constrain(ctx, p)` — Recipe adapter for supported direct two-bone IK; use animation.constrain; check reachable targets and sampled contact error.
- [`amt.motion_authoring.finish`](../../amt/motion_authoring.py#L32) · `finish(ctx, w, prov, p, extra)` — motion authoring.finish Inspect the contract and source before composing.
- [`amt.motion_authoring.grid`](../../amt/motion_authoring.py#L13) · `grid(duration, fps, extra=())` — Build bounded bake sample grid including meaningful source/envelope keys; don't mistake sampled coverage for continuous guarantee.
- [`amt.motion_authoring.rest`](../../amt/motion_authoring.py#L17) · `rest(d, n, path)` — motion authoring.rest Inspect the contract and source before composing.

## motion_quality

- [`amt.motion_quality.motion_preview`](../../amt/motion_quality.py#L112) · `motion_preview(path, selector, out, nodes=(), samples=32)` — Generate diagnostic wireframe GIF from supported sampled poses; fresh path; not PBR, animation playback timing or artistic approval.
- [`amt.motion_quality.review_motion`](../../amt/motion_quality.py#L54) · `review_motion(path, selector, checks=(), samples=61, nodes=())` — Sample selected clip/nodes and explicit checks; use higher samples for fast motion, not proof of continuous collision; inspect threshold failures.
- [`amt.motion_quality.trajectory_preview`](../../amt/motion_quality.py#L97) · `trajectory_preview(report, out)` — Draw diagnostic XY/XZ traces from measured report; controlled fresh path; plot not a motion simulation.
- [`amt.motion_quality.vec_target`](../../amt/motion_quality.py#L92) · `vec_target(check)` — motion quality.vec target Inspect the contract and source before composing.

## nature

- [`amt.nature.curve`](../../amt/nature.py#L43) · `curve(a, b, bend, steps)` — nature.curve Inspect the contract and source before composing.
- [`amt.nature.curved_tube`](../../amt/nature.py#L17) · `curved_tube(path, radii, sides=10, tile=1)` — Closed tapered sweep with transported frames, UV seam and separate cap normals.
- [`amt.nature.fern`](../../amt/nature.py#L105) · `fern(ctx, p)` — Build via manifest recipe model.fern. nature.fern
- [`amt.nature.foliage_leaf`](../../amt/nature.py#L46) · `foliage_leaf(a, d, width, length, detail=0)` — One curved mesh; glTF doubleSided handles backfaces without duplicate geometry.
- [`amt.nature.fungus`](../../amt/nature.py#L121) · `fungus(ctx, p)` — Build via manifest recipe model.fungus. nature.fungus
- [`amt.nature.needle_spray`](../../amt/nature.py#L59) · `needle_spray(a, d, width, length, detail=0)` — Four pointed, divergent needle strips per spray; two in reduced LOD.
- [`amt.nature.tree`](../../amt/nature.py#L68) · `tree(ctx, p)` — Build via manifest recipe model.tree. nature.tree
- [`amt.nature.unit`](../../amt/nature.py#L14) · `unit(v)` — nature.unit Inspect the contract and source before composing.

## optimization_review

- [`amt.optimization_review.inventory`](../../amt/optimization_review.py#L9) · `inventory(root)` — Find duplicate bytes and optimization evidence from verified output; do not delete tracked data or confuse identical bytes with interchangeable semantics.

## organic

- [`amt.organic.combine`](../../amt/organic.py#L93) · `combine(meshes)` — organic.combine Inspect the contract and source before composing.
- [`amt.organic.icosphere`](../../amt/organic.py#L10) · `icosphere(level)` — organic.icosphere Inspect the contract and source before composing.
- [`amt.organic.leaf`](../../amt/organic.py#L74) · `leaf(a, d, width, length)` — organic.leaf Inspect the contract and source before composing.
- [`amt.organic.rock`](../../amt/organic.py#L55) · `rock(ctx, p)` — Build via manifest recipe model.rock. organic.rock
- [`amt.organic.rock_mesh`](../../amt/organic.py#L32) · `rock_mesh(level, size, seed, roughness, faceted, normalization=None)` — organic.rock mesh Inspect the contract and source before composing.
- [`amt.organic.stem`](../../amt/organic.py#L67) · `stem(a, b, r0, r1, segments)` — organic.stem Inspect the contract and source before composing.
- [`amt.organic.vegetation`](../../amt/organic.py#L97) · `vegetation(ctx, p)` — Build via manifest recipe model.vegetation. organic.vegetation

## organic_authoring

- [`amt.organic_authoring.audit_organic`](../../amt/organic_authoring.py#L110) · `audit_organic(base, meta)` — organic authoring.audit organic Inspect the contract and source before composing.
- [`amt.organic_authoring.dependency_issues`](../../amt/organic_authoring.py#L95) · `dependency_issues(params, declared)` — Check explicit material dependencies without opening input files.
- [`amt.organic_authoring.organic`](../../amt/organic_authoring.py#L11) · `organic(ctx, p)` — Recipe adapter; prefer model.organic manifest for limits, materials and LOD publication; verify overlaps and shape.

## organic_geometry

- [`amt.organic_geometry.Curve`](../../amt/organic_geometry.py#L26) · `Curve(points, up)` — Create curve with distinct points and nondegenerate up reference; sample to check twist and curvature; no global intersection guarantee.
- [`amt.organic_geometry.Curve.frame`](../../amt/organic_geometry.py#L41) · `frame(t)` — Evaluate normalized curve parameter within 0..1; returned position, tangent, U, V are local geometric basis, not global pose; inspect consistency at bends.
- [`amt.organic_geometry.Curve.sample`](../../amt/organic_geometry.py#L46) · `sample(n)` — Choose segment count for approximate equal arc-length samples; retains endpoints, not exact error bound; use enough samples for narrow shape features.
- [`amt.organic_geometry.Profile`](../../amt/organic_geometry.py#L51) · `Profile(values, dim, label)` — Use positive dimensions with full normalized span; choose knots that can be resolved by output sampling; verify taper.
- [`amt.organic_geometry.Profile.__call__`](../../amt/organic_geometry.py#L58) · `__call__(t)` — Evaluate positive PCHIP dimensions at normalized t within authored interval; do not extrapolate or assume uniform sampling preserves narrow knots.
- [`amt.organic_geometry.attach_frame`](../../amt/organic_geometry.py#L114) · `attach_frame(parent, t, angle, inset)` — Compute approximate frame on parent analytic surface; verify sampled join and orientation; not physical collision constraint.
- [`amt.organic_geometry.ribbon`](../../amt/organic_geometry.py#L98) · `ribbon(curve, profile, steps, across, camber, edge_wave)` — Build thin zero-thickness curved sheet, choose across and longitudinal samples; assign double-sided material and inspect edge silhouette.
- [`amt.organic_geometry.ridge_factor`](../../amt/organic_geometry.py#L61) · `ridge_factor(theta, t, ridges)` — organic geometry.ridge factor Inspect the contract and source before composing.
- [`amt.organic_geometry.stable_rng`](../../amt/organic_geometry.py#L110) · `stable_rng(seed, name)` — organic geometry.stable rng Inspect the contract and source before composing.
- [`amt.organic_geometry.sweep`](../../amt/organic_geometry.py#L68) · `sweep(curve, profile, steps, sides, ridges=None)` — Create individually capped curved elliptical volume; choose sides/steps to resolve ridges and normals; not welded branching geometry.
- [`amt.organic_geometry.transport`](../../amt/organic_geometry.py#L18) · `transport(u, a, b)` — Shortest rotation from unit a to unit b, without a Frenet inflection flip.
- [`amt.organic_geometry.unit`](../../amt/organic_geometry.py#L12) · `unit(v)` — organic geometry.unit Inspect the contract and source before composing.

## particles

- [`amt.particles.ParticleSet`](../../amt/particles.py#L13) · `ParticleSet(position, velocity=(0, 0, 0), birth=0, lifetime=1, **attrs)` — Mutable structure of arrays. Time is absolute, birth inclusive, death exclusive. See docs/PARTICLES.md.
- [`amt.particles.ParticleSet.age`](../../amt/particles.py#L57) · `ParticleSet.age(self)` — particles.ParticleSet.age Inspect the contract and source before composing.
- [`amt.particles.ParticleSet.alive`](../../amt/particles.py#L61) · `ParticleSet.alive(self)` — particles.ParticleSet.alive Inspect the contract and source before composing.
- [`amt.particles.ParticleSet.attribute`](../../amt/particles.py#L64) · `ParticleSet.attribute(self, name, value)` — Add or replace a numeric custom channel. One row per particle or a scalar. See docs/PARTICLES.md.
- [`amt.particles.ParticleSet.map`](../../amt/particles.py#L80) · `ParticleSet.map(self, source, target, curve)` — Map age, life fraction, speed or a named scalar through a Curve or callback. See docs/PARTICLES.md.
- [`amt.particles.ParticleSet.snapshot`](../../amt/particles.py#L97) · `ParticleSet.snapshot(self)` — Independent active arrays including identity, time, age and arbitrary attributes. See docs/PARTICLES.md.
- [`amt.particles.advance`](../../amt/particles.py#L424) · `advance(p, dt, acceleration=(0, 0, 0), target=None, response='bounce', restitution=0.4, friction=0.2, surface_id=None, radius=None, max_hits=1)` — Advance in place and return timestamped birth, contact and death events. Swept points or spheres with a bounded contact count. See docs/GEOMETRY.md.
- [`amt.particles.distance_field`](../../amt/particles.py#L626) · `distance_field(mask)` — Convert a 3D occupied grid to approximate signed distances, negative inside. See docs/PARTICLES.md.
- [`amt.particles.emit`](../../amt/particles.py#L145) · `emit(source, count=1, seed=0, speed=0, direction=(0, 1, 0), spread=0, birth=0, lifetime=1, weights=None, surface=None, **attrs)` — Sample point, polyline, bounds, mesh, selection, scalar Field, events or live parent particles. See docs/PARTICLES.md.
- [`amt.particles.emit_mask`](../../amt/particles.py#L587) · `emit_mask(mesh, weight, count=1, seed=0, **options)` — Sample a UV material mask on a unique chart with area-corrected barycentric emission. See docs/PARTICLES.md.
- [`amt.particles.force`](../../amt/particles.py#L259) · `force(p, kind, strength=1, axis=(0, -1, 0), center=(0, 0, 0), scale=1, field=None, mask=1)` — Return accelerations for gravity, drag, wind, attract, repel, vortex, curl, follow, cohesion or separation. See docs/PARTICLES.md.
- [`amt.particles.schedule`](../../amt/particles.py#L117) · `schedule(duration, rate=None, bursts=(), path=None, spacing=None, seed=0, jitter=0)` — Return spawn times from bursts, rate per second or distance along a vector Curve. See docs/PARTICLES.md.
- [`amt.particles.simulate`](../../amt/particles.py#L555) · `simulate(p, duration, fps=60, substeps=1, record=True, **options)` — Run a bounded offline interval, sampling the state at frame starts. Return snapshots and events. See docs/PARTICLES.md.
- [`amt.particles.surface_force`](../../amt/particles.py#L642) · `surface_force(p, mesh, axis=(0, -1, 0), offset=0, strength=10)` — Project along an axis and return a damped normal acceleration for surface following. See docs/PARTICLES.md.

## patina

- [`amt.patina.atlas`](../../amt/patina.py#L206) · `atlas(mesh, padding=0.017)` — Pack six dominant-axis projections for convex objects with distinct face UVs. See docs/MODELING.md.
- [`amt.patina.bake`](../../amt/patina.py#L32) · `bake(mesh, size=256, values=None)` — Rasterize unique 0..1 UVs to position, normal, coverage and optional vertex data. See docs/MODELING.md.
- [`amt.patina.edge_map`](../../amt/patina.py#L72) · `edge_map(mesh, points, angle=30, side='both', radius=None)` — World-space distance to dihedrals or accumulated bends across a rounded strip. See docs/MODELING.md.
- [`amt.patina.finish`](../../amt/patina.py#L194) · `finish(size, color, roughness=0.55, metallic=0)` — Create a square editable linear Surface for masked layering. See docs/MODELING.md.
- [`amt.patina.mask`](../../amt/patina.py#L63) · `mask(values, low=0, high=1, invert=False)` — Smoothly map physical samples to a unitless AMT Field at UV texel centres. See docs/MODELING.md.
- [`amt.patina.paint`](../../amt/patina.py#L173) · `paint(surface, weight, **channels)` — Blend any subset of linear color, ao, metallic, roughness and height in metres. See docs/MODELING.md.
- [`amt.patina.project`](../../amt/patina.py#L121) · `project(image, points, mode='planar', normal=None, origin=(0, 0, 0), scale=1, axes='xy', sharpness=4)` — Sample a linear image in world space. Decal uses a bounded planar projection. See docs/MODELING.md.
- [`amt.patina.proximity`](../../amt/patina.py#L100) · `proximity(points, target)` — Exact triangle distance for local points, using closest-surface queries. See docs/MODELING.md.
- [`amt.patina.publish`](../../amt/patina.py#L280) · `publish(surface, directory, tile)` — Bake editable PBR maps to a new directory and return an AMT Writer material. See docs/MODELING.md.
- [`amt.patina.stroke`](../../amt/patina.py#L108) · `stroke(points, curve, radius, softness=0.3)` — Stamp one point or a polyline onto arbitrary world samples. See docs/MODELING.md.
- [`amt.patina.transfer`](../../amt/patina.py#L236) · `transfer(source, values, points, direction, max_distance=1.0)` — Ray-transfer scalar or RGB vertex data with barycentric interpolation and hit mask. See docs/MODELING.md.

## planar

- [`amt.planar.convex_cells`](../../amt/planar.py#L148) · `convex_cells(field)` — Cover negative XYZ samples by disjoint convex boxes. Approximate at voxel resolution. See docs/GEOMETRY.md.
- [`amt.planar.repair`](../../amt/planar.py#L176) · `repair(mesh, tolerance=1e-08)` — Snap nearby seam positions and drop collapsed and duplicate triangles. Return mesh and retained face IDs. See docs/GEOMETRY.md.
- [`amt.planar.triangulate`](../../amt/planar.py#L106) · `triangulate(rings, normal)` — Triangulate disjoint or nested planar XYZ loops using even-odd fill. Do not repeat endpoints. See docs/GEOMETRY.md.
- [`amt.planar.voxelize`](../../amt/planar.py#L111) · `voxelize(mesh, step, padding=2)` — Sample a watertight mesh on a padded XYZ grid by ray parity. Return an approximate signed distance Field. See docs/GEOMETRY.md.

## production_review

- [`amt.production_review.quality_report`](../../amt/production_review.py#L27) · `quality_report(root, out, *, previews=True, animation_samples=17, ids=None)` — Create unified technical review for verified build and optional subset; fresh output, no_previews equivalent via previews=False; inspect missing checks and actual artifacts.
- [`amt.production_review.timeline`](../../amt/production_review.py#L14) · `timeline(base, meta, out)` — production review.timeline Inspect the contract and source before composing.

## project

- [`amt.project.ProjectDocument`](../../amt/project.py#L11) · `ProjectDocument(source_root, data)` — Use immutable snapshot with correct source_root; content hash is request bytes, not hash of external inputs; preserve those separately.
- [`amt.project.ProjectDocument.data`](../../amt/project.py#L34) · `data` — Read detached dict for inspection; changes to it do not modify document; compile a new document for edits.
- [`amt.project.ProjectDocument.digest`](../../amt/project.py#L37) · `digest` — Use request-byte SHA-256 for provenance, not full asset cache key; compare input source hashes too.
- [`amt.project.ProjectDocument.from_file`](../../amt/project.py#L25) · `from_file(file)` — Load exact original UTF-8 bytes and source location; don't move source root or assume external inputs frozen.
- [`amt.project.ProjectDocument.write`](../../amt/project.py#L39) · `write(target)` — Publish new manifest within source root, never overwrite or relocate relative input paths; verify bytes after publication.
- [`amt.project.build`](../../amt/project.py#L116) · `build(file, target, *, selected_ids=None, profile=None)` — Build into new directory using one manifest snapshot; don't modify external inputs; verify and audit before delivery.
- [`amt.project.package`](../../amt/project.py#L229) · `package(root, target, ids)` — Select explicit complete assets and publish fresh ZIP; dependencies are provenance unless selected; unpack and verify package before use.
- [`amt.project.plan`](../../amt/project.py#L65) · `plan(file)` — Plan schema-1 DAG with explicit dependencies; no actual geometry or backend validation; inspect topological order.
- [`amt.project.selected_order`](../../amt/project.py#L101) · `selected_order(order, ids)` — Select final IDs and required closure from validated order; don't pass unvalidated arbitrary graph; verify order and final ID selection separately.
- [`amt.project.validate_asset`](../../amt/project.py#L52) · `validate_asset(a, reg)` — Check one asset's structural fields/ID/budget against registry; graph and nested validation separate; use plan and preflight for complete graph.
- [`amt.project.verify`](../../amt/project.py#L171) · `verify(root)` — Check tracked file integrity and metadata structure; don't infer art quality or full semantic conformance; fail on mismatch.

## publication

- [`amt.publication.fresh_preview`](../../amt/publication.py#L46) · `fresh_preview(target)` — Validate fresh diagnostic path outside protected build/asset directories; do not modify tracked output for review.
- [`amt.publication.publish_directory`](../../amt/publication.py#L20) · `publish_directory(source, target)` — Atomically publish completed staging directory to fresh destination; verify first, keep target parent stable; failure must not be presented as success.
- [`amt.publication.publish_file`](../../amt/publication.py#L10) · `publish_file(source, target)` — Publish staged source to new target without replacement under supported filesystem semantics; do not use to overwrite or mutate verified output.

## quality

- [`amt.quality.audit`](../../amt/quality.py#L10) · `audit(root)` — Run semantic checks after verified publication; inspect ERROR/REVIEW/PASS and missing backends; do not infer artistic quality.

## quality_metrics

- [`amt.quality_metrics.file_metrics`](../../amt/quality_metrics.py#L30) · `file_metrics(path)` — Measure actual supported file, not declared budget; handle unsupported/partial metadata; compare with target runtime metrics separately.
- [`amt.quality_metrics.metric_changes`](../../amt/quality_metrics.py#L91) · `metric_changes(before, after)` — Compare before/after measured dictionaries with compatible units; absent data is not zero; read regressions rather than just percent savings.

## reactions

- [`amt.reactions.audio_from_events`](../../amt/reactions.py#L106) · `audio_from_events(events, source, duration, gain='intensity', pan=None, threshold=0)` — Mix a shared mono take or event callback directly at sample times. No per-particle WAVs. See docs/PARTICLES.md.
- [`amt.reactions.deposit`](../../amt/reactions.py#L22) · `deposit(source, grid, attribute=None, mode='sum', sigma=0, decay=1)` — Conservative linear splat into 2D/3D scalar or vector Fields. Grid coordinates follow named axes. See docs/PARTICLES.md.
- [`amt.reactions.export`](../../amt/reactions.py#L222) · `export(directory, frames, events, clock, tracks=None)` — Publish ragged NPZ cache, event JSON and portable time metadata to a fresh folder. See docs/PARTICLES.md.
- [`amt.reactions.features`](../../amt/reactions.py#L134) · `features(sound, bands=None, window=0.02, hop=0.005, sensitivity=0.12)` — Extract audio envelope, named band amplitudes, positive spectral flux and onset events. See docs/PARTICLES.md.
- [`amt.reactions.flipbook`](../../amt/reactions.py#L380) · `flipbook(directory, frames, draw, fps, size=128, columns=8, padding=2)` — Render cached frames through a caller-supplied RGBA callback into an AMT atlas. See docs/PARTICLES.md.
- [`amt.reactions.imprint`](../../amt/reactions.py#L82) · `imprint(events, baked, radius, attribute='intensity', mode='sum', base=None, softness=0.6)` — Project world-space contact footprints to UV texels. Return a scalar v,u Field. See docs/PARTICLES.md.
- [`amt.reactions.instances`](../../amt/reactions.py#L205) · `instances(frame, align='velocity')` — Return one scaled transform per particle with local +Y aligned to the requested channel. See docs/PARTICLES.md.
- [`amt.reactions.modulate`](../../amt/reactions.py#L188) · `modulate(sound, track)` — Multiply a mono audio buffer by sample-accurate scalar gain. See docs/PARTICLES.md.
- [`amt.reactions.ribbon`](../../amt/reactions.py#L318) · `ribbon(points, width, view=(0, 0, 1))` — Build a camera-oriented triangle strip as an AMT Mesh from an XYZ history. See docs/PARTICLES.md.
- [`amt.reactions.sprites`](../../amt/reactions.py#L285) · `sprites(frame, right=(1, 0, 0), up=(0, 1, 0), mode='billboard', stretch=0)` — Return four XYZ corners per particle for camera-facing, normal-oriented or streak quads. See docs/PARTICLES.md.
- [`amt.reactions.statistics`](../../amt/reactions.py#L338) · `statistics(frames, attribute='speed', aggregation='mean')` — Turn active particle count or scalar statistics over time into a Curve. See docs/PARTICLES.md.
- [`amt.reactions.trails`](../../amt/reactions.py#L196) · `trails(frames)` — Group XYZ history by particle ID. Use the resulting arrays with sweep or stroke. See docs/PARTICLES.md.
- [`amt.reactions.transform`](../../amt/reactions.py#L361) · `transform(frame, matrix)` — Move a cached local snapshot to a rigid parent frame, including directions. See docs/PARTICLES.md.

## registry

- [`amt.registry.available`](../../amt/registry.py#L28) · `available(name)` — Check module/executable detection only; verify backend by executing a small real job; don't silently install.
- [`amt.registry.recipes`](../../amt/registry.py#L17) · `recipes()` — Discover registered recipe objects; prefer ordinary manifest to calling build adapter directly; do not treat internal modules as stable runtime API.

## relations

- [`amt.relations.arrange`](../../amt/relations.py#L12) · `arrange(parts, rules)` — Resolve per-axis align, flush, between and distribute constraints from current mesh bounds. Return translated copies.
- [`amt.relations.joint`](../../amt/relations.py#L180) · `joint(source, target, *, direction=None, penetration_max=0.0, protected_volume=None, wall_min=0.0, allowed_faces=None, mode='required', tolerance=1e-05)` — Audit closed meshes for contact, directed embedding, forbidden target faces and clearance from a protected solid.
- [`amt.relations.trim`](../../amt/relations.py#L254) · `trim(source, point, normal)` — Keep the positive side of a planar cut on a closed convex part, including a fitted cap.

## review

- [`amt.review.review`](../../amt/review.py#L7) · `review(root, out, *, ids=None)` — Generate diagnostic review outside immutable build; verify input first; inspect resulting artifacts and limitations.

## rigging

- [`amt.rigging.bind`](../../amt/rigging.py#L52) · `bind(path, out, joints, mode, mapping=None, radius=0.1)` — Bind compatible flat static model to authored joint list; map rigid parts exactly, proximity smooth needs visual deformation review; use recipe for managed provenance.
- [`amt.rigging.editor`](../../amt/rigging.py#L20) · `editor(doc, blob)` — rigging.editor Inspect the contract and source before composing.
- [`amt.rigging.raw`](../../amt/rigging.py#L24) · `raw(w, a, kind, component, target=None)` — rigging.raw Inspect the contract and source before composing.
- [`amt.rigging.result`](../../amt/rigging.py#L74) · `result(ctx, report, prov, extra)` — rigging.result Inspect the contract and source before composing.
- [`amt.rigging.rig_bind`](../../amt/rigging.py#L78) · `rig_bind(ctx, p)` — Build via manifest recipe rig.bind. rigging.rig bind
- [`amt.rigging.robot`](../../amt/rigging.py#L82) · `robot(ctx, p)` — Build via manifest recipe rig.robot. rigging.robot
- [`amt.rigging.segment_weights`](../../amt/rigging.py#L35) · `segment_weights(points, positions, parents, radius, *, allowed=None)` — Use spatial proximity on explicit joint segments, not anatomical weighting; inspect influence transitions and normalize; test representative bends.
- [`amt.rigging.skeleton`](../../amt/rigging.py#L28) · `skeleton(joints)` — Create explicit rest hierarchy from ordered joints; use matching world metre positions and valid parent relationships; inspect resulting skeleton.
- [`amt.rigging.source`](../../amt/rigging.py#L9) · `source(ctx, p)` — rigging.source Inspect the contract and source before composing.

## robot_assets

- [`amt.robot_assets.robot`](../../amt/robot_assets.py#L13) · `robot(ctx, p)` — Build via manifest recipe character.robot. robot assets.robot

## runtime

- [`amt.runtime.export`](../../amt/runtime.py#L173) · `export(directory, data, target='javascript')` — Publish standalone JavaScript, WebGL, WebGPU or Godot data, typed buffers and helpers without a recipe build. See docs/BRIDGE.md.
- [`amt.runtime.multiplatform`](../../amt/runtime.py#L235) · `multiplatform(directory, data, targets=('godot', 'javascript', 'webgl', 'webgpu'), *, force=None)` — Pack named data once and atomically publish independent verified platform folders with optional force shaders.
- [`amt.runtime.particles`](../../amt/runtime.py#L11) · `particles(frames)` — Pack variable particle counts into typed channels with per-frame offsets. See docs/BRIDGE.md.
- [`amt.runtime.read_cache`](../../amt/runtime.py#L55) · `read_cache(path)` — Read reactions.export timeline, events and optional NumPy particle cache without pickle. See docs/BRIDGE.md.

## solid_modeling

- [`amt.solid_modeling.solid`](../../amt/solid_modeling.py#L82) · `solid(ctx, p)` — Build via manifest recipe model.solid. solid modeling.solid
- [`amt.solid_modeling.solid_primitive`](../../amt/solid_modeling.py#L12) · `solid_primitive(cq, p)` — Create supported CadQuery primitive in correct coordinate units; use for closed solids not arbitrary mesh unwrap; verify shape validity.
- [`amt.solid_modeling.tessellate_solid`](../../amt/solid_modeling.py#L33) · `tessellate_solid(shape, tolerance, angular, tile)` — Export B-rep with explicit absolute tolerance in mm; verify all bodies, geometric bounds and normals; projection UV not production unwrap.

## sound_design

- [`amt.sound_design.ambience`](../../amt/sound_design.py#L35) · `ambience(ctx, p)` — Build via manifest recipe audio.ambience. sound design.ambience
- [`amt.sound_design.band`](../../amt/sound_design.py#L13) · `band(rng, n, lo, hi)` — sound design.band Inspect the contract and source before composing.
- [`amt.sound_design.layered`](../../amt/sound_design.py#L16) · `layered(ctx, p)` — Build via manifest recipe audio.layered_impact. sound design.layered

## studio_cli

- [`amt.studio_cli.register`](../../amt/studio_cli.py#L17) · `register(sub)` — studio cli.register Inspect the contract and source before composing.
- [`amt.studio_cli.run`](../../amt/studio_cli.py#L38) · `run(args)` — studio cli.run Inspect the contract and source before composing.

## surface_fields

- [`amt.surface_fields.cell_field`](../../amt/surface_fields.py#L43) · `cell_field(size, count, rng, output, jitter)` — Use isotropic periodic cell field with selected distance/edge/value semantics and reasonable jitter; approximate edges are not SDF.
- [`amt.surface_fields.centers`](../../amt/surface_fields.py#L26) · `centers(size, count)` — surface fields.centers Inspect the contract and source before composing.
- [`amt.surface_fields.evaluate_fields`](../../amt/surface_fields.py#L88) · `evaluate_fields(ctx, spec, size, tile_m, seed=0, *, shared_fields=None)` — Evaluate named material masks; same masks can drive caller-authored surface and geometry operations.
- [`amt.surface_fields.field_names`](../../amt/surface_fields.py#L69) · `field_names(spec)` — surface fields.field names Inspect the contract and source before composing.
- [`amt.surface_fields.lattice_counts`](../../amt/surface_fields.py#L17) · `lattice_counts(scale, tile_m, size)` — Choose physical scale and resolution so rounded periodic cell count is resolvable; inspect effective scale instead of assuming exact requested frequency.
- [`amt.surface_fields.read_scalar_image`](../../amt/surface_fields.py#L75) · `read_scalar_image(ctx, spec, size)` — Load licensed square grayscale scalar data, preserve source bit depth/provenance where supported; no guarantee of seamlessness.
- [`amt.surface_fields.value_noise`](../../amt/surface_fields.py#L30) · `value_noise(size, counts, rng)` — Use coherent periodic lattice and deterministic RNG; inspect resulting scalar distribution and tiling, not a physical material measurement.

## surfaces

- [`amt.surfaces.gray`](../../amt/surfaces.py#L18) · `gray(a)` — surfaces.gray Inspect the contract and source before composing.
- [`amt.surfaces.noise`](../../amt/surfaces.py#L14) · `noise(rng, n, sigma)` — surfaces.noise Inspect the contract and source before composing.
- [`amt.surfaces.surface`](../../amt/surfaces.py#L21) · `surface(ctx, p)` — Build via manifest recipe material.surface. surfaces.surface

## target_optimization

- [`amt.target_optimization.assess`](../../amt/target_optimization.py#L39) · `assess(before, after, goal, maximum=None, constraints=None)` — target optimization.assess Inspect the contract and source before composing.
- [`amt.target_optimization.compare_assets`](../../amt/target_optimization.py#L151) · `compare_assets(before, after, out)` — Compare independent supported files and actual diagnostics; no automatic temporal alignment or artistic equivalence; inspect limitations.
- [`amt.target_optimization.compare_files`](../../amt/target_optimization.py#L13) · `compare_files(before, after, out=None)` — target optimization.compare files Inspect the contract and source before composing.
- [`amt.target_optimization.optimize_target`](../../amt/target_optimization.py#L49) · `optimize_target(source, out, *, goal='bytes', maximum=None, max_bytes=None, max_triangles=None, max_texture_edge=None, max_animation_keys=None, texture_size=None, role=None, lod_ratio=None, rotation_tolerance=None, translation_tolerance=None, scale_tolerance=None, audio_format='flac', vorbis_quality=None, license=None, previews=False, min_silhouette_iou=None)` — Measure explicit goal with constraints; keep source, opt in to lossy operations and new output; numerical suggestion not final selection.
- [`amt.target_optimization.record_selection`](../../amt/target_optimization.py#L141) · `record_selection(directory, candidate, reason, out)` — Record explicit candidate and reason after review; use fresh path and validate candidate hash; not automatic runtime installation.

## texture_channels

- [`amt.texture_channels.channels`](../../amt/texture_channels.py#L6) · `channels(ctx, p)` — Build via manifest recipe texture.channels. texture channels.channels

## universal_material

- [`amt.universal_material.color`](../../amt/universal_material.py#L36) · `color(spec, values, n)` — universal material.color Inspect the contract and source before composing.
- [`amt.universal_material.compose`](../../amt/universal_material.py#L96) · `compose(ctx, p, *, shared_fields=None)` — Recipe adapter requiring Context and exact manifest params; use material.compose unless implementing tooling; preserve dependency and output role checks.
- [`amt.universal_material.dependency_issues`](../../amt/universal_material.py#L194) · `dependency_issues(params, declared)` — universal material.dependency issues Inspect the contract and source before composing.
- [`amt.universal_material.field_value`](../../amt/universal_material.py#L25) · `field_value(values, name)` — universal material.field value Inspect the contract and source before composing.
- [`amt.universal_material.inline_fields`](../../amt/universal_material.py#L42) · `inline_fields(spec, values, n, base=False)` — universal material.inline fields Inspect the contract and source before composing.
- [`amt.universal_material.layer_surface`](../../amt/universal_material.py#L82) · `layer_surface(ctx, spec, values, n, tile, base=False)` — universal material.layer surface Inspect the contract and source before composing.
- [`amt.universal_material.output_roles`](../../amt/universal_material.py#L19) · `output_roles(value)` — universal material.output roles Inspect the contract and source before composing.
- [`amt.universal_material.scalar`](../../amt/universal_material.py#L29) · `scalar(spec, values, n, name, lo, hi)` — universal material.scalar Inspect the contract and source before composing.
- [`amt.universal_material.source_surface`](../../amt/universal_material.py#L51) · `source_surface(ctx, name, n, tile, missing_height)` — universal material.source surface Inspect the contract and source before composing.
- [`amt.universal_material.split_channels`](../../amt/universal_material.py#L89) · `split_channels(directory, meta, roles)` — universal material.split channels Inspect the contract and source before composing.
- [`amt.universal_material.verify_material_contract`](../../amt/universal_material.py#L206) · `verify_material_contract(directory, meta)` — Check actual map role/dimensions/ORM/height metadata; not PBR renderer; use full audit for integrity.

## vfx_artwork

- [`amt.vfx_artwork.check`](../../amt/vfx_artwork.py#L16) · `check(n, count, c, p)` — vfx artwork.check Inspect the contract and source before composing.
- [`amt.vfx_artwork.dims`](../../amt/vfx_artwork.py#L19) · `dims(p, default=192)` — vfx artwork.dims Inspect the contract and source before composing.
- [`amt.vfx_artwork.electric`](../../amt/vfx_artwork.py#L22) · `electric(ctx, p)` — Build via manifest recipe vfx.electric. vfx artwork.electric
- [`amt.vfx_artwork.export`](../../amt/vfx_artwork.py#L9) · `export(ctx, frames, cols, pad, fps=None, loop=False, extra=None)` — Pack actual RGBA frames with padding, rects and playback metadata; keep variant vs temporal semantics explicit; use recipe for managed publication.
- [`amt.vfx_artwork.particle`](../../amt/vfx_artwork.py#L40) · `particle(ctx, p)` — Build via manifest recipe particle.detail. vfx artwork.particle

## vfx_import

- [`amt.vfx_import.prepare`](../../amt/vfx_import.py#L8) · `prepare(ctx, p)` — Build via manifest recipe vfx.prepare. vfx import.prepare

## vfx_mesh

- [`amt.vfx_mesh.mesh`](../../amt/vfx_mesh.py#L30) · `mesh(ctx, p)` — Build via manifest recipe vfx.mesh. vfx mesh.mesh
- [`amt.vfx_mesh.ribbon_mesh`](../../amt/vfx_mesh.py#L18) · `ribbon_mesh(points, width)` — Use nonreversing distinct XY path and controlled width; open plane with U along path; inspect sharp turns and UVs.
- [`amt.vfx_mesh.ring_mesh`](../../amt/vfx_mesh.py#L8) · `ring_mesh(radius, width, segments)` — Use radius greater than half width and sufficient segments; open XZ plane, not volumetric ring or collider; check UV seam.

## vfx_preview

- [`amt.vfx_preview.preview`](../../amt/vfx_preview.py#L69) · `preview(directory, out, background='dark', view=None, *, channel='beauty')` — Review actual atlas on contrasting background with valid view; use new output path; GIF quantization and blend differences remain.

## vfx_volume

- [`amt.vfx_volume.volume`](../../amt/vfx_volume.py#L9) · `volume(ctx, p)` — Build via manifest recipe vfx.volume. vfx volume.volume

## volume

- [`amt.volume.Volume`](../../amt/volume.py#L32) · `Volume(base, step, cells=16, origin=(0, 0, 0), material=0)` — Lazy signed volume with damage, material IDs, local edits and incremental chunk meshing. See docs/DESTRUCTION.md.
- [`amt.volume.Volume.edit`](../../amt/volume.py#L107) · `Volume.edit(self, path, radius, mode='carve', **options)` — Sweep a sphere along XYZ points. Forward time, intensity, material and resistance to stamp. See docs/DESTRUCTION.md.
- [`amt.volume.Volume.field`](../../amt/volume.py#L93) · `Volume.field(self, key, channel='distance', halo=0)` — Read a distance, damage, material or cut Field, optionally padded for collisions. See docs/DESTRUCTION.md.
- [`amt.volume.Volume.mesh`](../../amt/volume.py#L229) · `Volume.mesh(self, key, tile=1)` — Mesh signed chunks with consistent tetrahedral diagonals, world UVs and material slots. See docs/DESTRUCTION.md.
- [`amt.volume.Volume.pop_dirty`](../../amt/volume.py#L87) · `Volume.pop_dirty(self)` — Return sorted chunk keys affected since last call and reset the queue. See docs/DESTRUCTION.md.
- [`amt.volume.Volume.restore`](../../amt/volume.py#L209) · `Volume.restore(path, base, material=0)` — Restore overrides with the original user-provided base and material samplers. See docs/DESTRUCTION.md.
- [`amt.volume.Volume.save`](../../amt/volume.py#L194) · `Volume.save(self, path)` — Persist sparse overrides only in a compressed NumPy archive. See docs/DESTRUCTION.md.
- [`amt.volume.Volume.stamp`](../../amt/volume.py#L120) · `Volume.stamp(self, shape, bounds, mode='carve', material=0, time=0, intensity=1, resistance=1, normal=None)` — Apply a bounded custom signed shape. Emit one event per changed material and return EventStream. See docs/DESTRUCTION.md.

## volume_fields

- [`amt.volume_fields.GasGrid`](../../amt/volume_fields.py#L18) · `GasGrid(n, seed, kind, turbulence=1.0)` — Use bounded offline Eulerian gas solver only; grid size and substeps trade quality for memory; not runtime liquid physics.
- [`amt.volume_fields.GasGrid.divergence`](../../amt/volume_fields.py#L48) · `divergence(v)` — volume fields.GasGrid.divergence Inspect the contract and source before composing.
- [`amt.volume_fields.GasGrid.project`](../../amt/volume_fields.py#L43) · `project(v)` — volume fields.GasGrid.project Inspect the contract and source before composing.
- [`amt.volume_fields.GasGrid.step`](../../amt/volume_fields.py#L71) · `step(dt, injection, *, force=None, density_source=None, heat_source=None, transport='midpoint')` — Advance gas state with optional caller-provided force, density and heat sources in solver array coordinates.
- [`amt.volume_fields.simulate`](../../amt/volume_fields.py#L118) · `simulate(kind, n, seed, frames, substeps, duration, turbulence)` — Bake gas sequence with explicit grid, seed, duration and substeps; retain time order; preview actual frames.
- [`amt.volume_fields.smooth_noise`](../../amt/volume_fields.py#L13) · `smooth_noise(rng, n, scale)` — volume fields.smooth noise Inspect the contract and source before composing.

## volume_render

- [`amt.volume_render.dilate_rgb`](../../amt/volume_render.py#L22) · `dilate_rgb(rgb, alpha, radius=8)` — volume render.dilate rgb Inspect the contract and source before composing.
- [`amt.volume_render.linear_to_srgb`](../../amt/volume_render.py#L7) · `linear_to_srgb(x)` — volume render.linear to srgb Inspect the contract and source before composing.
- [`amt.volume_render.render_volume`](../../amt/volume_render.py#L39) · `render_volume(density, heat, kind, size, extinction=7.0, fade=1.0, view='front', emission_gain=1.0, detail=None)` — Render offline gas fields with appropriate view/lighting; check LDR alpha and emission, not actual scene volumetric lighting.
- [`amt.volume_render.resize_float`](../../amt/volume_render.py#L17) · `resize_float(a, size)` — volume render.resize float Inspect the contract and source before composing.
- [`amt.volume_render.rgba_image`](../../amt/volume_render.py#L31) · `rgba_image(premult, alpha, size, bleed=8)` — volume render.rgba image Inspect the contract and source before composing.
- [`amt.volume_render.srgb_to_linear`](../../amt/volume_render.py#L12) · `srgb_to_linear(x)` — volume render.srgb to linear Inspect the contract and source before composing.
