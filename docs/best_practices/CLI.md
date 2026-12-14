# AMT commands

Run `python -m amt COMMAND --help` for exact arguments.

## animation-inspect

Sample supported clip poses and deformed geometry.

~~~sh
python -m amt animation-inspect [-h] [--clip CLIP] [--samples SAMPLES] file
~~~

## asset-contract

Inspect files and versioned export roles from a verified build or extracted package.

~~~sh
python -m amt asset-contract [-h] [--role ROLE] [--frame FRAME] [--texel X Y] [--clip CLIP] directory asset
~~~

## audio

Discover and render offline Foley sounds.

~~~sh
python -m amt audio [-h] {tools,help,analyze,batch} ...
~~~

## audio-compare

Compare decoded WAV spectral and temporal shapes with gain-invariant metrics.

~~~sh
python -m amt audio-compare [-h] [--loop] first second
~~~

## audio-inspect

Measure decoded WAV and optional loop metrics.

~~~sh
python -m amt audio-inspect [-h] [--loop] file
~~~

## audio-preview

Write diagnostic waveform/spectrogram.

~~~sh
python -m amt audio-preview [-h] --out OUT [--loop] file
~~~

## audit

Check actual verified output semantics.

~~~sh
python -m amt audit [-h] directory
~~~

## blender

Run a trusted local author script explicitly.

~~~sh
python -m amt blender [-h] --script SCRIPT --out OUT [--blender BLENDER]
~~~

## bridge

Plan or publish selected roles. Repeat --target for a multi-platform bundle.

~~~sh
python -m amt bridge [-h] --target {javascript,webgl,webgpu,godot} [--out OUT] [--ids IDS [IDS ...]] [--bindings BINDINGS] [--portable-scalars] [--cache CACHE] directory
~~~

## bridge-verify

Check bridge payload and helper hashes against its manifest.

~~~sh
python -m amt bridge-verify [-h] directory
~~~

## build

Create verified authoring outputs without delivery audit.

~~~sh
python -m amt build [-h] --out OUT project
~~~

## bundle-inspect

Inventory actual tracked files and metadata in verified bundle.

~~~sh
python -m amt bundle-inspect [-h] directory
~~~

## capabilities

Find recipe contracts, families and detected backends.

~~~sh
python -m amt capabilities [-h] [--prefix PREFIX]
~~~

## catalog

Compare related recipes or consume structured contracts.

~~~sh
python -m amt catalog [-h] [--prefix PREFIX]
~~~

## character-inspect

Inspect joints, skins, morph targets and clips.

~~~sh
python -m amt character-inspect [-h] [--joints [JOINTS ...]] [--clips [CLIPS ...]] file
~~~

## compare-assets

Compare independent original and candidate at common scale.

~~~sh
python -m amt compare-assets [-h] --out OUT before after
~~~

## deliver

Build, audit and export selected final assets atomically.

~~~sh
python -m amt deliver [-h] --out OUT [--ids IDS [IDS ...]] [--strict] [--include-dependencies] [--quality-report] project
~~~

## describe

Read exact contract and best practices for one recipe.

~~~sh
python -m amt describe [-h] [--brief] kind
~~~

## destruction

Split solids and edit volumes.

~~~sh
python -m amt destruction [-h] {tools,help} ...
~~~

## diagnose

Review an asset, parameter mapping or catalogue coverage

~~~sh
python -m amt diagnose [-h] [--kind KIND] [--reference REFERENCE] [--loop] [--detail] [--coverage] [--operation OPERATION] [--params PARAMS] [path]
~~~

## doctor

Detect installed modules and executable locations.

~~~sh
python -m amt doctor [-h]
~~~

## events

Create events and time curves.

~~~sh
python -m amt events [-h] {tools,help} ...
~~~

## find

Find operations by intent.

~~~sh
python -m amt find [-h] [--why] [--limit LIMIT] [--to TO] query
~~~

## fluid-inspect

Validate exported liquid geometry, maps and integration data.

~~~sh
python -m amt fluid-inspect [-h] directory
~~~

## geometry

Build geometry and check surface contacts.

~~~sh
python -m amt geometry [-h] {tools,help,preview} ...
~~~

## inspect

Read supported GLB structure and scene metrics.

~~~sh
python -m amt inspect [-h] file
~~~

## layout

Plan spatial layouts and place objects.

~~~sh
python -m amt layout [-h] {tools,help} ...
~~~

## list

Discover candidates by recipe prefix, not every generator at once.

~~~sh
python -m amt list [-h] [--prefix PREFIX] [--available]
~~~

## material

Create surface maps and masks.

~~~sh
python -m amt material [-h] {tools,help} ...
~~~

## material-preview

Render material on a sphere or repeating plane using Blender Cycles.

~~~sh
python -m amt material-preview [-h] --out OUT [--blender BLENDER] [--resolution RESOLUTION] [--samples SAMPLES] [--shape {sphere,plane}] [--repeats REPEATS] [--light-angle LIGHT_ANGLE] directory
~~~

## motion-inspect

Measure trajectories and optional explicit sampled motion checks.

~~~sh
python -m amt motion-inspect [-h] --clip CLIP [--nodes [NODES ...]] [--samples SAMPLES] [--checks CHECKS] [--strict] file
~~~

## optimization-inventory

Identify repeated bytes and optimization evidence.

~~~sh
python -m amt optimization-inventory [-h] directory
~~~

## optimize-target

Evaluate candidates for explicit byte/triangle/texture/key goal.

~~~sh
python -m amt optimize-target [-h] --out OUT --license LICENSE --goal {bytes,triangles,texture_edge,animation_keys} [--maximum MAXIMUM] [--max-bytes MAX_BYTES] [--max-triangles MAX_TRIANGLES] [--max-texture-edge MAX_TEXTURE_EDGE] [--max-animation-keys MAX_ANIMATION_KEYS] [--texture-size TEXTURE_SIZE] [--lod-ratio LOD_RATIO] [--rotation-tolerance ROTATION_TOLERANCE] [--translation-tolerance TRANSLATION_TOLERANCE] [--scale-tolerance SCALE_TOLERANCE] [--vorbis-quality VORBIS_QUALITY] [--role {color,normal,data}] [--audio-format {flac,ogg}] [--previews] [--min-silhouette-iou MIN_SILHOUETTE_IOU] file
~~~

## overview

Discover installed recipes, commands, relevant tools and optional backend availability.

~~~sh
python -m amt overview [-h] [--query QUERY] [--operations] [--limit LIMIT]
~~~

## pack

Export selected IDs from a verified build.

~~~sh
python -m amt pack [-h] --out OUT --ids IDS [IDS ...] directory
~~~

## particles

Simulate particle motion and spatial reactions.

~~~sh
python -m amt particles [-h] {tools,help} ...
~~~

## plan

Validate manifest structure and dependency order.

~~~sh
python -m amt plan [-h] project
~~~

## preflight

Detect manifest and known dependency-family/backend problems cheaply.

~~~sh
python -m amt preflight [-h] [--ids IDS [IDS ...]] project
~~~

## quality-report

Collect actual metrics and diagnostic previews in one directory.

~~~sh
python -m amt quality-report [-h] --out OUT [--ids IDS [IDS ...]] [--no-previews] [--animation-samples ANIMATION_SAMPLES] directory
~~~

## render

Render supported GLB via local Blender.

~~~sh
python -m amt render [-h] --out OUT [--blender BLENDER] [--resolution RESOLUTION] [--samples SAMPLES] file
~~~

## review

Create existing image/audio/model diagnostic contact sheets.

~~~sh
python -m amt review [-h] --out OUT directory
~~~

## runtime

Export runtime data for JavaScript, WebGL, WebGPU and Godot.

~~~sh
python -m amt runtime [-h] {tools,help} ...
~~~

## select-variant

Record a deliberate candidate choice and reason.

~~~sh
python -m amt select-variant [-h] --reason REASON --out OUT directory candidate
~~~

## verify

Check integrity of tracked build/selected bundle.

~~~sh
python -m amt verify [-h] directory
~~~

## vfx-preview

Review actual atlas sequence on contrasting background.

~~~sh
python -m amt vfx-preview [-h] --out OUT [--background {dark,light,checker}] [--view {front,side,back}] [--channel {beauty,alpha,emission,surface,split}] directory
~~~

## workflow-compile

Expand reusable data-only templates or nested components into a schema-1 manifest.

~~~sh
python -m amt workflow-compile [-h] [--out OUT] workflow
~~~

## workflow-deliver

Run a template or nested component workflow through existing build/audit/package pipeline.

~~~sh
python -m amt workflow-deliver [-h] --out OUT [--ids IDS [IDS ...]] [--strict] [--include-dependencies] [--quality-report] workflow
~~~

## workflow-plan

Preflight a compiled template or nested component graph without build.

~~~sh
python -m amt workflow-plan [-h] [--ids IDS [IDS ...]] workflow
~~~
