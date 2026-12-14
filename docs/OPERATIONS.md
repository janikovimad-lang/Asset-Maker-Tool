# Operation reference

Use the exact ID with `python -m amt describe ID`. Required names refer to named arguments. Pass graph connections separately for DSP nodes. Internal functions can require a build context.

## amt.acoustics

### `amt.acoustics.timeline`

Measure spectral evolution, stable tones, waveform repetition and optional seam and reference differences.

`acoustics.timeline(source, *, reference=None, steps=12, loop=False)`

- Required names • source
- Result • Measure spectral evolution, stable tones, waveform repetition and optional seam and reference differences.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source object or path as specified by the operation
- `reference` • Optional reference buffer or WAV path, compared in normalised time • `{"default_expression": "None"}`
- `steps` • Integer number of time bins from 1 to 256 • `{"default_expression": "12"}`
- `loop` • Enable channel-wise end-to-start seam test • `{"default_expression": "False"}`

## amt.advanced_models

### `amt.advanced_models.architecture`

Build via manifest recipe model.architecture. advanced models.architecture

`advanced_models.architecture(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of advanced_models.architecture. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.advanced_models.gear`

Build via manifest recipe model.gear. advanced models.gear

`advanced_models.gear(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of advanced_models.gear. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.advanced_models.profile`

Build via manifest recipe model.profile. advanced models.profile

`advanced_models.profile(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of advanced_models.profile. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.animation_ik

### `amt.animation_ik.ik`

Build via manifest recipe animation.ik. animation ik.ik

`animation_ik.ik(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of animation_ik.ik. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.animation_ik.solve`

Use nondegenerate direct two-segment geometry and reachable target/pole; returned rotations refer to supplied rest vectors; inspect elbow orientation and singularities.

`animation_ik.solve(a, b, c, target, pole)`

- Required names • a, b, c, target, pole
- Result • Tuple (root scipy Rotation, local middle Rotation, solved elbow XYZ); target reach is constrained.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 3D rest root position
- `b` • 3D rest middle joint
- `c` • 3D rest end joint
- `target` • 3D target point
- `pole` • 3D pole point defining bend plane

## amt.animation_review

### `amt.animation_review.deformed`

Evaluate supported CPU skin deformation from world matrices; no guarantee of target GPU or morph behavior; inspect actual surfaces.

`animation_review.deformed(doc, blob, matrices, *, only_nodes=None)`

- Required names • doc, blob, matrices
- Result • Iterator of (node index, primitive dict, Nx3 world positions); ignores morph targets.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • Parsed glTF document
- `blob` • Matching binary chunk
- `matrices` • Node index to 4x4 world matrix
- `only_nodes` • Optional collection of node indices • `{"default_expression": "None"}`

### `amt.animation_review.inspect_animation`

Choose unique clip or index and adequate samples; supports limited TRS evaluation, not all morph/cubic; sample real deformation and loop.

`animation_review.inspect_animation(path, clip_name=None, samples=17)`

- Required names • path
- Result • Per-clip bounds, deformation and loop diagnostics with limitations.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Uncompressed GLB path
- `clip_name` • Unique clip name or #index, None means all • `{"default_expression": "None"}`
- `samples` • 2..121 pose samples • `{"default_expression": "17", "bounds": {"min": 2, "max": 121}, "scalar_type": "integer"}`

### `amt.animation_review.poses`

Sample supported clip at explicit times, not arbitrary morph/cubic; review boundary and fast-motion samples.

`animation_review.poses(doc, blob, name, times)`

- Required names • doc, blob, name, times
- Result • Iterator of node-index-to-world-matrix dictionaries, one per time.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • Parsed glTF document
- `blob` • Matching binary chunk
- `name` • Unique name/#index or None for rest
- `times` • Array of sample seconds

### `amt.animation_review.world`

Evaluate node hierarchy with compatible overrides; use actual rest/animated TRS and check matrix convention; not engine scene physics.

`animation_review.world(doc, overrides=None)`

- Required names • doc
- Result • Node-index mapping of 4x4 matrices; column-vector transforms.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • Parsed glTF scene
- `overrides` • Optional node-index mapping of local TRS overrides • `{"default_expression": "None"}`

## amt.animation_tools

### `amt.animation_tools.append`

Add uniquely named clip with validated channels to existing writer; preserve source clips and inspect produced GLB.

`animation_tools.append(w, name, channels)`

- Required names • w, name, channels
- Result • None; appends clip and binary accessors to writer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `w` • Mutable Writer with target nodes
- `name` • Unique portable clip name
- `channels` • Iterable (node index, TRS path, times, values, LINEAR/STEP)

### `amt.animation_tools.author`

Build via manifest recipe animation.author. animation tools.author

`animation_tools.author(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of animation_tools.author. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.animation_tools.bake`

Build via manifest recipe animation.bake. animation tools.bake

`animation_tools.bake(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of animation_tools.bake. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.animation_tools.clip`

Select unique clip by name or #index, especially duplicate/unnamed clips; verify selected duration and tracks.

`animation_tools.clip(doc, name)`

- Required names • doc, name
- Result • Selected animation dictionary (original object, not copy).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • Parsed glTF document
- `name` • Unique animation name or #index

### `amt.animation_tools.continuous`

Maintain quaternion sign continuity across samples; preserve actual rotations, don't confuse sign flip with full rotation path.

`animation_tools.continuous(q)`

- Required names • q
- Result • Copied quaternion array with adjacent sign continuity.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `q` • Nx4 XYZW quaternions in chronological order

### `amt.animation_tools.names`

Use unique named nodes as lookup; ambiguous names are not safe track or rig targets; inspect actual GLB names.

`animation_tools.names(doc)`

- Required names • doc
- Result • Mapping of unique nonempty names to node indices; excludes duplicates.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • Parsed glTF document containing nodes

### `amt.animation_tools.output`

animation tools.output

`animation_tools.output(ctx, w, prov, extra)`

- Required names • ctx, w, prov, extra
- Result • Implementation helper. Source return evidence: keys 'type', 'file', 'metrics', 'bounds', 'origin', 'provenance', 'rest_pose_only'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `w` • w (positional_or_keyword, required)
- `prov` • prov (positional_or_keyword, required)
- `extra` • extra (positional_or_keyword, required)

### `amt.animation_tools.retarget`

Build via manifest recipe animation.retarget. animation tools.retarget

`animation_tools.retarget(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of animation_tools.retarget. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.animation_tools.rotation`

Interpret normalized glTF XYZW quaternion in correct frame; don't use Euler degrees or WXYZ order; test known orientations.

`animation_tools.rotation(q)`

- Required names • q
- Result • SciPy Rotation object.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `q` • Finite XYZW quaternion or batch, norm within .01 of one

### `amt.animation_tools.sample`

Evaluate supported track at selected times with proper path/interpolation; don't linearly interpolate quaternions yourself; verify time bounds and STEP behavior.

`animation_tools.sample(t, v, method, path, at)`

- Required names • t, v, method, path, at
- Result • Sampled values at requested times, Slerp for rotations.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `t` • Ascending key seconds
- `v` • Nx3 translation/scale or Nx4 XYZW rotation
- `method` • LINEAR or STEP
- `path` • rotation, translation or scale
- `at` • Array of requested seconds (clamped to key interval)

### `amt.animation_tools.tracks`

Read supported local TRS track arrays from compatible clip; handle interpolation restrictions, not a generic morph/cubic evaluator.

`animation_tools.tracks(doc, blob, a)`

- Required names • doc, blob, a
- Result • Iterator (node, path, times, values, interpolation), float TRS only.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • Parsed glTF document
- `blob` • Matching binary
- `a` • Selected animation dictionary

## amt.asset_optimize

### `amt.asset_optimize.audio`

Build via manifest recipe audio.compress. asset optimize.audio

`asset_optimize.audio(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of asset_optimize.audio. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.asset_optimize.ffmpeg`

asset optimize.ffmpeg

`asset_optimize.ffmpeg(args)`

- Required names • args
- Result • Implementation helper. Source return evidence: name r
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `args` • args (positional_or_keyword, required)

### `amt.asset_optimize.file_source`

asset optimize.file source

`asset_optimize.file_source(ctx, p)`

- Required names • ctx, p
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.asset_optimize.glb_recipe`

Build via manifest recipe model.optimize. asset optimize.glb recipe

`asset_optimize.glb_recipe(ctx, p, reduce=False)`

- Required names • ctx, p
- Result • Implementation result of asset_optimize.glb_recipe. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input
- `reduce` • reduce (positional_or_keyword, optional) • `{"default_expression": "False"}`

### `amt.asset_optimize.reduce_recipe`

Build via manifest recipe animation.reduce. asset optimize.reduce recipe

`asset_optimize.reduce_recipe(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of asset_optimize.reduce_recipe. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.asset_optimize.resize_float`

asset optimize.resize float

`asset_optimize.resize_float(a, shape)`

- Required names • a, shape
- Result • Implementation helper. Source return evidence: call np.stack
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `shape` • shape (positional_or_keyword, required)

### `amt.asset_optimize.resize_image`

asset optimize.resize image

`asset_optimize.resize_image(im, shape, role)`

- Required names • im, shape, role
- Result • Implementation helper. Source return evidence: call Image.fromarray
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `im` • im (positional_or_keyword, required)
- `shape` • shape (positional_or_keyword, required)
- `role` • role (positional_or_keyword, required)

### `amt.asset_optimize.texture`

Build via manifest recipe texture.optimize. asset optimize.texture

`asset_optimize.texture(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of asset_optimize.texture. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.atelier

### `amt.atelier.Selection`

atelier.Selection

`atelier.Selection(mesh: amt.geometry.Mesh, faces: numpy.ndarray, vertices: numpy.ndarray, edges: numpy.ndarray) -> None`

- Required names • mesh, faces, vertices, edges
- Result • Implementation helper. Source return evidence: constructor
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • mesh (positional_or_keyword, required)
- `faces` • faces (positional_or_keyword, required)
- `vertices` • vertices (positional_or_keyword, required)
- `edges` • edges (positional_or_keyword, required)

### `amt.atelier.Selection.boundary`

Ordered perimeter loops, with no duplicated closing vertex. See docs/MODELING.md.

`atelier.Selection.boundary(self)`

- Required names • none declared
- Result • List of ordered XYZ polylines.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound Selection instance

### `amt.atelier.Selection.combine`

Boolean operations on face and vertex masks. See docs/MODELING.md.

`atelier.Selection.combine(self, other=None, op='union')`

- Required names • none declared
- Result • Selection bound to source mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound Selection instance
- `other` • Selection on same mesh • `{"default_expression": "None"}`
- `op` • union, subtract, intersect or invert • `{"default_expression": "'union'"}`

### `amt.atelier.Selection.grow`

Positive expands, negative erodes on the welded edge graph. See docs/MODELING.md.

`atelier.Selection.grow(self, distance)`

- Required names • distance
- Result • Selection bound to source mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound Selection instance
- `distance` • Signed graph distance in metres

### `amt.atelier.Selection.weights`

Soft geodesic falloff in metres, suitable for masks and protected edits. See docs/MODELING.md.

`atelier.Selection.weights(self, radius=0)`

- Required names • none declared
- Result • Scalar samples aligned with mesh vertices.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound Selection instance
- `radius` • Distance in metres • `{"default_expression": "0", "bounds": {"min": 1e-10}}`

### `amt.atelier.add_to`

Append one named mesh to a GLB Writer with automatic tangent splitting for normals. See docs/MODELING.md.

`atelier.add_to(writer, name, mesh, material)`

- Required names • writer, name, mesh, material
- Result • GLB node index within writer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `writer` • Existing amt.glb.Writer
- `name` • GLB node name
- `mesh` • AMT Mesh with metre-scale positions
- `material` • Writer material dictionary

### `amt.atelier.bridge`

Join matching ordered rings by a strip, preserving the first ring direction. See docs/MODELING.md.

`atelier.bridge(first, second)`

- Required names • first, second
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `first` • Ordered 3D ring without closing duplicate
- `second` • Second ordered 3D ring

### `amt.atelier.chains`

Stitch unordered segments into open or closed polylines, splitting at junctions. See docs/MODELING.md.

`atelier.chains(segments)`

- Required names • segments
- Result • List of ordered XYZ polylines.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `segments` • Segment pairs, shape N x 2 x 3

### `amt.atelier.deform`

Local non-destructive edit. Welding preserves seams. Protected points stay fixed. See docs/MODELING.md.

`atelier.deform(mesh, mode, amount, weights=None, protect=None, axis=(0, 1, 0), origin=None, seed=0, scale=0.1)`

- Required names • mesh, mode, amount
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `mode` • Operation mode, see guide
- `amount` • Metres, offset vector, factor or radians/metre by edit
- `weights` • Vertex array, Selection or 3D scalar Field • `{"default_expression": "None"}`
- `protect` • Selection of fixed vertices • `{"default_expression": "None"}`
- `axis` • Direction vector or height axis • `{"default_expression": "(0, 1, 0)"}`
- `origin` • Reference position in metres • `{"default_expression": "None"}`
- `seed` • Integer noise seed • `{"default_expression": "0"}`
- `scale` • Physical scale in metres • `{"default_expression": "0.1", "bounds": {"min": 1e-07}}`

### `amt.atelier.distance`

Exact Euclidean distance to a nonempty collection of 3D segments. See docs/MODELING.md.

`atelier.distance(points, segments)`

- Required names • points, segments
- Result • Scalar array matching point grid.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • World positions with last dimension 3
- `segments` • Segment pairs, shape N x 2 x 3

### `amt.atelier.field`

Per-vertex scalar samples. Distances use metres and curvature uses signed degrees. See docs/MODELING.md.

`atelier.field(mesh, kind, axis=(0, 1, 0), target=None, selection=None)`

- Required names • mesh, kind
- Result • Scalar samples aligned with mesh vertices.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `kind` • Scalar channel name, see MODELING
- `axis` • Direction vector or height axis • `{"default_expression": "(0, 1, 0)"}`
- `target` • Target Mesh in the same frame • `{"default_expression": "None"}`
- `selection` • Selection on this mesh • `{"default_expression": "None"}`

### `amt.atelier.geometry_spec`

Encode mesh as an inline model.compose geometry including optional face slot names. See docs/MODELING.md.

`atelier.geometry_spec(mesh, slots=None)`

- Required names • mesh
- Result • Inline geometry dictionary for model.compose definitions.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `slots` • Per-face slot names • `{"default_expression": "None"}`

### `amt.atelier.intersection`

Return noncoplanar triangle intersection segments between two meshes. See docs/MODELING.md.

`atelier.intersection(mesh, target)`

- Required names • mesh, target
- Result • Array of XYZ segment pairs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `target` • Target Mesh in the same frame

### `amt.atelier.merge`

Combine buffers retaining authored normals, topology and UV seams. See docs/MODELING.md.

`atelier.merge(meshes)`

- Required names • meshes
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `meshes` • Iterable of AMT Mesh objects

### `amt.atelier.panel`

Extrude planar regions with holes. Inset and bevel require one convex loop. See docs/GEOMETRY.md.

`atelier.panel(selection, inset=0, depth=0, bevel=0, segments=3)`

- Required names • selection
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `selection` • Selection on this mesh
- `inset` • Inward lip width in metres • `{"default_expression": "0"}`
- `depth` • Signed extrusion distance in metres • `{"default_expression": "0"}`
- `bevel` • Lip radius in metres • `{"default_expression": "0"}`
- `segments` • Lip subdivisions 1..32 • `{"default_expression": "3", "bounds": {"min": 1, "max": 32}}`

### `amt.atelier.path`

Shortest edge path between two nearest vertices, crossing duplicated UV seams. See docs/MODELING.md.

`atelier.path(mesh, start, end)`

- Required names • mesh, start, end
- Result • Ordered XYZ points along welded edges.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `start` • Start point in metres
- `end` • End point in metres

### `amt.atelier.section`

Slice triangles with a plane. Return segment pairs, skipping coplanar faces. See docs/MODELING.md.

`atelier.section(mesh, point, normal)`

- Required names • mesh, point, normal
- Result • Array of XYZ segment pairs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `point` • Point on cutting plane
- `normal` • Nonzero plane or face normal

### `amt.atelier.select`

Choose faces, vertex neighbourhoods or signed dihedral edges. Face filters intersect. See docs/MODELING.md.

`atelier.select(mesh, normal=None, tolerance=10, near=None, radius=None, axis=None, interval=None, angle=None, mask=None, slots=None, slot=None)`

- Required names • mesh
- Result • Selection bound to source mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `normal` • Nonzero plane or face normal • `{"default_expression": "None"}`
- `tolerance` • Face cone in degrees • `{"default_expression": "10"}`
- `near` • World-space center point • `{"default_expression": "None"}`
- `radius` • Distance in metres • `{"default_expression": "None", "bounds": {"min": 0}}`
- `axis` • Direction vector or height axis • `{"default_expression": "None"}`
- `interval` • Inclusive projected minimum and maximum • `{"default_expression": "None"}`
- `angle` • Minimum angle in degrees or signed interval • `{"default_expression": "None"}`
- `mask` • Per-face or per-vertex weights • `{"default_expression": "None"}`
- `slots` • Per-face slot names • `{"default_expression": "None"}`
- `slot` • Required slot name • `{"default_expression": "None"}`

### `amt.atelier.shell`

Thicken an open oriented mesh inward and close its boundary loops. See docs/MODELING.md.

`atelier.shell(mesh, thickness)`

- Required names • mesh, thickness
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `thickness` • Positive shell thickness in metres • `{"bounds": {"min": 1e-08}}`

### `amt.atelier.split`

Extract a compact independent mesh of selected triangles. See docs/MODELING.md.

`atelier.split(selection)`

- Required names • selection
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `selection` • Selection on this mesh

### `amt.atelier.transition`

Resample two closed profiles by length and align cyclic starts before bridging. See docs/MODELING.md.

`atelier.transition(first, second, count=32)`

- Required names • first, second
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `first` • Ordered 3D ring without closing duplicate
- `second` • Second ordered 3D ring
- `count` • Number of frame samples or ring vertices • `{"default_expression": "32", "bounds": {"min": 3, "max": 512}, "scalar_type": "integer"}`

### `amt.atelier.trim`

Clip to positive half-space, interpolating UVs. Cut ends stay open. See docs/MODELING.md.

`atelier.trim(mesh, point, normal)`

- Required names • mesh, point, normal
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `point` • Point on cutting plane
- `normal` • Nonzero plane or face normal

## amt.audio

### `amt.audio.impact`

Build via manifest recipe audio.impact. audio.impact

`audio.impact(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of audio.impact. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.audio.load`

audio.load

`audio.load(path)`

- Required names • path
- Result • Implementation helper. Source return evidence: IfExp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • path (positional_or_keyword, required)

### `amt.audio.normalize`

audio.normalize

`audio.normalize(a, db)`

- Required names • a, db
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `db` • db (positional_or_keyword, required)

### `amt.audio.output`

audio.output

`audio.output(ctx, name, a, db)`

- Required names • ctx, name, a, db
- Result • Implementation helper. Source return evidence: keys 'file', 'duration_s', 'channels', 'peak_dbfs', 'rms_dbfs', 'seam_jump'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `name` • name (positional_or_keyword, required)
- `a` • a (positional_or_keyword, required)
- `db` • db (positional_or_keyword, required)

### `amt.audio.prepare`

Build via manifest recipe audio.prepare. audio.prepare

`audio.prepare(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of audio.prepare. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.audio_authoring

### `amt.audio_authoring.generate_environment`

Build via manifest recipe audio.environment. audio authoring.generate environment

`audio_authoring.generate_environment(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of audio_authoring.generate_environment. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.audio_authoring.generate_event`

Build via manifest recipe audio.event. audio authoring.generate event

`audio_authoring.generate_event(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of audio_authoring.generate_event. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.audio_authoring.generate_machine`

Build via manifest recipe audio.machine. audio authoring.generate machine

`audio_authoring.generate_machine(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of audio_authoring.generate_machine. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.audio_authoring.master`

Build via manifest recipe audio.master. audio authoring.master

`audio_authoring.master(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of audio_authoring.master. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.audio_authoring.mix`

Build via manifest recipe audio.mix. audio authoring.mix

`audio_authoring.mix(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of audio_authoring.mix. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.audio_authoring.options`

audio authoring.options

`audio_authoring.options(p, default_duration, maximum=30)`

- Required names • p, default_duration
- Result • Implementation helper. Source return evidence: tuple 4
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input
- `default_duration` • default_duration (positional_or_keyword, required)
- `maximum` • maximum (positional_or_keyword, optional) • `{"default_expression": "30"}`

### `amt.audio_authoring.result`

audio authoring.result

`audio_authoring.result(takes, loop, provenance)`

- Required names • takes, loop, provenance
- Result • Implementation helper. Source return evidence: call dict
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `takes` • takes (positional_or_keyword, required)
- `loop` • Enable channel-wise end-to-start seam test
- `provenance` • provenance (positional_or_keyword, required)

### `amt.audio_authoring.source`

Resolve explicit licensed local WAV or declared WAV-take dependency; respect one-based take index/trim and inherited provenance; no compressed input conversion.

`audio_authoring.source(ctx, p)`

- Required names • ctx, p
- Result • Tuple (48 kHz mono/stereo signal, provenance dictionary).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context with declared dependencies
- `p` • Licensed local WAV or dependency take spec with optional trim

### `amt.audio_authoring.variations`

Build via manifest recipe audio.variations. audio authoring.variations

`audio_authoring.variations(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of audio_authoring.variations. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.audio_composition

### `amt.audio_composition.bounds`

audio composition.bounds

`audio_composition.bounds(p, default, shift=1)`

- Required names • p, default
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input
- `default` • default (positional_or_keyword, required)
- `shift` • shift (positional_or_keyword, optional) • `{"default_expression": "1"}`

### `amt.audio_composition.compose`

Recipe adapter for layered sound; use managed audio.compose for provenance, limits and takes; listen to decoded result.

`audio_composition.compose(ctx, p)`

- Required names • ctx, p
- Result • Audio recipe metadata; writes WAV takes and optional stems.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context with writable output
- `p` • Validated audio.compose parameters, layers/takes/master/stems

### `amt.audio_composition.curve`

Use normalized layer-relative envelope keys and finite amplitudes; inspect endpoints and avoid abrupt gain jumps.

`audio_composition.curve(keys, n, name, lo=0, hi=1)`

- Required names • keys, n, name
- Result • Length-n interpolated amplitude curve.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `keys` • Normalized time/value pairs with increasing time
- `n` • Number of sample frames
- `name` • Diagnostic name
- `lo` • Minimum permitted value • `{"default_expression": "0"}`
- `hi` • Maximum permitted value • `{"default_expression": "1"}`

### `amt.audio_composition.dependency_issues`

audio composition.dependency issues

`audio_composition.dependency_issues(p, depends)`

- Required names • p, depends
- Result • Implementation helper. Source return evidence: name issues
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input
- `depends` • depends (positional_or_keyword, required)

### `amt.audio_composition.loudness_master`

Recipe adapter for WAV mastering; use audio.loudness with explicit source and peak ceiling; verify decoded metrics.

`audio_composition.loudness_master(ctx, p)`

- Required names • ctx, p
- Result • Audio metadata and mastered WAV in output.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `p` • audio.loudness recipe source/master/loop controls

### `amt.audio_composition.synthesize`

Synthesize one validated layer using explicit RNG and sample budget; inspect standalone signal before master; prefer recipe for mixed asset.

`audio_composition.synthesize(p, n, rng, shift)`

- Required names • p, n, rng, shift
- Result • Mono floating-point synthesis buffer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • One layer dict with type and optional design
- `n` • Number of 48 kHz samples
- `rng` • NumPy Generator
- `shift` • Frequency multiplier for take variation

## amt.audio_dsp

### `amt.audio_dsp.as_audio`

Normalize supported array layout for DSP, preserve mono/stereo channels; validate finite values and actual sample rate separately.

`audio_dsp.as_audio(a)`

- Required names • a
- Result • Validated floating-point mono/stereo buffer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • Finite mono N or stereo Nx2 array in normalized sample units

### `amt.audio_dsp.band_noise`

Use RNG and valid band below Nyquist for noise layer; spectral shaping not brick-wall; audition the result at matched level.

`audio_dsp.band_noise(rng, n, lo, hi)`

- Required names • rng, n, lo, hi
- Result • Mono shaped noise, normalized by standard deviation, not peak.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • NumPy Generator
- `n` • Sample count
- `lo` • Low cutoff Hz
- `hi` • High cutoff Hz below Nyquist

### `amt.audio_dsp.crossfade_loop`

Use overlap shorter than half clip; output length shrinks, update runtime loop duration; listen across several repeats.

`audio_dsp.crossfade_loop(a, ms)`

- Required names • a, ms
- Result • Shortened loop buffer with complementary seam crossfade.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 48 kHz mono/stereo buffer
- `ms` • Overlap milliseconds, shorter than half signal

### `amt.audio_dsp.db`

audio dsp.db

`audio_dsp.db(x)`

- Required names • x
- Result • Implementation helper. Source return evidence: call float
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • x (positional_or_keyword, required)

### `amt.audio_dsp.envelope`

Apply controlled amplitude shape across signal frames; choose endpoints to preserve intended attack/decay, compare actual waveform.

`audio_dsp.envelope(a, e)`

- Required names • a, e
- Result • Signal with envelope applied, same shape.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • Mono/stereo sample buffer
- `e` • One amplitude multiplier per frame

### `amt.audio_dsp.fade`

Choose brief fade to suppress clicks without erasing transient; inspect signal and listen.

`audio_dsp.fade(a, ms=5)`

- Required names • a
- Result • Faded signal; inspect attack and tail.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 48 kHz sample buffer
- `ms` • Edge fade milliseconds • `{"default_expression": "5"}`

### `amt.audio_dsp.metrics`

Compute waveform and spectral metrics including estimated true peak.

`audio_dsp.metrics(a, loop=False)`

- Required names • a
- Result • Signal peak/RMS/spectral/loop diagnostics, not artistic assessment.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 48 kHz finite mono/stereo buffer
- `loop` • Loop analysis flag • `{"default_expression": "False"}`

### `amt.audio_dsp.peak_estimate`

Estimate peak using oversampling, pass intended loop behavior; not a certified true-peak meter; check final quantized audio.

`audio_dsp.peak_estimate(a, loop=False)`

- Required names • a
- Result • Scalar approximate oversampled peak amplitude, not certified dBTP.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 48 kHz mono/stereo buffer
- `loop` • Whether oversampling wraps at seam • `{"default_expression": "False"}`

### `amt.audio_dsp.peaking`

Design parametric EQ with intended frequency/gain/Q; avoid unnecessary extreme boosts and check peak after filtering.

`audio_dsp.peaking(freq, gain, q)`

- Required names • freq, gain, q
- Result • SciPy second-order section coefficients for peaking EQ.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `freq` • Center frequency Hz
- `gain` • Gain dB
- `q` • Positive Q

### `amt.audio_dsp.periodic_noise`

Use periodic shaped noise for loopable beds; verify decoded loop endpoints and perceived repetition after processing.

`audio_dsp.periodic_noise(rng, n, lo, hi, slope=0.0)`

- Required names • rng, n, lo, hi
- Result • Periodic mono noise buffer with RMS-like normalization.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • NumPy Generator
- `n` • Sample count
- `lo` • Low frequency Hz
- `hi` • High frequency Hz below Nyquist
- `slope` • Spectral slope control • `{"default_expression": "0.0"}`

### `amt.audio_dsp.pitch`

Resample pitch deliberately; duration changes, reserve tail space; compare timbre and aliasing at extremes.

`audio_dsp.pitch(a, semitones)`

- Required names • a, semitones
- Result • Resampled buffer; duration changes inversely with pitch ratio.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 48 kHz mono/stereo sample buffer
- `semitones` • Pitch change in semitones

### `amt.audio_dsp.process`

Offline EQ, compressor and optional level control; explicit settings and no runtime.

`audio_dsp.process(a, p, loop=False)`

- Required names • a, p
- Result • Processed signal (inspect output and clipping after filters).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 48 kHz mono/stereo samples
- `p` • DSP parameter dict
- `loop` • Periodic loop flag • `{"default_expression": "False"}`

### `amt.audio_dsp.read_source`

Load bounded WAV audio into normalized 48 kHz floating-point samples.

`audio_dsp.read_source(path)`

- Required names • path
- Result • Decoded normalized 48 kHz buffer; resamples source rate if needed.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Readable supported mono/stereo WAV path

### `amt.audio_dsp.stereo`

Pan mono equal-power or balance stereo source; check mono compatibility and output peak; not spatial acoustics.

`audio_dsp.stereo(a, pan=0.0)`

- Required names • a
- Result • Nx2 stereo buffer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • Mono N or stereo Nx2 signal
- `pan` • Pan/balance -1..1 • `{"default_expression": "0.0"}`

### `amt.audio_dsp.write_take`

audio dsp.write take

`audio_dsp.write_take(ctx, name, a, master=None, loop=False, fade_ms=5)`

- Required names • ctx, name, a
- Result • Implementation helper. Source return evidence: name m
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `name` • name (positional_or_keyword, required)
- `a` • a (positional_or_keyword, required)
- `master` • master (positional_or_keyword, optional) • `{"default_expression": "None"}`
- `loop` • Enable channel-wise end-to-start seam test • `{"default_expression": "False"}`
- `fade_ms` • fade_ms (positional_or_keyword, optional) • `{"default_expression": "5"}`

## amt.audio_graph

### `amt.audio_graph.export_stems`

Export aligned PCM24 layers with common gain and no per-layer normalization.

`audio_graph.export_stems(directory, stems, *, loop_crossfade_ms=0, fade_ms=0)`

- Required names • directory, stems
- Result • Common-gain PCM24 stem metadata; writes per-layer WAV, reconstructs pre-master sum.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Fresh directory
- `stems` • Aligned named mono/stereo 48 kHz buffers of same shape
- `loop_crossfade_ms` • Loop overlap ms (0 disables) • `{"default_expression": "0"}`
- `fade_ms` • Nonloop edge fade ms • `{"default_expression": "0"}`

### `amt.audio_graph.render_graph`

Render named reusable DAG branches using AMT synthesis and offline DSP at 48 kHz.

`audio_graph.render_graph(nodes, outputs, *, duration, seed=0, inputs=None)`

- Required names • nodes, outputs, duration
- Result • Dictionary of named rendered mono/stereo signals, stable node seeds.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `nodes` • Mapping node IDs to op/inputs/params DAG
- `outputs` • Requested output node IDs
- `duration` • Duration .02..30 seconds at 48 kHz • `{"bounds": {"min": 0.02, "max": 30}, "unit_hint": "s"}`
- `seed` • uint32 seed • `{"default_expression": "0", "bounds": {"min": 0}, "scalar_type": "integer"}`
- `inputs` • Optional mapping source names to mono/stereo buffers • `{"default_expression": "None"}`

## amt.audio_loudness

### `amt.audio_loudness.loudness`

Measure 48 kHz mono/stereo normalized signal; integrated unavailable under 400 ms/below gate; not certified meter; cross-check independent decoder.

`audio_loudness.loudness(a)`

- Required names • a
- Result • Integrated/ungated LUFS, blocks, gate; None if too short or silent.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 48 kHz mono or stereo normalized samples

### `amt.audio_loudness.master_buffer`

Apply optional DSP and peak-constrained mastering at 48 kHz; not an artistic approval.

`audio_loudness.master_buffer(a, p, loop=False, fade_ms=5)`

- Required names • a, p
- Result • Tuple (signed int32 quantized PCM samples at selected 16/24-bit scale, mastering metadata); divide by 2**(bits-1) for normalized signal.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • 48 kHz mono/stereo samples
- `p` • Mastering parameter dict
- `loop` • Periodic loop flag • `{"default_expression": "False"}`
- `fade_ms` • Edge fade milliseconds • `{"default_expression": "5"}`

### `amt.audio_loudness.mastering_options`

audio loudness.mastering options

`audio_loudness.mastering_options(p)`

- Required names • p
- Result • Implementation helper. Source return evidence: tuple 6
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input

### `amt.audio_loudness.write_master`

Write mastered PCM via matching bit-depth contract; verify decoded samples and headers; use fresh controlled path and preserve original.

`audio_loudness.write_master(ctx, name, a, p, loop=False, fade_ms=5)`

- Required names • ctx, name, a, p
- Result • Take metadata with measured mastering results; writes WAV.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `name` • Output WAV filename
- `a` • 48 kHz mono/stereo samples
- `p` • Mastering parameter dict
- `loop` • Periodic loop flag • `{"default_expression": "False"}`
- `fade_ms` • Nonloop edge fade ms • `{"default_expression": "5"}`

## amt.audio_review

### `amt.audio_review.inspect_audio`

Measure decoded WAV with intended loop flag; interpret estimated peak and unavailable LUFS correctly; listening required.

`audio_review.inspect_audio(path, loop=False)`

- Required names • path
- Result • Decoded format, loudness and signal metrics.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • WAV path
- `loop` • Whether to analyze loop behavior • `{"default_expression": "False"}`

### `amt.audio_review.preview`

Generate waveform/spectrogram at controlled new path; no subjective audio quality inference; listen to actual WAV.

`audio_review.preview(path, out, loop=False)`

- Required names • path, out
- Result • Report including output path; writes waveform/spectrogram.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Source WAV path
- `out` • New diagnostic image path
- `loop` • Loop-analysis flag • `{"default_expression": "False"}`

## amt.audio_synthesis

### `amt.audio_synthesis.add_burst`

Add a deliberately timed short material event to a buffer; keep offset and tail within intended clip; listen for clutter or clipping.

`audio_synthesis.add_burst(a, rng, start, material, strength, size, duration=0.24)`

- Required names • a, rng, start, material, strength, size
- Result • None; adds event into buffer in place.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • Writable mono buffer
- `rng` • NumPy Generator
- `start` • Start sample index
- `material` • Material profile name
- `strength` • Event amplitude
- `size` • Relative resonator size
- `duration` • Duration seconds • `{"default_expression": "0.24", "unit_hint": "s"}`

### `amt.audio_synthesis.environment`

audio synthesis.environment

`audio_synthesis.environment(rng, n, style)`

- Required names • rng, n, style
- Result • Implementation helper. Source return evidence: name a
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `style` • style (positional_or_keyword, required)

### `amt.audio_synthesis.event`

audio synthesis.event

`audio_synthesis.event(rng, n, style, material, intensity, size)`

- Required names • rng, n, style, material, intensity, size
- Result • Implementation helper. Source return evidence: name a
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `style` • style (positional_or_keyword, required)
- `material` • material (positional_or_keyword, required)
- `intensity` • intensity (positional_or_keyword, required)
- `size` • Square viewport width in pixels

### `amt.audio_synthesis.machine`

audio synthesis.machine

`audio_synthesis.machine(rng, n, style, rpm, load, mode)`

- Required names • rng, n, style, rpm, load, mode
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `style` • style (positional_or_keyword, required)
- `rpm` • rpm (positional_or_keyword, required)
- `load` • load (positional_or_keyword, required)
- `mode` • mode (positional_or_keyword, required)

### `amt.audio_synthesis.modal_hit`

Use material-themed impact including contact noise, not pure modal resonance; choose audio.compose modal for independent control and listen for unintended noise.

`audio_synthesis.modal_hit(rng, n, material, intensity, size)`

- Required names • rng, n, material, intensity, size
- Result • Mono 48 kHz material-themed impact signal.
- Check • diagnostics.validate + inspect
- Delivery • runtime.export Sound then gd.audio_stream
- `rng` • NumPy Generator
- `n` • Sample count
- `material` • Known material profile
- `intensity` • Event intensity
- `size` • Relative size controlling resonance

## amt.authoring

### `amt.authoring.AssetBundle`

Open a verified build or unpacked bundle; do not mutate tracked files concurrently; inspect inventory before file access.

`authoring.AssetBundle(root)`

- Required names • root
- Result • Verified reader instance.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `root` • Verified build or unpacked bundle root

### `amt.authoring.AssetBundle.asset`

Retrieve one verified detached entry by actual ID; inspect metadata instead of inferring filenames.

`authoring.asset(name)`

- Required names • name
- Result • Detached metadata/files entry; verifies tracked bytes.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Tracked asset ID

### `amt.authoring.AssetBundle.contract`

Inspect tracked output roles, coordinate metadata and frame or texel details when preparing assets for import.

`authoring.contract(name, *, role=None, frame=None, texel=None, clip=None)`

- Required names • name
- Result • Export role/frame/texel/clip contract for tracked asset.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Tracked asset name
- `role` • Optional output role • `{"default_expression": "None"}`
- `frame` • Optional frame index • `{"default_expression": "None"}`
- `texel` • Optional texel coordinates • `{"default_expression": "None"}`
- `clip` • Optional animation clip • `{"default_expression": "None"}`

### `amt.authoring.AssetBundle.file`

Resolve tracked file; give explicit filename for map/take bundles; never treat arbitrary path as tracked file; handle missing or corrupt data as error.

`authoring.file(name, filename=None)`

- Required names • name
- Result • Verified Path to tracked file.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Tracked asset ID
- `filename` • Explicit tracked basename or None if unambiguous • `{"default_expression": "None"}`

### `amt.authoring.AssetBundle.inventory`

Get detached tracked entries, not proposed output; check file roles and hashes, not just nominal IDs.

`authoring.inventory()`

- Required names • none declared
- Result • Detached list of tracked assets, roles and hashes.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.authoring.AuthoringProject`

Use mutable local draft for reusable asset graphs, not runtime; bind one existing source root, don't share mutable instance across threads; compile before delivery.

`authoring.AuthoringProject(source_root)`

- Required names • source_root
- Result • Mutable authoring draft object.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source_root` • Existing source root for relative inputs

### `amt.authoring.AuthoringProject.add`

Add ordinary asset with unique portable ID; forward dependencies allowed but graph must resolve on compile; use declared depends, not magic name scanning.

`authoring.add(asset)`

- Required names • asset
- Result • Added asset ID; mutates draft.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `asset` • Schema-1 asset dictionary with unique ID and dependencies

### `amt.authoring.AuthoringProject.build`

Build selected closure in new target; use deliver if audit/pack required; audit and review result explicitly.

`authoring.build(target, ids=None)`

- Required names • target
- Result • Build manifest; writes generated assets.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Fresh target directory
- `ids` • Optional selected IDs, including dependency closure • `{"default_expression": "None"}`

### `amt.authoring.AuthoringProject.compile`

Freeze draft to immutable ProjectDocument and validate DAG; compile is not recipe build; review exact bytes and source root.

`authoring.compile()`

- Required names • none declared
- Result • Validated immutable manifest snapshot.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.authoring.AuthoringProject.deliver`

Atomic build/audit/package; use explicit final IDs, optional strict and quality report; review compiled manifest and selected ZIP, not just status.

`authoring.deliver(target, ids=None, *, strict=False, include_dependencies=False, quality_report_enabled=False)`

- Required names • target
- Result • Build/audit/package report; publishes files.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Fresh target directory
- `ids` • Selected final IDs • `{"default_expression": "None"}`
- `strict` • Treat review findings as fatal • `{"default_expression": "False"}`
- `include_dependencies` • Include dependencies in delivery • `{"default_expression": "False"}`
- `quality_report_enabled` • Generate technical quality report • `{"default_expression": "False"}`

### `amt.authoring.AuthoringProject.from_manifest`

Import manifest for editing, not byte-preserving provenance; canonical serialization may change; compare compiled data.

`authoring.from_manifest(file)`

- Required names • file
- Result • Mutable draft rooted at manifest directory.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `file` • Existing schema-1 manifest path

### `amt.authoring.AuthoringProject.instantiate`

Expand data-only template with explicit prefix, typed params and already-declared inputs; no recursive evaluation or auto-conversion; check returned ID map.

`authoring.instantiate(prefix, template, *, parameters=None, inputs=None)`

- Required names • prefix, template
- Result • Mapping local names to expanded IDs; mutates draft.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `prefix` • Unique ID prefix
- `template` • Data-only template spec
- `parameters` • Typed parameter bindings • `{"default_expression": "None"}`
- `inputs` • Explicit input asset IDs • `{"default_expression": "None"}`

### `amt.authoring.AuthoringProject.preflight`

Validate selected closure and known family/backend constraints; not full nested/source validation; inspect ready and issues before real build.

`authoring.preflight(ids=None)`

- Required names • none declared
- Result • Structural/backend readiness report; no actual build.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ids` • Optional selected asset IDs • `{"default_expression": "None"}`

### `amt.authoring.capabilities`

Discover family/backend metadata by prefix; do not infer actual compatibility or working backend from detection; inspect returned contract before build.

`authoring.capabilities(prefix=None)`

- Required names • none declared
- Result • Recipe mapping enriched with output family and missing backend names.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `prefix` • Optional literal recipe-name prefix • `{"default_expression": "None"}`

### `amt.authoring.load_workflow`

Load data-only JSON from stable source directory; use template references rather than interpolated strings; preflight expanded IDs.

`authoring.load_workflow(file)`

- Required names • file
- Result • Expanded AuthoringProject.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `file` • Data-only workflow JSON path

## amt.blender_backend

### `amt.blender_backend.author`

Run trusted local Blender script to produce custom asset; preserve source and licenses, inspect actual output; no untrusted script execution.

`blender_backend.author(script, target, blender=None)`

- Required names • script, target
- Result • Output path and model metrics; executes script locally.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `script` • Trusted local Blender Python script path
- `target` • Fresh target GLB
- `blender` • Optional explicit Blender executable • `{"default_expression": "None"}`

### `amt.blender_backend.bridge`

blender backend.bridge

`blender_backend.bridge()`

- Required names • none declared
- Result • Implementation helper. Source return evidence: call Path(__file__).with_name
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.blender_backend.build`

Build via manifest recipe model.blend. blender backend.build

`blender_backend.build(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of blender_backend.build. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.blender_backend.executable`

Resolve local trusted executable, optionally explicit path; detection not successful execution; do not download implicitly.

`blender_backend.executable(explicit=None)`

- Required names • none declared
- Result • Resolved executable path or implementation error if unavailable.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `explicit` • Explicit trusted Blender path or None for discovery • `{"default_expression": "None"}`

### `amt.blender_backend.render`

Render supported model at controlled fresh path with local Blender; start moderate resolution/samples; compare target rendering separately.

`blender_backend.render(source, target, blender=None, resolution=720, samples=24)`

- Required names • source, target
- Result • Render report; writes CPU studio preview.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source model path
- `target` • Fresh image path
- `blender` • Optional Blender executable • `{"default_expression": "None"}`
- `resolution` • Output resolution • `{"default_expression": "720", "bounds": {"min": 128, "max": 2048}, "scalar_type": "integer"}`
- `samples` • Render sample count • `{"default_expression": "24", "bounds": {"min": 1, "max": 256}, "scalar_type": "integer"}`

### `amt.blender_backend.run`

blender backend.run

`blender_backend.run(command, timeout=240)`

- Required names • command
- Result • Implementation helper. Source return evidence: Subscript
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `command` • command (positional_or_keyword, required)
- `timeout` • timeout (positional_or_keyword, optional) • `{"default_expression": "240"}`

## amt.blender_bridge

### `amt.blender_bridge.export`

blender bridge.export

`blender_bridge.export(target, objects, animations)`

- Required names • target, objects, animations
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • target (positional_or_keyword, required)
- `objects` • objects (positional_or_keyword, required)
- `animations` • animations (positional_or_keyword, required)

### `amt.blender_bridge.render`

blender bridge.render

`blender_bridge.render(source, target, resolution=720, samples=24)`

- Required names • source, target
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source object or path as specified by the operation
- `target` • target (positional_or_keyword, required)
- `resolution` • resolution (positional_or_keyword, optional) • `{"default_expression": "720"}`
- `samples` • samples (positional_or_keyword, optional) • `{"default_expression": "24"}`

### `amt.blender_bridge.render_with_fallback`

blender bridge.render with fallback

`blender_bridge.render_with_fallback(scene)`

- Required names • scene
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `scene` • scene (positional_or_keyword, required)

## amt.bridge_data

### `amt.bridge_data.pack_scalar16`

Lossless high-R low-G 16-bit scalar encoding in linear RGBA8 PNG.

`bridge_data.pack_scalar16(source, destination)`

- Required names • source, destination
- Result • Encoding contract; high byte R, low G, linear; writes file, disable lossy conversion/mips.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • 16-bit grayscale PNG path
- `destination` • New RGBA8 output PNG path

### `amt.bridge_data.shader_parameters`

Extract uniform-ready atlas rectangles and decode constants from metadata.

`bridge_data.shader_parameters(spec)`

- Required names • spec
- Result • Uniform-ready subset of available metadata.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `spec` • Export role metadata with optional size_px, rects, timeline and decode constants

## amt.cad

### `amt.cad.build`

Build via manifest recipe model.step. cad.build

`cad.build(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of cad.build. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.catalog

### `amt.catalog.catalog`

Filter by literal prefix to reduce context; catalog is reference, not validation of arbitrary parameter values.

`catalog.catalog(prefix=None)`

- Required names • none declared
- Result • Detached recipe documentation mapping.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `prefix` • Optional literal recipe prefix • `{"default_expression": "None"}`

### `amt.catalog.guide`

Get detached targeted recipe contract; example fixture licenses are placeholders, replace with real provenance; read nested contracts and best practices.

`catalog.guide(kind)`

- Required names • kind
- Result • Detached entry with parameters, nested rules and examples.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `kind` • Registered recipe kind

### `amt.catalog.parameter_issues`

Use for structural key/conditional checks; no complete numeric or nested validation; use recipe build for definitive errors.

`catalog.parameter_issues(kind, params)`

- Required names • kind, params
- Result • List of structural/conditional validation messages.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `kind` • Registered kind
- `params` • Candidate parameter dictionary

## amt.character_assets

### `amt.character_assets.accessor`

Read a validated core accessor with known semantics; don't trust arbitrary unsupported GLB; inspect document and verify shape/type.

`character_assets.accessor(doc, blob, i)`

- Required names • doc, blob, i
- Result • Decoded NumPy accessor array, supported uncompressed layouts.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • Parsed glTF document
- `blob` • Matching binary chunk
- `i` • Accessor index

### `amt.character_assets.accessory`

Build via manifest recipe model.accessory_fit. character assets.accessory

`character_assets.accessory(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of character_assets.accessory. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.character_assets.audit`

Inspect existing supported skinned GLB and required names; no repair/anatomical validation; verify actual poses/import separately.

`character_assets.audit(path, required_joints=(), required_clips=())`

- Required names • path
- Result • Skin, joint and animation technical diagnostics.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • GLB path
- `required_joints` • Required joint names • `{"default_expression": "()"}`
- `required_clips` • Required clip names • `{"default_expression": "()"}`

### `amt.character_assets.intake`

Build via manifest recipe character.audit. character assets.intake

`character_assets.intake(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of character_assets.intake. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.character_assets.morph`

Build via manifest recipe character.morph. character assets.morph

`character_assets.morph(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of character_assets.morph. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.character_assets.similarity`

Use paired non-collinear 3D landmarks in compatible metre frames; optional uniform scale; residual not proof of no intersection.

`character_assets.similarity(source, target, allow_scale=True)`

- Required names • source, target
- Result • Tuple (transform matrix, scale, fit errors).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source corresponding Nx3 points
- `target` • Target Nx3 points in same order
- `allow_scale` • Allow uniform scale fitting • `{"default_expression": "True"}`

## amt.cli

### `amt.cli.main`

cli.main

`cli.main(argv=None)`

- Required names • none declared
- Result • Implementation helper. Source return evidence: Constant, IfExp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `argv` • argv (positional_or_keyword, optional) • `{"default_expression": "None"}`

## amt.common

### `amt.common.AssetError`

Treat as a controlled authoring/validation failure, preserve diagnostic text, and rebuild fresh after fixing cause. Do not mask failures or publish partial outputs.

`common.AssetError()`

- Required names • none declared
- Result • ValueError subclass for AMT validation failures.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.common.Context`

Managed recipe adapter context; normally supplied by build, not constructed by end users. Preserve source root, output directory and built dependencies.

`common.Context(source, output, built)`

- Required names • source, output, built
- Result • Immutable context record for recipe execution.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source Path root
- `output` • Writable output Path
- `built` • Declared built dependency mapping

### `amt.common.Context.dependency`

Access already-built explicitly declared dependency; check actual metadata and expected family; not arbitrary project lookup.

`common.dependency(name)`

- Required names • name
- Result • Existing entry; no copy.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Declared built dependency ID

### `amt.common.Context.input`

Resolve a local input from recipe source root, not cwd; use real source license; no implicit downloading or conversion.

`common.input(path)`

- Required names • path
- Result • Resolved validated local file Path.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Relative file path inside source root

### `amt.common.Recipe`

Registry declaration for an adapter, not general runtime generator API; keep exact contract and tests aligned if extending toolkit.

`common.Recipe(name, summary, params, build, optional=())`

- Required names • name, summary, params, build
- Result • Immutable recipe descriptor, not automatically registered.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Unique registered kind
- `summary` • Short summary
- `params` • Parameter descriptions mapping
- `build` • Callable (Context, params) -> metadata
- `optional` • Optional backend names • `{"default_expression": "()"}`

### `amt.common.fields`

Reject unsupported keys and absent required fields at adapter boundary; nested semantics still need dedicated validation.

`common.fields(obj, allowed, required=())`

- Required names • obj, allowed
- Result • None or AssetError for unknown/missing keys.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `obj` • Candidate dict
- `allowed` • Collection of allowed keys
- `required` • Collection of required keys • `{"default_expression": "()"}`

### `amt.common.ident`

Use portable identifier validation for authored asset/part names; validate case-insensitive uniqueness separately in collection.

`common.ident(x)`

- Required names • x
- Result • Original valid string or AssetError.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • Portable ASCII identifier starting with letter, max 64, not reserved

### `amt.common.integer`

Validate actual integral count within deliberate limits; avoid silently casting floats or booleans to counts.

`common.integer(x, name, lo, hi)`

- Required names • x, name, lo, hi
- Result • Validated integer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • Integer excluding bool
- `name` • Diagnostic label
- `lo` • Inclusive lower integer
- `hi` • Inclusive upper integer

### `amt.common.json_decode`

Parse finite strict JSON input and reject invalid numbers; use existing reader rather than permissive json.loads for external manifest data.

`common.json_decode(raw)`

- Required names • raw
- Result • Decoded JSON value; rejects duplicate keys and overflow.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `raw` • UTF-8 JSON text/bytes, no duplicates or nonfinite numbers

### `amt.common.json_read`

Read local JSON with existing finite-value validation; keep source stable; for manifests use ProjectDocument snapshot when provenance matters.

`common.json_read(path)`

- Required names • path
- Result • Strict decoded JSON value.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Existing UTF-8 JSON file

### `amt.common.json_write`

Serialize finite JSON to a controlled authoring path; do not overwrite verified build metadata; use managed publication when atomic behavior matters.

`common.json_write(path, data)`

- Required names • path, data
- Result • None; writes UTF-8 JSON (can overwrite).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Destination path
- `data` • Finite JSON-serializable data

### `amt.common.number`

Validate finite numeric value and explicit bounds; keep booleans distinct from numbers and units documented.

`common.number(x, name, lo=None, hi=None)`

- Required names • x, name
- Result • Validated float.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • Finite real int/float excluding bool
- `name` • Diagnostic label
- `lo` • Optional inclusive lower bound • `{"default_expression": "None"}`
- `hi` • Optional inclusive upper bound • `{"default_expression": "None"}`

### `amt.common.require`

Use for explicit invariant validation with useful error text in custom authoring; not a substitute for testing the actual output.

`common.require(condition, message)`

- Required names • condition, message
- Result • None or raises AssetError.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `condition` • Truthy condition
- `message` • Failure message

### `amt.common.safe_relative`

Resolve source or tracked path within explicit root; reject escape/symlink problems; keep sources stable against concurrent mutation.

`common.safe_relative(root, path)`

- Required names • root, path
- Result • Resolved existing file within root, rejects escape.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `root` • Trusted root directory
- `path` • Nonempty relative file path

### `amt.common.sha`

Measure actual file SHA-256 for provenance/integrity; not proof of quality, license or complete input cache identity.

`common.sha(path)`

- Required names • path
- Result • Lowercase SHA-256 hex digest.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Readable file path

### `amt.common.vec`

Validate a finite vector with correct dimensionality and optional component limits; choose world/local and metre/degree units first.

`common.vec(x, n, name, lo=None, hi=None)`

- Required names • x, n, name
- Result • List of validated floats.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • List/tuple of finite numbers
- `n` • Required vector length
- `name` • Diagnostic label
- `lo` • Optional per-component minimum • `{"default_expression": "None"}`
- `hi` • Optional per-component maximum • `{"default_expression": "None"}`

## amt.components

### `amt.components.compile_components`

Compile nested data-only component instances with typed input ports and named outputs into a standard validated DAG. The returned aliases are explicit, not runtime objects.

`components.compile_components(source_root, data)`

- Required names • source_root, data
- Result • Tuple (AuthoringProject, exported alias map).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source_root` • Source root
- `data` • Data-only nested component workflow with typed parameters/ports

## amt.composition

### `amt.composition.audit_composition`

Reinspect actual exported hierarchy and material links against metadata; verify build integrity separately; not artistic approval.

`composition.audit_composition(path, meta)`

- Required names • path, meta
- Result • Composition technical audit results.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Composed GLB path
- `meta` • Matching composition metadata with checks

### `amt.composition.compose`

Build via manifest recipe model.compose. composition.compose

`composition.compose(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of composition.compose. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.composition.dependency_issues`

Structural preflight for nested references; no asset files opened.

`composition.dependency_issues(params, declared)`

- Required names • params, declared
- Result • Implementation helper. Source return evidence: List, call list
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `params` • params (positional_or_keyword, required)
- `declared` • declared (positional_or_keyword, required)

### `amt.composition.expand_parts`

Expand authored repeats with deterministic names and limits; inspect duplicates and counts before exporting.

`composition.expand_parts(parts)`

- Required names • parts
- Result • Expanded independent part specs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `parts` • Authored part list including reusable repetitions

### `amt.composition.local_transforms`

Resolve parent-local and attachment transforms; inspect world socket alignment; no runtime constraints.

`composition.local_transforms(parts, anchors, *, query=None, placements=None)`

- Required names • parts, anchors
- Result • Tuple (parents, local matrices, world matrices).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `parts` • Expanded parts
- `anchors` • Per-part local anchor transforms
- `query` • Optional spatial query callback • `{"default_expression": "None"}`
- `placements` • Optional placement information • `{"default_expression": "None"}`

### `amt.composition.point_bounds`

Compute bounding box from actual points; use for coarse spatial checks, not exact collision or mass center.

`composition.point_bounds(points, matrix)`

- Required names • points, matrix
- Result • 2x3 min/max of transformed points.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • Nx3 points
- `matrix` • 4x4 transform matrix

### `amt.composition.pose`

Use explicit pose with local translation and rotation; verify coordinate convention and handedness; no automatic collision solving.

`composition.pose(position=(0, 0, 0), rotation=(0, 0, 0))`

- Required names • none declared
- Result • 4x4 homogeneous transform.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `position` • XYZ translation in metres • `{"default_expression": "(0, 0, 0)"}`
- `rotation` • XYZ Euler rotation degrees • `{"default_expression": "(0, 0, 0)"}`

### `amt.composition.sockets`

Validate named local rigid frames; use explicit rotation and translation, verify attachment alignment after origin shifts.

`composition.sockets(data)`

- Required names • data
- Result • Mapping of socket names to local matrices.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `data` • Socket name to authored pose specification

### `amt.composition.spatial_checks`

Use AABB and socket measurements as conservative geometric checks; not exact collisions; choose meaningful tolerances.

`composition.spatial_checks(specs, bounds, frames, *, world=None, query=None, triangles=None)`

- Required names • specs, bounds, frames
- Result • List of measured spatial check results.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `specs` • Spatial check specifications
- `bounds` • Part bounds
- `frames` • Part socket frames
- `world` • Optional world matrices • `{"default_expression": "None"}`
- `query` • Optional query callback • `{"default_expression": "None"}`
- `triangles` • Optional triangles • `{"default_expression": "None"}`

## amt.composition_geometry

### `amt.composition_geometry.StaticAsset`

Reuse only supported static core GLB; reject skin/animation/morph/camera or unsupported accessors; preserve source material and origin.

`composition_geometry.StaticAsset(path)`

- Required names • path
- Result • Static source asset wrapper with geometry and nodes.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Existing compatible static GLB path

### `amt.composition_geometry.StaticAsset.instantiate`

Instantiate registered static dependency nodes with valid mesh offset and name; do not re-register data per identical instance; verify world bounds.

`composition_geometry.instantiate(w, mesh_offset, name)`

- Required names • w, mesh_offset, name
- Result • Root node indices; adds instance to writer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `w` • Destination Writer
- `mesh_offset` • Registered mesh offset
- `name` • Instance name

### `amt.composition_geometry.StaticAsset.register`

Register imported buffers/materials once for compatible Writer; keep returned offsets tied to that writer; inspect embedded images.

`composition_geometry.register(w)`

- Required names • w
- Result • Offset of registered source meshes; mutates writer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `w` • Destination mutable Writer

### `amt.composition_geometry.SurfaceMesh`

Pair validated mesh with one material-slot label per triangle; choose slot identity before export; split hard edges/UVs at geometry level. Optional local sockets are available on generated loft sections.

`composition_geometry.SurfaceMesh(mesh, slots, sockets=field(default_factory=dict))`

- Required names • mesh, slots
- Result • SurfaceMesh structure retaining face slots and anchors.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • Validated Mesh
- `slots` • Material slot labels per face
- `sockets` • Optional socket mapping • `{"default_expression": "field(default_factory=dict)"}`

### `amt.composition_geometry.primitive`

Build supported reusable geometry from exact definition; choose slot assignments and UV convention; prefer recipe for full validation/publication.

`composition_geometry.primitive(p)`

- Required names • p
- Result • SurfaceMesh with semantic material slots.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Supported primitive/loft spec dict

### `amt.composition_geometry.write_surfaces`

Register validated mesh and complete slot-to-material mapping in Writer, reuse compatible geometry buffers; inspect actual primitives and materials.

`composition_geometry.write_surfaces(writer, name, surface, materials)`

- Required names • writer, name, surface, materials
- Result • Tuple (mesh index, groups); writes grouped primitives to writer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `writer` • Destination Writer
- `name` • Mesh name
- `surface` • SurfaceMesh
- `materials` • Material slot to writer material mapping

## amt.contracts

### `amt.contracts.dependency_contract_issues`

Check known reference positions rather than scanning all strings; explicit dependencies and actual recipe checks still required.

`contracts.dependency_contract_issues(a, kinds)`

- Required names • a, kinds
- Result • List of structural dependency-family mismatch messages.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • Asset dictionary
- `kinds` • Mapping of dependency IDs to kinds

### `amt.contracts.output_family`

Use coarse declared family to route dependencies; never treat it as proof of skin, clip, UV, map role or codec compatibility.

`contracts.output_family(kind)`

- Required names • kind
- Result • Output family identifier or unknown.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `kind` • Recipe kind string

## amt.custom_mesh

### `amt.custom_mesh.custom`

Build via manifest recipe model.mesh. custom mesh.custom

`custom_mesh.custom(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of custom_mesh.custom. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.custom_mesh.mesh_from_arrays`

Convert triangle data with matching UV and optional normals; use split vertices for hard edges; validate winding and imported silhouette.

`custom_mesh.mesh_from_arrays(p, f, uv, n=None)`

- Required names • p, f, uv
- Result • Validated Mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Nx3 positions
- `f` • Mx3 integer triangle indices
- `uv` • Nx2 UV
- `n` • Optional Nx3 normals (otherwise computed) • `{"default_expression": "None"}`

### `amt.custom_mesh.publish`

custom mesh.publish

`custom_mesh.publish(ctx, p, mesh, extra=None)`

- Required names • ctx, p, mesh
- Result • Implementation helper. Source return evidence: keys 'type', 'file', 'units', 'up', 'front', 'origin', 'bounds', 'metrics', 'rest_pose_only'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input
- `mesh` • mesh (positional_or_keyword, required)
- `extra` • extra (positional_or_keyword, optional) • `{"default_expression": "None"}`

### `amt.custom_mesh.terrain`

Build via manifest recipe model.terrain. custom mesh.terrain

`custom_mesh.terrain(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of custom_mesh.terrain. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.data_core

### `amt.data_core.Field`

Immutable finite scalar/component-last grid; explicit origin, spacing, axes and unit.

`data_core.Field(values, origin, spacing, axes, unit='1')`

- Required names • values, origin, spacing, axes
- Result • Immutable finite scalar/component-last sampled grid, float64.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `values` • Finite scalar 2D/3D or component-last grid, <=16M values
- `origin` • First sample center in axis order
- `spacing` • Positive coordinate spacing per axis
- `axes` • Unique nonempty axis labels
- `unit` • Data value unit string • `{"default_expression": "'1'"}`

### `amt.data_core.Field.advect`

Semi-Lagrangian field transport; not conservative; explicit timestep and boundary.

`data_core.advect(velocity, dt, *, boundary='nearest', method='euler')`

- Required names • velocity, dt
- Result • Transported Field, semi-Lagrangian not mass conserving.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `velocity` • Velocity Field aligned to same origin/spacing/axes, component order same as axes
- `dt` • Nonnegative finite timestep seconds
- `boundary` • nearest, grid-wrap or constant zero • `{"default_expression": "'nearest'"}`
- `method` • Euler or midpoint backtrace • `{"default_expression": "'euler'", "choices": ["euler", "midpoint"]}`

### `amt.data_core.Field.gradient`

Finite-difference gradient, component order follows axes.

`data_core.gradient(*, boundary='nearest')`

- Required names • none declared
- Result • Component-last finite difference gradient in source axis order; value unit /m (coordinates assumed metres).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `boundary` • nearest one-sided edges or grid-wrap central differences • `{"default_expression": "'nearest'", "choices": ["nearest", "grid-wrap"]}`

### `amt.data_core.Field.positions`

World-space sample center positions in declared axis order.

`data_core.positions()`

- Required names • none declared
- Result • Array of world sample centers, shape spatial grid plus coordinate dimension.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.data_core.Field.sample`

Sample arbitrary world-space batches with named axis remapping and bounded working memory; source vector components keep source order.

`data_core.sample(points, *, boundary='nearest', points_axes=None, order=1)`

- Required names • points
- Result • Scalar or batch array, component-last if vector field; component order stays in source order.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • Single point or batch ending in coordinate dimension
- `boundary` • nearest, grid-wrap or constant zero • `{"default_expression": "'nearest'", "choices": ["nearest", "grid-wrap", "constant"]}`
- `points_axes` • Optional point axis order permutation • `{"default_expression": "None"}`
- `order` • 0 nearest or 1 linear interpolation • `{"default_expression": "1"}`

### `amt.data_core.Field.smooth`

Gaussian smooth with radius in grid coordinate units, preserving component axes.

`data_core.smooth(radius, *, boundary='nearest')`

- Required names • radius
- Result • New smoothed Field, no component-axis blur.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `radius` • Gaussian standard deviation in coordinate units
- `boundary` • nearest, grid-wrap or constant zero • `{"default_expression": "'nearest'", "choices": ["nearest", "grid-wrap", "constant"]}`

### `amt.data_core.Field.with_values`

Reuse spatial grid with replacement data, including scalar/vector conversions.

`data_core.with_values(values, unit=None)`

- Required names • values
- Result • New Field on same spatial grid, scalar/vector changes allowed.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `values` • Replacement samples with same spatial shape
- `unit` • Optional replacement value unit • `{"default_expression": "None"}`

### `amt.data_core.crossfade_frames`

Crossfade a finite sequence seam with complementary weights; color space and normal normalization are caller responsibility.

`data_core.crossfade_frames(frames, overlap)`

- Required names • frames, overlap
- Result • Shortened float64 sequence; linear blend, caller handles color/normal semantics.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `frames` • Finite array with time on axis 0
- `overlap` • Integer overlap >=2 and less than half frame count

### `amt.data_core.displace_vertices`

Displace mesh vertices in caller-selected directions; does not change topology.

`data_core.displace_vertices(positions, directions, field, *, scale=1.0, points_axes=None, boundary='nearest')`

- Required names • positions, directions, field
- Result • Displaced points; no topology or normal recomputation.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `positions` • Finite point array with last coordinate dimension
- `directions` • Matching displacement directions (not normalized automatically)
- `field` • Scalar Field
- `scale` • Finite scale multiplier • `{"default_expression": "1.0"}`
- `points_axes` • Optional point axis permutation • `{"default_expression": "None"}`
- `boundary` • nearest, grid-wrap or constant zero • `{"default_expression": "'nearest'"}`

### `amt.data_core.export_field`

Export typed little-endian field data plus shape, axes, units and integrity metadata; explicit precision.

`data_core.export_field(directory, field, *, dtype='float64')`

- Required names • directory, field
- Result • Metadata and field.bin/field.json with shape, coordinates, units, hash, conversion error.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Fresh directory
- `field` • Immutable sampled Field
- `dtype` • float64 lossless or explicit float32 conversion • `{"default_expression": "'float64'", "choices": ["float64", "float32"]}`

### `amt.data_core.load_field`

Validate and decode an exchanged field without arbitrary object deserialization.

`data_core.load_field(directory)`

- Required names • directory
- Result • Validated Field, rejects mismatched bytes/hash/shape.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Directory containing field.json and field.bin

### `amt.data_core.surface_mask`

Map shared spatial field to mesh vertex or texture masks.

`data_core.surface_mask(field, positions, *, low=0.0, high=1.0, points_axes=None, boundary='nearest')`

- Required names • field, positions
- Result • Sampled scalar values mapped/clamped to 0..1.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `field` • Scalar Field
- `positions` • World sample positions
- `low` • Finite lower mapping endpoint • `{"default_expression": "0.0"}`
- `high` • Finite upper > lower • `{"default_expression": "1.0"}`
- `points_axes` • Optional point axis permutation • `{"default_expression": "None"}`
- `boundary` • nearest, grid-wrap or constant zero • `{"default_expression": "'nearest'"}`

## amt.delivery

### `amt.delivery.deliver`

Atomic authoring publication from stable inputs; strict rejects REVIEW; optional QA outside ZIP; inspect report and actual asset files.

`delivery.deliver(file, target, ids=None, strict=False, include_dependencies=False, *, quality_report_enabled=False)`

- Required names • file, target
- Result • Published build/audit/package report.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `file` • Manifest path or ProjectDocument
- `target` • Fresh output directory
- `ids` • Optional selected final IDs • `{"default_expression": "None"}`
- `strict` • Strict audit flag • `{"default_expression": "False"}`
- `include_dependencies` • Include dependencies in package • `{"default_expression": "False"}`
- `quality_report_enabled` • Generate quality report flag • `{"default_expression": "False"}`

### `amt.delivery.preflight`

Use fast structural/backend/family checks on selected IDs; no proof of actual recipe compatibility; run real delivery.

`delivery.preflight(file, ids=None)`

- Required names • file
- Result • Ready flag, ordered entries and limitations; no recipe execution.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `file` • Manifest path or ProjectDocument
- `ids` • Optional selected asset IDs • `{"default_expression": "None"}`

## amt.detail_surfaces

### `amt.detail_surfaces.cells`

Periodic jittered cell field with first/second closest distances.

`detail_surfaces.cells(rng, x, y, count)`

- Required names • rng, x, y, count
- Result • Implementation helper. Source return evidence: tuple 3
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `x` • x (positional_or_keyword, required)
- `y` • y (positional_or_keyword, required)
- `count` • count (positional_or_keyword, required)

### `amt.detail_surfaces.detail`

Build via manifest recipe material.detail. detail surfaces.detail

`detail_surfaces.detail(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of detail_surfaces.detail. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.diagnostics

### `amt.diagnostics.coverage`

Audit contracts against the inventory and count indexed operations by module and namespace.

`diagnostics.coverage()`

- Required names • none declared
- Result • Compare every indexed operation contract and recipe against the available inventory.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.diagnostics.inspect`

Review a value, a decoded buffer, a file, an assembly or a published directory. Report issues without editing inputs.

`diagnostics.inspect(value, *, kind='auto', reference=None, loop=False, links=(), joints=(), size=96, detail=False, operation=None)`

- Required names • value
- Result • Review a value, a decoded buffer, a file, an assembly or a published directory. Report issues without editing inputs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `value` • See diagnostics.inspect for value
- `kind` • See diagnostics.inspect for kind • `{"default_expression": "'auto'"}`
- `reference` • Optional reference buffer or WAV path, compared in normalised time • `{"default_expression": "None"}`
- `loop` • Enable channel-wise end-to-start seam test • `{"default_expression": "False"}`
- `links` • Declared ordered pairs of part IDs, upper then lower • `{"default_expression": "()"}`
- `joints` • Solid contact rules by named source and target, with an optional protected volume • `{"default_expression": "()"}`
- `size` • Square viewport width in pixels • `{"default_expression": "96"}`
- `detail` • See diagnostics.inspect for detail • `{"default_expression": "False"}`
- `operation` • See diagnostics.inspect for operation • `{"default_expression": "None"}`

### `amt.diagnostics.validate`

Preflight named arguments across Python, recipes, CLI, DSP and native helpers. Checks depend on declared constraints.

`diagnostics.validate(operation, params)`

- Required names • operation, params
- Result • Check named parameter structure for Python, recipes, cli.NAME or dsp.NAME without executing the operation.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `operation` • operation (positional_or_keyword, required)
- `params` • params (positional_or_keyword, required)

## amt.discovery

### `amt.discovery.connect`

Find a short typed candidate chain. Shared families do not imply argument or shape compatibility.

`discovery.connect(source, target, *, max_steps=3)`

- Required names • source, target
- Result • Find a short typed candidate chain. Shared families do not imply argument or shape compatibility.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source object or path as specified by the operation
- `target` • target (positional_or_keyword, required)
- `max_steps` • max_steps (keyword_only, optional) • `{"default_expression": "3"}`

### `amt.discovery.contract`

Retrieve a Python, recipe, CLI, DSP or native helper contract by its search identifier.

`discovery.contract(name)`

- Required names • name
- Result • Retrieve a Python, recipe, CLI, DSP or native helper contract by its search identifier.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • name (positional_or_keyword, required)

### `amt.discovery.describe_operation`

Describe a documented operation by its fully qualified Python name without importing it.

`discovery.describe_operation(name, *, brief=False)`

- Required names • name
- Result • Targeted signature, parameter and result semantics, source, limitations and optional candidate links.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Documented fully qualified operation name, optional amt prefix
- `brief` • Brief mode omits candidates/nodes • `{"default_expression": "False"}`

### `amt.discovery.search`

Rank catalogue IDs by intent. Intersect kind:, module:, in:, out: and param: filters. A suggestion indicates a spelling fallback.

`discovery.search(query, *, limit=5)`

- Required names • query
- Result • Search all entry points offline. Return ranked IDs, matched terms and unmet terms for each candidate.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `query` • Natural intent or operation name with optional filters
- `limit` • limit (keyword_only, optional) • `{"default_expression": "5"}`

### `amt.discovery.search_operations`

Search documented operation names, signatures, purposes and annotated data types.

`discovery.search_operations(query=None, *, limit=20)`

- Required names • none declared
- Result • Ranked compact operation matches and total count; not full docs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `query` • Optional case-insensitive search terms (all match) • `{"default_expression": "None"}`
- `limit` • Maximum 1..200 results • `{"default_expression": "20", "bounds": {"min": 1, "max": 200}, "scalar_type": "integer"}`

## amt.effect_art

### `amt.effect_art.cinematic`

Build via manifest recipe vfx.coherent. effect art.cinematic

`effect_art.cinematic(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of effect_art.cinematic. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.effect_art.effect`

effect art.effect

`effect_art.effect(kind, n, t, noise, phase, loop=False)`

- Required names • kind, n, t, noise, phase
- Result • Implementation helper. Source return evidence: call rgba
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `kind` • kind (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `t` • t (positional_or_keyword, required)
- `noise` • noise (positional_or_keyword, required)
- `phase` • phase (positional_or_keyword, required)
- `loop` • Enable channel-wise end-to-start seam test • `{"default_expression": "False"}`

### `amt.effect_art.particles`

Build via manifest recipe particle.atlas. effect art.particles

`effect_art.particles(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of effect_art.particles. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.effect_art.rgba`

effect art.rgba

`effect_art.rgba(rgb, alpha)`

- Required names • rgb, alpha
- Result • Implementation helper. Source return evidence: call Image.fromarray
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rgb` • rgb (positional_or_keyword, required)
- `alpha` • alpha (positional_or_keyword, required)

### `amt.effect_art.texture`

effect art.texture

`effect_art.texture(rng, n)`

- Required names • rng, n
- Result • Implementation helper. Source return evidence: name out
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)

## amt.effect_composition

### `amt.effect_composition.audit_effect`

Inspect actual synchronized effect atlases and metadata; not real target blending/HDR or visual quality approval.

`effect_composition.audit_effect(base, meta)`

- Required names • base, meta
- Result • Tuple (technical diagnostics, warning list).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `base` • Asset directory
- `meta` • Matching exported effect metadata

### `amt.effect_composition.compose`

Build via manifest recipe vfx.compose. effect composition.compose

`effect_composition.compose(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of effect_composition.compose. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.effect_composition.config`

effect composition.config

`effect_composition.config(p, n, seed, allow_volume)`

- Required names • p, n, seed, allow_volume
- Result • Implementation helper. Source return evidence: name result
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input
- `n` • n (positional_or_keyword, required)
- `seed` • seed (positional_or_keyword, required)
- `allow_volume` • allow_volume (positional_or_keyword, required)

### `amt.effect_composition.finish`

effect composition.finish

`effect_composition.finish(layers, n, t, variation=(1.0, 0.0), *, periodic=False, surface=False)`

- Required names • layers, n, t
- Result • Implementation helper. Source return evidence: IfExp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `layers` • layers (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `t` • t (positional_or_keyword, required)
- `variation` • variation (positional_or_keyword, optional) • `{"default_expression": "(1.0, 0.0)"}`
- `periodic` • periodic (keyword_only, optional) • `{"default_expression": "False"}`
- `surface` • surface (keyword_only, optional) • `{"default_expression": "False"}`

### `amt.effect_composition.frame_metrics`

Read actual frame/alpha/emission diagnostics; interpret temporal changes descriptively, not as artistic scores; use actual playback.

`effect_composition.frame_metrics(im)`

- Required names • im
- Result • Alpha mean/peak and visible-pixel count.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `im` • PIL RGBA frame

### `amt.effect_composition.particles`

Build via manifest recipe particle.compose. effect composition.particles

`effect_composition.particles(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of effect_composition.particles. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.effect_composition.publish`

effect composition.publish

`effect_composition.publish(ctx, ims, ems, cols, pad, fps, emit, losses, seed, layers, extra, *, mode='one_shot', surfaces=None)`

- Required names • ctx, ims, ems, cols, pad, fps, emit, losses, seed, layers, extra
- Result • Implementation helper. Source return evidence: name metadata
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `ims` • ims (positional_or_keyword, required)
- `ems` • ems (positional_or_keyword, required)
- `cols` • cols (positional_or_keyword, required)
- `pad` • pad (positional_or_keyword, required)
- `fps` • fps (positional_or_keyword, required) • `{"unit_hint": "Hz"}`
- `emit` • emit (positional_or_keyword, required)
- `losses` • losses (positional_or_keyword, required)
- `seed` • seed (positional_or_keyword, required)
- `layers` • layers (positional_or_keyword, required)
- `extra` • extra (positional_or_keyword, required)
- `mode` • mode (keyword_only, optional) • `{"default_expression": "'one_shot'"}`
- `surfaces` • surfaces (keyword_only, optional) • `{"default_expression": "None"}`

## amt.effect_layers

### `amt.effect_layers.PlanarLayer`

Create validated normalized 2D layer with fixed seed; inspect silhouette at target size before adding noise and emission.

`effect_layers.PlanarLayer(p, n, seed)`

- Required names • p, n, seed
- Result • Reusable planar layer with seeded fields.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Layer parameter dict
- `n` • Square resolution
- `seed` • Deterministic seed

### `amt.effect_layers.PlanarLayer.render`

Evaluate layer at normalized time and chosen variation; preserve continuous noise phase, not independent frame seeds; use coherent blend.

`effect_layers.render(t, variation=(1.0, 0.0), *, periodic=False)`

- Required names • t
- Result • Tuple (premultiplied linear RGB, alpha, premultiplied emission).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `t` • Normalized time
- `variation` • Tuple (scale multiplier, angle offset degrees) • `{"default_expression": "(1.0, 0.0)"}`
- `periodic` • Periodic time flag • `{"default_expression": "False"}`

### `amt.effect_layers.VolumeLayer`

Create bounded offline gas layer with validated injection and units; avoid claiming calibrated fluid dynamics; inspect memory/time.

`effect_layers.VolumeLayer(p, seed)`

- Required names • p, seed
- Result • Stateful volume layer with gas grid.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Volume layer controls including 24..80 grid
- `seed` • Deterministic seed

### `amt.effect_layers.VolumeLayer.render`

Render front orthographic state at normalized time and output size; no shared depth or HDR; inspect alpha and borders.

`effect_layers.render(t, n)`

- Required names • t, n
- Result • Tuple (linear premultiplied scatter RGB, alpha, linear emission RGB).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `t` • Normalized envelope time
- `n` • Output square resolution

### `amt.effect_layers.VolumeLayer.step`

Advance existing state sequentially with appropriate positive timestep and normalized injection time; do not evaluate out of sequence.

`effect_layers.step(dt, t, *, force=None, density_source=None, heat_source=None, transport='midpoint')`

- Required names • dt, t
- Result • None; advances density, heat, velocity and detail state.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `dt` • Positive timestep in art units
- `t` • Normalized envelope time
- `force` • Optional force grid or vector Field • `{"default_expression": "None"}`
- `density_source` • Optional density source grid or scalar Field • `{"default_expression": "None"}`
- `heat_source` • Optional heat source grid or scalar Field • `{"default_expression": "None"}`
- `transport` • Transport euler or midpoint • `{"default_expression": "'midpoint'"}`

### `amt.effect_layers.curve`

Validate normalized time keys covering 0..1; avoid abrupt unintended jumps and choose correct layer-specific envelope.

`effect_layers.curve(keys, name)`

- Required names • keys, name
- Result • Validated Kx2 key array.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `keys` • 2..32 ordered normalized time/value pairs spanning 0..1
- `name` • Diagnostic label

### `amt.effect_layers.empty`

effect layers.empty

`effect_layers.empty(n)`

- Required names • n
- Result • Implementation helper. Source return evidence: tuple 3
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `n` • n (positional_or_keyword, required)

### `amt.effect_layers.over`

Combine premultiplied linear layer buffers in declared order; avoid mixing straight alpha or gamma-space values; check emission composition.

`effect_layers.over(back, front)`

- Required names • back, front
- Result • Front-over-back composited passes in linear space.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `back` • Back tuple (premult RGB, alpha, emission)
- `front` • Front tuple with same shapes

### `amt.effect_layers.smooth`

effect layers.smooth

`effect_layers.smooth(x)`

- Required names • x
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • x (positional_or_keyword, required)

### `amt.effect_layers.value`

Sample validated curve at normalized time; use one coherent time domain for all synchronized effect layers.

`effect_layers.value(keys, t)`

- Required names • keys, t
- Result • Interpolated scalar value.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `keys` • Kx2 curve keys
- `t` • Normalized time

## amt.events

### `amt.events.Curve`

Sampled scalar or vector track. Keys are rows of time followed by channels. See docs/PARTICLES.md.

`events.Curve(keys, mode='linear')`

- Required names • keys
- Result • Scalar or multichannel Curve.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `keys` • Rows [seconds, value ...]
- `mode` • Operation mode, see guide • `{"default_expression": "'linear'"}`

### `amt.events.Curve.__call__`

Evaluate at one or more times with clamped ends. See docs/PARTICLES.md.

`events.Curve.__call__(self, time)`

- Required names • time
- Result • Values interpolated at requested seconds.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `time` • Time in seconds • `{"unit_hint": "s"}`

### `amt.events.Curve.combine`

Evaluate both curves at their union of knots and combine values. See docs/PARTICLES.md.

`events.Curve.combine(self, other, op=<ufunc 'add'>)`

- Required names • other
- Result • Scalar or multichannel Curve.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `other` • Second control curve
- `op` • Operator name or callable • `{"default_expression": "<ufunc 'add'>"}`

### `amt.events.Curve.edit`

Transform keys using delay, stretch, reverse, scale, noise, power, resample, smooth, derivative, integral, loop or a callback. See docs/PARTICLES.md.

`events.Curve.edit(self, op, value=None, seed=0)`

- Required names • op
- Result • Scalar or multichannel Curve.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `op` • Operator name or callable
- `value` • Operation parameter or numeric channel values • `{"default_expression": "None", "bounds": {"min": 1, "max": 10000}}`
- `seed` • Integer random seed • `{"default_expression": "0"}`

### `amt.events.Curve.remap`

Clamp and map the input range into new limits, per channel. See docs/PARTICLES.md.

`events.Curve.remap(self, low, high, bounds=None)`

- Required names • low, high
- Result • Scalar or multichannel Curve.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `low` • New lower limit
- `high` • New upper limit
- `bounds` • Optional input limits • `{"default_expression": "None"}`

### `amt.events.Curve.triggers`

Find upward threshold crossings, interpolating continuous keys. See docs/PARTICLES.md.

`events.Curve.triggers(self, level, kind='trigger')`

- Required names • level
- Result • Rising threshold EventStream.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `level` • Upward threshold
- `kind` • Caller-defined event label or operation name • `{"default_expression": "'trigger'"}`

### `amt.events.Event`

JSON-compatible event. Optional world-space XYZ data and caller-defined attributes. See docs/PARTICLES.md.

`events.Event(time, kind='event', position=None, intensity=1.0, **attributes)`

- Required names • time
- Result • Event dictionary with custom attributes.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `time` • Time in seconds • `{"unit_hint": "s"}`
- `kind` • Caller-defined event label or operation name • `{"default_expression": "'event'"}`
- `position` • World XYZ in metres, Nx3 for a set • `{"default_expression": "None"}`
- `intensity` • Nonnegative event strength • `{"default_expression": "1.0"}`
- `attributes` • JSON-compatible custom event values

### `amt.events.EventStream`

Chronologically sorted events with stable order for equal timestamps. See docs/PARTICLES.md.

`events.EventStream(rows=())`

- Required names • none declared
- Result • Time-sorted EventStream of dictionaries.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rows` • Iterable of event dictionaries • `{"default_expression": "()"}`

### `amt.events.EventStream.cluster`

Group by anchored time window and optional spatial radius. Preserve summed intensity. See docs/PARTICLES.md.

`events.EventStream.cluster(self, window=0.025, radius=None, by=('kind',), limit=None)`

- Required names • none declared
- Result • Time-sorted EventStream of dictionaries.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `window` • Window length in seconds • `{"default_expression": "0.025", "bounds": {"min": 0}, "scalar_type": "number"}`
- `radius` • Radius in metres • `{"default_expression": "None", "bounds": {"min": 1e-12}}`
- `by` • Tuple of attributes that must match • `{"default_expression": "('kind',)"}`
- `limit` • Optional number of strongest groups • `{"default_expression": "None", "bounds": {"min": 1, "max": 10000000}}`

### `amt.events.EventStream.curve`

Bin events to a scalar Track. density reports occurrences per second. See docs/PARTICLES.md.

`events.EventStream.curve(self, duration, window=0.02, attribute='intensity', aggregation='sum')`

- Required names • duration
- Result • Scalar binned step Curve.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `duration` • Positive length in seconds • `{"bounds": {"min": 1e-06}, "scalar_type": "number", "unit_hint": "s"}`
- `window` • Window length in seconds • `{"default_expression": "0.02", "bounds": {"min": 1e-07}, "scalar_type": "number"}`
- `attribute` • Scalar attribute name or deposition values • `{"default_expression": "'intensity'"}`
- `aggregation` • Reduction operation, see guide • `{"default_expression": "'sum'", "choices": ["sum", "max", "mean", "density", "count", "accumulate"]}`

### `amt.events.EventStream.filter`

Select by kind, predicate or half-open interval. See docs/PARTICLES.md.

`events.EventStream.filter(self, kind=None, where=None, start=0, end=inf)`

- Required names • none declared
- Result • Time-sorted EventStream of dictionaries.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `kind` • Caller-defined event label or operation name • `{"default_expression": "None"}`
- `where` • Predicate taking one event • `{"default_expression": "None"}`
- `start` • Inclusive start in seconds • `{"default_expression": "0"}`
- `end` • Exclusive end in seconds • `{"default_expression": "inf"}`

### `amt.events.Timeline`

Independent visual and audio clocks with half-open intervals. See docs/PARTICLES.md.

`events.Timeline(duration: float, fps: float = 60, audio_rate: int = 48000) -> None`

- Required names • duration
- Result • Timeline with independent frame and sample clocks.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `duration` • Positive length in seconds • `{"unit_hint": "s"}`
- `fps` • Video sampling frequency in Hz • `{"default_expression": "60", "unit_hint": "Hz"}`
- `audio_rate` • Integer PCM sample rate in Hz • `{"default_expression": "48000"}`

### `amt.events.Timeline.frame`

Frame containing the instant. End time is exclusive. See docs/PARTICLES.md.

`events.Timeline.frame(self, time)`

- Required names • time
- Result • Integer index or array of frame times for times().
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `time` • Time in seconds • `{"unit_hint": "s"}`

### `amt.events.Timeline.sample`

Nearest sample, without quantizing to a video frame. See docs/PARTICLES.md.

`events.Timeline.sample(self, time)`

- Required names • time
- Result • Integer index or array of frame times for times().
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `time` • Time in seconds • `{"unit_hint": "s"}`

### `amt.events.Timeline.times`

Video frame start times in seconds. See docs/PARTICLES.md.

`events.Timeline.times(self)`

- Required names • none declared
- Result • Integer index or array of frame times for times().
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object

## amt.fluid_authoring

### `amt.fluid_authoring.audit_fluid`

fluid authoring.audit fluid

`fluid_authoring.audit_fluid(base, meta, output)`

- Required names • base, meta, output
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `base` • base (positional_or_keyword, required)
- `meta` • meta (positional_or_keyword, required)
- `output` • output (positional_or_keyword, required)

### `amt.fluid_authoring.compose`

Recipe adapter for offline maps/cache and integration; prefer fluid.compose for validation and publication; engine remains responsible for actual shader.

`fluid_authoring.compose(ctx, p)`

- Required names • ctx, p
- Result • Fluid atlas/mesh metadata; writes synchronized files.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `p` • fluid.compose params for path or pool, appearance and output

### `amt.fluid_authoring.depth_atlas`

Encode linear uint16 pool depth/ripple with explicit scale semantics; preserve frame rectangles, decode actual exported values to validate volume.

`fluid_authoring.depth_atlas(out, heights, cols, pad, scale)`

- Required names • out, heights, cols, pad, scale
- Result • None; writes encoded depth PNG atlas.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `out` • Output file path
- `heights` • Sequence of scalar depth grids
- `cols` • Atlas columns
- `pad` • Padding pixels
- `scale` • Physical depth scale metres

### `amt.fluid_authoring.inspect_fluid`

Reopen actual fluid asset data and ledger; not file hash verification or visual refraction; audit build separately.

`fluid_authoring.inspect_fluid(directory)`

- Required names • directory
- Result • Technical diagnostics, warnings, artistic approval not assessed.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Published fluid asset directory

### `amt.fluid_authoring.pool_mesh`

Generate the static pool proxy for integration; do not claim final deforming water surface from proxy alone; use decoded height on adequate tessellation.

`fluid_authoring.pool_mesh(extent)`

- Required names • extent
- Result • Plane mesh with UVs for pool maps.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `extent` • Two positive pool extents in metres

### `amt.fluid_authoring.save_atlas`

fluid authoring.save atlas

`fluid_authoring.save_atlas(out, images, cols, pad, mode)`

- Required names • out, images, cols, pad, mode
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `out` • out (positional_or_keyword, required)
- `images` • images (positional_or_keyword, required)
- `cols` • cols (positional_or_keyword, required)
- `pad` • pad (positional_or_keyword, required)
- `mode` • mode (positional_or_keyword, required)

## amt.fluid_motion

### `amt.fluid_motion.droplets`

Generate deterministic advisory samples from explicit source/sink or XYZ; not actual coupled droplet motion or volume; test target emitter.

`fluid_motion.droplets(p, physical, seed, origin, *, period=None)`

- Required names • p, physical, seed, origin
- Result • Deterministic droplet trajectory metadata.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Droplet configuration
- `physical` • Validated physical properties
- `seed` • Seed
- `origin` • World source XYZ
- `period` • Optional loop period seconds • `{"default_expression": "None"}`

### `amt.fluid_motion.path_mesh`

Create prescribed surface or ballistic jet with authored cross section; no terrain collisions or physical breakup; check frames/geometry.

`fluid_motion.path_mesh(mode, p, physical)`

- Required names • mode, p, physical
- Result • Tuple (mesh, curve, physical path metadata).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mode` • Path mode channel/cascade
- `p` • Path parameters
- `physical` • Validated physical properties

### `amt.fluid_motion.pool_config`

Validate finite pool boundary, capacity, grid and source/drain support; check units and geometry before simulate_pool.

`fluid_motion.pool_config(p, n)`

- Required names • p, n
- Result • Tuple (validated config, free mask, source weights, drain weights, bed, cell area).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Pool parameter dictionary
- `n` • Grid edge resolution

### `amt.fluid_motion.properties`

Validate artist-controlled fluid properties independently of runtime engine.

`fluid_motion.properties(p)`

- Required names • p
- Result • Validated physical properties and defaults.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Physical fluid controls with optional density, viscosity, speed, cohesion, turbulence

### `amt.fluid_motion.simulate_pool`

Conservative offline height diffusion with static obstacles, bed elevations and optional local overflow redistribution.

`fluid_motion.simulate_pool(p, physical, n, frames, duration)`

- Required names • p, physical, n, frames, duration
- Result • Tuple (validated config, list of depth grids, list of velocity grids, mass ledger, simulation metadata). Conservative diffusion, not inertial CFD.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Pool spec with optional obstacles, bed and spill policy
- `physical` • Validated physical properties
- `n` • Grid edge • `{"bounds": {"min": 2, "max": 256}, "scalar_type": "integer"}`
- `frames` • Number of cache frames • `{"bounds": {"min": 2, "max": 64}, "scalar_type": "integer"}`
- `duration` • Duration seconds • `{"bounds": {"min": 0.01, "max": 60}, "scalar_type": "number", "unit_hint": "s"}`

## amt.fluid_review

### `amt.fluid_review.normalized`

fluid review.normalized

`fluid_review.normalized(x)`

- Required names • x
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • x (positional_or_keyword, required)

### `amt.fluid_review.raster`

fluid review.raster

`fluid_review.raster(path, mode, w=420, h=320)`

- Required names • path, mode
- Result • Implementation helper. Source return evidence: tuple 7
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • path (positional_or_keyword, required)
- `mode` • mode (positional_or_keyword, required)
- `w` • w (positional_or_keyword, optional) • `{"default_expression": "420"}`
- `h` • h (positional_or_keyword, optional) • `{"default_expression": "320"}`

### `amt.fluid_review.render_preview`

Produce diagnostic mesh/atlas playback; no actual refraction or engine lighting/collision. Review target shader separately.

`fluid_review.render_preview(base, meta, out)`

- Required names • base, meta, out
- Result • Diagnostic preview report; writes animated image.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `base` • Fluid asset directory
- `meta` • Matching fluid metadata
- `out` • New preview file path

## amt.fluid_surface

### `amt.fluid_surface.appearance`

Validate independent visual style; keep sRGB colors and linear data distinct; no built-in runtime shader.

`fluid_surface.appearance(p)`

- Required names • p
- Result • Validated appearance controls.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Fluid appearance dictionary (colors, displacement, foam etc.)

### `amt.fluid_surface.surface_frame`

Create synchronized color/normal/mask artwork at shared phase; use consistent seed and material maps; verify linear data vs sRGB and atlas frame alignment.

`fluid_surface.surface_frame(n, phase, style, seed, *, pool=False, wet=None, depth=None, source=None, depth_spacing=None)`

- Required names • n, phase, style, seed
- Result • Dict of synchronized color, normal, mask, emission and ripple data.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `n` • Square map size
- `phase` • Normalized phase
- `style` • Validated appearance controls
- `seed` • Seed
- `pool` • Pool mode flag • `{"default_expression": "False"}`
- `wet` • Optional wet mask • `{"default_expression": "None"}`
- `depth` • Optional depth array • `{"default_expression": "None"}`
- `source` • Optional source mask • `{"default_expression": "None"}`
- `depth_spacing` • Optional depth spacing • `{"default_expression": "None"}`

### `amt.fluid_surface.u8`

fluid surface.u8

`fluid_surface.u8(a)`

- Required names • a
- Result • Implementation helper. Source return evidence: call np.uint8
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)

## amt.foley

### `amt.foley.Body`

foley.Body

`foley.Body(material: str, form: str = 'solid', size: float = 1.0, thickness: float = 0.02, support: str = 'free', wear: float = 0.0, roughness: float = 0.45, fill: float = 0.0, hollow: bool = False, damping: float = 1.0, modes: tuple = ()) -> None`

- Required names • material
- Result • Implementation helper. Source return evidence: constructor
- Check • diagnostics.validate + inspect
- Delivery • runtime.export Sound then gd.audio_stream
- `material` • material (positional_or_keyword, required)
- `form` • form (positional_or_keyword, optional)
- `size` • Square viewport width in pixels
- `thickness` • thickness (positional_or_keyword, optional)
- `support` • Existing fracture.Support graph
- `wear` • wear (positional_or_keyword, optional)
- `roughness` • roughness (positional_or_keyword, optional)
- `fill` • fill (positional_or_keyword, optional)
- `hollow` • hollow (positional_or_keyword, optional)
- `damping` • damping (positional_or_keyword, optional)
- `modes` • modes (positional_or_keyword, optional)

### `amt.foley.Sound`

foley.Sound

`foley.Sound(layers: dict, spec: dict = <factory>) -> None`

- Required names • layers
- Result • Implementation helper. Source return evidence: constructor
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `layers` • layers (positional_or_keyword, required)
- `spec` • spec (positional_or_keyword, optional)

### `amt.foley.Sound.add`

foley.Sound.add

`foley.Sound.add(self, name, buffer)`

- Required names • name, buffer
- Result • Implementation helper. Source return evidence: name self
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • name (positional_or_keyword, required)
- `buffer` • buffer (positional_or_keyword, required)

### `amt.foley.Sound.decay`

foley.Sound.decay

`foley.Sound.decay(self, name, seconds)`

- Required names • name, seconds
- Result • Implementation helper. Source return evidence: name self
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • name (positional_or_keyword, required)
- `seconds` • number(seconds, 'seconds', 0.001, 60) • `{"bounds": {"min": 0.001, "max": 60}, "unit_hint": "s"}`

### `amt.foley.Sound.gain`

foley.Sound.gain

`foley.Sound.gain(self, name, db)`

- Required names • name, db
- Result • Implementation helper. Source return evidence: name self
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • name (positional_or_keyword, required)
- `db` • number(db, 'db', -100, 30) • `{"bounds": {"max": 30}}`

### `amt.foley.Sound.mix`

foley.Sound.mix

`foley.Sound.mix(self)`

- Required names • none declared
- Result • Implementation helper. Source return evidence: call as_audio
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.foley.Sound.remove`

foley.Sound.remove

`foley.Sound.remove(self, name)`

- Required names • name
- Result • Implementation helper. Source return evidence: name self
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • name (positional_or_keyword, required)

### `amt.foley.body`

Material name + optional Body fields, or an existing Body / dictionary. See amt.foley and docs/FOLEY.md.

`foley.body(material, **properties)`

- Required names • material
- Result • Immutable acoustic Body profile.
- Check • diagnostics.validate + inspect
- Delivery • runtime.export Sound then gd.audio_stream
- `material` • Material name, Body or dictionary
- `properties` • Optional Body fields including form, size and damping

### `amt.foley.body_from_model`

Infer dimensions from Mesh.positions or metadata with dimensions in metres. See amt.foley and docs/FOLEY.md.

`foley.body_from_model(model, material=None, **overrides)`

- Required names • model
- Result • Body inferred from extents with explicit material.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `model` • Mesh or dimensions metadata in metres
- `material` • Material name, Body or dictionary • `{"default_expression": "None"}`
- `overrides` • Explicit Body field overrides

### `amt.foley.contact`

Render two objects into editable layers. Angle in degrees from the normal. See amt.foley and docs/FOLEY.md.

`foley.contact(a, b, action='impact', force=0.75, angle=0, duration=1.2, seed=0, secondary=True, position=None, friction=None, contact_ms=None, resonance=1.0, brightness=1.0)`

- Required names • a, b
- Result • Sound with aligned editable mono layers and spec.
- Check • diagnostics.validate + inspect
- Delivery • runtime.export Sound then gd.audio_stream
- `a` • Source body or material
- `b` • Target body or material
- `action` • Contact action from ACTIONS • `{"default_expression": "'impact'"}`
- `force` • Relative strength .001..1 • `{"default_expression": "0.75", "bounds": {"min": 0.001, "max": 1}, "scalar_type": "number"}`
- `angle` • Degrees from normal 0..90 • `{"default_expression": "0", "bounds": {"min": 0, "max": 90}, "scalar_type": "number"}`
- `duration` • Seconds, contact .08..12, sequence .01..120 • `{"default_expression": "1.2", "bounds": {"min": 0.08, "max": 12}, "unit_hint": "s"}`
- `seed` • Integer random seed • `{"default_expression": "0", "bounds": {"min": 0}}`
- `secondary` • Enable drop bounces and wear rattle • `{"default_expression": "True"}`
- `position` • Normalized contact location .01.. .99 • `{"default_expression": "None", "bounds": {"min": 0.01, "max": 0.99}}`
- `friction` • Surface roughness override 0..1 • `{"default_expression": "None", "bounds": {"min": 0, "max": 1}}`
- `contact_ms` • Attack time .1..80 ms • `{"default_expression": "None", "bounds": {"min": 0.1, "max": 80}}`
- `resonance` • Resonator gain 0..4 • `{"default_expression": "1.0", "bounds": {"min": 0, "max": 4}, "scalar_type": "number"}`
- `brightness` • Noise bandwidth scale .1..3 • `{"default_expression": "1.0", "bounds": {"min": 0.1, "max": 3}, "scalar_type": "number"}`

### `amt.foley.detail`

Transform any mono buffer. Use result - input for a separate residual layer. See amt.foley and docs/FOLEY.md.

`foley.detail(buffer, kind, amount=0.1, seed=0)`

- Required names • buffer, kind
- Result • Transformed mono array of same length.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `buffer` • Mono signal at 48 kHz
- `kind` • Transform name from DETAILS
- `amount` • Effect amount 0..1 • `{"default_expression": "0.1", "bounds": {"min": 0, "max": 1}, "scalar_type": "number"}`
- `seed` • Integer random seed • `{"default_expression": "0"}`

### `amt.foley.from_field`

Map scalar field values at contact coordinates to force. See amt.foley and docs/FOLEY.md.

`foley.from_field(a, b, field, points, axes, seed=0, **options)`

- Required names • a, b, field, points, axes
- Result • List of Sounds ordered by sample position.
- Check • diagnostics.validate + inspect
- Delivery • runtime.export Sound then gd.audio_stream
- `a` • Source body or material
- `b` • Target body or material
- `field` • Scalar Field normalized to 0..1
- `points` • Batch of world positions
- `axes` • Axis order of input points
- `seed` • Integer random seed • `{"default_expression": "0"}`
- `options` • Extra contact keyword arguments

### `amt.foley.sequence`

Align (time_s, Sound or mono array) pairs to animation markers, retaining layers. See amt.foley and docs/FOLEY.md.

`foley.sequence(events, duration)`

- Required names • events, duration
- Result • Sound with aligned event layers.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `events` • Pairs of seconds and mono signals or Sounds
- `duration` • Seconds, contact .08..12, sequence .01..120 • `{"bounds": {"min": 0.01, "max": 120}, "unit_hint": "s"}`

### `amt.foley.vary`

Rerender the original contact specification with linked variations. See amt.foley and docs/FOLEY.md.

`foley.vary(sound, count=4, force=None, consistency=0.85, seed=0)`

- Required names • sound
- Result • List of Sounds rerendered from the spec.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `sound` • Sound with original contact specification
- `count` • Number of variants 1..128 • `{"default_expression": "4"}`
- `force` • Optional pair of force limits .001..1 • `{"default_expression": "None"}`
- `consistency` • 0..1, higher narrows position and default force range • `{"default_expression": "0.85", "bounds": {"min": 0, "max": 1}, "scalar_type": "number"}`
- `seed` • Integer random seed • `{"default_expression": "0"}`

## amt.foley_cli

### `amt.foley_cli.register`

foley cli.register

`foley_cli.register(sub)`

- Required names • sub
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `sub` • sub (positional_or_keyword, required)

### `amt.foley_cli.run`

foley cli.run

`foley_cli.run(args)`

- Required names • args
- Result • Implementation helper. Source return evidence: call foley.batch, DictComp, keys 'module', 'tools', 'actions', 'materials', name info
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `args` • args (positional_or_keyword, required)

## amt.foley_export

### `amt.foley_export.batch`

Cartesian product to a fresh folder. Relative dynamics preserved by default. See amt.foley and docs/FOLEY.md.

`foley_export.batch(source, targets, actions, forces, out, variants=1, seed=0, normalize='group', peak_db=-2, reference=None, **options)`

- Required names • source, targets, actions, forces, out
- Result • Compact counts, warnings and manifest path.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source material, Body or dictionary
- `targets` • Target body list
- `actions` • Action list
- `forces` • Relative force list
- `out` • New directory
- `variants` • 1..128 per combination • `{"default_expression": "1", "bounds": {"min": 1, "max": 128}, "scalar_type": "integer"}`
- `seed` • Integer random seed • `{"default_expression": "0", "bounds": {"min": 0}, "scalar_type": "integer"}`
- `normalize` • group, individual, preserve or reference • `{"default_expression": "'group'"}`
- `peak_db` • Estimated ceiling -60..-.1 dBTP except preserve • `{"default_expression": "-2"}`
- `reference` • Linear reference peak for reference mode • `{"default_expression": "None"}`
- `options` • Extra contact keyword arguments

### `amt.foley_export.export`

Write one new mono PCM16 file. Reference mode uses a common reference peak. See amt.foley and docs/FOLEY.md.

`foley_export.export(sound, path, peak_db=-2, normalize='individual', reference=None)`

- Required names • sound, path
- Result • Written file, gain and peak estimate.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `sound` • Sound or 48 kHz samples
- `path` • New WAV path
- `peak_db` • Estimated ceiling -60..-.1 dBTP except preserve • `{"default_expression": "-2"}`
- `normalize` • group, individual, preserve or reference • `{"default_expression": "'individual'"}`
- `reference` • Linear reference peak for reference mode • `{"default_expression": "None"}`

## amt.foley_reference

### `amt.foley_reference.analyze`

WAV, Sound or 48 kHz array to JSON-compatible spectrum and envelope. See amt.foley and docs/FOLEY.md.

`foley_reference.analyze(source)`

- Required names • source
- Result • JSON-compatible spectral and timing profile.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • WAV path, signal or Sound

### `amt.foley_reference.match`

Bounded spectral and envelope transfer. Returns a mono render. See amt.foley and docs/FOLEY.md.

`foley_reference.match(sound, reference, strength=0.75, parts=('spectrum', 'envelope'))`

- Required names • sound, reference
- Result • Mono array with bounded EQ or gain transfer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `sound` • Sound or 48 kHz samples
- `reference` • Reference profile, Sound, signal or WAV
- `strength` • Transfer amount 0..1 • `{"default_expression": "0.75", "bounds": {"min": 0, "max": 1}, "scalar_type": "number"}`
- `parts` • Subset of spectrum, envelope, decay • `{"default_expression": "('spectrum', 'envelope')"}`

### `amt.foley_reference.search`

Return top candidates with render and parameters. Trial zero is baseline. See amt.foley and docs/FOLEY.md.

`foley_reference.search(sound, reference, vary=None, trials=32, keep=3, seed=0, score=None)`

- Required names • sound, reference
- Result • List of score, params, sound dictionaries.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `sound` • Sound with original contact specification
- `reference` • Reference profile, Sound, signal or WAV
- `vary` • Parameter names or mapping to numeric bounds • `{"default_expression": "None"}`
- `trials` • 1..512 candidates including original • `{"default_expression": "32", "bounds": {"min": 1, "max": 512}, "scalar_type": "integer"}`
- `keep` • Return top 1..16 up to trials • `{"default_expression": "3", "bounds": {"min": 1}, "scalar_type": "integer"}`
- `seed` • Integer random seed • `{"default_expression": "0"}`
- `score` • Optional callback on two profiles, higher wins • `{"default_expression": "None"}`

## amt.forces

### `amt.forces.bake`

Sample an inclusive XYZ box to a ZYX Field with XYZ components for texture upload.

`forces.bake(spec, low, high, shape)`

- Required names • spec, low, high, shape
- Result • vector_field • Inclusive box. Shape XYZ, output ZYX×3, components XYZ.
- Check • field
- Delivery • gd.vector_texture
- `spec` • Portable expression from forces.field
- `low` • XYZ lower bound in metres
- `high` • XYZ upper bound in metres
- `shape` • XYZ counts, each 2..1024
- Limits • Inclusive box. Shape XYZ, output ZYX×3, components XYZ.

### `amt.forces.cache`

Bake fixed population particles with compact offsets and XYZ positions, omitting unused channels.

`forces.cache(spec, positions, velocities, duration, *, fps=30, substeps=1)`

- Required names • spec, positions, velocities, duration
- Result • particle_cache • Fixed population. Samples at frame starts, terminal time excluded.
- Check • cache
- Delivery • gd.particle_player
- `spec` • Portable expression from forces.field
- `positions` • N×3 initial positions in metres
- `velocities` • Initial XYZ velocity or N×3 in m/s
- `duration` • Seconds • `{"unit_hint": "s"}`
- `fps` • Samples per second • `{"default_expression": "30", "unit_hint": "Hz"}`
- `substeps` • Integration steps per frame • `{"default_expression": "1", "bounds": {"min": 1, "max": 256}, "scalar_type": "integer"}`
- Limits • Fixed population. Samples at frame starts, terminal time excluded.

### `amt.forces.evaluate`

Sample a portable expression at N×3 points. Return N×3 accelerations.

`forces.evaluate(spec, points)`

- Required names • spec, points
- Result • accelerations • Finite N×3 XYZ, same frame as the force.
- Check • array
- Delivery • gd.acceleration
- `spec` • Portable expression from forces.field
- `points` • N×3 XYZ in metres
- Limits • Finite N×3 XYZ, same frame as the force.

### `amt.forces.field`

Compose uniform, radial and vortex acceleration terms. Negative radial strength attracts.

`forces.field(*terms)`

- Required names • terms
- Result • force_expression • Sum of 1..64 local terms. Radial falloff uses distance, vortex uses distance to axis.
- Check • bundle
- Delivery • gd.acceleration
- `terms` • One or more force dictionaries as positional arguments
- Limits • Sum of 1..64 local terms. Radial falloff uses distance, vortex uses distance to axis.

### `amt.forces.shader`

Emit a pure amt_force(p) function for Godot, GLSL or WGSL shaders.

`forces.shader(spec, language='godot')`

- Required names • spec
- Result • shader_source • Insert function once in Godot, GLSL or WGSL source.
- Check • shader
- Delivery • godot.publish shader
- `spec` • Portable expression from forces.field
- `language` • godot, glsl or wgsl • `{"default_expression": "'godot'", "choices": ["godot", "glsl", "wgsl"]}`
- Limits • Insert function once in Godot, GLSL or WGSL source.

## amt.fracture

### `amt.fracture.Piece`

Closed geometry with per-face material labels and provenance for every cut. See docs/DESTRUCTION.md.

`fracture.Piece(mesh: amt.geometry.Mesh, slots: numpy.ndarray, cuts: numpy.ndarray) -> None`

- Required names • mesh, slots, cuts
- Result • Piece with material slots and cut IDs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT triangle Mesh
- `slots` • Per-face material names
- `cuts` • Per-face cut indices, exterior -1

### `amt.fracture.Piece.measure`

Return signed-volume-based volume, mass and centroid for an oriented closed part. See docs/DESTRUCTION.md.

`fracture.Piece.measure(self, density=1)`

- Required names • none declared
- Result • Volume, mass and centroid.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `density` • Mass per cubic metre • `{"default_expression": "1"}`

### `amt.fracture.Piece.region`

Select all inner faces or one numbered cut for emission and material authoring. See docs/DESTRUCTION.md.

`fracture.Piece.region(self, cut=None)`

- Required names • none declared
- Result • Selection of exposed faces.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `cut` • Optional interface identifier • `{"default_expression": "None"}`

### `amt.fracture.Piece.spec`

Produce model.compose geometry including original and newly exposed slots. See docs/DESTRUCTION.md.

`fracture.Piece.spec(self)`

- Required names • none declared
- Result • Model composition input.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object

### `amt.fracture.Support`

Weighted connectivity for arbitrary authored parts. No implicit dynamics. See docs/DESTRUCTION.md.

`fracture.Support(centers, links, anchors)`

- Required names • centers, links, anchors
- Result • Connectivity and damage state.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `centers` • Mapping of identifiers to XYZ
- `links` • Triples of endpoints and capacity
- `anchors` • Fixed node identifiers

### `amt.fracture.Support.groups`

Return connected components and their current anchor status, including isolated nodes. See docs/DESTRUCTION.md.

`fracture.Support.groups(self)`

- Required names • none declared
- Result • Components and support flags.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object

### `amt.fracture.Support.load`

Apply scalar, per-bond or callback loads. Emit only new breaks and losses of support. See docs/DESTRUCTION.md.

`fracture.Support.load(self, values, time=0)`

- Required names • values
- Result • New breaks and detachments.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `values` • Scalar, per-link loads or midpoint callback
- `time` • Seconds from origin • `{"default_expression": "0", "bounds": {"min": 0}, "scalar_type": "number"}`

### `amt.fracture.accumulate`

Accumulate normalized damage. Return new state and a mask of first threshold crossings. See docs/DESTRUCTION.md.

`fracture.accumulate(previous, load, resistance=1, protect=0)`

- Required names • previous, load
- Result • Damage and first crossing mask.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `previous` • Prior scalar Field or damage array
- `load` • Nonnegative load values
- `resistance` • Positive resistance, spatial sampler for volume edits • `{"default_expression": "1"}`
- `protect` • Protection from 0 to 1 • `{"default_expression": "0"}`

### `amt.fracture.balance`

Check volume and mass balance of closed pieces, allowing explicit removed m³ and kg.

`fracture.balance(source, parts, density=1, *, densities=None, removed=(0, 0), tolerance=1e-05)`

- Required names • source, parts
- Result • Check volume and mass balance of closed pieces, allowing explicit removed m³ and kg.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source object or path as specified by the operation
- `parts` • Rest-space pieces or named meshes in one common frame
- `density` • Source density in kg per cubic metre • `{"default_expression": "1"}`
- `densities` • Optional per-piece density values in kg per cubic metre • `{"default_expression": "None"}`
- `removed` • Removed volume and mass in cubic metres and kg • `{"default_expression": "(0, 0)"}`
- `tolerance` • Allowed relative balance error or joint tolerance in metres • `{"default_expression": "1e-05", "bounds": {"min": 0}, "scalar_type": "number"}`

### `amt.fracture.bonds`

Infer shared cut interfaces from one partition. Capacity equals shared area times strength. See docs/DESTRUCTION.md.

`fracture.bonds(parts, strength=1)`

- Required names • parts
- Result • Weighted contact edges.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `parts` • Partition mapping
- `strength` • Capacity per square metre • `{"default_expression": "1", "bounds": {"min": 1e-10}}`

### `amt.fracture.combine`

Sum weighted XYZ vectors from grids, point callbacks or arrays in a shared frame.

`fracture.combine(points, fields, weights=None)`

- Required names • points, fields
- Result • Sum weighted XYZ vectors from grids, point callbacks or arrays in a shared frame.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • Finite Nx3 positions in grid frame
- `fields` • Sequence of XYZ grids, vector arrays or point callbacks
- `weights` • One multiplier for each field • `{"default_expression": "None"}`

### `amt.fracture.deform`

Apply scalar normal displacement or XYZ vectors with optional protected vertices. See docs/DESTRUCTION.md.

`fracture.deform(mesh, weights, displacement, protect=None)`

- Required names • mesh, weights, displacement
- Result • Edited mesh and displacement lengths.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT triangle Mesh
- `weights` • Vertex weights, selection or scalar Field
- `displacement` • Normal distance or XYZ vector data
- `protect` • Protection from 0 to 1 • `{"default_expression": "None"}`

### `amt.fracture.influence`

Evaluate a radial point or swept polyline weight at arbitrary world samples. See docs/DESTRUCTION.md.

`fracture.influence(points, path, radius, falloff=None)`

- Required names • points, path, radius
- Result • Scalar spatial weights.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • XYZ sample positions
- `path` • XYZ point or polyline for brush, or file path for persistence
- `radius` • Radius in metres • `{"bounds": {"min": 1e-10}}`
- `falloff` • Optional callback of normalized distance • `{"default_expression": "None"}`

### `amt.fracture.partition`

Voronoi partition of a convex solid by supplied XYZ sites. Empty cells omitted. See docs/DESTRUCTION.md.

`fracture.partition(source, seeds, inside='inside', tile=0.2)`

- Required names • source, seeds
- Result • Site to Piece mapping.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Closed mesh or Piece
- `seeds` • Distinct XYZ sites
- `inside` • New material slot name • `{"default_expression": "'inside'"}`
- `tile` • UV repeat length in metres • `{"default_expression": "0.2", "bounds": {"min": 1e-07}, "scalar_type": "number"}`

### `amt.fracture.piece`

Validate watertight oriented input after welding UV seams and preserve exterior slots. See docs/DESTRUCTION.md.

`fracture.piece(mesh, slots=None)`

- Required names • mesh
- Result • Piece with material slots and cut IDs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT triangle Mesh
- `slots` • Per-face material names • `{"default_expression": "None"}`

### `amt.fracture.propagate`

Apply one exposure to Support then redistribute forces after breaks, charging only increases in demand.

`fracture.propagate(support, loads, *, exposure=1, time=0)`

- Required names • support, loads
- Result • Apply one exposure to Support then redistribute forces after breaks, charging only increases in demand.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `support` • Existing fracture.Support graph
- `loads` • Node IDs mapped to XYZ loads in capacity units
- `exposure` • Nonnegative dimensionless dose • `{"default_expression": "1", "bounds": {"min": 0}, "scalar_type": "number"}`
- `time` • Event timestamp in seconds • `{"default_expression": "0"}`

### `amt.fracture.split`

Split a closed part by a plane. Return positive part, negative part and a fracture stream. See docs/DESTRUCTION.md.

`fracture.split(source, point, normal, inside='inside', tile=0.2, time=0, intensity=1)`

- Required names • source, point, normal
- Result • Two closed pieces and event stream.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Closed mesh or Piece
- `point` • XYZ point on plane
- `normal` • Nonzero XYZ normal
- `inside` • New material slot name • `{"default_expression": "'inside'"}`
- `tile` • UV repeat length in metres • `{"default_expression": "0.2", "bounds": {"min": 1e-07}, "scalar_type": "number"}`
- `time` • Seconds from origin • `{"default_expression": "0"}`
- `intensity` • Nonnegative event strength or damage load • `{"default_expression": "1"}`

### `amt.fracture.stress`

Solve an anchored vector spring graph. Report bond forces, utilization and unsupported components without mutation.

`fracture.stress(support, loads)`

- Required names • support, loads
- Result • Solve an anchored vector spring graph. Report bond forces, utilization and unsupported components without mutation.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `support` • Existing fracture.Support graph
- `loads` • Node IDs mapped to XYZ loads in capacity units

### `amt.fracture.transfer`

Map rest-space pieces through a vertex deformation. Return new Pieces and parallel face attribute dictionaries.

`fracture.transfer(rest, deformed, parts, *, attributes=None, interior=None)`

- Required names • rest, deformed, parts
- Result • Map rest-space pieces through a vertex deformation. Return new Pieces and parallel face attribute dictionaries.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rest` • Closed original mesh in metres
- `deformed` • Mesh with source vertex order and triangle indices
- `parts` • Rest-space pieces or named meshes in one common frame
- `attributes` • Per-source-triangle arrays keyed by attribute name • `{"default_expression": "None"}`
- `interior` • Callback on Nx3 interior points returning XYZ displacement in metres • `{"default_expression": "None"}`

## amt.geometry

### `amt.geometry.Mesh`

Construct aligned positions/normals/UV/triangles; split vertices at hard edges/UV seams; validate before any writer call.

`geometry.Mesh(positions, normals, uv, triangles)`

- Required names • positions, normals, uv, triangles
- Result • Mesh data container; call validate before export.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `positions` • Nx3 positions
- `normals` • Nx3 normals
- `uv` • Nx2 UV
- `triangles` • Mx3 triangle indices

### `amt.geometry.Mesh.moved`

Use explicit translation in same metre frame; preserve original and recompute bounds; do not shift twice after origin handling.

`geometry.moved(offset)`

- Required names • offset
- Result • Translated mesh copy.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `offset` • XYZ translation offset

### `amt.geometry.Mesh.rotated`

Use proper rotation matrix for positions/normals; avoid treating scale or shear as rotation; validate transformed normals and winding.

`geometry.rotated(rotation)`

- Required names • rotation
- Result • Rotated positions/normals, copied UVs and indices.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rotation` • 3x3 rotation matrix

### `amt.geometry.Mesh.validate`

Check finite geometry, valid indices and orientation; not manifold/self-intersection guarantee; inspect silhouette and topology separately.

`geometry.validate()`

- Required names • none declared
- Result • Same Mesh after geometric checks or exception.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.geometry.box`

Use actual XYZ sizes and moderate bevel/segments; tile_m where suitable; inspect bevel relative to smallest dimension and face UVs.

`geometry.box(size, bevel=0.0, segments=3, tile_m=None)`

- Required names • size
- Result • Validated box mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `size` • Three positive XYZ dimensions • `{"bounds": {"min": 0.001, "max": 1000}, "length": 3}`
- `bevel` • Bevel radius • `{"default_expression": "0.0", "bounds": {"min": 0}, "scalar_type": "number"}`
- `segments` • Bevel segments • `{"default_expression": "3", "bounds": {"min": 1, "max": 12}, "scalar_type": "integer"}`
- `tile_m` • Optional physical texture repeat length metres • `{"default_expression": "None", "bounds": {"min": 0.001, "max": 1000}}`

### `amt.geometry.cylinder`

Set radius and height, choose segments based on silhouette; Y axis; verify caps, normals and actual bounds.

`geometry.cylinder(radius, height, segments=48)`

- Required names • radius, height
- Result • Capped cylinder mesh along Y.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `radius` • Radius • `{"bounds": {"min": 0.0005, "max": 1000}, "scalar_type": "number"}`
- `height` • Height • `{"bounds": {"min": 0.001, "max": 1000}, "scalar_type": "number"}`
- `segments` • Radial segment count • `{"default_expression": "48"}`

### `amt.geometry.lathe`

Use simple closed radius/Y profile with appropriate winding; avoid self intersections or degenerate radii; check seam and end geometry.

`geometry.lathe(profile, segments=48)`

- Required names • profile
- Result • Revolved mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `profile` • Sequence of (radius,Y) profile points
- `segments` • Radial segment count • `{"default_expression": "48", "bounds": {"min": 3, "max": 256}, "scalar_type": "integer"}`

### `amt.geometry.pipe`

Use well-separated route points, valid wall and bend radius; increase segments only if needed; inspect bore, bends and self intersections.

`geometry.pipe(points, radius, wall, bend_radius, segments=32)`

- Required names • points, radius, wall, bend_radius
- Result • Hollow pipe mesh along rounded path.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • XYZ polyline
- `radius` • Outer radius • `{"bounds": {"min": 0.002, "max": 10}, "scalar_type": "number"}`
- `wall` • Wall thickness • `{"bounds": {"min": 0.0001}, "scalar_type": "number"}`
- `bend_radius` • Bend radius • `{"bounds": {"max": 100}, "scalar_type": "number"}`
- `segments` • Radial segment count • `{"default_expression": "32", "bounds": {"min": 8, "max": 128}, "scalar_type": "integer"}`

### `amt.geometry.rotation_xyz`

Use intended XYZ degrees, not radians or world-space Euler assumption; test known axes before composing transform.

`geometry.rotation_xyz(deg)`

- Required names • deg
- Result • 3x3 Rz @ Ry @ Rx rotation matrix.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `deg` • Three Euler angles in degrees • `{"length": 3}`

### `amt.geometry.rounded_path`

Round path where enough straight span exists; avoid reversal/coincident points; inspect bend continuity and extent.

`geometry.rounded_path(points, radius, steps=12)`

- Required names • points, radius
- Result • Smoothed path point array.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • Distinct XYZ path points
- `radius` • Corner rounding radius
- `steps` • Samples per bend • `{"default_expression": "12"}`

## amt.geometry_review

### `amt.geometry_review.compare_animation`

Compare sampled matching clip poses at normalized times; no proof of equal duration or continuous motion; inspect timing and contact separately.

`geometry_review.compare_animation(before, after, out)`

- Required names • before, after, out
- Result • Sampled animation silhouette comparison report.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `before` • Before GLB path
- `after` • After GLB path
- `out` • Fresh output image path

### `amt.geometry_review.contact_sheet`

Compare source/candidate at common world scale; silhouette IoU is view-specific, not exact topology, material or artistic equivalence.

`geometry_review.contact_sheet(before, after, out, size=256)`

- Required names • before, after, out
- Result • Multi-view silhouette report and image.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `before` • Before GLB
- `after` • After GLB
- `out` • Fresh image path
- `size` • Resolution per view • `{"default_expression": "256"}`

### `amt.geometry_review.frame`

geometry review.frame

`geometry_review.frame(tris, view, center, span, size=256)`

- Required names • tris, view, center, span
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `tris` • tris (positional_or_keyword, required)
- `view` • view (positional_or_keyword, required)
- `center` • center (positional_or_keyword, required)
- `span` • span (positional_or_keyword, required)
- `size` • Square viewport width in pixels • `{"default_expression": "256"}`

### `amt.geometry_review.load_model`

Use supported ordinary triangle GLB and known sample budgets; no PBR/morph/extensions; inspect unsupported review warnings.

`geometry_review.load_model(path)`

- Required names • path
- Result • Tuple (document, binary chunk, world-space triangles).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Source GLB path

### `amt.geometry_review.pose_sheet`

Review sampled supported clip poses, not continuous animation guarantee; compare with real playback.

`geometry_review.pose_sheet(path, out)`

- Required names • path, out
- Result • Sampled wireframe pose sheet report.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Source GLB path
- `out` • Fresh image path

### `amt.geometry_review.triangles`

geometry review.triangles

`geometry_review.triangles(doc, blob, matrices)`

- Required names • doc, blob, matrices
- Result • Implementation helper. Source return evidence: call np.concatenate
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • doc (positional_or_keyword, required)
- `blob` • blob (positional_or_keyword, required)
- `matrices` • matrices (positional_or_keyword, required)

## amt.glb

### `amt.glb.Writer`

Use fresh writer for custom offline geometry; validate every mesh and material, keep data aligned; inspect exported GLB after write.

`glb.Writer()`

- Required names • none declared
- Result • Mutable GLB writer with document and binary storage.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.glb.Writer.accessor`

Use typed finite arrays and matching glTF accessor kind; check counts, min/max and actual vertex/index interpretation after export.

`glb.accessor(array, kind, target=None)`

- Required names • array, kind
- Result • Accessor index; appends buffer data.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `array` • Numeric array supported by kind
- `kind` • Accessor semantic kind
- `target` • Optional glTF buffer target • `{"default_expression": "None"}`

### `amt.glb.Writer.add`

Add validated mesh with stable name and intended translation; writer not general physics/scene builder; check vertex winding and actual bounds.

`glb.add(name, mesh, material, translation=(0, 0, 0), *, tangents=None)`

- Required names • name, mesh, material
- Result • Created node index; modifies writer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Node name
- `mesh` • Mesh
- `material` • Writer material index
- `translation` • XYZ translation • `{"default_expression": "(0, 0, 0)"}`
- `tangents` • Optional tangent array • `{"default_expression": "None"}`

### `amt.glb.Writer.material`

Supply supported material spec with linear factors and correct texture slots; don't pass scalar map as numeric factor; inspect material bindings.

`glb.material(spec)`

- Required names • spec
- Result • Material index; deduplicates matching material.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `spec` • Material spec supported by Writer

### `amt.glb.Writer.texture`

Embed compatible local image; track license outside raw writer; verify actual color/data roles at material assignment.

`glb.texture(path)`

- Required names • path
- Result • Texture index; embeds/deduplicates image.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Local image path

### `amt.glb.Writer.translation_clip`

Author simple node translation with increasing times and matched vectors; use animation.author for richer tracks; inspect clip and endpoints.

`glb.translation_clip(name, node, times, positions)`

- Required names • name, node, times, positions
- Result • None; adds animation to writer.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Clip name
- `node` • Target node index
- `times` • Ordered time seconds
- `positions` • Nx3 translation keys

### `amt.glb.Writer.view`

Add raw binary buffer view only when implementing custom GLB payloads; supply correct alignment/target, not arbitrary external paths; validate final extents.

`glb.view(data, target=None)`

- Required names • data
- Result • Buffer view index; appends aligned payload.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `data` • Bytes-like payload
- `target` • Optional glTF target constant • `{"default_expression": "None"}`

### `amt.glb.Writer.write`

Write custom GLB to controlled authoring path, don't use to bypass build publication protections; inspect file and use model.import for managed delivery.

`glb.write(path)`

- Required names • path
- Result • None; writes binary GLB.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Destination GLB path

### `amt.glb.inspect`

Inspect self-contained supported core GLB and actual scene counts; bounds are base pose, not animated swept volume; use independent importer for target.

`glb.inspect(path)`

- Required names • path
- Result • Counts, bounds, materials, animation and skin metrics.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Existing GLB path

### `amt.glb.read`

Read supported GLB document/blob for inspection; read alone not semantic validation; run inspect before trusting content.

`glb.read(path)`

- Required names • path
- Result • Tuple (JSON document, binary chunk bytes).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Existing GLB path

## amt.glb_optimize

### `amt.glb_optimize.access_refs`

Mutable (container, key) reference slots for the core schema.

`glb_optimize.access_refs(d)`

- Required names • d
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `d` • d (positional_or_keyword, required)

### `amt.glb_optimize.compact_views`

glb optimize.compact views

`glb_optimize.compact_views(d, data)`

- Required names • d, data
- Result • Implementation helper. Source return evidence: name blob
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `d` • d (positional_or_keyword, required)
- `data` • data (positional_or_keyword, required)

### `amt.glb_optimize.core_only`

glb optimize.core only

`glb_optimize.core_only(doc)`

- Required names • doc
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • doc (positional_or_keyword, required)

### `amt.glb_optimize.material_texture_refs`

glb optimize.material texture refs

`glb_optimize.material_texture_refs(d)`

- Required names • d
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `d` • d (positional_or_keyword, required)

### `amt.glb_optimize.optimize`

Use core GLB; default compaction before opt-in texture/animation changes; preserve source and verify actual metrics, contract and target import.

`glb_optimize.optimize(src, dst, *, reduce_keys=False, translation_tol=0.0, scale_tol=0.0, rotation_tol=0.0, max_texture_size=None)`

- Required names • src, dst
- Result • Before/after optimization report; writes candidate GLB.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `src` • Source GLB
- `dst` • New destination GLB
- `reduce_keys` • Enable animation key reduction • `{"default_expression": "False"}`
- `translation_tol` • Translation tolerance metres • `{"default_expression": "0.0"}`
- `scale_tol` • Scale tolerance • `{"default_expression": "0.0"}`
- `rotation_tol` • Rotation tolerance • `{"default_expression": "0.0"}`
- `max_texture_size` • Optional texture edge cap • `{"default_expression": "None"}`

### `amt.glb_optimize.reduce_linear`

Piecewise-linear simplification. Original sample residual bounds the continuous segment error.

`glb_optimize.reduce_linear(t, v, tolerance)`

- Required names • t, v, tolerance
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `t` • t (positional_or_keyword, required)
- `v` • v (positional_or_keyword, required)
- `tolerance` • Allowed relative balance error or joint tolerance in metres

### `amt.glb_optimize.reduce_rotation`

Opt-in angular simplification; check keys and quarter points, not a continuous bound.

`glb_optimize.reduce_rotation(t, v, tolerance_deg)`

- Required names • t, v, tolerance_deg
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `t` • t (positional_or_keyword, required)
- `v` • v (positional_or_keyword, required)
- `tolerance_deg` • tolerance_deg (positional_or_keyword, required)

### `amt.glb_optimize.remap`

Prune unreferenced items and deduplicate exact JSON descriptors only.

`glb_optimize.remap(d, name, slots, prune=True)`

- Required names • d, name, slots
- Result • Implementation helper. Source return evidence: NoneType
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `d` • d (positional_or_keyword, required)
- `name` • name (positional_or_keyword, required)
- `slots` • slots (positional_or_keyword, required)
- `prune` • prune (positional_or_keyword, optional) • `{"default_expression": "True"}`

### `amt.glb_optimize.resize_embedded`

Explicit opt-in: resize only recognized, single-role, plain embedded PNG/JPEG images.

`glb_optimize.resize_embedded(w, maximum)`

- Required names • w, maximum
- Result • Implementation helper. Source return evidence: name reports
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `w` • w (positional_or_keyword, required)
- `maximum` • maximum (positional_or_keyword, required)

### `amt.glb_optimize.simplify_animation`

glb optimize.simplify animation

`glb_optimize.simplify_animation(w, translation_tol, scale_tol, rotation_tol)`

- Required names • w, translation_tol, scale_tol, rotation_tol
- Result • Implementation helper. Source return evidence: name reports
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `w` • w (positional_or_keyword, required)
- `translation_tol` • translation_tol (positional_or_keyword, required)
- `scale_tol` • scale_tol (positional_or_keyword, required)
- `rotation_tol` • rotation_tol (positional_or_keyword, required)

## amt.godot

### `amt.godot.assembly`

Prepare a named Godot hierarchy with shared Mesh resources, local affine transforms and optional PBR bindings.

`godot.assembly(parts, *, parents=None, transforms=None, materials=None)`

- Required names • parts
- Result • godot_assembly • Parents use node IDs. Transforms are local column transforms.
- Check • bundle
- Delivery • gd.make_assembly
- `parts` • Name to Mesh mapping
- `parents` • Child name to parent name • `{"default_expression": "None"}`
- `transforms` • Node to local 4×4 affine transform • `{"default_expression": "None"}`
- `materials` • Per-node sRGB color, roughness, metallic and emission • `{"default_expression": "None"}`
- Limits • Parents use node IDs. Transforms are local column transforms.

### `amt.godot.check_pack`

Mount a trusted PCK in an empty headless project. Check direct hashes or imported resource targets.

`godot.check_pack(project, directory, pack, *, godot='godot')`

- Required names • project, directory, pack
- Result • Mount a trusted PCK in an empty headless project. Check direct hashes or imported resource targets.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `project` • Godot project root directory
- `directory` • Bridge folder inside the project
- `pack` • Trusted exported PCK file
- `godot` • Editor executable on PATH or explicit path • `{"default_expression": "'godot'"}`

### `amt.godot.convert`

Convert XYZ points, vectors or inverse-transpose normals between two local-to-world affine matrices.

`godot.convert(values, source, target, kind='point')`

- Required names • values, source, target
- Result • Convert XYZ points, vectors or inverse-transpose normals between two local-to-world affine matrices.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `values` • values (positional_or_keyword, required)
- `source` • Source object or path as specified by the operation
- `target` • target (positional_or_keyword, required)
- `kind` • kind (positional_or_keyword, optional) • `{"default_expression": "'point'"}`

### `amt.godot.preflight`

Check Bridge integrity and estimate export coverage without editing Godot presets.

`godot.preflight(project, directory, preset=None)`

- Required names • project, directory
- Result • Check Bridge integrity and estimate export coverage without editing Godot presets.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `project` • Godot project root directory
- `directory` • Bridge folder inside the project
- `preset` • Exact preset name, optional for one preset • `{"default_expression": "None"}`

### `amt.godot.publish`

Export a Godot Bridge bundle from meshes, a portable force, a ZYX vector field, particle cache and named extras.

`godot.publish(directory, *, parts=None, parents=None, transforms=None, materials=None, forces=None, grid=None, cache=None, extra=None)`

- Required names • directory
- Result • bridge_report • Fresh directory. Use preflight then check_pack on a trusted export.
- Check • bridge
- Delivery • gd.read_runtime
- `directory` • New export directory
- `parts` • Name to Mesh mapping • `{"default_expression": "None"}`
- `parents` • Child name to parent name • `{"default_expression": "None"}`
- `transforms` • Node to local 4×4 affine transform • `{"default_expression": "None"}`
- `materials` • Per-node sRGB color, roughness, metallic and emission • `{"default_expression": "None"}`
- `forces` • Portable acceleration expression • `{"default_expression": "None"}`
- `grid` • Field with dimensions Z,Y,X,3 • `{"default_expression": "None"}`
- `cache` • Packed particle channels or list of snapshots • `{"default_expression": "None"}`
- `extra` • Additional named runtime objects • `{"default_expression": "None"}`
- Limits • Fresh directory. Use preflight then check_pack on a trusted export.

## amt.hard_surface

### `amt.hard_surface.industrial`

Build via manifest recipe model.industrial. hard surface.industrial

`hard_surface.industrial(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of hard_surface.industrial. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.hierarchical_rig

### `amt.hierarchical_rig.hierarchy`

Recipe adapter for oriented skeleton; prefer rig.hierarchy to enforce source restrictions and managed export; inspect rest pose and weights.

`hierarchical_rig.hierarchy(ctx, p)`

- Required names • ctx, p
- Result • Model metadata; writes rigged GLB.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `p` • Hierarchical rig binding parameters

### `amt.hierarchical_rig.joint_frames`

Create oriented joint frames from explicit parent-first world rest definitions; verify local matrices and bind pose, not automatic anatomy.

`hierarchical_rig.joint_frames(joints)`

- Required names • joints
- Result • Tuple (names, parents, world 4x4 frames).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `joints` • Ordered joint definitions with valid parent relationships

### `amt.hierarchical_rig.normalize`

hierarchical rig.normalize

`hierarchical_rig.normalize(x)`

- Required names • x
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • x (positional_or_keyword, required)

## amt.images

### `amt.images.atlas`

Pack same-size RGBA tiles with padding and explicit columns; preserve returned rects and order; avoid global mip bleed.

`images.atlas(frames, padding, columns)`

- Required names • frames, padding, columns
- Result • Tuple (atlas PIL image, content rect metadata).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `frames` • Sequence of equal-size PIL images
- `padding` • Padding pixels
- `columns` • Column count

### `amt.images.flipbook`

Build via manifest recipe vfx.flipbook. images.flipbook

`images.flipbook(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of images.flipbook. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.images.make_frame`

images.make frame

`images.make_frame(kind, size, t, rng)`

- Required names • kind, size, t, rng
- Result • Implementation helper. Source return evidence: call Image.fromarray
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `kind` • kind (positional_or_keyword, required)
- `size` • Square viewport width in pixels
- `t` • t (positional_or_keyword, required)
- `rng` • rng (positional_or_keyword, required)

### `amt.images.sprite`

Build via manifest recipe image.sprite. images.sprite

`images.sprite(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of images.sprite. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.images.sprite_atlas`

Build via manifest recipe image.atlas. images.sprite atlas

`images.sprite_atlas(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of images.sprite_atlas. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.importers

### `amt.importers.character`

Build via manifest recipe character.prepare. importers.character

`importers.character(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of importers.character. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.importers.prepare`

Build via manifest recipe model.import. importers.prepare

`importers.prepare(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of importers.prepare. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.incremental

### `amt.incremental.fingerprint`

Fingerprint a file Path, bytes, numeric ndarray or finite JSON value by content.

`incremental.fingerprint(value)`

- Required names • value
- Result • Fingerprint a file Path, bytes, numeric ndarray or finite JSON value by content.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `value` • value (positional_or_keyword, required)

### `amt.incremental.plan`

Predict affected outputs in build order from source values and task (version, dependencies) pairs.

`incremental.plan(inputs, tasks, previous=None, *, missing=())`

- Required names • inputs, tasks
- Result • Predict affected outputs in build order from source values and task (version, dependencies) pairs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `inputs` • Named immutable inputs, use Path for files
- `tasks` • Output ID to version and ordered dependency IDs
- `previous` • Prior successful state of fingerprints • `{"default_expression": "None"}`
- `missing` • Force regeneration of these missing results and their dependents • `{"default_expression": "()"}`

### `amt.incremental.update`

Run dirty callbacks against a staged cache. Publish only after all callbacks succeed.

`incremental.update(inputs, tasks, builders, cache, previous=None)`

- Required names • inputs, tasks, builders, cache
- Result • Run dirty callbacks against a staged cache. Publish only after all callbacks succeed.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `inputs` • Named immutable inputs, use Path for files
- `tasks` • Output ID to version and ordered dependency IDs
- `builders` • Pure callbacks keyed by output ID
- `cache` • Mutable output mapping, published on success
- `previous` • Prior successful state of fingerprints • `{"default_expression": "None"}`

## amt.integration

### `amt.integration.export_bridge`

Export selected roles to a fresh directory. Pass one platform string or a sequence for an atomic bundle with a platforms.json index.

`integration.export_bridge(directory, out, target, *, ids=None, bindings=None, portable_scalars=False, runtime=None)`

- Required names • directory, out, target
- Result • Bridge metadata; publishes selected assets, contracts and helpers; no engine import.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Verified build directory
- `out` • Fresh output directory
- `target` • Platform name or nonempty list/tuple of distinct javascript, webgl, webgpu, godot targets
- `ids` • Optional selected IDs • `{"default_expression": "None"}`
- `bindings` • Optional explicit bindings • `{"default_expression": "None"}`
- `portable_scalars` • Enable lossless portable scalar packing • `{"default_expression": "False"}`
- `runtime` • Optional named portable AMT objects • `{"default_expression": "None"}`

### `amt.integration.plan_bridge`

Inspect selected tracked role metadata and plan handoff without writing files.

`integration.plan_bridge(directory, target, *, ids=None, bindings=None)`

- Required names • directory, target
- Result • Non-mutating planned bridge mapping with source roles and target paths.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Verified build directory
- `target` • javascript/webgl/webgpu/godot
- `ids` • Optional selected IDs • `{"default_expression": "None"}`
- `bindings` • Optional role/path binding map • `{"default_expression": "None"}`

### `amt.integration.verify_bridge`

Check one bridge.json or all platforms.json targets including helper, shader, role and binary payload hashes.

`integration.verify_bridge(directory)`

- Required names • directory
- Result • Validated target, asset/file counts and engine_verified false; verifies hashes, not runtime.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Exported bridge directory

## amt.joinery

### `amt.joinery.apply_fixes`

Apply only selected seat or flush proposals to a copy. Reject unresolved joints. See docs/MODELING.md.

`joinery.apply_fixes(parts, approved, tolerance=0.0002)`

- Required names • parts, approved
- Result • Updated mapping, unchanged inputs.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `parts` • Named mesh mapping or model.compose subtree
- `approved` • Approved subset of diagnose issues
- `tolerance` • Clearance tolerance in metres • `{"default_expression": "0.0002"}`

### `amt.joinery.between`

Extrude a closed 2D outline precisely between endpoints in metres. See docs/MODELING.md.

`joinery.between(start, end, profile)`

- Required names • start, end, profile
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `start` • Start point in metres
- `end` • End point in metres
- `profile` • Simple closed polygon of 2D offsets in metres

### `amt.joinery.contact`

Signed directed clearance. Missed rays count as unsupported. Positive gaps mean air. See docs/MODELING.md.

`joinery.contact(source, target, direction=(0, -1, 0), region=None, samples=256, tolerance=0.0002, gap=0)`

- Required names • source, target
- Result • Dictionary of contact measurements or issues.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source Mesh in metres
- `target` • Target Mesh in the same frame
- `direction` • Nonzero projection direction • `{"default_expression": "(0, -1, 0)"}`
- `region` • Optional source face Selection • `{"default_expression": "None"}`
- `samples` • 16..4096 area samples plus corners • `{"default_expression": "256"}`
- `tolerance` • Clearance tolerance in metres • `{"default_expression": "0.0002", "bounds": {"min": 0}, "scalar_type": "number"}`
- `gap` • Desired signed clearance in metres • `{"default_expression": "0"}`

### `amt.joinery.diagnose`

Report only failed author-declared joints. Never modify geometry. See docs/MODELING.md.

`joinery.diagnose(parts, links, tolerance=0.0002)`

- Required names • parts, links
- Result • Dictionary of contact measurements or issues.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `parts` • Named mesh mapping or model.compose subtree
- `links` • Pairs of source and target names
- `tolerance` • Clearance tolerance in metres • `{"default_expression": "0.0002"}`

### `amt.joinery.fit`

Propose an independent mesh by translation, rigid flush alignment or conforming vertices. See docs/MODELING.md.

`joinery.fit(source, target, direction=(0, -1, 0), region=None, mode='seat', gap=0, samples=256, tolerance=0.0002)`

- Required names • source, target
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source Mesh in metres
- `target` • Target Mesh in the same frame
- `direction` • Nonzero projection direction • `{"default_expression": "(0, -1, 0)"}`
- `region` • Optional source face Selection • `{"default_expression": "None"}`
- `mode` • Operation mode, see guide • `{"default_expression": "'seat'", "choices": ["seat", "flush", "insert", "conform"]}`
- `gap` • Desired signed clearance in metres • `{"default_expression": "0"}`
- `samples` • 16..4096 area samples plus corners • `{"default_expression": "256"}`
- `tolerance` • Clearance tolerance in metres • `{"default_expression": "0.0002"}`

### `amt.joinery.fit_inside`

Center and scale inside an axis-aligned envelope, with per-side clearance. See docs/MODELING.md.

`joinery.fit_inside(mesh, low, high, clearance=0, uniform=True)`

- Required names • mesh, low, high
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `low` • Lower bound
- `high` • Upper bound
- `clearance` • Inset margin per side in metres • `{"default_expression": "0", "bounds": {"min": 0}}`
- `uniform` • Keep aspect ratio if true • `{"default_expression": "True"}`

### `amt.joinery.frames`

Equidistant rigid frames along a polyline. Local +Y follows the tangent. See docs/MODELING.md.

`joinery.frames(points, count, closed=False, up=None)`

- Required names • points, count
- Result • Array of rigid homogeneous matrices.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • World positions with last dimension 3
- `count` • Number of frame samples or ring vertices • `{"bounds": {"min": 2, "max": 4096}, "scalar_type": "integer"}`
- `closed` • Close the polyline • `{"default_expression": "False"}`
- `up` • Optional initial local Z reference • `{"default_expression": "None"}`

### `amt.joinery.gap_map`

Signed metre gaps for a baked contact patch. NaN marks unsupported pixels. See docs/MODELING.md.

`joinery.gap_map(points, target, direction=(0, -1, 0))`

- Required names • points, target
- Result • Scalar array matching point grid.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • World positions with last dimension 3
- `target` • Target Mesh in the same frame
- `direction` • Nonzero projection direction • `{"default_expression": "(0, -1, 0)"}`

### `amt.joinery.repeat`

Expand a complete model.compose subtree, preserving internal attachments and sockets. See docs/MODELING.md.

`joinery.repeat(parts, placements, prefix='copy', overrides=None)`

- Required names • parts, placements
- Result • Expanded model.compose parts list.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `parts` • Named mesh mapping or model.compose subtree
- `placements` • Sequence of rigid 4x4 matrices
- `prefix` • New subtree name prefix • `{"default_expression": "'copy'"}`
- `overrides` • Index to part to property overrides • `{"default_expression": "None"}`

### `amt.joinery.sweep`

Sweep arbitrary polygon sections along exact path knots, with parallel transport. See docs/MODELING.md.

`joinery.sweep(points, profile, closed=False, up=None, caps=True)`

- Required names • points, profile
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • World positions with last dimension 3
- `profile` • Simple closed polygon of 2D offsets in metres
- `closed` • Close the polyline • `{"default_expression": "False"}`
- `up` • Optional initial local Z reference • `{"default_expression": "None"}`
- `caps` • Cap open path ends • `{"default_expression": "True"}`

## amt.layout

### `amt.layout.Box`

World bounds in metres, optionally carrying an asset identifier and a Y quarter turn. See docs/LAYOUT.md.

`layout.Box(low: tuple, high: tuple, asset: str = '', turn: int = 0, relation: str = '', parent: str = '') -> None`

- Required names • low, high
- Result • Immutable spatial proxy.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `low` • Minimum XYZ
- `high` • Maximum XYZ
- `asset` • Asset identifier • `{"default_expression": "''"}`
- `turn` • Quarter turns around Y • `{"default_expression": "0"}`
- `relation` • Placement relation • `{"default_expression": "''"}`
- `parent` • Optional supporting object name • `{"default_expression": "''"}`

### `amt.layout.Box.center`

Return the XYZ midpoint. See docs/LAYOUT.md.

`layout.Box.center(self)`

- Required names • none declared
- Result • World XYZ vector.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object

### `amt.layout.Box.contains`

Test full containment including boundary contact. See docs/LAYOUT.md.

`layout.Box.contains(self, other)`

- Required names • other
- Result • Geometric predicate result.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `other` • Other world Box

### `amt.layout.Box.overlaps`

Test positive 3D overlap. Flush face contacts are allowed. See docs/LAYOUT.md.

`layout.Box.overlaps(self, other)`

- Required names • other
- Result • Geometric predicate result.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `other` • Other world Box

### `amt.layout.Box.place`

Rotate a matching Mesh about Y and translate its actual bounds to this placement. See docs/LAYOUT.md.

`layout.Box.place(self, mesh)`

- Required names • mesh
- Result • Rigidly placed mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `mesh` • AMT triangle mesh

### `amt.layout.Box.size`

Return world XYZ extents. See docs/LAYOUT.md.

`layout.Box.size(self)`

- Required names • none declared
- Result • World XYZ vector.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object

### `amt.layout.adjacent`

List pairs of side-adjacent zones with enough shared horizontal span and height overlap. See docs/LAYOUT.md.

`layout.adjacent(zones, width=0)`

- Required names • zones
- Result • Pairs sharing side boundaries.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `zones` • Mapping of keys to boxes
- `width` • Passage width in metres • `{"default_expression": "0", "bounds": {"min": 0}, "scalar_type": "number"}`

### `amt.layout.against`

Mount on a vertical wall, facing outward. Use uv=(u,0) for floor alignment. See docs/LAYOUT.md.

`layout.against(target, size, face='front', **options)`

- Required names • target, size
- Result • Placed object bounds.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Supporting Box
- `size` • Local XYZ dimensions
- `face` • World face of target • `{"default_expression": "'front'", "choices": ["left", "right", "front", "back", "inner_left", "inner_right", "inner_front", "inner_back"]}`
- `options` • Forwarded placement keywords

### `amt.layout.along`

Space a row along a wall or support without overlapping footprints. See docs/LAYOUT.md.

`layout.along(target, size, count, face='front', v=0, **options)`

- Required names • target, size, count
- Result • Row or alternative placements.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Supporting Box
- `size` • Local XYZ dimensions
- `count` • Number of copies • `{"bounds": {"min": 1, "max": 10000}, "scalar_type": "integer"}`
- `face` • World face of target • `{"default_expression": "'front'"}`
- `v` • Vertical or second face coordinate • `{"default_expression": "0"}`
- `options` • Forwarded placement keywords

### `amt.layout.attach`

Place on top, hang under a ceiling or mount against a wall at normalized face coordinates. See docs/LAYOUT.md.

`layout.attach(target, size, face='top', uv=(0.5, 0.5), gap=0, asset='', turn=None, parent='')`

- Required names • target, size
- Result • Placed object bounds.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Supporting Box
- `size` • Local XYZ dimensions
- `face` • World face of target • `{"default_expression": "'top'"}`
- `uv` • Normalized coordinates within usable face • `{"default_expression": "(0.5, 0.5)"}`
- `gap` • Nonnegative clearance in metres • `{"default_expression": "0", "bounds": {"min": 0}, "scalar_type": "number"}`
- `asset` • Asset identifier • `{"default_expression": "''"}`
- `turn` • Quarter turns around Y • `{"default_expression": "None", "bounds": {"min": 0, "max": 3}}`
- `parent` • Optional supporting object name • `{"default_expression": "''"}`

### `amt.layout.bounds`

Extract an axis-aligned planning proxy from a solid mesh. See docs/LAYOUT.md.

`layout.bounds(mesh, asset='')`

- Required names • mesh
- Result • World box of a mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT triangle mesh
- `asset` • Asset identifier • `{"default_expression": "''"}`

### `amt.layout.divide`

Split a region proportionally along x, y or z with optional space between children. See docs/LAYOUT.md.

`layout.divide(zone, axis, ratios, gap=0)`

- Required names • zone, axis, ratios
- Result • Ordered child regions.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `zone` • World bounds Box
- `axis` • Axis x y or z
- `ratios` • Positive relative sizes
- `gap` • Nonnegative clearance in metres • `{"default_expression": "0", "bounds": {"min": 0}}`

### `amt.layout.fingerprint`

Hash the asset layout without the seed, input order or decision trace. See docs/LAYOUT.md.

`layout.fingerprint(scene, precision=4)`

- Required names • scene
- Result • Stable layout digest.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `scene` • Mapping of keys to placed boxes
- `precision` • Decimal places in metres • `{"default_expression": "4", "bounds": {"min": 0, "max": 12}, "scalar_type": "integer"}`

### `amt.layout.on`

Rest an object on a support or tabletop. See docs/LAYOUT.md.

`layout.on(target, size, **options)`

- Required names • target, size
- Result • Placed object bounds.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Supporting Box
- `size` • Local XYZ dimensions
- `options` • Forwarded placement keywords

### `amt.layout.reachable`

Check an XZ passage on a flat floor for an upright square footprint using rectangle boundaries. See docs/LAYOUT.md.

`layout.reachable(zone, start, end, obstacles, width, height)`

- Required names • zone, start, end, obstacles, width, height
- Result • True when unobstructed.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `zone` • World bounds Box
- `start` • Start XYZ for sight or XZ for passage
- `end` • End XYZ for sight or XZ for passage
- `obstacles` • Iterable of solid boxes
- `width` • Passage width in metres • `{"bounds": {"min": 1e-08}}`
- `height` • Required free height • `{"bounds": {"min": 1e-08}}`

### `amt.layout.sites`

Yield alternative contact placements including corners and edges. Skip oversize variants. See docs/LAYOUT.md.

`layout.sites(target, size, face='top', grid=(3, 3), **options)`

- Required names • target, size
- Result • Row or alternative placements.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Supporting Box
- `size` • Local XYZ dimensions
- `face` • World face of target • `{"default_expression": "'top'"}`
- `grid` • Number of sites per axis • `{"default_expression": "(3, 3)"}`
- `options` • Forwarded placement keywords

### `amt.layout.solve`

Search ordered candidate factories with backtracking, hard rules, local preferences and replay metadata. See docs/LAYOUT.md.

`layout.solve(tasks, seed=0, zone=None, blocked=(), fixed=None, check=None, score=None, accept=None, budget=10000, exclude=())`

- Required names • tasks
- Result • Result with status, scene and diagnostics.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `tasks` • Ordered mapping to candidate factories
- `seed` • Stable JSON seed • `{"default_expression": "0"}`
- `zone` • World bounds Box • `{"default_expression": "None"}`
- `blocked` • Reserved boxes • `{"default_expression": "()"}`
- `fixed` • Existing solid boxes by key • `{"default_expression": "None"}`
- `check` • Candidate rejection callback • `{"default_expression": "None"}`
- `score` • Local preference callback, higher first • `{"default_expression": "None"}`
- `accept` • Final scene rejection callback • `{"default_expression": "None"}`
- `budget` • Maximum placement attempts • `{"default_expression": "10000", "bounds": {"min": 1, "max": 10000000}, "scalar_type": "integer"}`
- `exclude` • Previously used fingerprints • `{"default_expression": "()"}`

### `amt.layout.stream`

Open a repeatable PCG64 random stream for one named decision. See docs/LAYOUT.md.

`layout.stream(seed, *names)`

- Required names • seed, names
- Result • Independent random stream.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `seed` • Stable JSON seed
- `names` • Independent JSON labels

### `amt.layout.subseed`

Derive a stable independent 128-bit seed from JSON labels. See docs/LAYOUT.md.

`layout.subseed(seed, *names)`

- Required names • seed, names
- Result • Derived integer seed.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `seed` • Stable JSON seed
- `names` • Independent JSON labels

### `amt.layout.under`

Hang an object flush under a ceiling or shelf. See docs/LAYOUT.md.

`layout.under(target, size, **options)`

- Required names • target, size
- Result • Placed object bounds.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Supporting Box
- `size` • Local XYZ dimensions
- `options` • Forwarded placement keywords

### `amt.layout.visible`

Test a line segment against solid boxes. Touching a box blocks visibility. See docs/LAYOUT.md.

`layout.visible(start, end, obstacles)`

- Required names • start, end, obstacles
- Result • True when unobstructed.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `start` • Start XYZ for sight or XZ for passage
- `end` • End XYZ for sight or XZ for passage
- `obstacles` • Iterable of solid boxes

### `amt.layout.weighted`

Order variants without replacement by relative weight. Zero excludes a variant. See docs/LAYOUT.md.

`layout.weighted(items, weights, rng)`

- Required names • items, weights, rng
- Result • Ordered available variants.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `items` • Ordered variant sequence
- `weights` • Nonnegative relative weights
- `rng` • NumPy random generator

## amt.liquid_fields

### `amt.liquid_fields.deposit_particles`

Conservative nearest-cell deposition of parcel weights on a shared grid.

`liquid_fields.deposit_particles(positions, field, *, weights=None)`

- Required names • positions, field
- Result • New scalar Field containing nearest-cell summed parcel weights, conserves sum.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `positions` • N x D positions inside field bounds
- `field` • Reference Field for grid
- `weights` • Optional nonnegative weight per particle • `{"default_expression": "None"}`

### `amt.liquid_fields.particle_step`

Advance particle parcels with optional static obstacle grid, repulsion and local velocity averaging.

`liquid_fields.particle_step(positions, velocities, field, dt, *, obstacles=None, radius=0.02, separation=1.0, viscosity=0.25, follow=1.0)`

- Required names • positions, velocities, field, dt
- Result • Tuple (updated positions, velocities), closed domain and static obstacles; not calibrated SPH.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `positions` • N x D positions, 1..10000
- `velocities` • Same-shape velocities in coordinate units/s
- `field` • Component-last aligned velocity Field
- `dt` • 0<dt<=1 seconds
- `obstacles` • Boolean obstacle mask matching spatial grid • `{"default_expression": "None"}`
- `radius` • Positive neighbor radius • `{"default_expression": "0.02"}`
- `separation` • Nonnegative repulsion coefficient • `{"default_expression": "1.0"}`
- `viscosity` • 0..1 local velocity averaging • `{"default_expression": "0.25"}`
- `follow` • 0..1 flow-follow factor • `{"default_expression": "1.0"}`

### `amt.liquid_fields.path_velocity`

Periodic UV local velocity in metres per second, dependent on fluid properties.

`liquid_fields.path_velocity(size, phase, physical, seed=0)`

- Required names • size, phase, physical
- Result • HxWx2 periodic UV velocity grid in m/s (row/lateral and longitudinal components).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `size` • Grid edge 2..1024
- `phase` • Finite normalized phase, wraps modulo 1
- `physical` • Validated physical properties
- `seed` • Deterministic seed • `{"default_expression": "0"}`

## amt.lookdev

### `amt.lookdev.assembly`

Inspect declared directional joints and part visibility with the same camera and z-buffer as Lookdev.

`lookdev.assembly(parts, links=(), *, views=((0, 0, 1), (1, 0, 0), (0.8, 0.55, 1)), size=96, tolerance=0.0002)`

- Required names • parts
- Result • Inspect declared directional joints and part visibility with the same camera and z-buffer as Lookdev.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `parts` • Rest-space pieces or named meshes in one common frame
- `links` • Declared ordered pairs of part IDs, upper then lower • `{"default_expression": "()"}`
- `views` • Directions from centre toward camera • `{"default_expression": "((0, 0, 1), (1, 0, 0), (0.8, 0.55, 1))"}`
- `size` • Square viewport width in pixels • `{"default_expression": "96"}`
- `tolerance` • Allowed relative balance error or joint tolerance in metres • `{"default_expression": "0.0002"}`

### `amt.lookdev.render`

Preview a static opaque GLB, Mesh or list of (Mesh, material) pairs in perspective. See docs/MODELING.md.

`lookdev.render(source, out=None, views=((0.8, 0.55, 1),), size=384, mode='beauty', focus=None, zoom=1)`

- Required names • source
- Result • PIL RGB image, optionally also written to PNG.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Opaque static GLB path, Mesh or mesh-material list
- `out` • Optional new PNG path • `{"default_expression": "None"}`
- `views` • List of named views or XYZ eye directions • `{"default_expression": "((0.8, 0.55, 1),)"}`
- `size` • Square image size in pixels • `{"default_expression": "384", "bounds": {"min": 64, "max": 1536}, "scalar_type": "integer"}`
- `mode` • Operation mode, see guide • `{"default_expression": "'beauty'", "choices": ["beauty", "clay", "normal", "material", "uv", "roughness", "silhouette", "contact", "intersection"]}`
- `focus` • Optional XYZ camera target • `{"default_expression": "None"}`
- `zoom` • Positive framing multiplier • `{"default_expression": "1"}`

## amt.material_bake

### `amt.material_bake.bake_ao`

Build via manifest recipe texture.bake_ao. material bake.bake ao

`material_bake.bake_ao(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of material_bake.bake_ao. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.material_blender_bridge

### `amt.material_blender_bridge.ao`

material blender bridge.ao

`material_blender_bridge.ao(dest, p)`

- Required names • dest, p
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `dest` • dest (positional_or_keyword, required)
- `p` • Recipe parameters or module-local input

### `amt.material_blender_bridge.clear`

material blender bridge.clear

`material_blender_bridge.clear()`

- Required names • none declared
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.material_blender_bridge.render_with_fallback`

material blender bridge.render with fallback

`material_blender_bridge.render_with_fallback(scene)`

- Required names • scene
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `scene` • scene (positional_or_keyword, required)

### `amt.material_blender_bridge.swatch`

material blender bridge.swatch

`material_blender_bridge.swatch(dest, p)`

- Required names • dest, p
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `dest` • dest (positional_or_keyword, required)
- `p` • Recipe parameters or module-local input

## amt.material_composite

### `amt.material_composite.layered`

Build via manifest recipe material.layered. material composite.layered

`material_composite.layered(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of material_composite.layered. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.material_composite.mask_field`

Select uniform, noise or licensed image mask deliberately, maintain normalized scalar semantics and intended coverage; inspect scale and boundary transitions.

`material_composite.mask_field(ctx, p, n)`

- Required names • ctx, p, n
- Result • Tuple (scalar 0..1 mask array, generation/source description).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context for licensed sources
- `p` • Mask parameter dict
- `n` • Square resolution

### `amt.material_composite.photo`

Build via manifest recipe material.photo. material composite.photo

`material_composite.photo(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of material_composite.photo. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.material_composite.read_square`

material composite.read square

`material_composite.read_square(ctx, file, n, mode)`

- Required names • ctx, file, n, mode
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `file` • file (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `mode` • mode (positional_or_keyword, required)

### `amt.material_composite.seamless`

Shift seam to center, blend with original in a cross-shaped band.

`material_composite.seamless(a, fraction)`

- Required names • a, fraction
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `fraction` • fraction (positional_or_keyword, required)

### `amt.material_composite.size`

material composite.size

`material_composite.size(p)`

- Required names • p
- Result • Implementation helper. Source return evidence: call integer
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input

## amt.material_diagnostics

### `amt.material_diagnostics.comparison_preview`

Compare source and candidate diagnostic lighting at common scale; not target IBL, displacement or quality certification.

`material_diagnostics.comparison_preview(source, source_meta, target, target_meta, out, size=224)`

- Required names • source, source_meta, target, target_meta, out
- Result • Same-lighting comparison report and image.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source asset directory
- `source_meta` • Source metadata
- `target` • Target directory
- `target_meta` • Target metadata
- `out` • Fresh image path
- `size` • Preview resolution • `{"default_expression": "224"}`

### `amt.material_diagnostics.load_maps`

material diagnostics.load maps

`material_diagnostics.load_maps(base, meta)`

- Required names • base, meta
- Result • Implementation helper. Source return evidence: name maps
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `base` • base (positional_or_keyword, required)
- `meta` • meta (positional_or_keyword, required)

### `amt.material_diagnostics.sample`

material diagnostics.sample

`material_diagnostics.sample(a, u, v)`

- Required names • a, u, v
- Result • Implementation helper. Source return evidence: call np.stack
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `u` • u (positional_or_keyword, required)
- `v` • v (positional_or_keyword, required)

### `amt.material_diagnostics.seam_metrics`

Compare adjacent edge and interior differences; descriptive not proof of seamless tile; inspect actual repeated render.

`material_diagnostics.seam_metrics(maps)`

- Required names • maps
- Result • Per-channel X/Y edge steps and interior ratios.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `maps` • Mapping channel names to scalar or component-last arrays

### `amt.material_diagnostics.shade`

material diagnostics.shade

`material_diagnostics.shade(rgb, orm, n)`

- Required names • rgb, orm, n
- Result • Implementation helper. Source return evidence: call linear_to_srgb
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rgb` • rgb (positional_or_keyword, required)
- `orm` • orm (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)

### `amt.material_diagnostics.surface_preview`

Generate CPU diagnostic sphere from actual opaque maps; fresh output; not IBL or target lighting; inspect tiling separately.

`material_diagnostics.surface_preview(base, meta, out, size=288)`

- Required names • base, meta, out
- Result • CPU PBR diagnostic report and image.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `base` • Asset directory
- `meta` • Material metadata
- `out` • Fresh image path
- `size` • Preview resolution • `{"default_expression": "288"}`

## amt.material_fields

### `amt.material_fields.Surface`

Represent aligned linear color and scalar material fields, optional physical height/normal; preserve shared shape, units and role semantics.

`material_fields.Surface(color, roughness, metallic, ao, height=None, normal=None)`

- Required names • color, roughness, metallic, ao
- Result • Surface container with corresponding channel grids.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `color` • HxWx3 linear RGB
- `roughness` • HxW roughness
- `metallic` • HxW metallic
- `ao` • HxW AO
- `height` • Optional HxW height metres • `{"default_expression": "None"}`
- `normal` • Optional HxWx3 signed tangent normals • `{"default_expression": "None"}`

### `amt.material_fields.Surface.publish`

Publish validated material fields using managed Context and explicit tile scale/provenance; height is auxiliary, not auto-displacement; audit exported maps.

`material_fields.publish(ctx, tile, provenance, *, include_normal=True, include_height=True, alpha=None, alpha_mode='OPAQUE', alpha_cutoff=0.5, **extra)`

- Required names • ctx, tile, provenance
- Result • Material metadata; writes encoded maps to ctx.output.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `tile` • Positive physical tile width metres
- `provenance` • Provenance dictionary
- `include_normal` • Write normal flag • `{"default_expression": "True"}`
- `include_height` • Write height flag • `{"default_expression": "True"}`
- `alpha` • Optional HxW opacity • `{"default_expression": "None"}`
- `alpha_mode` • OPAQUE/MASK/BLEND • `{"default_expression": "'OPAQUE'"}`
- `alpha_cutoff` • Alpha cutoff • `{"default_expression": "0.5"}`
- `extra` • Additional metadata keys

### `amt.material_fields.as_image`

material fields.as image

`material_fields.as_image(a)`

- Required names • a
- Result • Implementation helper. Source return evidence: call Image.fromarray
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)

### `amt.material_fields.height_normal`

Use physical height in metres and physical tile dimension, wrapped derivatives; inspect normal +Y orientation and source seams.

`material_fields.height_normal(h, tile, *, boundary='grid-wrap')`

- Required names • h, tile
- Result • HxWx3 unit signed tangent normal; +Y convention.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `h` • Finite HxW physical height in metres
- `tile` • Positive physical tile width metres
- `boundary` • grid-wrap periodic or nearest nonperiodic derivative • `{"default_expression": "'grid-wrap'", "choices": ["grid-wrap", "nearest"]}`

### `amt.material_fields.linear_to_srgb`

Encode linear color for final color texture only; preserve data channels in linear space and inspect clipping.

`material_fields.linear_to_srgb(v)`

- Required names • v
- Result • sRGB-encoded scalar/array.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `v` • Scalar/array in linear color, clipped 0..1

### `amt.material_fields.normalized`

material fields.normalized

`material_fields.normalized(a)`

- Required names • a
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)

### `amt.material_fields.periodic_noise`

material fields.periodic noise

`material_fields.periodic_noise(rng, n, sy, sx=None)`

- Required names • rng, n, sy
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `sy` • sy (positional_or_keyword, required)
- `sx` • sx (positional_or_keyword, optional) • `{"default_expression": "None"}`

### `amt.material_fields.read_material`

Resolve declared material from Context at required size; check tile compatibility and physical height availability before blending.

`material_fields.read_material(ctx, name, n)`

- Required names • ctx, name, n
- Result • Tuple (resampled linear Surface, source metadata).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Context with declared material dependency
- `name` • Dependency ID
- `n` • Square target resolution

### `amt.material_fields.save_height`

Save physical linear uint16 height and keep returned encoding endpoints; don't use as sRGB or lose metadata.

`material_fields.save_height(path, h)`

- Required names • path, h
- Result • 16-bit linear encoded height metadata with min/max metres; writes PNG.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Output PNG Path
- `h` • Finite height grid in metres

### `amt.material_fields.smoothstep`

material fields.smoothstep

`material_fields.smoothstep(lo, hi, v)`

- Required names • lo, hi, v
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `lo` • lo (positional_or_keyword, required)
- `hi` • hi (positional_or_keyword, required)
- `v` • v (positional_or_keyword, required)

### `amt.material_fields.srgb_to_linear`

Decode normalized sRGB color before blending; don't gamma-convert ORM, normal, masks or height as color.

`material_fields.srgb_to_linear(v)`

- Required names • v
- Result • Linear color scalar/array.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `v` • Scalar/array in sRGB 0..1, clipped

## amt.material_optimize

### `amt.material_optimize.actual_roles`

material optimize.actual roles

`material_optimize.actual_roles(meta)`

- Required names • meta
- Result • Implementation helper. Source return evidence: ListComp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `meta` • meta (positional_or_keyword, required)

### `amt.material_optimize.copy_or_compact`

Keep the original if recompression is not smaller, or metadata exists.

`material_optimize.copy_or_compact(src, dst)`

- Required names • src, dst
- Result • Implementation helper. Source return evidence: NoneType
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `src` • src (positional_or_keyword, required)
- `dst` • dst (positional_or_keyword, required)

### `amt.material_optimize.optimize_material`

Recipe adapter for coherent map processing; keep role and physical encoding contract; prefer material.optimize for managed delivery.

`material_optimize.optimize_material(ctx, p)`

- Required names • ctx, p
- Result • Optimized material metadata and candidate files.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `p` • material optimization recipe params

### `amt.material_optimize.role_paths`

material optimize.role paths

`material_optimize.role_paths(meta)`

- Required names • meta
- Result • Implementation helper. Source return evidence: keys 
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `meta` • meta (positional_or_keyword, required)

## amt.material_preview

### `amt.material_preview.render_material`

Use a real material directory and a fresh output outside the managed build. Compare sphere and plane using identical UV repeats and lighting.

`material_preview.render_material(source, target, blender=None, resolution=384, samples=16, *, shape='sphere', repeats=1, light_angle=0)`

- Required names • source, target
- Result • Blender material preview report and image.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source material directory
- `target` • Fresh image path
- `blender` • Optional Blender executable • `{"default_expression": "None"}`
- `resolution` • Resolution • `{"default_expression": "384", "bounds": {"min": 128, "max": 2048}}`
- `samples` • Render sample count • `{"default_expression": "16", "bounds": {"min": 1, "max": 128}}`
- `shape` • Preview sphere/plane etc. • `{"default_expression": "'sphere'", "choices": ["sphere", "plane"]}`
- `repeats` • Tile repeat count • `{"default_expression": "1", "bounds": {"min": 1, "max": 8}}`
- `light_angle` • Light angle degrees • `{"default_expression": "0", "bounds": {"max": 360}}`

## amt.materials

### `amt.materials.img`

materials.img

`materials.img(path, mode, size)`

- Required names • path, mode, size
- Result • Implementation helper. Source return evidence: call im.convert(mode).resize
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • path (positional_or_keyword, required)
- `mode` • mode (positional_or_keyword, required)
- `size` • Square viewport width in pixels

### `amt.materials.maps`

materials.maps

`materials.maps(ctx, base, rough, metal, ao, normal, alpha='OPAQUE', cutoff=0.5)`

- Required names • ctx, base, rough, metal, ao, normal
- Result • Implementation helper. Source return evidence: keys 'type', 'maps', 'color_space', 'orm_channels', 'alpha_mode', 'alpha_cutoff', 'size'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `base` • base (positional_or_keyword, required)
- `rough` • rough (positional_or_keyword, required)
- `metal` • metal (positional_or_keyword, required)
- `ao` • ao (positional_or_keyword, required)
- `normal` • normal (positional_or_keyword, required)
- `alpha` • alpha (positional_or_keyword, optional) • `{"default_expression": "'OPAQUE'"}`
- `cutoff` • cutoff (positional_or_keyword, optional) • `{"default_expression": "0.5"}`

### `amt.materials.normal_from_height`

Use aligned scalar height and deliberate relative strength; not calibrated physical relief; material_fields.height_normal for metric height.

`materials.normal_from_height(height, strength)`

- Required names • height, strength
- Result • PIL RGB encoded normal image.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `height` • 2D height samples
- `strength` • Relative normal strength

### `amt.materials.procedural`

Build via manifest recipe material.procedural. materials.procedural

`materials.procedural(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of materials.procedural. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.materials.renormalize_normal`

Renormalize filtered tangent-space normal image; verify convention and vector direction; do not treat as ordinary color.

`materials.renormalize_normal(im)`

- Required names • im
- Result • PIL normalized RGB normal image.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `im` • PIL encoded RGB normal map

### `amt.materials.save`

materials.save

`materials.save(im, path)`

- Required names • im, path
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `im` • im (positional_or_keyword, required)
- `path` • path (positional_or_keyword, required)

### `amt.materials.source`

Build via manifest recipe material.pbr. materials.source

`materials.source(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of materials.source. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.media_comparison

### `amt.media_comparison.audio`

media comparison.audio

`media_comparison.audio(before, after, out)`

- Required names • before, after, out
- Result • Implementation helper. Source return evidence: keys 'before_decoded_frames', 'after_decoded_frames', 'same_sample_grid', 'decoded_sample_exact', 'unaligned_rms_error', 'limitations'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `before` • before (positional_or_keyword, required)
- `after` • after (positional_or_keyword, required)
- `out` • out (positional_or_keyword, required)

### `amt.media_comparison.audio_data`

media comparison.audio data

`media_comparison.audio_data(path)`

- Required names • path
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • path (positional_or_keyword, required)

### `amt.media_comparison.images`

media comparison.images

`media_comparison.images(before, after, out)`

- Required names • before, after, out
- Result • Implementation helper. Source return evidence: keys 'same_dimensions_and_mode', 'pixel_exact', 'limitations'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `before` • before (positional_or_keyword, required)
- `after` • after (positional_or_keyword, required)
- `out` • out (positional_or_keyword, required)

## amt.mesh_tools

### `amt.mesh_tools.annulus`

Use compatible outer/inner loops for closed ring, inspect winding and wall thickness; use CAD for general Boolean holes.

`mesh_tools.annulus(outer, inner, height, tile=1)`

- Required names • outer, inner, height
- Result • Extruded annular mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `outer` • Outer 2D contour
- `inner` • Inner matched 2D contour
- `height` • Extrusion height • `{"bounds": {"min": 0.001, "max": 1000}, "scalar_type": "number"}`
- `tile` • Physical UV repeat • `{"default_expression": "1", "bounds": {"min": 0.001, "max": 1000}, "scalar_type": "number"}`

### `amt.mesh_tools.prism`

Extrude simple profile at actual height and tile scale; check end caps and side UVs; not CAD Boolean solver.

`mesh_tools.prism(poly, height, tile=1)`

- Required names • poly, height
- Result • Triangulated extruded prism mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `poly` • Simple 2D polygon
- `height` • Extrusion height • `{"bounds": {"min": 0.001, "max": 1000}, "scalar_type": "number"}`
- `tile` • Physical UV repeat • `{"default_expression": "1", "bounds": {"min": 0.001, "max": 1000}, "scalar_type": "number"}`

### `amt.mesh_tools.triangulate`

Supply simple planar polygon in intended order, reject self-intersecting or degenerate input; check generated winding.

`mesh_tools.triangulate(poly)`

- Required names • poly
- Result • Tuple (cleaned polygon, face indices).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `poly` • Simple planar polygon, no crossing edges

## amt.model_output

### `amt.model_output.publish_parts`

levels: list of lists of (name, Mesh, material spec, local translation).

`model_output.publish_parts(ctx, params, levels, sockets=None, extra=None, double_sided_parts=(), tangent_parts=(), instances=None)`

- Required names • ctx, params, levels
- Result • Implementation helper. Source return evidence: keys 'type', 'file', 'units', 'up', 'front', 'handedness', 'origin', 'bounds', 'metrics', 'rest_pose_only', 'lods', 'lod_total_triangles', 'sockets'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `params` • params (positional_or_keyword, required)
- `levels` • levels (positional_or_keyword, required)
- `sockets` • sockets (positional_or_keyword, optional) • `{"default_expression": "None"}`
- `extra` • extra (positional_or_keyword, optional) • `{"default_expression": "None"}`
- `double_sided_parts` • double_sided_parts (positional_or_keyword, optional) • `{"default_expression": "()"}`
- `tangent_parts` • tangent_parts (positional_or_keyword, optional) • `{"default_expression": "()"}`
- `instances` • instances (positional_or_keyword, optional) • `{"default_expression": "None"}`

## amt.modeling_backend

### `amt.modeling_backend.boolean`

Build via manifest recipe model.boolean. modeling backend.boolean

`modeling_backend.boolean(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of modeling_backend.boolean. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.modeling_backend.lod`

Build via manifest recipe model.lod. modeling backend.lod

`modeling_backend.lod(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of modeling_backend.lod. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.modeling_backend.normal_bake`

Build via manifest recipe texture.bake_normal. modeling backend.normal bake

`modeling_backend.normal_bake(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of modeling_backend.normal_bake. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.modeling_backend.primitive`

modeling backend.primitive

`modeling_backend.primitive(p)`

- Required names • p
- Result • Implementation helper. Source return evidence: name out
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input

### `amt.modeling_backend.source`

modeling backend.source

`modeling_backend.source(ctx, p, key='source')`

- Required names • ctx, p
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input
- `key` • key (positional_or_keyword, optional) • `{"default_expression": "'source'"}`

## amt.modeling_bridge

### `amt.modeling_bridge.activate`

modeling bridge.activate

`modeling_bridge.activate(o)`

- Required names • o
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `o` • o (positional_or_keyword, required)

### `amt.modeling_bridge.boolean`

modeling bridge.boolean

`modeling_bridge.boolean(dest, p)`

- Required names • dest, p
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `dest` • dest (positional_or_keyword, required)
- `p` • Recipe parameters or module-local input

### `amt.modeling_bridge.clear`

modeling bridge.clear

`modeling_bridge.clear()`

- Required names • none declared
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.modeling_bridge.export`

modeling bridge.export

`modeling_bridge.export(path, selected=False)`

- Required names • path
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • path (positional_or_keyword, required)
- `selected` • selected (positional_or_keyword, optional) • `{"default_expression": "False"}`

### `amt.modeling_bridge.lod`

modeling bridge.lod

`modeling_bridge.lod(dest, p)`

- Required names • dest, p
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `dest` • dest (positional_or_keyword, required)
- `p` • Recipe parameters or module-local input

### `amt.modeling_bridge.normal_bake`

modeling bridge.normal bake

`modeling_bridge.normal_bake(dest, p)`

- Required names • dest, p
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `dest` • dest (positional_or_keyword, required)
- `p` • Recipe parameters or module-local input

### `amt.modeling_bridge.primitive`

modeling bridge.primitive

`modeling_bridge.primitive(p)`

- Required names • p
- Result • Implementation helper. Source return evidence: name o
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input

## amt.models

### `amt.models.assembly`

Build via manifest recipe model.assembly. models.assembly

`models.assembly(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of models.assembly. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.models.b`

models.b

`models.b(name, size, pos, mat, bevel=0.004)`

- Required names • name, size, pos, mat
- Result • Implementation helper. Source return evidence: call part
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • name (positional_or_keyword, required)
- `size` • Square viewport width in pixels
- `pos` • pos (positional_or_keyword, required)
- `mat` • mat (positional_or_keyword, required)
- `bevel` • bevel (positional_or_keyword, optional) • `{"default_expression": "0.004"}`

### `amt.models.c`

models.c

`models.c(name, r, h, pos, mat)`

- Required names • name, r, h, pos, mat
- Result • Implementation helper. Source return evidence: call part
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • name (positional_or_keyword, required)
- `r` • r (positional_or_keyword, required)
- `h` • h (positional_or_keyword, required)
- `pos` • pos (positional_or_keyword, required)
- `mat` • mat (positional_or_keyword, required)

### `amt.models.material`

models.material

`models.material(ctx, value)`

- Required names • ctx, value
- Result • Implementation helper. Source return evidence: call dict, keys 'name', 'color', 'roughness', 'metallic', 'alpha_mode', 'alpha_cutoff', name value
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `value` • value (positional_or_keyword, required)

### `amt.models.part`

models.part

`models.part(name, shape, position, mat, **kw)`

- Required names • name, shape, position, mat
- Result • Implementation helper. Source return evidence: call dict
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • name (positional_or_keyword, required)
- `shape` • shape (positional_or_keyword, required)
- `position` • position (positional_or_keyword, required)
- `mat` • mat (positional_or_keyword, required)
- `kw` • kw (var_keyword, optional)

### `amt.models.pipe`

Build via manifest recipe model.pipe. models.pipe

`models.pipe(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of models.pipe. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.models.prop`

Build via manifest recipe model.prop. models.prop

`models.prop(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of models.prop. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.motion_authoring

### `amt.motion_authoring.blend`

Blend compatible TRS sample arrays using correct weight/path/mode; additive rotation rest-relative, positive scale; inspect transition endpoints.

`motion_authoring.blend(current, target, base, weight, path, mode)`

- Required names • current, target, base, weight, path, mode
- Result • Blended local TRS array, quaternion aware.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `current` • Current value array
- `target` • Target array
- `base` • Base/rest array
- `weight` • Blend weight
- `path` • TRS path
- `mode` • Blend mode

### `amt.motion_authoring.compose`

Recipe adapter for baked local TRS layers; prefer animation.compose; check masks, transition edges and source clip support.

`motion_authoring.compose(ctx, p)`

- Required names • ctx, p
- Result • Baked animation model metadata; writes GLB.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `p` • Motion composition parameters

### `amt.motion_authoring.constrain`

Recipe adapter for supported direct two-bone IK; use animation.constrain; check reachable targets and sampled contact error.

`motion_authoring.constrain(ctx, p)`

- Required names • ctx, p
- Result • Constrained sampled motion metadata; writes GLB.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `p` • Two-bone constraint recipe parameters

### `amt.motion_authoring.finish`

motion authoring.finish

`motion_authoring.finish(ctx, w, prov, p, extra)`

- Required names • ctx, w, prov, p, extra
- Result • Implementation helper. Source return evidence: name meta
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `w` • w (positional_or_keyword, required)
- `prov` • prov (positional_or_keyword, required)
- `p` • Recipe parameters or module-local input
- `extra` • extra (positional_or_keyword, required)

### `amt.motion_authoring.grid`

Build bounded bake sample grid including meaningful source/envelope keys; don't mistake sampled coverage for continuous guarantee.

`motion_authoring.grid(duration, fps, extra=())`

- Required names • duration, fps
- Result • Sorted bake sample time grid.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `duration` • Duration seconds
- `fps` • Target FPS • `{"unit_hint": "Hz"}`
- `extra` • Extra key times • `{"default_expression": "()"}`

### `amt.motion_authoring.rest`

motion authoring.rest

`motion_authoring.rest(d, n, path)`

- Required names • d, n, path
- Result • Implementation helper. Source return evidence: call np.asarray
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `d` • d (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `path` • path (positional_or_keyword, required)

## amt.motion_quality

### `amt.motion_quality.motion_preview`

Generate diagnostic wireframe GIF from supported sampled poses; fresh path; not PBR, animation playback timing or artistic approval.

`motion_quality.motion_preview(path, selector, out, nodes=(), samples=32)`

- Required names • path, selector, out
- Result • Sampled wireframe motion preview report.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • GLB path
- `selector` • Clip selector
- `out` • Fresh image path
- `nodes` • Optional node names • `{"default_expression": "()"}`
- `samples` • Sample count • `{"default_expression": "32", "bounds": {"min": 2, "max": 48}, "scalar_type": "integer"}`

### `amt.motion_quality.review_motion`

Sample selected clip/nodes and explicit checks; use higher samples for fast motion, not proof of continuous collision; inspect threshold failures.

`motion_quality.review_motion(path, selector, checks=(), samples=61, nodes=())`

- Required names • path, selector
- Result • Sampled trajectories, measurements and check results.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • GLB path
- `selector` • Clip name/#index
- `checks` • Authored check specifications • `{"default_expression": "()"}`
- `samples` • Sample count • `{"default_expression": "61", "bounds": {"min": 2, "max": 121}, "scalar_type": "integer"}`
- `nodes` • Optional node names • `{"default_expression": "()"}`

### `amt.motion_quality.trajectory_preview`

Draw diagnostic XY/XZ traces from measured report; controlled fresh path; plot not a motion simulation.

`motion_quality.trajectory_preview(report, out)`

- Required names • report, out
- Result • Writes trajectory visualization, no return value.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `report` • Motion review report
- `out` • Fresh image path

### `amt.motion_quality.vec_target`

motion quality.vec target

`motion_quality.vec_target(check)`

- Required names • check
- Result • Implementation helper. Source return evidence: call vec
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `check` • check (positional_or_keyword, required)

## amt.nature

### `amt.nature.curve`

nature.curve

`nature.curve(a, b, bend, steps)`

- Required names • a, b, bend, steps
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `b` • b (positional_or_keyword, required)
- `bend` • bend (positional_or_keyword, required)
- `steps` • Integer number of time bins from 1 to 256

### `amt.nature.curved_tube`

Closed tapered sweep with transported frames, UV seam and separate cap normals.

`nature.curved_tube(path, radii, sides=10, tile=1)`

- Required names • path, radii
- Result • Implementation helper. Source return evidence: call Mesh(np.array(v), np.array(n), np.array(uv), np.array(f)).validate
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • path (positional_or_keyword, required)
- `radii` • radii (positional_or_keyword, required)
- `sides` • integer(sides, 'sides', 5, 64) • `{"default_expression": "10", "bounds": {"min": 5, "max": 64}, "scalar_type": "integer"}`
- `tile` • number(tile, 'tile', 0.001, 100) • `{"default_expression": "1", "bounds": {"min": 0.001, "max": 100}, "scalar_type": "number"}`

### `amt.nature.fern`

Build via manifest recipe model.fern. nature.fern

`nature.fern(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of nature.fern. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.nature.foliage_leaf`

One curved mesh; glTF doubleSided handles backfaces without duplicate geometry.

`nature.foliage_leaf(a, d, width, length, detail=0)`

- Required names • a, d, width, length
- Result • Implementation helper. Source return evidence: call mesh_from_arrays
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `d` • d (positional_or_keyword, required)
- `width` • width (positional_or_keyword, required)
- `length` • length (positional_or_keyword, required)
- `detail` • detail (positional_or_keyword, optional) • `{"default_expression": "0"}`

### `amt.nature.fungus`

Build via manifest recipe model.fungus. nature.fungus

`nature.fungus(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of nature.fungus. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.nature.needle_spray`

Four pointed, divergent needle strips per spray; two in reduced LOD.

`nature.needle_spray(a, d, width, length, detail=0)`

- Required names • a, d, width, length
- Result • Implementation helper. Source return evidence: call combine
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `d` • d (positional_or_keyword, required)
- `width` • width (positional_or_keyword, required)
- `length` • length (positional_or_keyword, required)
- `detail` • detail (positional_or_keyword, optional) • `{"default_expression": "0"}`

### `amt.nature.tree`

Build via manifest recipe model.tree. nature.tree

`nature.tree(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of nature.tree. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.nature.unit`

nature.unit

`nature.unit(v)`

- Required names • v
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `v` • v (positional_or_keyword, required)

## amt.optimization_review

### `amt.optimization_review.inventory`

Find duplicate bytes and optimization evidence from verified output; do not delete tracked data or confuse identical bytes with interchangeable semantics.

`optimization_review.inventory(root)`

- Required names • root
- Result • Asset byte and duplicate file inventory, technical metrics.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `root` • Verified build directory

## amt.organic

### `amt.organic.combine`

organic.combine

`organic.combine(meshes)`

- Required names • meshes
- Result • Implementation helper. Source return evidence: call Mesh(np.concatenate([m.positions for m in meshes]), np.concatenate([m.normals for m in mes
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `meshes` • meshes (positional_or_keyword, required)

### `amt.organic.icosphere`

organic.icosphere

`organic.icosphere(level)`

- Required names • level
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `level` • level (positional_or_keyword, required)

### `amt.organic.leaf`

organic.leaf

`organic.leaf(a, d, width, length)`

- Required names • a, d, width, length
- Result • Implementation helper. Source return evidence: call Mesh(np.vstack([v, v]), np.vstack([m.normals, -m.normals]), np.vstack([uv, uv]), np.vstack
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `d` • d (positional_or_keyword, required)
- `width` • width (positional_or_keyword, required)
- `length` • length (positional_or_keyword, required)

### `amt.organic.rock`

Build via manifest recipe model.rock. organic.rock

`organic.rock(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of organic.rock. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.organic.rock_mesh`

organic.rock mesh

`organic.rock_mesh(level, size, seed, roughness, faceted, normalization=None)`

- Required names • level, size, seed, roughness, faceted
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `level` • level (positional_or_keyword, required)
- `size` • Square viewport width in pixels
- `seed` • seed (positional_or_keyword, required)
- `roughness` • roughness (positional_or_keyword, required)
- `faceted` • faceted (positional_or_keyword, required)
- `normalization` • normalization (positional_or_keyword, optional) • `{"default_expression": "None"}`

### `amt.organic.stem`

organic.stem

`organic.stem(a, b, r0, r1, segments)`

- Required names • a, b, r0, r1, segments
- Result • Implementation helper. Source return evidence: call m.rotated(np.column_stack([x, y, z])).moved
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `b` • b (positional_or_keyword, required)
- `r0` • r0 (positional_or_keyword, required)
- `r1` • r1 (positional_or_keyword, required)
- `segments` • segments (positional_or_keyword, required)

### `amt.organic.vegetation`

Build via manifest recipe model.vegetation. organic.vegetation

`organic.vegetation(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of organic.vegetation. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.organic_authoring

### `amt.organic_authoring.audit_organic`

organic authoring.audit organic

`organic_authoring.audit_organic(base, meta)`

- Required names • base, meta
- Result • Implementation helper. Source return evidence: keys 'levels', 'junctions'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `base` • base (positional_or_keyword, required)
- `meta` • meta (positional_or_keyword, required)

### `amt.organic_authoring.dependency_issues`

Check explicit material dependencies without opening input files.

`organic_authoring.dependency_issues(params, declared)`

- Required names • params, declared
- Result • Implementation helper. Source return evidence: List, name issues
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `params` • params (positional_or_keyword, required)
- `declared` • declared (positional_or_keyword, required)

### `amt.organic_authoring.organic`

Recipe adapter; prefer model.organic manifest for limits, materials and LOD publication; verify overlaps and shape.

`organic_authoring.organic(ctx, p)`

- Required names • ctx, p
- Result • Generated organic model metadata; writes model.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `p` • Organic curve/profile/part recipe parameters

## amt.organic_geometry

### `amt.organic_geometry.Curve`

Create curve with distinct points and nondegenerate up reference; sample to check twist and curvature; no global intersection guarantee.

`organic_geometry.Curve(points, up)`

- Required names • points, up
- Result • Sampled spline and approximate arc-length curve object.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • Distinct 3D control points
- `up` • Reference up vector

### `amt.organic_geometry.Curve.frame`

Evaluate normalized curve parameter within 0..1; returned position, tangent, U, V are local geometric basis, not global pose; inspect consistency at bends.

`organic_geometry.frame(t)`

- Required names • t
- Result • Tuple (center, tangent, up, cross axis).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `t` • Normalized spline parameter

### `amt.organic_geometry.Curve.sample`

Choose segment count for approximate equal arc-length samples; retains endpoints, not exact error bound; use enough samples for narrow shape features.

`organic_geometry.sample(n)`

- Required names • n
- Result • n+1 approximate arc-length-spaced spline parameters.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `n` • Positive longitudinal segment count

### `amt.organic_geometry.Profile`

Use positive dimensions with full normalized span; choose knots that can be resolved by output sampling; verify taper.

`organic_geometry.Profile(values, dim, label)`

- Required names • values, dim, label
- Result • Interpolating profile object.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `values` • Authored profile key values
- `dim` • Component dimension
- `label` • Diagnostic label

### `amt.organic_geometry.Profile.__call__`

Evaluate positive PCHIP dimensions at normalized t within authored interval; do not extrapolate or assume uniform sampling preserves narrow knots.

`organic_geometry.__call__(t)`

- Required names • t
- Result • Interpolated profile values.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `t` • Normalized parameter or compatible array

### `amt.organic_geometry.attach_frame`

Compute approximate frame on parent analytic surface; verify sampled join and orientation; not physical collision constraint.

`organic_geometry.attach_frame(parent, t, angle, inset)`

- Required names • parent, t, angle, inset
- Result • Tuple (position, orientation matrix).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `parent` • Parent analytic surface
- `t` • Normalized attachment parameter
- `angle` • Angle around parent
- `inset` • Inset distance

### `amt.organic_geometry.ribbon`

Build thin zero-thickness curved sheet, choose across and longitudinal samples; assign double-sided material and inspect edge silhouette.

`organic_geometry.ribbon(curve, profile, steps, across, camber, edge_wave)`

- Required names • curve, profile, steps, across, camber, edge_wave
- Result • Open sheet mesh, no thickness.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `curve` • Curve
- `profile` • Width profile
- `steps` • Longitudinal segments
- `across` • Across segments
- `camber` • Camber
- `edge_wave` • Edge wave amplitude/control

### `amt.organic_geometry.ridge_factor`

organic geometry.ridge factor

`organic_geometry.ridge_factor(theta, t, ridges)`

- Required names • theta, t, ridges
- Result • Implementation helper. Source return evidence: call np.ones, BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `theta` • theta (positional_or_keyword, required)
- `t` • t (positional_or_keyword, required)
- `ridges` • ridges (positional_or_keyword, required)

### `amt.organic_geometry.stable_rng`

organic geometry.stable rng

`organic_geometry.stable_rng(seed, name)`

- Required names • seed, name
- Result • Implementation helper. Source return evidence: call np.random.default_rng
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `seed` • seed (positional_or_keyword, required)
- `name` • name (positional_or_keyword, required)

### `amt.organic_geometry.sweep`

Create individually capped curved elliptical volume; choose sides/steps to resolve ridges and normals; not welded branching geometry.

`organic_geometry.sweep(curve, profile, steps, sides, ridges=None)`

- Required names • curve, profile, steps, sides
- Result • Capped curved volume mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `curve` • Curve
- `profile` • Cross-section profile
- `steps` • Longitudinal segments
- `sides` • Radial sides
- `ridges` • Optional ridge controls • `{"default_expression": "None"}`

### `amt.organic_geometry.transport`

Shortest rotation from unit a to unit b, without a Frenet inflection flip.

`organic_geometry.transport(u, a, b)`

- Required names • u, a, b
- Result • Implementation helper. Source return evidence: call unit
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `u` • u (positional_or_keyword, required)
- `a` • a (positional_or_keyword, required)
- `b` • b (positional_or_keyword, required)

### `amt.organic_geometry.unit`

organic geometry.unit

`organic_geometry.unit(v)`

- Required names • v
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `v` • v (positional_or_keyword, required)

## amt.particles

### `amt.particles.ParticleSet`

Mutable structure of arrays. Time is absolute, birth inclusive, death exclusive. See docs/PARTICLES.md.

`particles.ParticleSet(position, velocity=(0, 0, 0), birth=0, lifetime=1, **attrs)`

- Required names • position
- Result • Mutable ParticleSet with numeric channels.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `position` • World XYZ in metres, Nx3 for a set
- `velocity` • XYZ velocity in m/s, one or per point • `{"default_expression": "(0, 0, 0)"}`
- `birth` • Spawn seconds, scalar or per point • `{"default_expression": "0"}`
- `lifetime` • Lifetime seconds, scalar or per point • `{"default_expression": "1"}`
- `attrs` • Custom numeric attributes

### `amt.particles.ParticleSet.age`

particles.ParticleSet.age

`particles.ParticleSet.age(self)`

- Required names • none declared
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.particles.ParticleSet.alive`

particles.ParticleSet.alive

`particles.ParticleSet.alive(self)`

- Required names • none declared
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.particles.ParticleSet.attribute`

Add or replace a numeric custom channel. One row per particle or a scalar. See docs/PARTICLES.md.

`particles.ParticleSet.attribute(self, name, value)`

- Required names • name, value
- Result • Mutable ParticleSet with numeric channels.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `name` • Identifier of attribute
- `value` • Operation parameter or numeric channel values

### `amt.particles.ParticleSet.map`

Map age, life fraction, speed or a named scalar through a Curve or callback. See docs/PARTICLES.md.

`particles.ParticleSet.map(self, source, target, curve)`

- Required names • source, target, curve
- Result • Mutable ParticleSet with numeric channels.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `source` • Source data or channel name, see guide
- `target` • Destination channel or collision surface
- `curve` • Vectorized curve or callable

### `amt.particles.ParticleSet.snapshot`

Independent active arrays including identity, time, age and arbitrary attributes. See docs/PARTICLES.md.

`particles.ParticleSet.snapshot(self)`

- Required names • none declared
- Result • Dictionary of active particle buffers.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object

### `amt.particles.advance`

Advance in place and return timestamped birth, contact and death events. Swept points or spheres with a bounded contact count. See docs/GEOMETRY.md.

`particles.advance(p, dt, acceleration=(0, 0, 0), target=None, response='bounce', restitution=0.4, friction=0.2, surface_id=None, radius=None, max_hits=1)`

- Required names • p, dt
- Result • EventStream, input particles advanced in place.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Mutable ParticleSet
- `dt` • Step seconds in (0,1] • `{"bounds": {"min": 1e-09, "max": 1}, "scalar_type": "number"}`
- `acceleration` • XYZ acceleration or callback on ParticleSet • `{"default_expression": "(0, 0, 0)"}`
- `target` • Destination channel or collision surface • `{"default_expression": "None"}`
- `response` • Contact action or callback • `{"default_expression": "'bounce'"}`
- `restitution` • Normal restitution in [0,1] • `{"default_expression": "0.4", "bounds": {"min": 0, "max": 1}, "scalar_type": "number"}`
- `friction` • Tangential loss in [0,1] • `{"default_expression": "0.2", "bounds": {"min": 0, "max": 1}, "scalar_type": "number"}`
- `surface_id` • Optional target identifier • `{"default_expression": "None"}`
- `radius` • Scalar, per-particle array or function of ParticleSet, metres • `{"default_expression": "None"}`
- `max_hits` • Contact limit per step, 1..64 • `{"default_expression": "1", "bounds": {"min": 1, "max": 64}, "scalar_type": "integer"}`

### `amt.particles.distance_field`

Convert a 3D occupied grid to approximate signed distances, negative inside. See docs/PARTICLES.md.

`particles.distance_field(mask)`

- Required names • mask
- Result • Approximate signed distance Field.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mask` • Weights or occupancy Field

### `amt.particles.emit`

Sample point, polyline, bounds, mesh, selection, scalar Field, events or live parent particles. See docs/PARTICLES.md.

`particles.emit(source, count=1, seed=0, speed=0, direction=(0, 1, 0), spread=0, birth=0, lifetime=1, weights=None, surface=None, **attrs)`

- Required names • source
- Result • ParticleSet with optional inherited channels.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source data or channel name, see guide
- `count` • Particle count, per event for event emission • `{"default_expression": "1", "bounds": {"min": 0, "max": 1000000}, "scalar_type": "integer"}`
- `seed` • Integer random seed • `{"default_expression": "0"}`
- `speed` • Initial speed in m/s • `{"default_expression": "0"}`
- `direction` • XYZ unit direction or normal • `{"default_expression": "(0, 1, 0)"}`
- `spread` • Cone half-angle in degrees • `{"default_expression": "0", "bounds": {"min": 0, "max": 180}}`
- `birth` • Spawn seconds, scalar or per point • `{"default_expression": "0"}`
- `lifetime` • Lifetime seconds, scalar or per point • `{"default_expression": "1"}`
- `weights` • Optional per-face multipliers • `{"default_expression": "None"}`
- `surface` • Optional AMT Surface for material inheritance • `{"default_expression": "None"}`
- `attrs` • Custom numeric attributes

### `amt.particles.emit_mask`

Sample a UV material mask on a unique chart with area-corrected barycentric emission. See docs/PARTICLES.md.

`particles.emit_mask(mesh, weight, count=1, seed=0, **options)`

- Required names • mesh, weight
- Result • ParticleSet with optional inherited channels.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh in metres
- `weight` • Nonnegative UV raster or Field
- `count` • Particle count, per event for event emission • `{"default_expression": "1", "bounds": {"min": 1, "max": 1000000}, "scalar_type": "integer"}`
- `seed` • Integer random seed • `{"default_expression": "0"}`
- `options` • Forwarded keyword arguments, see guide

### `amt.particles.force`

Return accelerations for gravity, drag, wind, attract, repel, vortex, curl, follow, cohesion or separation. See docs/PARTICLES.md.

`particles.force(p, kind, strength=1, axis=(0, -1, 0), center=(0, 0, 0), scale=1, field=None, mask=1)`

- Required names • p, kind
- Result • Nx3 acceleration array.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Mutable ParticleSet
- `kind` • Caller-defined event label or operation name
- `strength` • Force gain • `{"default_expression": "1"}`
- `axis` • XYZ axis • `{"default_expression": "(0, -1, 0)"}`
- `center` • XYZ reference position • `{"default_expression": "(0, 0, 0)"}`
- `scale` • Positive length scale in metres • `{"default_expression": "1", "bounds": {"min": 1e-09}, "scalar_type": "number"}`
- `field` • Flow Field or path coordinates • `{"default_expression": "None"}`
- `mask` • Weights or occupancy Field • `{"default_expression": "1"}`

### `amt.particles.schedule`

Return spawn times from bursts, rate per second or distance along a vector Curve. See docs/PARTICLES.md.

`particles.schedule(duration, rate=None, bursts=(), path=None, spacing=None, seed=0, jitter=0)`

- Required names • duration
- Result • Sorted vector of spawn times in seconds.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `duration` • Positive length in seconds • `{"bounds": {"min": 1e-08, "max": 3600}, "scalar_type": "number", "unit_hint": "s"}`
- `rate` • Particles per second or callable • `{"default_expression": "None"}`
- `bursts` • Sequence of (seconds, count) • `{"default_expression": "()"}`
- `path` • Vector Curve of positions • `{"default_expression": "None"}`
- `spacing` • Distance between spawns in metres • `{"default_expression": "None", "bounds": {"min": 1e-09}}`
- `seed` • Integer random seed • `{"default_expression": "0"}`
- `jitter` • Maximum time displacement in seconds • `{"default_expression": "0"}`

### `amt.particles.simulate`

Run a bounded offline interval, sampling the state at frame starts. Return snapshots and events. See docs/PARTICLES.md.

`particles.simulate(p, duration, fps=60, substeps=1, record=True, **options)`

- Required names • p, duration
- Result • Pair of snapshot list and EventStream.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Mutable ParticleSet
- `duration` • Positive length in seconds • `{"unit_hint": "s"}`
- `fps` • Video sampling frequency in Hz • `{"default_expression": "60", "unit_hint": "Hz"}`
- `substeps` • 1..256 integration steps per frame • `{"default_expression": "1", "bounds": {"min": 1, "max": 256}, "scalar_type": "integer"}`
- `record` • Whether to store snapshots • `{"default_expression": "True"}`
- `options` • Forwarded keyword arguments, see guide

### `amt.particles.surface_force`

Project along an axis and return a damped normal acceleration for surface following. See docs/PARTICLES.md.

`particles.surface_force(p, mesh, axis=(0, -1, 0), offset=0, strength=10)`

- Required names • p, mesh
- Result • Nx3 acceleration array.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Mutable ParticleSet
- `mesh` • AMT Mesh in metres
- `axis` • XYZ axis • `{"default_expression": "(0, -1, 0)"}`
- `offset` • Surface standoff in metres • `{"default_expression": "0"}`
- `strength` • Force gain • `{"default_expression": "10"}`

## amt.patina

### `amt.patina.atlas`

Pack six dominant-axis projections for convex objects with distinct face UVs. See docs/MODELING.md.

`patina.atlas(mesh, padding=0.017)`

- Required names • mesh
- Result • New AMT Mesh in metres.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `padding` • Island margin fraction • `{"default_expression": "0.017", "bounds": {"min": 0, "max": 0.45}, "scalar_type": "number"}`

### `amt.patina.bake`

Rasterize unique 0..1 UVs to position, normal, coverage and optional vertex data. See docs/MODELING.md.

`patina.bake(mesh, size=256, values=None)`

- Required names • mesh
- Result • Dictionary of UV raster arrays and coverage.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `size` • Square image size in pixels • `{"default_expression": "256", "bounds": {"min": 8, "max": 2048}, "scalar_type": "integer"}`
- `values` • Scalar samples or named vertex channels • `{"default_expression": "None"}`

### `amt.patina.edge_map`

World-space distance to dihedrals or accumulated bends across a rounded strip. See docs/MODELING.md.

`patina.edge_map(mesh, points, angle=30, side='both', radius=None)`

- Required names • mesh, points
- Result • Scalar array matching point grid.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • AMT Mesh with metre-scale positions
- `points` • World positions with last dimension 3
- `angle` • Minimum angle in degrees or signed interval • `{"default_expression": "30"}`
- `side` • both, convex, concave or boundary • `{"default_expression": "'both'", "choices": ["both", "convex", "concave", "boundary"]}`
- `radius` • Distance in metres • `{"default_expression": "None"}`

### `amt.patina.finish`

Create a square editable linear Surface for masked layering. See docs/MODELING.md.

`patina.finish(size, color, roughness=0.55, metallic=0)`

- Required names • size, color
- Result • Editable linear AMT Surface.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `size` • Square image size in pixels • `{"bounds": {"min": 8, "max": 2048}, "scalar_type": "integer"}`
- `color` • Linear RGB triple
- `roughness` • Unit roughness • `{"default_expression": "0.55"}`
- `metallic` • Unit metallic factor • `{"default_expression": "0"}`

### `amt.patina.mask`

Smoothly map physical samples to a unitless AMT Field at UV texel centres. See docs/MODELING.md.

`patina.mask(values, low=0, high=1, invert=False)`

- Required names • values
- Result • Immutable scalar Field with v,u axes.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `values` • Scalar samples or named vertex channels
- `low` • Lower bound • `{"default_expression": "0"}`
- `high` • Upper bound • `{"default_expression": "1"}`
- `invert` • Reverse mask ramp • `{"default_expression": "False"}`

### `amt.patina.paint`

Blend any subset of linear color, ao, metallic, roughness and height in metres. See docs/MODELING.md.

`patina.paint(surface, weight, **channels)`

- Required names • surface, weight
- Result • Editable linear AMT Surface.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `surface` • Linear AMT material Surface
- `weight` • 2D unit mask array or Field
- `channels` • Partial PBR channels, height in metres

### `amt.patina.project`

Sample a linear image in world space. Decal uses a bounded planar projection. See docs/MODELING.md.

`patina.project(image, points, mode='planar', normal=None, origin=(0, 0, 0), scale=1, axes='xy', sharpness=4)`

- Required names • image, points
- Result • Scalar or color values at world positions.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `image` • Linear scalar or color array
- `points` • World positions with last dimension 3
- `mode` • Operation mode, see guide • `{"default_expression": "'planar'"}`
- `normal` • Nonzero plane or face normal • `{"default_expression": "None"}`
- `origin` • Reference position in metres • `{"default_expression": "(0, 0, 0)"}`
- `scale` • Physical scale in metres • `{"default_expression": "1", "bounds": {"min": 1e-09}}`
- `axes` • Two axis names for planar projection • `{"default_expression": "'xy'"}`
- `sharpness` • Triplanar weight exponent • `{"default_expression": "4"}`

### `amt.patina.proximity`

Exact triangle distance for local points, using closest-surface queries. See docs/MODELING.md.

`patina.proximity(points, target)`

- Required names • points, target
- Result • Scalar array matching point grid.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • World positions with last dimension 3
- `target` • Target Mesh in the same frame

### `amt.patina.publish`

Bake editable PBR maps to a new directory and return an AMT Writer material. See docs/MODELING.md.

`patina.publish(surface, directory, tile)`

- Required names • surface, directory, tile
- Result • Material dictionary with map paths.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `surface` • Linear AMT material Surface
- `directory` • Fresh directory for maps
- `tile` • Physical texture width in metres

### `amt.patina.stroke`

Stamp one point or a polyline onto arbitrary world samples. See docs/MODELING.md.

`patina.stroke(points, curve, radius, softness=0.3)`

- Required names • points, curve, radius
- Result • Scalar array matching point grid.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • World positions with last dimension 3
- `curve` • One XYZ point or path samples
- `radius` • Distance in metres • `{"bounds": {"min": 1e-09}, "scalar_type": "number"}`
- `softness` • Fraction of radius fading to zero • `{"default_expression": "0.3", "bounds": {"min": 1e-06, "max": 1}, "scalar_type": "number"}`

### `amt.patina.transfer`

Ray-transfer scalar or RGB vertex data with barycentric interpolation and hit mask. See docs/MODELING.md.

`patina.transfer(source, values, points, direction, max_distance=1.0)`

- Required names • source, values, points, direction
- Result • Pair of interpolated samples and hit mask.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source Mesh in metres
- `values` • Scalar samples or named vertex channels
- `points` • World positions with last dimension 3
- `direction` • Nonzero projection direction
- `max_distance` • Ray range in metres • `{"default_expression": "1.0"}`

## amt.planar

### `amt.planar.convex_cells`

Cover negative XYZ samples by disjoint convex boxes. Approximate at voxel resolution. See docs/GEOMETRY.md.

`planar.convex_cells(field)`

- Required names • field
- Result • Disjoint axis-aligned convex cell cover.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `field` • Scalar XYZ field

### `amt.planar.repair`

Snap nearby seam positions and drop collapsed and duplicate triangles. Return mesh and retained face IDs. See docs/GEOMETRY.md.

`planar.repair(mesh, tolerance=1e-08)`

- Required names • mesh
- Result • Cleaned mesh and source face indices.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • Closed outward Mesh
- `tolerance` • Maximum snap distance in metres • `{"default_expression": "1e-08", "bounds": {"min": 0}, "scalar_type": "number"}`

### `amt.planar.triangulate`

Triangulate disjoint or nested planar XYZ loops using even-odd fill. Do not repeat endpoints. See docs/GEOMETRY.md.

`planar.triangulate(rings, normal)`

- Required names • rings, normal
- Result • Filled planar triangle mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rings` • List of planar XYZ loops without repeated endpoints
- `normal` • Nonzero plane normal

### `amt.planar.voxelize`

Sample a watertight mesh on a padded XYZ grid by ray parity. Return an approximate signed distance Field. See docs/GEOMETRY.md.

`planar.voxelize(mesh, step, padding=2)`

- Required names • mesh, step
- Result • Signed distance Field.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `mesh` • Closed outward Mesh
- `step` • Sample spacing in metres • `{"bounds": {"min": 1e-05}, "scalar_type": "number"}`
- `padding` • Outside sample count • `{"default_expression": "2", "bounds": {"min": 1, "max": 32}, "scalar_type": "integer"}`

## amt.production_review

### `amt.production_review.quality_report`

Create unified technical review for verified build and optional subset; fresh output, no_previews equivalent via previews=False; inspect missing checks and actual artifacts.

`production_review.quality_report(root, out, *, previews=True, animation_samples=17, ids=None)`

- Required names • root, out
- Result • Unified technical review report and optional previews.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `root` • Verified build root
- `out` • Fresh output directory
- `previews` • Generate previews flag • `{"default_expression": "True"}`
- `animation_samples` • Animation sample count • `{"default_expression": "17", "bounds": {"min": 2, "max": 121}, "scalar_type": "integer"}`
- `ids` • Optional selected IDs • `{"default_expression": "None"}`

### `amt.production_review.timeline`

production review.timeline

`production_review.timeline(base, meta, out)`

- Required names • base, meta, out
- Result • Implementation helper. Source return evidence: keys 'fps', 'duration_s', 'frames', 'limitations'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `base` • base (positional_or_keyword, required)
- `meta` • meta (positional_or_keyword, required)
- `out` • out (positional_or_keyword, required)

## amt.project

### `amt.project.ProjectDocument`

Use immutable snapshot with correct source_root; content hash is request bytes, not hash of external inputs; preserve those separately.

`project.ProjectDocument(source_root, data)`

- Required names • source_root, data
- Result • Immutable request snapshot with source root.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source_root` • Source directory
- `data` • Schema-1 JSON-serializable data

### `amt.project.ProjectDocument.data`

Read detached dict for inspection; changes to it do not modify document; compile a new document for edits.

`project.data`

- Required names • none declared
- Result • Detached parsed manifest dictionary.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.project.ProjectDocument.digest`

Use request-byte SHA-256 for provenance, not full asset cache key; compare input source hashes too.

`project.digest`

- Required names • none declared
- Result • SHA-256 of request content bytes, not source input bytes.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

### `amt.project.ProjectDocument.from_file`

Load exact original UTF-8 bytes and source location; don't move source root or assume external inputs frozen.

`project.from_file(file)`

- Required names • file
- Result • Snapshot preserving source location and exact bytes.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `file` • Existing manifest path

### `amt.project.ProjectDocument.write`

Publish new manifest within source root, never overwrite or relocate relative input paths; verify bytes after publication.

`project.write(target)`

- Required names • target
- Result • Published manifest Path.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Fresh destination path within source root

### `amt.project.build`

Build into new directory using one manifest snapshot; don't modify external inputs; verify and audit before delivery.

`project.build(file, target, *, selected_ids=None, profile=None)`

- Required names • file, target
- Result • Published build manifest with files and metadata.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `file` • Manifest path or ProjectDocument
- `target` • Fresh build directory
- `selected_ids` • Optional selected IDs • `{"default_expression": "None"}`
- `profile` • Optional supported build profile • `{"default_expression": "None"}`

### `amt.project.package`

Select explicit complete assets and publish fresh ZIP; dependencies are provenance unless selected; unpack and verify package before use.

`project.package(root, target, ids)`

- Required names • root, target, ids
- Result • Package path, bytes and selected assets; writes ZIP.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `root` • Verified build directory
- `target` • Fresh ZIP destination
- `ids` • Explicit asset IDs

### `amt.project.plan`

Plan schema-1 DAG with explicit dependencies; no actual geometry or backend validation; inspect topological order.

`project.plan(file)`

- Required names • file
- Result • Tuple (document/source, topological order, recipe registry).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `file` • Manifest path or ProjectDocument

### `amt.project.selected_order`

Select final IDs and required closure from validated order; don't pass unvalidated arbitrary graph; verify order and final ID selection separately.

`project.selected_order(order, ids)`

- Required names • order, ids
- Result • Tuple (requested IDs, dependency closure in build order).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `order` • Validated topological list
- `ids` • Optional selected final IDs

### `amt.project.validate_asset`

Check one asset's structural fields/ID/budget against registry; graph and nested validation separate; use plan and preflight for complete graph.

`project.validate_asset(a, reg)`

- Required names • a, reg
- Result • Validated asset name/ID; raises for invalid spec.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • Asset dictionary
- `reg` • Registered recipe mapping

### `amt.project.verify`

Check tracked file integrity and metadata structure; don't infer art quality or full semantic conformance; fail on mismatch.

`project.verify(root)`

- Required names • root
- Result • Counts, bytes, duplicates; raises on integrity mismatch.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `root` • Build or unpacked delivery root

## amt.publication

### `amt.publication.fresh_preview`

Validate fresh diagnostic path outside protected build/asset directories; do not modify tracked output for review.

`publication.fresh_preview(target)`

- Required names • target
- Result • Validated resolved output path.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `target` • Proposed fresh diagnostic path

### `amt.publication.publish_directory`

Atomically publish completed staging directory to fresh destination; verify first, keep target parent stable; failure must not be presented as success.

`publication.publish_directory(source, target)`

- Required names • source, target
- Result • None; publishes directory without replacing target.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Completed staging directory
- `target` • Fresh final target directory

### `amt.publication.publish_file`

Publish staged source to new target without replacement under supported filesystem semantics; do not use to overwrite or mutate verified output.

`publication.publish_file(source, target)`

- Required names • source, target
- Result • None; publishes file without replacing target.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Completed staging file
- `target` • Fresh final target file

## amt.quality

### `amt.quality.audit`

Run semantic checks after verified publication; inspect ERROR/REVIEW/PASS and missing backends; do not infer artistic quality.

`quality.audit(root)`

- Required names • root
- Result • Per-asset PASS/REVIEW/ERROR and summary; technical only.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `root` • Verified build directory

## amt.quality_metrics

### `amt.quality_metrics.file_metrics`

Measure actual supported file, not declared budget; handle unsupported/partial metadata; compare with target runtime metrics separately.

`quality_metrics.file_metrics(path)`

- Required names • path
- Result • Measured format/size/geometry/audio metrics as available.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Supported actual local file path

### `amt.quality_metrics.metric_changes`

Compare before/after measured dictionaries with compatible units; absent data is not zero; read regressions rather than just percent savings.

`quality_metrics.metric_changes(before, after)`

- Required names • before, after
- Result • Measured metric differences; skips unavailable values.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `before` • Before metrics dictionary
- `after` • After metrics in same units

## amt.reactions

### `amt.reactions.audio_from_events`

Mix a shared mono take or event callback directly at sample times. No per-particle WAVs. See docs/PARTICLES.md.

`reactions.audio_from_events(events, source, duration, gain='intensity', pan=None, threshold=0)`

- Required names • events, source, duration
- Result • 48 kHz mono or stereo floating point array.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `events` • Time-ordered EventStream
- `source` • Shared audio take or event to take callback
- `duration` • Positive length in seconds • `{"bounds": {"min": 0.01, "max": 120}, "unit_hint": "s"}`
- `gain` • Gain scalar, attribute name or callback • `{"default_expression": "'intensity'"}`
- `pan` • Optional callback returning -1..1 • `{"default_expression": "None"}`
- `threshold` • Skip events at or below this intensity • `{"default_expression": "0", "bounds": {"min": 0}, "scalar_type": "number"}`

### `amt.reactions.deposit`

Conservative linear splat into 2D/3D scalar or vector Fields. Grid coordinates follow named axes. See docs/PARTICLES.md.

`reactions.deposit(source, grid, attribute=None, mode='sum', sigma=0, decay=1)`

- Required names • source, grid
- Result • New grid with accumulated samples.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source data or channel name, see guide
- `grid` • Spatial Field, axes subset of xyz
- `attribute` • Scalar attribute name or deposition values • `{"default_expression": "None"}`
- `mode` • Operation mode, see guide • `{"default_expression": "'sum'", "choices": ["sum", "mean", "max", "min", "replace"]}`
- `sigma` • Blur width in grid cells • `{"default_expression": "0", "bounds": {"min": 0, "max": 100}}`
- `decay` • Old value multiplier, 0..1 • `{"default_expression": "1", "bounds": {"min": 0, "max": 1}}`

### `amt.reactions.export`

Publish ragged NPZ cache, event JSON and portable time metadata to a fresh folder. See docs/PARTICLES.md.

`reactions.export(directory, frames, events, clock, tracks=None)`

- Required names • directory, frames, events, clock
- Result • Small export summary, cache and JSON on disk.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • New output directory
- `frames` • Ordered particle snapshots
- `events` • Time-ordered EventStream
- `clock` • Timeline reference
- `tracks` • Optional name to Curve mapping • `{"default_expression": "None"}`

### `amt.reactions.features`

Extract audio envelope, named band amplitudes, positive spectral flux and onset events. See docs/PARTICLES.md.

`reactions.features(sound, bands=None, window=0.02, hop=0.005, sensitivity=0.12)`

- Required names • sound
- Result • Named scalar tracks plus onset events.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `sound` • Sound, PCM WAV path or 48 kHz array
- `bands` • Band name to (low, high) Hz • `{"default_expression": "None"}`
- `window` • Window length in seconds • `{"default_expression": "0.02", "bounds": {"min": 0.002, "max": 0.25}}`
- `hop` • Analysis hop in seconds • `{"default_expression": "0.005", "bounds": {"min": 0.0005}}`
- `sensitivity` • Relative peak threshold 0..1 • `{"default_expression": "0.12", "bounds": {"min": 0, "max": 1}}`

### `amt.reactions.flipbook`

Render cached frames through a caller-supplied RGBA callback into an AMT atlas. See docs/PARTICLES.md.

`reactions.flipbook(directory, frames, draw, fps, size=128, columns=8, padding=2)`

- Required names • directory, frames, draw, fps
- Result • Atlas metadata and frame rectangles.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • New output directory
- `frames` • Ordered particle snapshots
- `draw` • Callback (frame,size) returning square PIL RGBA
- `fps` • Video sampling frequency in Hz • `{"bounds": {"min": 0.01, "max": 1000}, "scalar_type": "number", "unit_hint": "Hz"}`
- `size` • Frame size in pixels • `{"default_expression": "128", "bounds": {"min": 8, "max": 1024}, "scalar_type": "integer"}`
- `columns` • Atlas columns • `{"default_expression": "8", "bounds": {"min": 1, "max": 64}, "scalar_type": "integer"}`
- `padding` • Padding in pixels • `{"default_expression": "2", "bounds": {"min": 1, "max": 16}, "scalar_type": "integer"}`

### `amt.reactions.imprint`

Project world-space contact footprints to UV texels. Return a scalar v,u Field. See docs/PARTICLES.md.

`reactions.imprint(events, baked, radius, attribute='intensity', mode='sum', base=None, softness=0.6)`

- Required names • events, baked, radius
- Result • UV Field of footprint values.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `events` • Time-ordered EventStream
- `baked` • Output of patina.bake
- `radius` • Radius in metres
- `attribute` • Scalar attribute name or deposition values • `{"default_expression": "'intensity'"}`
- `mode` • Operation mode, see guide • `{"default_expression": "'sum'", "choices": ["sum", "max", "min", "replace"]}`
- `base` • Optional previous UV Field • `{"default_expression": "None"}`
- `softness` • Fractional edge width • `{"default_expression": "0.6"}`

### `amt.reactions.instances`

Return one scaled transform per particle with local +Y aligned to the requested channel. See docs/PARTICLES.md.

`reactions.instances(frame, align='velocity')`

- Required names • frame
- Result • Nx4x4 scaled matrices.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `frame` • Particle snapshot dictionary
- `align` • Direction attribute or None • `{"default_expression": "'velocity'"}`

### `amt.reactions.modulate`

Multiply a mono audio buffer by sample-accurate scalar gain. See docs/PARTICLES.md.

`reactions.modulate(sound, track)`

- Required names • sound, track
- Result • 48 kHz mono floating point samples.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `sound` • Sound, PCM WAV path or 48 kHz array
- `track` • Scalar Curve of linear gains

### `amt.reactions.ribbon`

Build a camera-oriented triangle strip as an AMT Mesh from an XYZ history. See docs/PARTICLES.md.

`reactions.ribbon(points, width, view=(0, 0, 1))`

- Required names • points, width
- Result • Open AMT Mesh strip.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • XYZ trail points
- `width` • Ribbon width in metres • `{"bounds": {"min": 1e-09}}`
- `view` • Camera axis • `{"default_expression": "(0, 0, 1)"}`

### `amt.reactions.sprites`

Return four XYZ corners per particle for camera-facing, normal-oriented or streak quads. See docs/PARTICLES.md.

`reactions.sprites(frame, right=(1, 0, 0), up=(0, 1, 0), mode='billboard', stretch=0)`

- Required names • frame
- Result • Nx4x3 quad corners in world space.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `frame` • Particle snapshot dictionary
- `right` • Camera right axis • `{"default_expression": "(1, 0, 0)"}`
- `up` • Camera up axis • `{"default_expression": "(0, 1, 0)"}`
- `mode` • Operation mode, see guide • `{"default_expression": "'billboard'", "choices": ["billboard", "normal", "streak"]}`
- `stretch` • Velocity stretch factor • `{"default_expression": "0"}`

### `amt.reactions.statistics`

Turn active particle count or scalar statistics over time into a Curve. See docs/PARTICLES.md.

`reactions.statistics(frames, attribute='speed', aggregation='mean')`

- Required names • frames
- Result • Scalar Curve of active frame statistics.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `frames` • Ordered particle snapshots
- `attribute` • Scalar attribute name or deposition values • `{"default_expression": "'speed'"}`
- `aggregation` • Reduction operation, see guide • `{"default_expression": "'mean'"}`

### `amt.reactions.trails`

Group XYZ history by particle ID. Use the resulting arrays with sweep or stroke. See docs/PARTICLES.md.

`reactions.trails(frames)`

- Required names • frames
- Result • Mapping from particle ID to ordered XYZ points.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `frames` • Ordered particle snapshots

### `amt.reactions.transform`

Move a cached local snapshot to a rigid parent frame, including directions. See docs/PARTICLES.md.

`reactions.transform(frame, matrix)`

- Required names • frame, matrix
- Result • Independent transformed frame.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `frame` • Particle snapshot dictionary
- `matrix` • Rigid 4x4 parent transform

## amt.registry

### `amt.registry.available`

Check module/executable detection only; verify backend by executing a small real job; don't silently install.

`registry.available(name)`

- Required names • name
- Result • Detection boolean, not execution proof.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `name` • Optional backend identifier

### `amt.registry.recipes`

Discover registered recipe objects; prefer ordinary manifest to calling build adapter directly; do not treat internal modules as stable runtime API.

`registry.recipes()`

- Required names • none declared
- Result • Registered recipe descriptor mapping.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging

## amt.relations

### `amt.relations.arrange`

Resolve per-axis align, flush, between and distribute constraints from current mesh bounds. Return translated copies.

`relations.arrange(parts, rules)`

- Required names • parts, rules
- Result • assembly • Rerun after changing dimensions. One constraint per part and axis.
- Check • assembly
- Delivery • godot.publish(parts=result)
- `parts` • Name to Mesh mapping
- `rules` • Ordered relation dictionaries with op, axis and named references
- Limits • Rerun after changing dimensions. One constraint per part and axis.

### `amt.relations.joint`

Audit closed meshes for contact, directed embedding, forbidden target faces and clearance from a protected solid.

`relations.joint(source, target, *, direction=None, penetration_max=0.0, protected_volume=None, wall_min=0.0, allowed_faces=None, mode='required', tolerance=1e-05)`

- Required names • source, target
- Result • joint_report • Closed outward meshes. Directed penetration uses finite probes.
- Check • joint
- Delivery • runtime.export extra report
- `source` • Source Mesh
- `target` • Target Mesh
- `direction` • XYZ insertion direction from source towards target • `{"default_expression": "None"}`
- `penetration_max` • Maximum sampled insertion in metres • `{"default_expression": "0.0", "bounds": {"min": 0}, "scalar_type": "number"}`
- `protected_volume` • Closed outward Mesh occupying the forbidden interior • `{"default_expression": "None"}`
- `wall_min` • Required clearance to protected volume in metres • `{"default_expression": "0.0", "bounds": {"min": 0}, "scalar_type": "number"}`
- `allowed_faces` • Target face indices or Selection • `{"default_expression": "None"}`
- `mode` • required, optional or forbidden contact • `{"default_expression": "'required'", "choices": ["required", "optional", "forbidden"]}`
- `tolerance` • Contact tolerance in metres • `{"default_expression": "1e-05", "bounds": {"min": 1e-10}, "scalar_type": "number"}`
- Limits • Closed outward meshes. Directed penetration uses finite probes.

### `amt.relations.trim`

Keep the positive side of a planar cut on a closed convex part, including a fitted cap.

`relations.trim(source, point, normal)`

- Required names • source, point, normal
- Result • mesh • Closed convex solid, plane must cross its interior.
- Check • mesh
- Delivery • gd.make_mesh
- `source` • Source Mesh
- `point` • XYZ point on cutting plane
- `normal` • Positive side to retain
- Limits • Closed convex solid, plane must cross its interior.

## amt.review

### `amt.review.review`

Generate diagnostic review outside immutable build; verify input first; inspect resulting artifacts and limitations.

`review.review(root, out, *, ids=None)`

- Required names • root, out
- Result • Review sheet count/path and limitations.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `root` • Verified build directory
- `out` • Fresh diagnostic directory
- `ids` • Optional asset IDs • `{"default_expression": "None"}`

## amt.rigging

### `amt.rigging.bind`

Bind compatible flat static model to authored joint list; map rigid parts exactly, proximity smooth needs visual deformation review; use recipe for managed provenance.

`rigging.bind(path, out, joints, mode, mapping=None, radius=0.1)`

- Required names • path, out, joints, mode
- Result • Rig audit report; writes bound model.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Static input GLB
- `out` • New output GLB
- `joints` • Ordered joint definitions
- `mode` • Rigid or smooth binding mode • `{"choices": ["rigid", "smooth"]}`
- `mapping` • Optional rigid mapping • `{"default_expression": "None"}`
- `radius` • Proximity radius metres • `{"default_expression": "0.1", "bounds": {"min": 0.0001, "max": 100}}`

### `amt.rigging.editor`

rigging.editor

`rigging.editor(doc, blob)`

- Required names • doc, blob
- Result • Implementation helper. Source return evidence: name w
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `doc` • doc (positional_or_keyword, required)
- `blob` • blob (positional_or_keyword, required)

### `amt.rigging.raw`

rigging.raw

`rigging.raw(w, a, kind, component, target=None)`

- Required names • w, a, kind, component
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `w` • w (positional_or_keyword, required)
- `a` • a (positional_or_keyword, required)
- `kind` • kind (positional_or_keyword, required)
- `component` • component (positional_or_keyword, required)
- `target` • target (positional_or_keyword, optional) • `{"default_expression": "None"}`

### `amt.rigging.result`

rigging.result

`rigging.result(ctx, report, prov, extra)`

- Required names • ctx, report, prov, extra
- Result • Implementation helper. Source return evidence: keys 'type', 'file', 'units', 'origin', 'metrics', 'bounds', 'rest_pose_only', 'provenance', 'report'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `report` • report (positional_or_keyword, required)
- `prov` • prov (positional_or_keyword, required)
- `extra` • extra (positional_or_keyword, required)

### `amt.rigging.rig_bind`

Build via manifest recipe rig.bind. rigging.rig bind

`rigging.rig_bind(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of rigging.rig_bind. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.rigging.robot`

Build via manifest recipe rig.robot. rigging.robot

`rigging.robot(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of rigging.robot. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.rigging.segment_weights`

Use spatial proximity on explicit joint segments, not anatomical weighting; inspect influence transitions and normalize; test representative bends.

`rigging.segment_weights(points, positions, parents, radius, *, allowed=None)`

- Required names • points, positions, parents, radius
- Result • Tuple (Nx4 uint16 joint indices, Nx4 float32 normalized weights).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • Nx3 model positions
- `positions` • Jx3 joint positions
- `parents` • Parent indices
- `radius` • Positive weighting radius metres
- `allowed` • Optional allowed joints • `{"default_expression": "None"}`

### `amt.rigging.skeleton`

Create explicit rest hierarchy from ordered joints; use matching world metre positions and valid parent relationships; inspect resulting skeleton.

`rigging.skeleton(joints)`

- Required names • joints
- Result • Tuple (names, world positions, parent indices).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `joints` • Ordered joints with positions and parent relationships

### `amt.rigging.source`

rigging.source

`rigging.source(ctx, p)`

- Required names • ctx, p
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.robot_assets

### `amt.robot_assets.robot`

Build via manifest recipe character.robot. robot assets.robot

`robot_assets.robot(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of robot_assets.robot. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.runtime

### `amt.runtime.export`

Publish standalone JavaScript, WebGL, WebGPU or Godot data, typed buffers and helpers without a recipe build. See docs/BRIDGE.md.

`runtime.export(directory, data, target='javascript')`

- Required names • directory, data
- Result • Verified portable runtime directory.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Fresh destination directory
- `data` • Named portable AMT objects or arrays
- `target` • javascript, webgl, webgpu or godot • `{"default_expression": "'javascript'"}`

### `amt.runtime.multiplatform`

Pack named data once and atomically publish independent verified platform folders with optional force shaders.

`runtime.multiplatform(directory, data, targets=('godot', 'javascript', 'webgl', 'webgpu'), *, force=None)`

- Required names • directory, data
- Result • platform_manifest • Fresh directory. Each target has its own binary. Shader compilation belongs to the host.
- Check • platforms
- Delivery • runtime.multiplatform
- `directory` • New export directory
- `data` • Named runtime values, including arrays, meshes and sounds
- `targets` • Nonempty unique list or tuple of godot, javascript, webgl, webgpu • `{"default_expression": "('godot', 'javascript', 'webgl', 'webgpu')"}`
- `force` • Optional forces.field expression stored under force and emitted as shader code on GPU targets • `{"default_expression": "None"}`
- Limits • Fresh directory. Each target has its own binary. Shader compilation belongs to the host.

### `amt.runtime.particles`

Pack variable particle counts into typed channels with per-frame offsets. See docs/BRIDGE.md.

`runtime.particles(frames)`

- Required names • frames
- Result • Ragged particle channels and offsets.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `frames` • Particle snapshots sharing keys

### `amt.runtime.read_cache`

Read reactions.export timeline, events and optional NumPy particle cache without pickle. See docs/BRIDGE.md.

`runtime.read_cache(path)`

- Required names • path
- Result • Particle arrays and events for runtime export.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • Path to reactions export

## amt.solid_modeling

### `amt.solid_modeling.solid`

Build via manifest recipe model.solid. solid modeling.solid

`solid_modeling.solid(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of solid_modeling.solid. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.solid_modeling.solid_primitive`

Create supported CadQuery primitive in correct coordinate units; use for closed solids not arbitrary mesh unwrap; verify shape validity.

`solid_modeling.solid_primitive(cq, p)`

- Required names • cq, p
- Result • CadQuery closed solid shape.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `cq` • CadQuery module object
- `p` • Supported primitive specification

### `amt.solid_modeling.tessellate_solid`

Export B-rep with explicit absolute tolerance in mm; verify all bodies, geometric bounds and normals; projection UV not production unwrap.

`solid_modeling.tessellate_solid(shape, tolerance, angular, tile)`

- Required names • shape, tolerance, angular, tile
- Result • Tuple (Mesh, skipped/fallback triangle diagnostics).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `shape` • CadQuery shape
- `tolerance` • Absolute tessellation tolerance mm
- `angular` • Angular tolerance
- `tile` • Physical UV repeat

## amt.sound_design

### `amt.sound_design.ambience`

Build via manifest recipe audio.ambience. sound design.ambience

`sound_design.ambience(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of sound_design.ambience. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.sound_design.band`

sound design.band

`sound_design.band(rng, n, lo, hi)`

- Required names • rng, n, lo, hi
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `lo` • lo (positional_or_keyword, required)
- `hi` • hi (positional_or_keyword, required)

### `amt.sound_design.layered`

Build via manifest recipe audio.layered_impact. sound design.layered

`sound_design.layered(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of sound_design.layered. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.studio_cli

### `amt.studio_cli.register`

studio cli.register

`studio_cli.register(sub)`

- Required names • sub
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `sub` • sub (positional_or_keyword, required)

### `amt.studio_cli.run`

studio cli.run

`studio_cli.run(args)`

- Required names • args
- Result • Implementation helper. Source return evidence: call dict, call connect, IfExp, name entries
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `args` • args (positional_or_keyword, required)

## amt.surface_fields

### `amt.surface_fields.cell_field`

Use isotropic periodic cell field with selected distance/edge/value semantics and reasonable jitter; approximate edges are not SDF.

`surface_fields.cell_field(size, count, rng, output, jitter)`

- Required names • size, count, rng, output, jitter
- Result • Periodic scalar array, distances clamped 0..1.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `size` • Square resolution
- `count` • Periodic isotropic cell count
- `rng` • NumPy Generator
- `output` • distance/edge/value
- `jitter` • Jitter 0..1

### `amt.surface_fields.centers`

surface fields.centers

`surface_fields.centers(size, count)`

- Required names • size, count
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `size` • Square viewport width in pixels
- `count` • count (positional_or_keyword, required)

### `amt.surface_fields.evaluate_fields`

Evaluate reusable periodic scalar DAG with optional shared spatial Field sampling from memory or verified field bundles.

`surface_fields.evaluate_fields(ctx, spec, size, tile_m, seed=0, *, shared_fields=None)`

- Required names • ctx, spec, size, tile_m
- Result • Tuple (name to float32 0..1 scalar arrays, name to descriptors); rejects cycles and sample budget overflow.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `spec` • Named scalar DAG up to 32 nodes
- `size` • Square 64..2048 resolution • `{"bounds": {"min": 64, "max": 2048}, "scalar_type": "integer"}`
- `tile_m` • Tile metres .01..100 • `{"bounds": {"min": 0.01, "max": 100}, "scalar_type": "number"}`
- `seed` • uint32 seed • `{"default_expression": "0", "bounds": {"min": 0}, "scalar_type": "integer"}`
- `shared_fields` • Optional named immutable Field mapping • `{"default_expression": "None"}`

### `amt.surface_fields.field_names`

surface fields.field names

`surface_fields.field_names(spec)`

- Required names • spec
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `spec` • spec (positional_or_keyword, required)

### `amt.surface_fields.lattice_counts`

Choose physical scale and resolution so rounded periodic cell count is resolvable; inspect effective scale instead of assuming exact requested frequency.

`surface_fields.lattice_counts(scale, tile_m, size)`

- Required names • scale, tile_m, size
- Result • Tuple (XY cell counts, effective XY scale metres).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `scale` • Scalar or XY physical feature scale metres • `{"bounds": {"min": 1e-06, "max": 1000}, "length": 2}`
- `tile_m` • Tile width metres
- `size` • Square resolution

### `amt.surface_fields.read_scalar_image`

Load licensed square grayscale scalar data, preserve source bit depth/provenance where supported; no guarantee of seamlessness.

`surface_fields.read_scalar_image(ctx, spec, size)`

- Required names • ctx, spec, size
- Result • Tuple (float32 scalar map, provenance).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `spec` • Licensed square grayscale file spec
- `size` • Target square resolution

### `amt.surface_fields.value_noise`

Use coherent periodic lattice and deterministic RNG; inspect resulting scalar distribution and tiling, not a physical material measurement.

`surface_fields.value_noise(size, counts, rng)`

- Required names • size, counts, rng
- Result • Interpolated periodic scalar noise array.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `size` • Square resolution
- `counts` • XY periodic cell counts
- `rng` • NumPy Generator

## amt.surfaces

### `amt.surfaces.gray`

surfaces.gray

`surfaces.gray(a)`

- Required names • a
- Result • Implementation helper. Source return evidence: call Image.fromarray
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)

### `amt.surfaces.noise`

surfaces.noise

`surfaces.noise(rng, n, sigma)`

- Required names • rng, n, sigma
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `sigma` • sigma (positional_or_keyword, required)

### `amt.surfaces.surface`

Build via manifest recipe material.surface. surfaces.surface

`surfaces.surface(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of surfaces.surface. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.target_optimization

### `amt.target_optimization.assess`

target optimization.assess

`target_optimization.assess(before, after, goal, maximum=None, constraints=None)`

- Required names • before, after, goal
- Result • Implementation helper. Source return evidence: keys 'goal', 'before', 'after', 'improved', 'meets_constraints', 'limits', 'changes', 'regressions'
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `before` • before (positional_or_keyword, required)
- `after` • after (positional_or_keyword, required)
- `goal` • goal (positional_or_keyword, required)
- `maximum` • maximum (positional_or_keyword, optional) • `{"default_expression": "None"}`
- `constraints` • constraints (positional_or_keyword, optional) • `{"default_expression": "None"}`

### `amt.target_optimization.compare_assets`

Compare independent supported files and actual diagnostics; no automatic temporal alignment or artistic equivalence; inspect limitations.

`target_optimization.compare_assets(before, after, out)`

- Required names • before, after, out
- Result • Metrics and diagnostics comparison report.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `before` • Before supported asset path
- `after` • After supported asset path
- `out` • Fresh output directory

### `amt.target_optimization.compare_files`

target optimization.compare files

`target_optimization.compare_files(before, after, out=None)`

- Required names • before, after
- Result • Implementation helper. Source return evidence: name result
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `before` • before (positional_or_keyword, required)
- `after` • after (positional_or_keyword, required)
- `out` • out (positional_or_keyword, optional) • `{"default_expression": "None"}`

### `amt.target_optimization.optimize_target`

Measure explicit goal with constraints; keep source, opt in to lossy operations and new output; numerical suggestion not final selection.

`target_optimization.optimize_target(source, out, *, goal='bytes', maximum=None, max_bytes=None, max_triangles=None, max_texture_edge=None, max_animation_keys=None, texture_size=None, role=None, lod_ratio=None, rotation_tolerance=None, translation_tolerance=None, scale_tolerance=None, audio_format='flac', vorbis_quality=None, license=None, previews=False, min_silhouette_iou=None)`

- Required names • source, out
- Result • Candidate reports; writes outputs without automatically replacing source.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `source` • Source asset
- `out` • Fresh candidate directory
- `goal` • Optimization objective • `{"default_expression": "'bytes'"}`
- `maximum` • Optional objective bound • `{"default_expression": "None", "bounds": {"min": 0}}`
- `max_bytes` • Byte budget • `{"default_expression": "None"}`
- `max_triangles` • Triangle budget • `{"default_expression": "None"}`
- `max_texture_edge` • Texture edge cap • `{"default_expression": "None"}`
- `max_animation_keys` • Animation key budget • `{"default_expression": "None"}`
- `texture_size` • Requested texture resolution • `{"default_expression": "None", "bounds": {"max": 16384}}`
- `role` • Optional map role • `{"default_expression": "None"}`
- `lod_ratio` • LOD ratio • `{"default_expression": "None", "bounds": {"min": 0.02, "max": 0.95}}`
- `rotation_tolerance` • Rotation tolerance • `{"default_expression": "None"}`
- `translation_tolerance` • Translation tolerance • `{"default_expression": "None"}`
- `scale_tolerance` • Scale tolerance • `{"default_expression": "None"}`
- `audio_format` • Target audio encoding • `{"default_expression": "'flac'", "choices": ["flac", "ogg"]}`
- `vorbis_quality` • Vorbis quality • `{"default_expression": "None"}`
- `license` • Source license • `{"default_expression": "None"}`
- `previews` • Generate previews flag • `{"default_expression": "False"}`
- `min_silhouette_iou` • Minimum silhouette IoU constraint • `{"default_expression": "None", "bounds": {"min": 0, "max": 1}}`

### `amt.target_optimization.record_selection`

Record explicit candidate and reason after review; use fresh path and validate candidate hash; not automatic runtime installation.

`target_optimization.record_selection(directory, candidate, reason, out)`

- Required names • directory, candidate, reason, out
- Result • Validated selection record; writes report only.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Optimization result directory
- `candidate` • Candidate identifier
- `reason` • Explicit selection reason
- `out` • Fresh report path

## amt.texture_channels

### `amt.texture_channels.channels`

Build via manifest recipe texture.channels. texture channels.channels

`texture_channels.channels(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of texture_channels.channels. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.universal_material

### `amt.universal_material.color`

universal material.color

`universal_material.color(spec, values, n)`

- Required names • spec, values, n
- Result • Implementation helper. Source return evidence: BinOp, call np.broadcast_to(a, (n, n, 3)).copy
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `spec` • vec(spec, 3, 'color', 0, 1) • `{"bounds": {"min": 0, "max": 1}, "length": 3}`
- `values` • values (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)

### `amt.universal_material.compose`

Recipe adapter requiring Context and exact manifest params; use material.compose unless implementing tooling; preserve dependency and output role checks.

`universal_material.compose(ctx, p, *, shared_fields=None)`

- Required names • ctx, p
- Result • PBR metadata; publishes maps and masks.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `p` • material.compose params incl. fields/base/layers
- `shared_fields` • Optional named in-memory Field mapping • `{"default_expression": "None"}`

### `amt.universal_material.dependency_issues`

universal material.dependency issues

`universal_material.dependency_issues(params, declared)`

- Required names • params, declared
- Result • Implementation helper. Source return evidence: name issues
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `params` • params (positional_or_keyword, required)
- `declared` • declared (positional_or_keyword, required)

### `amt.universal_material.field_value`

universal material.field value

`universal_material.field_value(values, name)`

- Required names • values, name
- Result • Implementation helper. Source return evidence: Subscript
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `values` • values (positional_or_keyword, required)
- `name` • name (positional_or_keyword, required)

### `amt.universal_material.inline_fields`

universal material.inline fields

`universal_material.inline_fields(spec, values, n, base=False)`

- Required names • spec, values, n
- Result • Implementation helper. Source return evidence: name result
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `spec` • spec (positional_or_keyword, required)
- `values` • values (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `base` • base (positional_or_keyword, optional) • `{"default_expression": "False"}`

### `amt.universal_material.layer_surface`

universal material.layer surface

`universal_material.layer_surface(ctx, spec, values, n, tile, base=False)`

- Required names • ctx, spec, values, n, tile
- Result • Implementation helper. Source return evidence: tuple 2, call source_surface
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `spec` • spec (positional_or_keyword, required)
- `values` • values (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `tile` • tile (positional_or_keyword, required)
- `base` • base (positional_or_keyword, optional) • `{"default_expression": "False"}`

### `amt.universal_material.output_roles`

universal material.output roles

`universal_material.output_roles(value)`

- Required names • value
- Result • Implementation helper. Source return evidence: ListComp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `value` • value (positional_or_keyword, required)

### `amt.universal_material.scalar`

universal material.scalar

`universal_material.scalar(spec, values, n, name, lo, hi)`

- Required names • spec, values, n, name, lo, hi
- Result • Implementation helper. Source return evidence: call (a + (b - a) * field_value(values, spec['field'])).astype, call np.full
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `spec` • spec (positional_or_keyword, required)
- `values` • values (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `name` • name (positional_or_keyword, required)
- `lo` • lo (positional_or_keyword, required)
- `hi` • hi (positional_or_keyword, required)

### `amt.universal_material.source_surface`

universal material.source surface

`universal_material.source_surface(ctx, name, n, tile, missing_height)`

- Required names • ctx, name, n, tile, missing_height
- Result • Implementation helper. Source return evidence: tuple 2
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `name` • name (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `tile` • tile (positional_or_keyword, required)
- `missing_height` • missing_height (positional_or_keyword, required) • `{"choices": ["require", "flat"]}`

### `amt.universal_material.split_channels`

universal material.split channels

`universal_material.split_channels(directory, meta, roles)`

- Required names • directory, meta, roles
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Bridge folder inside the project
- `meta` • meta (positional_or_keyword, required)
- `roles` • roles (positional_or_keyword, required)

### `amt.universal_material.verify_material_contract`

Check actual map role/dimensions/ORM/height metadata; not PBR renderer; use full audit for integrity.

`universal_material.verify_material_contract(directory, meta)`

- Required names • directory, meta
- Result • Verified role/dimension/encoding report, not art approval.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Material directory
- `meta` • Matching metadata

## amt.vfx_artwork

### `amt.vfx_artwork.check`

vfx artwork.check

`vfx_artwork.check(n, count, c, p)`

- Required names • n, count, c, p
- Result • Implementation helper. Source return evidence: undeclared
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `n` • n (positional_or_keyword, required)
- `count` • count (positional_or_keyword, required)
- `c` • c (positional_or_keyword, required)
- `p` • Recipe parameters or module-local input

### `amt.vfx_artwork.dims`

vfx artwork.dims

`vfx_artwork.dims(p, default=192)`

- Required names • p
- Result • Implementation helper. Source return evidence: tuple 4
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `p` • Recipe parameters or module-local input
- `default` • default (positional_or_keyword, optional) • `{"default_expression": "192"}`

### `amt.vfx_artwork.electric`

Build via manifest recipe vfx.electric. vfx artwork.electric

`vfx_artwork.electric(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of vfx_artwork.electric. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.vfx_artwork.export`

Pack actual RGBA frames with padding, rects and playback metadata; keep variant vs temporal semantics explicit; use recipe for managed publication.

`vfx_artwork.export(ctx, frames, cols, pad, fps=None, loop=False, extra=None)`

- Required names • ctx, frames, cols, pad
- Result • Atlas metadata; writes PNG atlas.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build Context
- `frames` • PIL frames
- `cols` • Atlas column count
- `pad` • Padding pixels
- `fps` • Optional playback FPS • `{"default_expression": "None", "unit_hint": "Hz"}`
- `loop` • Loop flag • `{"default_expression": "False"}`
- `extra` • Extra metadata • `{"default_expression": "None"}`

### `amt.vfx_artwork.particle`

Build via manifest recipe particle.detail. vfx artwork.particle

`vfx_artwork.particle(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of vfx_artwork.particle. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.vfx_import

### `amt.vfx_import.prepare`

Build via manifest recipe vfx.prepare. vfx import.prepare

`vfx_import.prepare(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of vfx_import.prepare. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.vfx_mesh

### `amt.vfx_mesh.mesh`

Build via manifest recipe vfx.mesh. vfx mesh.mesh

`vfx_mesh.mesh(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of vfx_mesh.mesh. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

### `amt.vfx_mesh.ribbon_mesh`

Use nonreversing distinct XY path and controlled width; open plane with U along path; inspect sharp turns and UVs.

`vfx_mesh.ribbon_mesh(points, width)`

- Required names • points, width
- Result • Open XY ribbon Mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `points` • Distinct 2D path points
- `width` • Positive strip width

### `amt.vfx_mesh.ring_mesh`

Use radius greater than half width and sufficient segments; open XZ plane, not volumetric ring or collider; check UV seam.

`vfx_mesh.ring_mesh(radius, width, segments)`

- Required names • radius, width, segments
- Result • Open XZ ring Mesh.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `radius` • Ring radius
- `width` • Width less than diameter
- `segments` • Segment count

## amt.vfx_preview

### `amt.vfx_preview.preview`

Review actual atlas on contrasting background with valid view; use new output path; GIF quantization and blend differences remain.

`vfx_preview.preview(directory, out, background='dark', view=None, *, channel='beauty')`

- Required names • directory, out
- Result • Preview metadata; writes palette-limited GIF.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `directory` • Published effect directory
- `out` • Fresh GIF path
- `background` • Background choice • `{"default_expression": "'dark'"}`
- `view` • Optional view • `{"default_expression": "None"}`
- `channel` • beauty/emission or available channel • `{"default_expression": "'beauty'"}`

## amt.vfx_volume

### `amt.vfx_volume.volume`

Build via manifest recipe vfx.volume. vfx volume.volume

`vfx_volume.volume(ctx, p)`

- Required names • ctx, p
- Result • Implementation result of vfx_volume.volume. Inspect source before direct use.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `ctx` • Build context supplied by AMT
- `p` • Recipe parameters or module-local input

## amt.volume

### `amt.volume.Volume`

Lazy signed volume with damage, material IDs, local edits and incremental chunk meshing. See docs/DESTRUCTION.md.

`volume.Volume(base, step, cells=16, origin=(0, 0, 0), material=0)`

- Required names • base, step
- Result • Mutable sparse volume.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `base` • Negative-inside scalar sampler
- `step` • Voxel size in metres
- `cells` • Cells per chunk axis • `{"default_expression": "16"}`
- `origin` • XYZ lattice origin • `{"default_expression": "(0, 0, 0)"}`
- `material` • Natural material ID or initial sampler • `{"default_expression": "0"}`

### `amt.volume.Volume.edit`

Sweep a sphere along XYZ points. Forward time, intensity, material and resistance to stamp. See docs/DESTRUCTION.md.

`volume.Volume.edit(self, path, radius, mode='carve', **options)`

- Required names • path, radius
- Result • Events grouped by affected material.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `path` • XYZ point or polyline for brush, or file path for persistence
- `radius` • Radius in metres • `{"bounds": {"min": 1e-10}, "scalar_type": "number"}`
- `mode` • carve, fill, erode or damage • `{"default_expression": "'carve'"}`
- `options` • Keyword arguments for stamp

### `amt.volume.Volume.field`

Read a distance, damage, material or cut Field, optionally padded for collisions. See docs/DESTRUCTION.md.

`volume.Volume.field(self, key, channel='distance', halo=0)`

- Required names • key
- Result • Grid with optional halo.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `key` • Integer XYZ chunk key
- `channel` • Distance, material, cut or damage channel • `{"default_expression": "'distance'"}`
- `halo` • Padding in samples • `{"default_expression": "0", "bounds": {"min": 0, "max": 32}, "scalar_type": "integer"}`

### `amt.volume.Volume.mesh`

Mesh signed chunks with consistent tetrahedral diagonals, world UVs and material slots. See docs/DESTRUCTION.md.

`volume.Volume.mesh(self, key, tile=1)`

- Required names • key
- Result • SurfaceMesh or None when empty.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `key` • Integer XYZ chunk key
- `tile` • UV repeat length in metres • `{"default_expression": "1", "bounds": {"min": 1e-07}, "scalar_type": "number"}`

### `amt.volume.Volume.pop_dirty`

Return sorted chunk keys affected since last call and reset the queue. See docs/DESTRUCTION.md.

`volume.Volume.pop_dirty(self)`

- Required names • none declared
- Result • Sorted affected chunk keys.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object

### `amt.volume.Volume.restore`

Restore overrides with the original user-provided base and material samplers. See docs/DESTRUCTION.md.

`volume.Volume.restore(path, base, material=0)`

- Required names • path, base
- Result • Mutable sparse volume.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `path` • XYZ point or polyline for brush, or file path for persistence
- `base` • Negative-inside scalar sampler
- `material` • Natural material ID or initial sampler • `{"default_expression": "0"}`

### `amt.volume.Volume.save`

Persist sparse overrides only in a compressed NumPy archive. See docs/DESTRUCTION.md.

`volume.Volume.save(self, path)`

- Required names • path
- Result • Writes sparse changes and returns None.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `path` • XYZ point or polyline for brush, or file path for persistence

### `amt.volume.Volume.stamp`

Apply a bounded custom signed shape. Emit one event per changed material and return EventStream. See docs/DESTRUCTION.md.

`volume.Volume.stamp(self, shape, bounds, mode='carve', material=0, time=0, intensity=1, resistance=1, normal=None)`

- Required names • shape, bounds
- Result • Events grouped by affected material.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `self` • Bound object
- `shape` • Signed brush sampler
- `bounds` • Lower and upper world XYZ
- `mode` • carve, fill, erode or damage • `{"default_expression": "'carve'", "choices": ["carve", "fill", "damage", "erode"]}`
- `material` • Natural material ID or initial sampler • `{"default_expression": "0", "bounds": {"min": 0, "max": 2147483647}}`
- `time` • Seconds from origin • `{"default_expression": "0", "bounds": {"min": 0}, "scalar_type": "number"}`
- `intensity` • Nonnegative event strength or damage load • `{"default_expression": "1", "bounds": {"min": 0}, "scalar_type": "number"}`
- `resistance` • Positive resistance, spatial sampler for volume edits • `{"default_expression": "1"}`
- `normal` • Nonzero XYZ normal • `{"default_expression": "None"}`

## amt.volume_fields

### `amt.volume_fields.GasGrid`

Use bounded offline Eulerian gas solver only; grid size and substeps trade quality for memory; not runtime liquid physics.

`volume_fields.GasGrid(n, seed, kind, turbulence=1.0)`

- Required names • n, seed, kind
- Result • Stateful cubic grid in normalized Z,Y,X coordinates.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `n` • Grid edge size
- `seed` • Seed
- `kind` • Supported gas kind
- `turbulence` • Artistic turbulence multiplier • `{"default_expression": "1.0"}`

### `amt.volume_fields.GasGrid.divergence`

volume fields.GasGrid.divergence

`volume_fields.divergence(v)`

- Required names • v
- Result • Implementation helper. Source return evidence: call sum
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `v` • v (positional_or_keyword, required)

### `amt.volume_fields.GasGrid.project`

volume fields.GasGrid.project

`volume_fields.project(v)`

- Required names • v
- Result • Implementation helper. Source return evidence: call np.stack
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `v` • v (positional_or_keyword, required)

### `amt.volume_fields.GasGrid.step`

Advance gas state with optional shared spatial forcing and source fields, Euler or midpoint transport.

`volume_fields.step(dt, injection, *, force=None, density_source=None, heat_source=None, transport='midpoint')`

- Required names • dt, injection
- Result • None; mutates gas state; external fields use normalized [-1,1] ZYX coordinates.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `dt` • Positive finite timestep art units
- `injection` • Nonnegative injection multiplier
- `force` • Optional component-first ZYX force array or vector Field • `{"default_expression": "None"}`
- `density_source` • Optional scalar density array/Field • `{"default_expression": "None"}`
- `heat_source` • Optional scalar heat array/Field • `{"default_expression": "None"}`
- `transport` • Euler or midpoint transport • `{"default_expression": "'midpoint'"}`

### `amt.volume_fields.simulate`

Bake gas sequence with explicit grid, seed, duration and substeps; retain time order; preview actual frames.

`volume_fields.simulate(kind, n, seed, frames, substeps, duration, turbulence)`

- Required names • kind, n, seed, frames, substeps, duration, turbulence
- Result • Iterator yielding same mutable GasGrid at successive frames; copy values to retain snapshots.
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `kind` • Supported gas kind
- `n` • Grid edge size
- `seed` • Seed
- `frames` • Frame count >=2
- `substeps` • Substeps per frame >=1
- `duration` • Positive art duration
- `turbulence` • Turbulence multiplier

### `amt.volume_fields.smooth_noise`

volume fields.smooth noise

`volume_fields.smooth_noise(rng, n, scale)`

- Required names • rng, n, scale
- Result • Implementation helper. Source return evidence: BinOp
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rng` • rng (positional_or_keyword, required)
- `n` • n (positional_or_keyword, required)
- `scale` • scale (positional_or_keyword, required)

## amt.volume_render

### `amt.volume_render.dilate_rgb`

volume render.dilate rgb

`volume_render.dilate_rgb(rgb, alpha, radius=8)`

- Required names • rgb, alpha
- Result • Implementation helper. Source return evidence: name rgb
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `rgb` • rgb (positional_or_keyword, required)
- `alpha` • alpha (positional_or_keyword, required)
- `radius` • radius (positional_or_keyword, optional) • `{"default_expression": "8"}`

### `amt.volume_render.linear_to_srgb`

volume render.linear to srgb

`volume_render.linear_to_srgb(x)`

- Required names • x
- Result • Implementation helper. Source return evidence: call np.where
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • x (positional_or_keyword, required)

### `amt.volume_render.render_volume`

Render offline gas fields with appropriate view/lighting; check LDR alpha and emission, not actual scene volumetric lighting.

`volume_render.render_volume(density, heat, kind, size, extinction=7.0, fade=1.0, view='front', emission_gain=1.0, detail=None)`

- Required names • density, heat, kind, size
- Result • Tuple (straight-alpha RGBA beauty, RGB LDR integrated emission).
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `density` • 3D ZYX nonnegative density
- `heat` • Matching heat array
- `kind` • Supported gas kind
- `size` • Output square size
- `extinction` • Optical extinction • `{"default_expression": "7.0"}`
- `fade` • Fade multiplier • `{"default_expression": "1.0"}`
- `view` • front/side/back • `{"default_expression": "'front'"}`
- `emission_gain` • Emission gain • `{"default_expression": "1.0"}`
- `detail` • Optional matching detail field • `{"default_expression": "None"}`

### `amt.volume_render.resize_float`

volume render.resize float

`volume_render.resize_float(a, size)`

- Required names • a, size
- Result • Implementation helper. Source return evidence: name a, call zoom
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `a` • a (positional_or_keyword, required)
- `size` • Square viewport width in pixels

### `amt.volume_render.rgba_image`

volume render.rgba image

`volume_render.rgba_image(premult, alpha, size, bleed=8)`

- Required names • premult, alpha, size
- Result • Implementation helper. Source return evidence: call Image.fromarray
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `premult` • premult (positional_or_keyword, required)
- `alpha` • alpha (positional_or_keyword, required)
- `size` • Square viewport width in pixels
- `bleed` • bleed (positional_or_keyword, optional) • `{"default_expression": "8"}`

### `amt.volume_render.srgb_to_linear`

volume render.srgb to linear

`volume_render.srgb_to_linear(x)`

- Required names • x
- Result • Implementation helper. Source return evidence: call np.where
- Check • diagnostics.validate + inspect
- Delivery • inspect runtime.export compatibility before packaging
- `x` • x (positional_or_keyword, required)

## cli

### `cli.animation-inspect`

Sample supported clip poses and deformed geometry.

`amt animation-inspect`

- Required names • file
- Result • Inspect loop, bounds and triangle distortion; no continuous contact guarantee.
- Check • Inspect loop, bounds and triangle distortion; no continuous contact guarantee.
- Delivery • CLI authoring command, see output roles
- Limits • Use unique name or quoted #index; choose enough samples, no morph/cubic review.

### `cli.asset-contract`

Inspect files and versioned export roles from a verified build or extracted package.

`amt asset-contract`

- Required names • directory, asset
- Result • Use the reported filename, hash, format, precision, clip duration or decoded sample in the consuming importer.
- Check • Use the reported filename, hash, format, precision, clip duration or decoded sample in the consuming importer.
- Delivery • CLI authoring command, see output roles
- Limits • Check decoder precision and target import separately. Frames are zero-based and texels are frame-local.

### `cli.audio`

Discover and render offline Foley sounds.

`amt audio`

- Required names • operation
- Result • Inspect manifest.json and audition the set.
- Check • Inspect manifest.json and audition the set.
- Delivery • CLI authoring command, see output roles
- Limits • Use a fresh output directory.

### `cli.audio-compare`

Compare decoded WAV spectral and temporal shapes with gain-invariant metrics.

`amt audio-compare`

- Required names • first, second
- Result • Inspect true peak, loudness and similarity; listen at matched level.
- Check • Inspect true peak, loudness and similarity; listen at matched level.
- Delivery • CLI authoring command, see output roles
- Limits • Separate spectral and time-envelope descriptors. Use --loop only for intended loops.

### `cli.audio-inspect`

Measure decoded WAV and optional loop metrics.

`amt audio-inspect`

- Required names • file
- Result • Listen at matched level; check true-peak estimate and duration.
- Check • Listen at matched level; check true-peak estimate and duration.
- Delivery • CLI authoring command, see output roles
- Limits • Use --loop only for intended loop; short clips may lack LUFS.

### `cli.audio-preview`

Write diagnostic waveform/spectrogram.

`amt audio-preview`

- Required names • file, out
- Result • Listen to exported audio, inspect clipping and transient/loop artifacts.
- Check • Listen to exported audio, inspect clipping and transient/loop artifacts.
- Delivery • CLI authoring command, see output roles
- Limits • Fresh output and --loop when appropriate; graphs not listening.

### `cli.audit`

Check actual verified output semantics.

`amt audit`

- Required names • directory
- Result • Read per-asset warnings, errors and checks; fix causes and inspect art separately.
- Check • Read per-asset warnings, errors and checks; fix causes and inspect art separately.
- Delivery • CLI authoring command, see output roles
- Limits • Run after build or unpacking; REVIEW is not ERROR and PASS is technical only.

### `cli.blender`

Run a trusted local author script explicitly.

`amt blender`

- Required names • script, out
- Result • Inspect produced GLB and license, then import/audit as needed.
- Check • Inspect produced GLB and license, then import/audit as needed.
- Delivery • CLI authoring command, see output roles
- Limits • Never execute unknown scripts or treat this as automatic manifest action; use available local Blender.

### `cli.bridge`

Plan or publish selected roles. Repeat --target for a multi-platform bundle.

`amt bridge`

- Required names • directory, target
- Result • Use bridge-verify and test actual consumer import and rendering.
- Check • Use bridge-verify and test actual consumer import and rendering.
- Delivery • CLI authoring command, see output roles
- Limits • No renderer or game policy is chosen. Explicitly select roles and preserve precision.

### `cli.bridge-verify`

Check bridge payload and helper hashes against its manifest.

`amt bridge-verify`

- Required names • directory
- Result • Validate copied files before loading and test the actual target separately.
- Check • Validate copied files before loading and test the actual target separately.
- Delivery • CLI authoring command, see output roles
- Limits • Integrity is not runtime compatibility, rendering quality or a signed authenticity guarantee.

### `cli.build`

Create verified authoring outputs without delivery audit.

`amt build`

- Required names • project, out
- Result • Run verify/audit and review before pack; use deliver for complete workflow.
- Check • Run verify/audit and review before pack; use deliver for complete workflow.
- Delivery • CLI authoring command, see output roles
- Limits • Fresh directory, stable external source files; no overwrite.

### `cli.bundle-inspect`

Inventory actual tracked files and metadata in verified bundle.

`amt bundle-inspect`

- Required names • directory
- Result • Use explicit filename for map/take bundles; check hashes and provenance.
- Check • Use explicit filename for map/take bundles; check hashes and provenance.
- Delivery • CLI authoring command, see output roles
- Limits • Use build root or unpacked ZIP; don't modify files in place.

### `cli.capabilities`

Find recipe contracts, families and detected backends.

`amt capabilities`

- Required names • none declared
- Result • Use describe and preflight for actual dependency structure.
- Check • Use describe and preflight for actual dependency structure.
- Delivery • CLI authoring command, see output roles
- Limits • Filter by prefix; family compatibility is coarse.

### `cli.catalog`

Compare related recipes or consume structured contracts.

`amt catalog`

- Required names • none declared
- Result • Select smallest useful recipe and verify against source constraints.
- Check • Select smallest useful recipe and verify against source constraints.
- Delivery • CLI authoring command, see output roles
- Limits • Filter by --prefix to avoid loading irrelevant context.

### `cli.character-inspect`

Inspect joints, skins, morph targets and clips.

`amt character-inspect`

- Required names • file
- Result • Review weights, poses and real importer.
- Check • Review weights, poses and real importer.
- Delivery • CLI authoring command, see output roles
- Limits • Request actual required names; no anatomy or repair certification.

### `cli.compare-assets`

Compare independent original and candidate at common scale.

`amt compare-assets`

- Required names • before, after, out
- Result • Read actual size/count deltas and preview limitations; review target import.
- Check • Read actual size/count deltas and preview limitations; review target import.
- Delivery • CLI authoring command, see output roles
- Limits • Choose same semantic asset and fresh output; does not align time or certify equivalence.

### `cli.deliver`

Build, audit and export selected final assets atomically.

`amt deliver`

- Required names • project, out
- Result • Review delivery.json, audit.json, assets.zip and optional quality folder; target import separate.
- Check • Review delivery.json, audit.json, assets.zip and optional quality folder; target import separate.
- Delivery • CLI authoring command, see output roles
- Limits • Use new --out, explicit --ids; --strict rejects warnings; include dependencies only deliberately.

### `cli.describe`

Read exact contract and best practices for one recipe.

`amt describe`

- Required names • kind
- Result • Check required fields, examples, nested contracts and backend before building.
- Check • Check required fields, examples, nested contracts and backend before building.
- Delivery • CLI authoring command, see output roles
- Limits • Use --brief for compact parameter and return contracts.

### `cli.destruction`

Split solids and edit volumes.

`amt destruction`

- Required names • operation
- Result • Inspect the signature and the documented return value.
- Check • Inspect the signature and the documented return value.
- Delivery • CLI authoring command, see output roles
- Limits • Check input types and coordinate conventions.

### `cli.diagnose`

Review an asset, parameter mapping or catalogue coverage

`amt diagnose`

- Required names • none declared
- Result • Inspect issue codes and coverage.
- Check • Inspect issue codes and coverage.
- Delivery • CLI authoring command, see output roles
- Limits • Check input data and report limitations.

### `cli.doctor`

Detect installed modules and executable locations.

`amt doctor`

- Required names • none declared
- Result • Run a small real operation for optional backend before committing pipeline.
- Check • Run a small real operation for optional backend before committing pipeline.
- Delivery • CLI authoring command, see output roles
- Limits • Not functional certification; no implicit install.

### `cli.events`

Create events and time curves.

`amt events`

- Required names • operation
- Result • Inspect the signature and the documented return value.
- Check • Inspect the signature and the documented return value.
- Delivery • CLI authoring command, see output roles
- Limits • Check input types and coordinate conventions.

### `cli.find`

Find operations by intent.

`amt find`

- Required names • query
- Result • Inspect the signature and the documented return value.
- Check • Inspect the signature and the documented return value.
- Delivery • CLI authoring command, see output roles
- Limits • Check input types and coordinate conventions.

### `cli.fluid-inspect`

Validate exported liquid geometry, maps and integration data.

`amt fluid-inspect`

- Required names • directory
- Result • Check ledger, height, normal/flow encoding and map roles; verify build separately.
- Check • Check ledger, height, normal/flow encoding and map roles; verify build separately.
- Delivery • CLI authoring command, see output roles
- Limits • Point to asset directory; not file hash verification or scene rendering.

### `cli.geometry`

Build geometry and check surface contacts.

`amt geometry`

- Required names • operation
- Result • Inspect the signature and the documented return value.
- Check • Inspect the signature and the documented return value.
- Delivery • CLI authoring command, see output roles
- Limits • Check input types and coordinate conventions.

### `cli.inspect`

Read supported GLB structure and scene metrics.

`amt inspect`

- Required names • file
- Result • Check triangle instances, units, bounds, materials and target import.
- Check • Check triangle instances, units, bounds, materials and target import.
- Delivery • CLI authoring command, see output roles
- Limits • Core self-contained GLB, base-pose bounds; not full Khronos conformance.

### `cli.layout`

Plan spatial layouts and place objects.

`amt layout`

- Required names • operation
- Result • Inspect the signature and the documented return value.
- Check • Inspect the signature and the documented return value.
- Delivery • CLI authoring command, see output roles
- Limits • Check input types and coordinate conventions.

### `cli.list`

Discover candidates by recipe prefix, not every generator at once.

`amt list`

- Required names • none declared
- Result • Compare summaries then describe the specific recipe.
- Check • Compare summaries then describe the specific recipe.
- Delivery • CLI authoring command, see output roles
- Limits • Use --available only to filter detected optional backends; do not infer working installations.

### `cli.material`

Create surface maps and masks.

`amt material`

- Required names • operation
- Result • Inspect the signature and the documented return value.
- Check • Inspect the signature and the documented return value.
- Delivery • CLI authoring command, see output roles
- Limits • Check input types and coordinate conventions.

### `cli.material-preview`

Render material on a sphere or repeating plane using Blender Cycles.

`amt material-preview`

- Required names • directory, out
- Result • Compare repeat at multiple scales and light angles. Verify tangent convention and coverage in the target importer.
- Check • Compare repeat at multiple scales and light angles. Verify tangent convention and coverage in the target importer.
- Delivery • CLI authoring command, see output roles
- Limits • Use actual asset directory, new output, correct backend; no AO/displacement simulation.

### `cli.motion-inspect`

Measure trajectories and optional explicit sampled motion checks.

`amt motion-inspect`

- Required names • file, clip
- Result • Read maximum errors and grid; test between-key motion/engine separately.
- Check • Read maximum errors and grid; test between-key motion/engine separately.
- Delivery • CLI authoring command, see output roles
- Limits • Choose clip, exact nodes and valid check JSON; --strict for mandatory limits.

### `cli.optimization-inventory`

Identify repeated bytes and optimization evidence.

`amt optimization-inventory`

- Required names • directory
- Result • Use hashes and actual selection; keep tracked build immutable.
- Check • Use hashes and actual selection; keep tracked build immutable.
- Delivery • CLI authoring command, see output roles
- Limits • Do not automatically delete files or assume duplicate filenames are interchangeable.

### `cli.optimize-target`

Evaluate candidates for explicit byte/triangle/texture/key goal.

`amt optimize-target`

- Required names • file, out, license, goal
- Result • Compare actual measures, silhouette/pose/audio evidence; no automatic acceptance.
- Check • Compare actual measures, silhouette/pose/audio evidence; no automatic acceptance.
- Delivery • CLI authoring command, see output roles
- Limits • Choose maximum and constraints; lossless first; opt in to lossy flags, real license and new directory.

### `cli.overview`

Discover installed recipes, commands, relevant tools and optional backend availability.

`amt overview`

- Required names • none declared
- Result • Inspect the chosen recipe via describe and build its example.
- Check • Inspect the chosen recipe via describe and build its example.
- Delivery • CLI authoring command, see output roles
- Limits • Search English terms from the contracts. Optional backend detection checks installation.

### `cli.pack`

Export selected IDs from a verified build.

`amt pack`

- Required names • directory, out, ids
- Result • Unpack and verify; include standalone maps/takes only if needed in target.
- Check • Unpack and verify; include standalone maps/takes only if needed in target.
- Delivery • CLI authoring command, see output roles
- Limits • Explicit --ids and new ZIP; authoring dependencies not automatically included.

### `cli.particles`

Simulate particle motion and spatial reactions.

`amt particles`

- Required names • operation
- Result • Inspect the signature and the documented return value.
- Check • Inspect the signature and the documented return value.
- Delivery • CLI authoring command, see output roles
- Limits • Check input types and coordinate conventions.

### `cli.plan`

Validate manifest structure and dependency order.

`amt plan`

- Required names • project
- Result • Review order and actual selected dependencies before build.
- Check • Review order and actual selected dependencies before build.
- Delivery • CLI authoring command, see output roles
- Limits • Not full parameter/backend QA; use preflight as additional check.

### `cli.preflight`

Detect manifest and known dependency-family/backend problems cheaply.

`amt preflight`

- Required names • project
- Result • Only proceed on ready; run actual build and audit.
- Check • Only proceed on ready; run actual build and audit.
- Delivery • CLI authoring command, see output roles
- Limits • Select final IDs; does not validate all nested values or local file content.

### `cli.quality-report`

Collect actual metrics and diagnostic previews in one directory.

`amt quality-report`

- Required names • directory, out
- Result • Review missing analyses/warnings and actual images/animation/audio; no aesthetic score.
- Check • Review missing analyses/warnings and actual images/animation/audio; no aesthetic score.
- Delivery • CLI authoring command, see output roles
- Limits • Use fresh path outside protected build; --ids limits review, not full audit; --no-previews still measures.

### `cli.render`

Render supported GLB via local Blender.

`amt render`

- Required names • file, out
- Result • Check real render and backend warning; still inspect target importer.
- Check • Check real render and backend warning; still inspect target importer.
- Delivery • CLI authoring command, see output roles
- Limits • Use trusted local source, new output, modest resolution/samples for draft.

### `cli.review`

Create existing image/audio/model diagnostic contact sheets.

`amt review`

- Required names • directory, out
- Result • Inspect actual generated previews and missing optional checks.
- Check • Inspect actual generated previews and missing optional checks.
- Delivery • CLI authoring command, see output roles
- Limits • New directory outside protected output; not real PBR rendering.

### `cli.runtime`

Export runtime data for JavaScript, WebGL, WebGPU and Godot.

`amt runtime`

- Required names • operation
- Result • Inspect the signature and the documented return value.
- Check • Inspect the signature and the documented return value.
- Delivery • CLI authoring command, see output roles
- Limits • Check input types and coordinate conventions.

### `cli.select-variant`

Record a deliberate candidate choice and reason.

`amt select-variant`

- Required names • directory, candidate, reason, out
- Result • Check candidate ID/hash and documented rationale; source preserved.
- Check • Check candidate ID/hash and documented rationale; source preserved.
- Delivery • CLI authoring command, see output roles
- Limits • Select only after review; new output; numerical suggestion is not mandatory.

### `cli.verify`

Check integrity of tracked build/selected bundle.

`amt verify`

- Required names • directory
- Result • Treat any mismatch as invalid, rebuild from stable originals.
- Check • Treat any mismatch as invalid, rebuild from stable originals.
- Delivery • CLI authoring command, see output roles
- Limits • Read-only, not artistic or full format conformance.

### `cli.vfx-preview`

Review actual atlas sequence on contrasting background.

`amt vfx-preview`

- Required names • directory, out
- Result • Inspect seam, alpha, frame rects and motion; target blend separate.
- Check • Inspect seam, alpha, frame rects and motion; target blend separate.
- Delivery • CLI authoring command, see output roles
- Limits • Select view if supported; source fps authoritative, GIF timing quantized.

### `cli.workflow-compile`

Expand reusable data-only templates or nested components into a schema-1 manifest.

`amt workflow-compile`

- Required names • workflow
- Result • Inspect compiled names, params and dependency DAG; ordinary CLI can build it.
- Check • Inspect compiled names, params and dependency DAG; ordinary CLI can build it.
- Delivery • CLI authoring command, see output roles
- Limits • Keep source paths relative to workflow root; --out must be new and same root.

### `cli.workflow-deliver`

Run a template or nested component workflow through existing build/audit/package pipeline.

`amt workflow-deliver`

- Required names • workflow, out
- Result • Inspect compiled-project.json, audit and selected ZIP, not just exit code.
- Check • Inspect compiled-project.json, audit and selected ZIP, not just exit code.
- Delivery • CLI authoring command, see output roles
- Limits • Fresh output and final IDs; choose strict/include-dependencies/quality-report deliberately.

### `cli.workflow-plan`

Preflight a compiled template or nested component graph without build.

`amt workflow-plan`

- Required names • workflow
- Result • Read ready and order; still run real delivery.
- Check • Read ready and order; still run real delivery.
- Delivery • CLI authoring command, see output roles
- Limits • Select final namespaced IDs; exact placeholder syntax only.

## dsp

### `dsp.convolve`

Convolve with a mono impulse response and truncate the tail at graph duration.

`DSP convolve`

- Required names • none declared
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound

### `dsp.delay`

Mix delayed repetitions with wet level and feedback.

`DSP delay`

- Required names • seconds
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `seconds` • 1/48000..5
- `wet` • 0..1 default .5
- `feedback` • 0...95 default .3; up to 64 taps

### `dsp.distortion`

Apply soft saturation through a scaled hyperbolic tangent.

`DSP distortion`

- Required names • none declared
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `drive` • .01..30 default 2; tanh waveshaping

### `dsp.dsp`

Remove DC and apply filtering, EQ and linked compression.

`DSP dsp`

- Required names • none declared
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `highpass_hz` • 0..2000 Hz, default 20
- `lowpass_hz` • 100..23500 Hz, default 22000
- `eq` • Up to eight hz/db/q bands
- `compressor` • threshold_db, ratio, attack_ms, release_ms
- `peak_db` • Accepted, applied only at write_take
- `rms_db` • Accepted, applied only at write_take
- `bits` • Accepted, applied only at write_take

### `dsp.envelope`

Scale the signal using amplitude curve keys in the range 0..4.

`DSP envelope`

- Required names • keys
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `keys` • 2..32 [normalized time, amplitude 0..4] keys from 0 to 1

### `dsp.filter`

Apply a Butterworth filter with scalar cutoff or two ordered band edges.

`DSP filter`

- Required names • type, hz
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `type` • lowpass/highpass/bandpass/bandstop
- `hz` • cutoff Hz or increasing pair, below 24000
- `order` • 1..6 default 2

### `dsp.gain`

Apply fixed gain in decibels to both channels.

`DSP gain`

- Required names • db
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `db` • -80..24 dB required

### `dsp.input`

Read a named external buffer using exact length or pad_trim.

`DSP input`

- Required names • name
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `name` • key in supplied 48 kHz buffers
- `fit` • exact (default) or pad_trim
- `offset_s` • 0..duration, pad_trim only

### `dsp.mix`

Mix sources with one gain in decibels per input.

`DSP mix`

- Required names • none declared
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `gains_db` • one -80..24 dB value per input, default all 0

### `dsp.multiply`

Multiply two signals sample by sample with mono broadcasting.

`DSP multiply`

- Required names • none declared
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound

### `dsp.oscillator`

Generate a sine with optional mono frequency modulation below Nyquist.

`DSP oscillator`

- Required names • hz
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `hz` • 0..22000
- `amplitude` • 0..4, default 1
- `fm_hz` • 0..22000, default 0; resulting instantaneous frequency must be below Nyquist
- `phase` • radians, default 0

### `dsp.pan`

Place a source in a stereo field between left and right.

`DSP pan`

- Required names • none declared
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `pan` • -1..1, default 0

### `dsp.synth`

Render a configured synthesis layer on the graph timeline.

`DSP synth`

- Required names • type
- Result • 48 kHz float signal, mono or stereo depending on node and inputs
- Check • diagnostics.inspect(kind=audio)
- Delivery • runtime.export signal or Sound
- `type` • modal, noise, harmonic, bursts or contact (see audio.compose nested contracts)
- `design` • existing synthesis design object

## gd

### `gd.acceleration`

Evaluate the portable expression in local metres per second squared.

`Godot acceleration(spec: Dictionary, point: Vector3)`

- Required names • spec, point
- Result • Vector3
- Check • diagnostics.validate
- Delivery • gd

### `gd.advance_particles`

In-place semi-implicit Euler step for caller-owned position and velocity buffers.

`Godot advance_particles(spec: Dictionary, points: PackedVector3Array, velocities: PackedVector3Array, dt: float)`

- Required names • spec, points, velocities, dt
- Result • bool
- Check • diagnostics.validate
- Delivery • gd

### `gd.atlas_frame`

Choose the atlas rectangle at playback time in seconds.

`Godot atlas_frame(spec: Dictionary, seconds: float)`

- Required names • spec, seconds
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.atlas_uv`

Map local UV to texel centres inside a top-left atlas rectangle.

`Godot atlas_uv(spec: Dictionary, index: int, uv: Vector2, repeat: bool = false)`

- Required names • spec, index, uv
- Result • Vector2
- Check • diagnostics.validate
- Delivery • gd

### `gd.audio_stream`

Create a playable Godot audio stream from exported sound samples.

`Godot audio_stream(sound: Dictionary, gains: Dictionary = {})`

- Required names • sound
- Result • AudioStreamWAV
- Check • diagnostics.validate
- Delivery • gd

### `gd.convert_frame`

Transform points, vectors or normals between coordinate frames.

`Godot convert_frame(value: Vector3, source: Transform3D, target: Transform3D, kind: String = "point")`

- Required names • value, source, target
- Result • Vector3
- Check • diagnostics.validate
- Delivery • gd

### `gd.decode_packed16`

Reconstruct one normalized scalar from two linear RG samples.

`Godot decode_packed16(rg: Vector2)`

- Required names • rg
- Result • float
- Check • diagnostics.validate
- Delivery • gd

### `gd.decode_runtime`

Unpack binary channels by dtype, byte offset and shape.

`Godot decode_runtime(manifest: Dictionary, data: PackedByteArray, verify: bool = true)`

- Required names • manifest, data
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.decode_scalar`

Recover a physical scalar using the stored offset and scale.

`Godot decode_scalar(spec: Dictionary, unorm: float)`

- Required names • spec, unorm
- Result • float
- Check • diagnostics.validate
- Delivery • gd

### `gd.decode_velocity`

Decode two signed velocity components in metres per second.

`Godot decode_velocity(spec: Dictionary, rg: Vector2)`

- Required names • spec, rg
- Result • Vector2
- Check • diagnostics.validate
- Delivery • gd

### `gd.events_between`

Select events in the half-open time interval [start, end).

`Godot events_between(events: Array, start: float, end: float)`

- Required names • events, start, end
- Result • Array
- Check • diagnostics.validate
- Delivery • gd

### `gd.load_bonds`

Apply load to bond damage and identify newly broken links.

`Godot load_bonds(graph: Dictionary, loads: Variant)`

- Required names • graph, loads
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.local_to_world`

Map a local point into the placed box frame relative to its pivot.

`Godot local_to_world(box: Dictionary, point: Vector3, pivot: Vector3 = Vector3.ZERO)`

- Required names • box, point
- Result • Vector3
- Check • diagnostics.validate
- Delivery • gd

### `gd.make_assembly`

Instantiate in parent order. Override individual material bindings by node name.

`Godot make_assembly(spec: Dictionary, overrides: Dictionary = {})`

- Required names • spec
- Result • Node3D
- Check • diagnostics.validate
- Delivery • gd

### `gd.make_mesh`

Create a reusable Godot mesh from a decoded Python Mesh.

`Godot make_mesh(spec: Dictionary)`

- Required names • spec
- Result • ArrayMesh
- Check • diagnostics.validate
- Delivery • gd

### `gd.mesh_arrays`

Convert a decoded mesh to Godot ArrayMesh surface channels.

`Godot mesh_arrays(mesh: Dictionary, flip_winding: bool = true)`

- Required names • mesh
- Result • Array
- Check • diagnostics.validate
- Delivery • gd

### `gd.mix_layers`

Mix named sound layers using caller-supplied gain overrides.

`Godot mix_layers(sound: Dictionary, gains: Dictionary = {})`

- Required names • sound
- Result • PackedFloat32Array
- Check • diagnostics.validate
- Delivery • gd

### `gd.particle_frame`

Slice particle channels using frame offsets and a frame index.

`Godot particle_frame(cache: Dictionary, index: int)`

- Required names • cache, index
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.particle_player`

Return one MultiMesh player for variable populations. Call seek, set speed, paused or repeat.

`Godot particle_player(cache: Dictionary, mesh: Mesh)`

- Required names • cache, mesh
- Result • MultiMeshInstance3D
- Check • diagnostics.validate
- Delivery • gd

### `gd.read_field`

Read a field from disk with its dimensional metadata.

`Godot read_field(directory: String)`

- Required names • directory
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.read_manifest`

Read a schema-1 Bridge manifest from a local path.

`Godot read_manifest(path: String)`

- Required names • path
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.read_runtime`

Read a Bridge manifest and decode its adjacent runtime buffer.

`Godot read_runtime(manifest_path: String, verify: bool = true)`

- Required names • manifest_path
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.role`

Look up one bound asset role by binding ID and role name.

`Godot role(manifest: Dictionary, binding: String, name: String)`

- Required names • manifest, binding, name
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.role_path`

Resolve a role file beside the supplied manifest path.

`Godot role_path(manifest_path: String, spec: Dictionary)`

- Required names • manifest_path, spec
- Result • String
- Check • diagnostics.validate
- Delivery • gd

### `gd.sample_track`

Sample a time track at the requested time in seconds.

`Godot sample_track(track: Dictionary, seconds: float)`

- Required names • track, seconds
- Result • Variant
- Check • diagnostics.validate
- Delivery • gd

### `gd.shader_parameters`

Extract texture decoding parameters from role metadata.

`Godot shader_parameters(spec: Dictionary)`

- Required names • spec
- Result • Dictionary
- Check • diagnostics.validate
- Delivery • gd

### `gd.support_groups`

Find connected support components after broken bonds are removed.

`Godot support_groups(graph: Dictionary)`

- Required names • graph
- Result • Array
- Check • diagnostics.validate
- Delivery • gd

### `gd.vector_texture`

Upload RGB float slices, X fastest. Coordinates use the exported origin and spacing in ZYX order.

`Godot vector_texture(grid: Dictionary)`

- Required names • grid
- Result • ImageTexture3D
- Check • diagnostics.validate
- Delivery • gd

## gdshader

### `gdshader.amt_atlas_uv`

Map UV into a frame with half-texel inset and optional repetition.

`Godot shader amt_atlas_uv(vec2 uv, vec4 rect, vec2 atlas_size, bool repeat_uv)`

- Required names • uv, rect, atlas_size, repeat_uv
- Result • vec2
- Check • diagnostics.validate
- Delivery • gdshader

### `gdshader.amt_damage`

Accumulate resisted load into a damage fraction capped at one.

`Godot shader amt_damage(float old, float load, float resistance, float protect)`

- Required names • old, load, resistance, protect
- Result • float
- Check • diagnostics.validate
- Delivery • gdshader

### `gdshader.amt_packed16`

Reconstruct a unit scalar from high and low linear texture bytes.

`Godot shader amt_packed16(vec2 rg)`

- Required names • rg
- Result • float
- Check • diagnostics.validate
- Delivery • gdshader

### `gdshader.amt_particle_center`

Predict particle centre with constant velocity over dt seconds.

`Godot shader amt_particle_center(vec3 p, vec3 velocity, float dt)`

- Required names • p, velocity, dt
- Result • vec3
- Check • diagnostics.validate
- Delivery • gdshader

### `gdshader.amt_scalar`

Decode a scaled scalar sample with additive offset.

`Godot shader amt_scalar(float unorm_value, float offset, float scale)`

- Required names • unorm_value, offset, scale
- Result • float
- Check • diagnostics.validate
- Delivery • gdshader

### `gdshader.amt_velocity`

Restore signed flow velocity from a normalized RG sample.

`Godot shader amt_velocity(vec2 rg, float scale)`

- Required names • rg, scale
- Result • vec2
- Check • diagnostics.validate
- Delivery • gdshader

## glsl

### `glsl.amt_atlas_uv`

Map UV into a frame with half-texel inset and optional repetition.

`WebGL amt_atlas_uv(vec2 uv, vec4 rect, vec2 atlas_size, bool repeat_uv)`

- Required names • uv, rect, atlas_size, repeat_uv
- Result • vec2
- Check • diagnostics.validate
- Delivery • glsl

### `glsl.amt_damage`

Accumulate resisted load into a damage fraction capped at one.

`WebGL amt_damage(float old, float load, float resistance, float protect)`

- Required names • old, load, resistance, protect
- Result • float
- Check • diagnostics.validate
- Delivery • glsl

### `glsl.amt_packed16`

Reconstruct a unit scalar from high and low linear texture bytes.

`WebGL amt_packed16(vec2 rg)`

- Required names • rg
- Result • float
- Check • diagnostics.validate
- Delivery • glsl

### `glsl.amt_particle_center`

Predict particle centre with constant velocity over dt seconds.

`WebGL amt_particle_center(vec3 p, vec3 velocity, float dt)`

- Required names • p, velocity, dt
- Result • vec3
- Check • diagnostics.validate
- Delivery • glsl

### `glsl.amt_scalar`

Decode a scaled scalar sample with additive offset.

`WebGL amt_scalar(float unorm_value, float offset, float scale)`

- Required names • unorm_value, offset, scale
- Result • float
- Check • diagnostics.validate
- Delivery • glsl

### `glsl.amt_velocity`

Restore signed flow velocity from a normalized RG sample.

`WebGL amt_velocity(vec2 rg, float scale)`

- Required names • rg, scale
- Result • vec2
- Check • diagnostics.validate
- Delivery • glsl

## js

### `js.accumulateDamage`

Combine existing damage with resisted load and report failure.

`JS accumulateDamage(old,load,resistance=1,protect=0)`

- Required names • old, load
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.atlasFrame`

Choose the atlas rectangle at playback time in seconds.

`JS atlasFrame(spec, seconds)`

- Required names • spec, seconds
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.atlasUV`

Map local UV to texel centres inside a top-left atlas rectangle.

`JS atlasUV(spec, index, u, v, {repeat=false}={})`

- Required names • spec, index, u, v
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.attach`

Place a box against a selected face with a UV anchor and gap.

`JS attach(target,size,face='top',{uv=[.5,.5],gap=0,turn,asset='',parent=''}={})`

- Required names • target, size
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.chooseLayout`

Search candidate placements within a budget and reject blocked boxes.

`JS chooseLayout(tasks,{budget=10000,blocked=[],accept=()=>true}={})`

- Required names • tasks
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.decodeField`

Interpret a raw field buffer with its supplied field metadata.

`JS decodeField(meta, buffer)`

- Required names • meta, buffer
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.decodePacked16`

Reconstruct one normalized scalar from two linear RG samples.

`JS decodePacked16(r,g)`

- Required names • r, g
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.decodeRuntime`

Unpack binary channels by dtype, byte offset and shape.

`JS decodeRuntime(manifest,buffer)`

- Required names • manifest, buffer
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.decodeScalar`

Recover a physical scalar using the stored offset and scale.

`JS decodeScalar(spec, unorm)`

- Required names • spec, unorm
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.decodeSigned`

Remap a normalized channel from [0,1] to [-1,1].

`JS decodeSigned(v)`

- Required names • v
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.decodeVelocity`

Decode two signed velocity components in metres per second.

`JS decodeVelocity(spec,r,g)`

- Required names • spec, r, g
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.eventsBetween`

Select events in the half-open time interval [start, end).

`JS eventsBetween(events,start,end)`

- Required names • events, start, end
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.fetchField`

Fetch field metadata and binary values from a directory URL.

`JS fetchField(directoryURL)`

- Required names • directoryURL
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.fetchManifest`

Fetch and parse a Bridge manifest from its URL.

`JS fetchManifest(url)`

- Required names • url
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.fetchRole`

Download a role payload and optionally verify its digest.

`JS fetchRole(manifestURL, spec, { verify = false } = {})`

- Required names • manifestURL, spec
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.fetchRuntime`

Fetch the runtime manifest and decode its typed binary channels.

`JS fetchRuntime(url,options={})`

- Required names • url
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.loadBonds`

Apply load to bond damage and identify newly broken links.

`JS loadBonds(graph,loads)`

- Required names • graph, loads
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.localToWorld`

Map a local point into the placed box frame relative to its pivot.

`JS localToWorld(box,point,pivot=[0,0,0])`

- Required names • box, point
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.mixLayers`

Mix named sound layers using caller-supplied gain overrides.

`JS mixLayers(sound,gains={})`

- Required names • sound
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.namedRandom`

Create a deterministic random stream keyed by seed and name.

`JS namedRandom(seed,name)`

- Required names • seed, name
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.overlap`

Test whether two box interiors overlap beyond contact tolerance.

`JS overlap(a,b)`

- Required names • a, b
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.particleFrame`

Slice particle channels using frame offsets and a frame index.

`JS particleFrame(cache,i)`

- Required names • cache, i
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.role`

Look up one bound asset role by binding ID and role name.

`JS role(manifest, binding, name)`

- Required names • manifest, binding, name
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.roleURL`

Resolve a role URL relative to its Bridge manifest URL.

`JS roleURL(manifestURL, spec)`

- Required names • manifestURL, spec
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.sampleTrack`

Sample a time track at the requested time in seconds.

`JS sampleTrack(track,t)`

- Required names • track, t
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.shaderParameters`

Extract texture decoding parameters from role metadata.

`JS shaderParameters(spec)`

- Required names • spec
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.srgbToLinear`

Convert one sRGB channel to linear light before arithmetic.

`JS srgbToLinear(v)`

- Required names • v
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.supportGroups`

Find connected support components after broken bonds are removed.

`JS supportGroups(graph)`

- Required names • graph
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.textureFormat`

Choose a texture format from role metadata and graphics API.

`JS textureFormat(spec, target)`

- Required names • spec, target
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.uploadChannelGL`

Allocate and fill a WebGL buffer from a decoded typed channel.

`JS uploadChannelGL(gl,channel,target=gl.ARRAY_BUFFER,usage=gl.STATIC_DRAW)`

- Required names • gl, channel
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.uploadChannelGPU`

Create a WebGPU buffer for a typed channel with explicit usage.

`JS uploadChannelGPU(device,channel,usage)`

- Required names • device, channel, usage
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.uploadWebGL2`

Upload RGBA texture pixels to a WebGL 2 context.

`JS uploadWebGL2(gl, spec, rgba)`

- Required names • gl, spec, rgba
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

### `js.uploadWebGPU`

Upload RGBA texture pixels to a WebGPU device with usage flags.

`JS uploadWebGPU(device, spec, rgba, usage=GPUTextureUsage.TEXTURE_BINDING|GPUTextureUsage.COPY_DST)`

- Required names • device, spec, rgba
- Result • dynamic
- Check • diagnostics.validate
- Delivery • js

## recipe.animation

### `recipe.animation.author`

Append authored local TRS clips.

`Recipe animation.author`

- Required names • clips
- Result • GLB with appended clips
- Check • Sample poses and loops, verify axes and actual duration; check deformation.
- Delivery • integration.export_bridge for supported roles
- Limits • No state machine or constraints; only authored tracks.

### `recipe.animation.bake`

Trim and resample LINEAR/STEP TRS clip.

`Recipe animation.bake`

- Required names • clip, name, start, end
- Result • GLB with baked clip
- Check • Compare original and baked poses near keys and discontinuities; check end time.
- Delivery • integration.export_bridge for supported roles
- Limits • LINEAR/STEP TRS only; no cubic spline or morph tracks.

### `recipe.animation.compose`

Bake ordered override and additive local animation layers.

`Recipe animation.compose`

- Required names • name, duration, layers
- Result • Self-contained GLB with skin or new baked clip; JSON rig/motion report and asset metadata.
- Check • Sample transition boundaries and loop, verify selected nodes remain unchanged outside masks, check contacts and deformation.
- Delivery • integration.export_bridge for supported roles
- Limits • LINEAR TRS only; no STEP/cubic/morph channels; no automatic transitions, collision or root-motion semantics. A nonzero layer envelope at interior boundaries can introduce an abrupt transition.

### `recipe.animation.constrain`

Bake two-bone IK over an existing animated base clip.

`Recipe animation.constrain`

- Required names • name, clip, chain, times, targets, pole
- Result • Self-contained GLB with skin or new baked clip; JSON rig/motion report and asset metadata.
- Check • Check maximum between-key sampled error, pole flips, deformation and optimized output; strict rejects declared failures.
- Delivery • integration.export_bridge for supported roles
- Limits • One direct two-bone chain; no angle limits, obstacle avoidance, contact physics or guaranteed between-key accuracy. LINEAR TRS only.

### `recipe.animation.ik`

Bake analytic two-bone IK to local rotation keyframes.

`Recipe animation.ik`

- Required names • name, chain, times, targets, pole
- Result • GLB with baked rotations
- Check • Sample between keys and inspect elbow direction; key accuracy not continuous contact.
- Delivery • integration.export_bridge for supported roles
- Limits • Offline two-bone IK, exact at keys only; no runtime IK.

### `recipe.animation.reduce`

Compact GLB and reduce linear TRS keys with explicit local error bounds; preserve STEP changes.

`Recipe animation.reduce`

- Required names • none declared
- Result • GLB and optimization.json
- Check • Review sampled world poses and motion contracts; reject if contacts or loop fail even when key count drops.
- Delivery • integration.export_bridge for supported roles
- Limits • Sampled rotation error, not continuous global guarantee; no cubic/morph compression.

### `recipe.animation.retarget`

Transfer explicit local rotation deltas between rigs.

`Recipe animation.retarget`

- Required names • clip, name, mapping
- Result • GLB with transferred clip
- Check • Inspect left/right orientation, contact drift and deformation; don't trust names alone.
- Delivery • integration.export_bridge for supported roles
- Limits • Rotation-only, no root motion, automatic humanoid mapping or foot locking.

## recipe.audio

### `recipe.audio.ambience`

Periodic designed machine and environmental ambience.

`Recipe audio.ambience`

- Required names • style
- Result • PCM16 WAV
- Check • Repeat loop several times and check discontinuity, spectrum and repetitive tonal artifacts.
- Delivery • integration.export_bridge for supported roles
- Limits • Synthetic mono loop, not a field recording.

### `recipe.audio.compose`

Compose independent modal, noise, harmonic, burst and licensed source layers with time curves and variants.

`Recipe audio.compose`

- Required names • duration, layers
- Result • 48 kHz mono/stereo PCM16 or PCM24 WAV takes; measured loudness and layer provenance in asset metadata.
- Check • Listen at matched level, solo layers to diagnose unwanted noise, check variant differences, clipping and loop length.
- Delivery • integration.export_bridge for supported roles
- Limits • Synthetic sounds are not recordings; no spatial runtime. Integrated loudness unavailable for clips shorter than 400 ms or below absolute gate. Estimated true peak, not certified. Gain-only target may be unreachable; non-strict reports REVIEW, strict rejects.

### `recipe.audio.compress`

Encode PCM WAV as verified FLAC or opt-in Ogg Vorbis.

`Recipe audio.compress`

- Required names • source, license
- Result • audio.flac or audio.ogg and optimization.json
- Check • Compare decoded sample grid, FFmpeg warning and optional libsndfile result; listen to lossy audio and test target decoder.
- Delivery • integration.export_bridge for supported roles
- Limits • Requires FFmpeg; SNR not perceived quality; loop metadata not transferred. For Vorbis decode-length mismatches, optional soundfile/libsndfile validates original encoded stream; FFmpeg discrepancy is reported and target compatibility remains unverified.

### `recipe.audio.environment`

Periodic synthetic environmental sound beds, optional stereo.

`Recipe audio.environment`

- Required names • style
- Result • WAV variants
- Check • Listen in stereo and mono, examine loop/peak and repetitive patterns.
- Delivery • integration.export_bridge for supported roles
- Limits • Synthetic ambience, not field recording.

### `recipe.audio.event`

Designed modal material impacts, fractures, footsteps, cinematic explosion and energy.

`Recipe audio.event`

- Required names • style
- Result • 48 kHz WAV variants
- Check • Listen for plausible impact/tail and repeated event fatigue; check peaks.
- Delivery • integration.export_bridge for supported roles
- Limits • Artistic synthesis; normalized intensity does not imply louder output.

### `recipe.audio.impact`

Designed impact/UI sound variations, not real recordings.

`Recipe audio.impact`

- Required names • style
- Result • WAV takes
- Check • Listen at matched level; check transient and tail, especially repeated playback.
- Delivery • integration.export_bridge for supported roles
- Limits • Synthetic sound, not measured acoustics.

### `recipe.audio.layered_impact`

Layered modal resonances, transient, low body and material-dependent secondary debris.

`Recipe audio.layered_impact`

- Required names • style
- Result • PCM16 WAV variants
- Check • Listen for unwanted gravel-like secondary clicks, attack and natural decay.
- Delivery • integration.export_bridge for supported roles
- Limits • Synthetic, not recorded; listen before acceptance.

### `recipe.audio.loudness`

Master a selected WAV using gated K-weighted loudness and estimated true peak constraints.

`Recipe audio.loudness`

- Required names • source, master
- Result • 48 kHz mono/stereo PCM16 or PCM24 WAV takes; measured loudness and layer provenance in asset metadata.
- Check • Read actual quantized PCM metrics and missed-target warning; compare against independent meter and listen.
- Delivery • integration.export_bridge for supported roles
- Limits • Synthetic sounds are not recordings; no spatial runtime. Integrated loudness unavailable for clips shorter than 400 ms or below absolute gate. Estimated true peak, not certified. Gain-only target may be unreachable; non-strict reports REVIEW, strict rejects.

### `recipe.audio.machine`

Mechanical harmonic/noise sound design with loop/start/stop modes.

`Recipe audio.machine`

- Required names • style
- Result • WAV variants
- Check • Check loop seam, tonal progression and repeated listening at target level.
- Delivery • integration.export_bridge for supported roles
- Limits • No runtime transitions; synthetic machinery, not recordings.

### `recipe.audio.master`

Master a selected recording or generated WAV with offline EQ, dynamics and level constraints.

`Recipe audio.master`

- Required names • source
- Result • WAV PCM16/24
- Check • Compare source and result at matched loudness; check shortened loop length and transient loss.
- Delivery • integration.export_bridge for supported roles
- Limits • True peak is estimated, not LUFS certification. Crossfade shortens length.

### `recipe.audio.mix`

Offline source-based sound layering with provenance.

`Recipe audio.mix`

- Required names • layers
- Result • WAV and source provenance
- Check • Listen to solo and combined layers, check clipping, stereo balance and tail.
- Delivery • integration.export_bridge for supported roles
- Limits • Offline mix only, pitch changes duration, no runtime mixer.

### `recipe.audio.prepare`

Prepare selected licensed WAV takes, resample, normalize, trim and optionally crossfade loops.

`Recipe audio.prepare`

- Required names • sources, license
- Result • PCM16 48 kHz WAV takes
- Check • Listen to all takes and repeat loops; check decoded channels, frame count, clipping and source license.
- Delivery • integration.export_bridge for supported roles
- Limits • Crossfade shortens the output; numerical checks do not replace listening.

### `recipe.audio.variations`

Seeded pitch and level variants from a single source.

`Recipe audio.variations`

- Required names • source
- Result • WAV variants
- Check • Listen to extreme variants, verify duration/loop and avoid repetitive artifacts.
- Delivery • integration.export_bridge for supported roles
- Limits • Pitch and duration are coupled; no independent time stretch.

## recipe.character

### `recipe.character.audit`

Preserve licensed skinned GLB and validate joint indices, weight sums, bind matrices, morph targets and required clips.

`Recipe character.audit`

- Required names • source, license
- Result • Original GLB and diagnostic metadata
- Check • Inspect normalized weights, pose behavior, morphs and target-engine importer.
- Delivery • integration.export_bridge for supported roles
- Limits • No generation of realistic anatomy, no repair or artistic certification.

### `recipe.character.morph`

Set defaults of existing authored morph targets without changing binary geometry or animation.

`Recipe character.morph`

- Required names • source, license, mesh, weights
- Result • GLB with updated defaults
- Check • Inspect default and animated pose in morph-capable renderer; base bounds not final shape.
- Delivery • integration.export_bridge for supported roles
- Limits • Does not create new shapes; bounds describe base mesh.

### `recipe.character.prepare`

Preserve existing skinned GLB with requested clips.

`Recipe character.prepare`

- Required names • source, license
- Result • Original skinned GLB
- Check • Inspect weights, clips and representative deformations; check target rig import.
- Delivery • integration.export_bridge for supported roles
- Limits • Does not create a skin or repair weights.

### `recipe.character.robot`

Static angular service robot with named armor parts, optics and joint sockets.

`Recipe character.robot`

- Required names • none declared
- Result • GLB and sockets
- Check • Review joint positions, actual proportions and component intersections.
- Delivery • integration.export_bridge for supported roles
- Limits • Stylized static robot, no skin/animation unless further processed.

## recipe.fluid

### `recipe.fluid.compose`

Offline liquid artwork, authored channels/falls/ballistic jets or conservative pool cache; synchronized maps, GLB and engine-neutral integration manifest.

`Recipe fluid.compose`

- Required names • mode
- Result • Synchronized RGBA atlas, tangent normal, foam/crust/emission masks, RG velocity map, optional emission and 16-bit pool depth, GLB proxy, integration.json, optional droplet sprite atlas and emitter data. Optional signed 16-bit ripple displacement for paths.
- Check • Run fluid-inspect, verify pool ledger and decoded height, watch playback/loop or final hold, check shader data color space and real target refraction/particles.
- Delivery • integration.export_bridge for supported roles
- Limits • No runtime CFD, terrain interaction, physical wetting, collision, interactive accumulation, calibrated viscosity or engine shader. Path speed is explicit. Pool uses conservative approximate height diffusion. Preview has no real refraction.

## recipe.image

### `recipe.image.atlas`

Pack named authored sprites into padded RGBA atlas.

`Recipe image.atlas`

- Required names • sources, license
- Result • RGBA atlas and sprite rectangles
- Check • Inspect every rect, gutters, crop/aspect and sampling at lower mip levels.
- Delivery • integration.export_bridge for supported roles
- Limits • Regular tile atlas, not optimal irregular packing.

### `recipe.image.sprite`

Trim and fit authored RGBA image with source-relative pivot.

`Recipe image.sprite`

- Required names • source, license
- Result • PNG sprite and pivot metadata
- Check • Check visible silhouette, transformed pivot metadata, alpha fringe and placement in target.
- Delivery • integration.export_bridge for supported roles
- Limits • Not a generator of original artwork; check visual cropping.

## recipe.material

### `recipe.material.compose`

Compose physically scaled scalar fields and independently authored PBR channels into material layers with explicit output maps.

`Recipe material.compose`

- Required names • base, tile_m
- Result • basecolor.png, orm.png; optional normal.png, physical 16-bit height.png, emission.png (sRGB), separate ao/roughness/metallic and layer masks. Map contract and field, layer and channel diagnostics in asset.json.
- Check • Check 2x2 repeat, actual height encoding, separate ORM equality and target normal/tangent convention; evaluate lighting not only color.
- Delivery • integration.export_bridge for supported roles
- Limits • Square material tiles. Procedural field lattices repeat; review seams in images and dependencies. Physical heights are composited before normal derivation; independently authored source tangent detail is retained approximately. MASK and BLEND describe coverage. Runtime transmission, refraction and displacement require separate target workflows.

### `recipe.material.detail`

Periodic multi-scale PBR with physical 16-bit relief and material-specific structures.

`Recipe material.detail`

- Required names • style
- Result • PBR PNG plus 16-bit height
- Check • Inspect height encoding, normal strength at real scale, repeats and roughness.
- Delivery • integration.export_bridge for supported roles
- Limits • Procedural stylized relief, not physically scanned properties.

### `recipe.material.layered`

Compose opaque PBR dependencies with noise, image or constant masks in linear color space.

`Recipe material.layered`

- Required names • base, layers
- Result • Composited PBR PNG and masks
- Check • Review blend boundary, normal recomputation/fallback, ORM and tiling.
- Delivery • integration.export_bridge for supported roles
- Limits • Only supported opaque materials; not a runtime material graph.

### `recipe.material.optimize`

Optimize a complete material map bundle coherently; preserve physical height scale and report per-map before/after metrics.

`Recipe material.optimize`

- Required names • material
- Result • Complete material map bundle plus optimization.json with before/after dimensions, per-map byte sizes, pixel equality for same-resolution maps, normal method and explicit role changes.
- Check • Compare matched roles, original height endpoints, pixel equality for lossless and normal/ORM quality for resize.
- Delivery • integration.export_bridge for supported roles
- Limits • No upscaling. Downsizing is lossy; no automatic GPU compression or mipmaps. Physical height keeps original encoding endpoints; independent normal maps filtered and renormalized. No normal/height inference. Source authoring masks are not copied.

### `recipe.material.pbr`

Prepare local authored PBR maps; pack ORM, preserve provenance.

`Recipe material.pbr`

- Required names • basecolor, roughness, metallic, license
- Result • PNG basecolor, ORM, optional normal; asset.json
- Check • Check ORM channels individually, normal +Y orientation, alpha mode, repeat seams and actual target lighting.
- Delivery • integration.export_bridge for supported roles
- Limits • No automatic recovery of physical properties; normal and height are mutually exclusive.

### `recipe.material.photo`

Prepare local square photo with optional illumination correction, seam crossfade and authored or inferred relief.

`Recipe material.photo`

- Required names • source, license
- Result • PBR PNG plus height where applicable
- Check • Check repeated seams, blurred joins, residual baked shadows and invented relief.
- Delivery • integration.export_bridge for supported roles
- Limits • Delighting and seams are approximations; luminance-derived height is not measured.

### `recipe.material.procedural`

Stylized tileable grain, brushed metal or wood-like surface.

`Recipe material.procedural`

- Required names • color
- Result • PNG PBR maps
- Check • Check tiling, contrast under neutral lighting and whether normals overwhelm the color.
- Delivery • integration.export_bridge for supported roles
- Limits • Simple synthetic patterns, not scanned materials.

### `recipe.material.surface`

Multi-scale tileable PBR surfaces with material-specific detail and metric normal scale.

`Recipe material.surface`

- Required names • style
- Result • PNG PBR maps
- Check • Inspect 2x2 repeats, roughness and silhouette of lighting rather than just base color.
- Delivery • integration.export_bridge for supported roles
- Limits • Stylized periodic synthetic detail.

## recipe.model

### `recipe.model.accessory_fit`

Rigid offline alignment of a static accessory using matched 3D landmarks.

`Recipe model.accessory_fit`

- Required names • source, license, source_points, target_points
- Result • Aligned static GLB
- Check • Review residual, orientation and visual penetration, not just RMS fit.
- Delivery • integration.export_bridge for supported roles
- Limits • Rigid alignment only; no clothing drape, skin or intersection checks.

### `recipe.model.architecture`

Modular doorway, solid stair or segmented masonry arch.

`Recipe model.architecture`

- Required names • style
- Result • GLB
- Check • Verify clearance, tread proportions, opening and pivot in target scene.
- Delivery • integration.export_bridge for supported roles
- Limits • Limited presets, no building code or structural certification.

### `recipe.model.assembly`

Build multi-part GLB from parametric meshes with optional translation clips.

`Recipe model.assembly`

- Required names • parts
- Result • GLB, bounds, sockets and optional translation clips
- Check • Verify shifted bounds, socket positions and translated clip endpoints; collider suggestion is not collision geometry.
- Delivery • integration.export_bridge for supported roles
- Limits • Only simple authored translation clips; not general assembly constraints, CAD or physics.

### `recipe.model.blend`

Optional local Blender export of authored BLEND, preserving compatible material, rig and animation data.

`Recipe model.blend`

- Required names • source, license
- Result • GLB
- Check • Inspect exported objects, materials, clips, axes and target import; compare against original Blender viewport.
- Delivery • integration.export_bridge for supported roles
- Limits • Requires Blender; export supports compatible glTF features, not every Blender shader/constraint.

### `recipe.model.boolean`

Blender exact CSG from boxes, cylinders and spheres, optional bevel and automatic UV.

`Recipe model.boolean`

- Required names • base, operations
- Result • GLB
- Check • Check holes, manifoldness, small faces and normals; inspect texture suitability.
- Delivery • integration.export_bridge for supported roles
- Limits • Supported primitives only; requires Blender; automatic UV is not guaranteed optimal.

### `recipe.model.compose`

Compose reusable geometry and static GLB components with hierarchy, surface attachment, material regions and audited portable texture bindings.

`Recipe model.compose`

- Required names • definitions, parts
- Result • model.glb with named hierarchy, authored material regions and socket markers; asset.json with spatial checks, material roles, provenance and UV metrics for audited slots.
- Check • Verify exported node and socket poses and choose signed probes or actual triangle distance for contact-critical joins. Check target import and close-up framing.
- Delivery • integration.export_bridge for supported roles
- Limits • Static core GLB only. AABB checks screen bounds; mesh_clearance measures minimum triangle surface distance. Zero can indicate contact or intersection, while complete containment can have positive surface distance. Signed probes measure a local direction at a named point. No runtime dynamics or skin/morph import. Normal-mapped parts without tangents require target importer review.

### `recipe.model.fern`

Arching fronds with paired geometric leaflets.

`Recipe model.fern`

- Required names • none declared
- Result • GLB and optional LODs
- Check • Inspect leaf silhouette, side views, double-sided appearance and LOD coverage.
- Delivery • integration.export_bridge for supported roles
- Limits • Stylized geometry, no wind simulation.

### `recipe.model.fungus`

Layered stylized mushroom with modeled stalk, cap and optional gills.

`Recipe model.fungus`

- Required names • none declared
- Result • GLB and optional LODs
- Check • Review underside, gill protrusion, junctions and actual silhouette at each LOD.
- Delivery • integration.export_bridge for supported roles
- Limits • Stylized static geometry.

### `recipe.model.gear`

Visual spur gear with true bore and trapezoidal teeth.

`Recipe model.gear`

- Required names • none declared
- Result • GLB
- Check • Inspect bore and tooth silhouette; test mating appearance manually, not inferred from teeth count.
- Delivery • integration.export_bridge for supported roles
- Limits • Visual trapezoidal teeth, not certified involute gearing or a meshing simulation.

### `recipe.model.import`

Preserve self-contained GLB and inspect structure; no destructive re-export.

`Recipe model.import`

- Required names • source, license
- Result • Original GLB and metadata
- Check • Verify hashes, expected scene, bounds and named clips, then actually import in the chosen engine.
- Delivery • integration.export_bridge for supported roles
- Limits • No re-export, retargeting or comprehensive glTF conformance certification. Triangle budgets count TRIANGLES, TRIANGLE_STRIP and TRIANGLE_FAN; normal-mapped primitives lacking tangents produce a QA review warning.

### `recipe.model.industrial`

Detailed modular industrial props with individual fasteners, bevels and mounting sockets.

`Recipe model.industrial`

- Required names • style
- Result • GLB and mounting metadata
- Check • Inspect slots, grilles/openings, mount positions, final bounds and texture scale.
- Delivery • integration.export_bridge for supported roles
- Limits • Nominal dimensions; decorative fasteners are not engineering components.

### `recipe.model.lod`

Decimate a local static GLB into separate LOD files without re-centering.

`Recipe model.lod`

- Required names • source, license
- Result • Separate GLB LODs
- Check • Compare triangle count, bytes, three-view silhouette and UV/normal damage for each LOD.
- Delivery • integration.export_bridge for supported roles
- Limits • No animated rig preservation guarantee; no measured global surface-error guarantee.

### `recipe.model.mesh`

Build arbitrary indexed mesh from local JSON (positions/triangles/UV/normals).

`Recipe model.mesh`

- Required names • source, license
- Result • GLB
- Check • Validate degeneracy, triangle orientation, seams, UV, bounds and silhouette from several views.
- Delivery • integration.export_bridge for supported roles
- Limits • No automatic UV unwrap or retopology.

### `recipe.model.optimize`

Conservative core GLB compaction, deduplication and exact index narrowing.

`Recipe model.optimize`

- Required names • none declared
- Result • GLB and optimization.json
- Check • Compare real bytes, geometry/materials and clips; check normal maps and motion contracts after processing.
- Delivery • integration.export_bridge for supported roles
- Limits • Core uncompressed GLB only; no Draco/Meshopt/KTX2; texture resize is lossy.

### `recipe.model.organic`

Author curved sweeps, ribbons and deterministic branches with static LOD, optional voxel fusion and reusable instance geometry.

`Recipe model.organic`

- Required names • parts
- Result • model.glb plus optional lod1.glb/lod2.glb; per-part attachment, material variant, sampled length and resolution metadata in asset.json.
- Check • Inspect branch joints, ridge silhouette, ribbon sidedness, closed individual sweeps and common-scale LODs.
- Delivery • integration.export_bridge for supported roles
- Limits • Static geometry. Voxel fusion requires Blender and regenerates topology and UVs for selected closed sweeps. Unfused parts remain separate. Ribbons have zero thickness. Sampled curves and LODs may miss narrow profile details. No full global self-intersection check.

### `recipe.model.pipe`

Continuous hollow pipe with rounded bends.

`Recipe model.pipe`

- Required names • points, radius, wall, bend_radius
- Result • GLB and spatial metadata
- Check • Inspect ends, bore, bend continuity, self-intersections and exact installation positions.
- Delivery • integration.export_bridge for supported roles
- Limits • Not a general self-intersection or piping engineering solver.

### `recipe.model.profile`

Solid concave profile extrusion for I-beam/channel/angle or custom outline.

`Recipe model.profile`

- Required names • none declared
- Result • GLB
- Check • Inspect cross-section, end caps, winding, dimensions and UV repeat.
- Delivery • integration.export_bridge for supported roles
- Limits • Not a structural engineering or tolerance solver.

### `recipe.model.prop`

Parametric crate, barrel, workbench or hammer.

`Recipe model.prop`

- Required names • style
- Result • GLB, bounds and anchors
- Check • Compare actual bounds, grip/top metadata and visible seams; check barrel diameter constraints.
- Delivery • integration.export_bridge for supported roles
- Limits • Preset geometry only; use custom mesh/Blender for distinctive hero props.

### `recipe.model.rock`

Seeded irregular rock with static LOD meshes and spherical UVs.

`Recipe model.rock`

- Required names • none declared
- Result • GLB and optional LOD GLBs
- Check • Compare LOD silhouettes at common scale, inspect shading and ground pivot.
- Delivery • integration.export_bridge for supported roles
- Limits • Procedural stylized rock, not a scan.

### `recipe.model.solid`

Author solid geometry with real Boolean operations, optional edge finishing and optional material regions on the final CAD surface.

`Recipe model.solid`

- Required names • base
- Result • model.glb with analytic normals where valid; asset.json with measured CAD volume, solid count, operation history, edge finishing, bounds and tessellation statistics.
- Check • Check B-rep volume/body count, exported watertightness/bores, tessellation bounds and projection UVs.
- Delivery • integration.export_bridge for supported roles
- Limits • CadQuery required. Boolean and edge finishing can fail on invalid geometry; no fallback. Broad edge selectors are not persistent CAD topology names. UV is per-triangle dominant-axis metric projection, not a production unwrap. No manufacturing or engineering certification.

### `recipe.model.step`

Optional CadQuery STEP to metre-scale Y-up GLB tessellation.

`Recipe model.step`

- Required names • source, license, units
- Result • Y-up GLB in metres
- Check • Check all bodies survived, visual bounds after axis conversion, hole geometry, normals and triangle count.
- Delivery • integration.export_bridge for supported roles
- Limits • Faceted mesh; CAD materials and hierarchy are not preserved. No engineering certification. All tessellatable STEP roots are included; QA compares source and exported bounds within tessellation tolerance.

### `recipe.model.terrain`

Static Y-up terrain mesh from local 8/16-bit height image.

`Recipe model.terrain`

- Required names • source, license, size, height
- Result • GLB
- Check • Inspect steep slopes, flat-normal fallback count, +Z row orientation and height scale.
- Delivery • integration.export_bridge for supported roles
- Limits • Static open surface, no terrain runtime or collision generation. Very steep triangles can use local flat-normal fallback; count recorded in grid.flat_normal_fallback_triangles.

### `recipe.model.tree`

Curved branching broadleaf/conifer-inspired tree with clustered leaf geometry and static LODs.

`Recipe model.tree`

- Required names • none declared
- Result • GLB and static LODs
- Check • Inspect crown silhouette, trunk joins, foliage variation and LOD coverage.
- Delivery • integration.export_bridge for supported roles
- Limits • Stylized vegetation, no wind/foliage runtime or botanical accuracy.

### `recipe.model.vegetation`

Stylized branching shrub with double-sided geometric leaves and static LODs.

`Recipe model.vegetation`

- Required names • none declared
- Result • GLB and optional LODs
- Check • Check coverage and LOD silhouette, leaf sidedness and scale in target.
- Delivery • integration.export_bridge for supported roles
- Limits • Stylized foliage, not a botanical simulation or photorealistic asset.

## recipe.particle

### `recipe.particle.atlas`

Independent particle sprite variants; no emitter or simulation.

`Recipe particle.atlas`

- Required names • kind
- Result • RGBA atlas
- Check • Inspect every sprite on dark/light and in motion at target size.
- Delivery • integration.export_bridge for supported roles
- Limits • Independent sprites, not animation or emitters.

### `recipe.particle.compose`

Compose planar shaded sprite variants with independent seeded fields and optional isolated LDR emission.

`Recipe particle.compose`

- Required names • layers
- Result • RGBA atlas.png and rect metadata; optional RGB emission.png (isolated integrated LDR emission, beauty already contains emission).
- Check • Inspect all tiles for visibility and variation; check alpha and emission on actual blend modes.
- Delivery • integration.export_bridge for supported roles
- Limits • One-shot flipbooks only; front orthographic volume and planar screen-space layers without shared depth; approximate gas and LDR artwork, not calibrated CFD, combustion, HDR, runtime particles or artistic approval. Particle layers evaluate at t=0; animation fields have no effect on variants.

### `recipe.particle.detail`

Shaded stone, metal, ember, ash, spark and droplet sprite variations.

`Recipe particle.detail`

- Required names • kind
- Result • RGBA atlas
- Check • Inspect alpha fringe, small-scale legibility and variations in target emitter.
- Delivery • integration.export_bridge for supported roles
- Limits • Stylized sprite art; no particles simulation.

## recipe.rig

### `recipe.rig.bind`

Create explicit skeleton and rigid or proximity skin weights from a static GLB.

`Recipe rig.bind`

- Required names • joints, mode
- Result • Skinned GLB
- Check • Compare rest shape and bends; examine normalized influences and seams.
- Delivery • integration.export_bridge for supported roles
- Limits • Not anatomical auto-rig, no existing skin rebinding.

### `recipe.rig.hierarchy`

Bind static hierarchical GLB with explicitly oriented joints, rigid or smooth parts and joint-bound authored markers.

`Recipe rig.hierarchy`

- Required names • joints, mode
- Result • Self-contained GLB with skin or new baked clip; JSON rig/motion report and asset metadata.
- Check • Compare pre/post rest geometry/materials, verify joint orientations/weights and sampled deformations.
- Delivery • integration.export_bridge for supported roles
- Limits • Source world transforms baked into vertices. Original node hierarchy and nonmesh sockets are discarded. Explicit markers can be authored with joint-relative output. Smooth weights are based on segment proximity and must be checked under motion.

### `recipe.rig.robot`

Bind AMT modular robot to its named sockets.

`Recipe rig.robot`

- Required names • asset
- Result • 15-joint skinned GLB
- Check • Verify expected joints/weights and representative rotations.
- Delivery • integration.export_bridge for supported roles
- Limits • Specific modular AMT robot, not a generic humanoid auto-rig.

## recipe.texture

### `recipe.texture.bake_ao`

Bake static ambient occlusion to a grayscale map using Blender Cycles.

`Recipe texture.bake_ao`

- Required names • source, license
- Result • AO PNG
- Check • Inspect UV bleed, shadow artifacts and use AO as a linear scalar in target.
- Delivery • integration.export_bridge for supported roles
- Limits • Blender Cycles required; no dynamic AO.

### `recipe.texture.bake_normal`

Blender Cycles selected-to-active tangent normal bake from aligned static high/low GLB meshes.

`Recipe texture.bake_normal`

- Required names • high, low, license, ray_distance
- Result • Tangent-space normal PNG
- Check • Check missed rays, seams, hard edges and tangent convention on low mesh in target.
- Delivery • integration.export_bridge for supported roles
- Limits • Requires Blender Cycles; no automatic retopology or guaranteed ray coverage.

### `recipe.texture.channels`

Pack or invert explicit channels from local images, material ORM/texture dependencies and constants.

`Recipe texture.channels`

- Required names • channels
- Result • packed.png
- Check • Compare output channel pixels to intended source after resize; use non-color import.
- Delivery • integration.export_bridge for supported roles
- Limits • Only square 8-bit L/RGB/RGBA inputs; no implicit gamma conversion.

### `recipe.texture.optimize`

Lossless PNG optimization or explicit role-aware downsampling.

`Recipe texture.optimize`

- Required names • source, license
- Result • texture.png and optimization.json
- Check • Check pixel equality when lossless, normalized normals when resized, actual bytes and seams.
- Delivery • integration.export_bridge for supported roles
- Limits • 16-bit resizing not supported; metadata-bearing images may be preserved/rejected.

## recipe.vfx

### `recipe.vfx.coherent`

Temporally coherent one-shot smoke, dust, steam, fire, flash and shockwave texture atlas.

`Recipe vfx.coherent`

- Required names • kind
- Result • RGBA flipbook atlas
- Check • Review first/last alpha and temporal motion on contrasting backgrounds.
- Delivery • integration.export_bridge for supported roles
- Limits • 2D noise art, not a 3D fluid simulation.

### `recipe.vfx.compose`

Layer offline planar and gas-volume artwork with explicit playback and synchronized RGBA, surface and emission atlases.

`Recipe vfx.compose`

- Required names • layers
- Result • Straight RGBA beauty and optional synchronized isolated RGB emission and non-emissive RGBA surface, tile rectangles, decoded atlas checks and timeline metadata.
- Check • Review GIFs on contrasting backgrounds, alpha timeline, border loss, temporal delta and isolated emission; don't add beauty emission twice.
- Delivery • integration.export_bridge for supported roles
- Limits • Offline front orthographic artwork; no shared depth buffer, HDR pipeline or runtime emitter. Dissipative gas transport supports one-shot and finite hold only. The split path and ready-made beauty use different LDR compression.

### `recipe.vfx.electric`

Coherent branching arc flipbook with core/glow and optional cyclic motion.

`Recipe vfx.electric`

- Required names • none declared
- Result • RGBA flipbook atlas
- Check • Inspect line thickness at final size and first-last temporal continuity; avoid excessive bloom.
- Delivery • integration.export_bridge for supported roles
- Limits • Stylized electricity, not physical plasma simulation.

### `recipe.vfx.flipbook`

Authored RGBA frame atlas or designed smoke/fire/spark/ring one-shot; no particle runtime.

`Recipe vfx.flipbook`

- Required names • none declared
- Result • RGBA atlas and frame rectangles
- Check • Review animation on black and white, first/last frame and frame rects; test engine blend and mips.
- Delivery • integration.export_bridge for supported roles
- Limits • Basic resampling and stylized effects; generated sequences are one-shot.

### `recipe.vfx.mesh`

Static UV-mapped ring or planar ribbon substrate, GLB.

`Recipe vfx.mesh`

- Required names • style
- Result • GLB
- Check • Inspect winding, UV flow, transparency sorting and camera angles.
- Delivery • integration.export_bridge for supported roles
- Limits • Open static mesh with placeholder material, not collision or shader runtime.

### `recipe.vfx.optimize`

Repack synchronized VFX passes, with optional per-tile role-aware resizing.

`Recipe vfx.optimize`

- Required names • asset
- Result • Repacked PNG roles and shared frame rectangles with tile checksums, regenerated UVs, native audit metrics and per-role before/after bytes and decoded linear error estimates.
- Check • Compare on actual playback, verify the decoded pixel deltas, the seam and original map roles.
- Delivery • integration.export_bridge for supported roles
- Limits • Layered AMT square-tile atlases with a role contract. Resizing is lossy; RGB emission and RGBA passes are filtered independently. No animation retiming, frame deletion, or target texture compression.

### `recipe.vfx.prepare`

Prepare external RGBA frames with linear-light alpha-aware resampling and loop diagnostics.

`Recipe vfx.prepare`

- Required names • sources, license
- Result • RGBA atlas and playback metadata
- Check • Compare playback to original, alpha fringe, rects and loop seam.
- Delivery • integration.export_bridge for supported roles
- Limits • Numerical continuity is not visual loop approval.

### `recipe.vfx.volume`

Offline 3D gas simulation and volume-rendered smoke, plume, steam, dust, fire or explosion; PNG atlas.

`Recipe vfx.volume`

- Required names • kind
- Result • RGBA flipbook atlas, optional LDR emission and alternate views
- Check • Check borders, temporal changes, emission alignment and view consistency; test alpha blend.
- Delivery • integration.export_bridge for supported roles
- Limits • Artistic offline gas solver; not calibrated CFD/combustion, one-shot, no HDR or runtime.

## wgsl

### `wgsl.amt_atlas_uv`

Map UV into a frame with half-texel inset and optional repetition.

`WebGPU amt_atlas_uv(uv: vec2<f32>, rect: vec4<f32>, atlas_size: vec2<f32>, repeat_uv: bool)`

- Required names • uv, rect, atlas_size, repeat_uv
- Result • vec2<f32>
- Check • diagnostics.validate
- Delivery • wgsl

### `wgsl.amt_damage`

Accumulate resisted load into a damage fraction capped at one.

`WebGPU amt_damage(old: f32, load: f32, resistance: f32, protect: f32)`

- Required names • old, load, resistance, protect
- Result • f32 { return min(1.0, old + load * (1.0-protect) / resistance); }
- Check • diagnostics.validate
- Delivery • wgsl

### `wgsl.amt_packed16`

Reconstruct a unit scalar from high and low linear texture bytes.

`WebGPU amt_packed16(rg: vec2<f32>)`

- Required names • rg
- Result • f32 { return dot(rg, vec2<f32>(65280.0,255.0)) / 65535.0; }
- Check • diagnostics.validate
- Delivery • wgsl

### `wgsl.amt_particle_center`

Predict particle centre with constant velocity over dt seconds.

`WebGPU amt_particle_center(p: vec3<f32>, velocity: vec3<f32>, dt: f32)`

- Required names • p, velocity, dt
- Result • vec3<f32> { return p + velocity * dt; }
- Check • diagnostics.validate
- Delivery • wgsl

### `wgsl.amt_scalar`

Decode a scaled scalar sample with additive offset.

`WebGPU amt_scalar(unorm_value: f32, offset: f32, scale: f32)`

- Required names • unorm_value, offset, scale
- Result • f32 { return offset + unorm_value * scale; }
- Check • diagnostics.validate
- Delivery • wgsl

### `wgsl.amt_velocity`

Restore signed flow velocity from a normalized RG sample.

`WebGPU amt_velocity(rg: vec2<f32>, scale: f32)`

- Required names • rg, scale
- Result • vec2<f32> { return (2.0 * rg - vec2<f32>(1.0)) * scale; }
- Check • diagnostics.validate
- Delivery • wgsl

