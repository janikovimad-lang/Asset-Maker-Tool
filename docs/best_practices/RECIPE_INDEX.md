# Recipes by domain

For parameters, examples and limitations, run `python -m amt describe KIND`.

## animation (7)

- [`animation.author`](recipes/animation.author.md) — Append authored local TRS clips.
- [`animation.bake`](recipes/animation.bake.md) — Trim and resample LINEAR/STEP TRS clip.
- [`animation.compose`](recipes/animation.compose.md) — Bake ordered override and additive local animation layers.
- [`animation.constrain`](recipes/animation.constrain.md) — Bake two-bone IK over an existing animated base clip.
- [`animation.ik`](recipes/animation.ik.md) — Bake analytic two-bone IK to local rotation keyframes.
- [`animation.reduce`](recipes/animation.reduce.md) — Compact GLB and reduce linear TRS keys with explicit local error bounds; preserve STEP changes.
- [`animation.retarget`](recipes/animation.retarget.md) — Transfer explicit local rotation deltas between rigs.

## audio (13)

- [`audio.ambience`](recipes/audio.ambience.md) — Periodic designed machine and environmental ambience.
- [`audio.compose`](recipes/audio.compose.md) — Compose independent modal, noise, harmonic, burst and licensed source layers with time curves and variants.
- [`audio.compress`](recipes/audio.compress.md) — Encode PCM WAV as verified FLAC or opt-in Ogg Vorbis.
- [`audio.environment`](recipes/audio.environment.md) — Periodic synthetic environmental sound beds, optional stereo.
- [`audio.event`](recipes/audio.event.md) — Designed modal material impacts, fractures, footsteps, cinematic explosion and energy.
- [`audio.impact`](recipes/audio.impact.md) — Designed impact/UI sound variations, not real recordings.
- [`audio.layered_impact`](recipes/audio.layered_impact.md) — Layered modal resonances, transient, low body and material-dependent secondary debris.
- [`audio.loudness`](recipes/audio.loudness.md) — Master a selected WAV using gated K-weighted loudness and estimated true peak constraints.
- [`audio.machine`](recipes/audio.machine.md) — Mechanical harmonic/noise sound design with loop/start/stop modes.
- [`audio.master`](recipes/audio.master.md) — Master a selected recording or generated WAV with offline EQ, dynamics and level constraints.
- [`audio.mix`](recipes/audio.mix.md) — Offline source-based sound layering with provenance.
- [`audio.prepare`](recipes/audio.prepare.md) — Prepare selected licensed WAV takes, resample, normalize, trim and optionally crossfade loops.
- [`audio.variations`](recipes/audio.variations.md) — Seeded pitch and level variants from a single source.

## character (4)

- [`character.audit`](recipes/character.audit.md) — Preserve licensed skinned GLB and validate joint indices, weight sums, bind matrices, morph targets and required clips.
- [`character.morph`](recipes/character.morph.md) — Set defaults of existing authored morph targets without changing binary geometry or animation.
- [`character.prepare`](recipes/character.prepare.md) — Preserve existing skinned GLB with requested clips.
- [`character.robot`](recipes/character.robot.md) — Static angular service robot with named armor parts, optics and joint sockets.

## fluid (1)

- [`fluid.compose`](recipes/fluid.compose.md) — Offline liquid artwork, authored channels/falls/ballistic jets or conservative pool cache; synchronized maps, GLB and engine-neutral integration manifest.

## image (2)

- [`image.atlas`](recipes/image.atlas.md) — Pack named authored sprites into padded RGBA atlas.
- [`image.sprite`](recipes/image.sprite.md) — Trim and fit authored RGBA image with source-relative pivot.

## material (8)

- [`material.compose`](recipes/material.compose.md) — Compose physically scaled scalar fields and independently authored PBR channels into material layers with explicit output maps.
- [`material.detail`](recipes/material.detail.md) — Periodic multi-scale PBR with physical 16-bit relief and material-specific structures.
- [`material.layered`](recipes/material.layered.md) — Compose opaque PBR dependencies with noise, image or constant masks in linear color space.
- [`material.optimize`](recipes/material.optimize.md) — Optimize a complete material map bundle coherently; preserve physical height scale and report per-map before/after metrics.
- [`material.pbr`](recipes/material.pbr.md) — Prepare local authored PBR maps; pack ORM, preserve provenance.
- [`material.photo`](recipes/material.photo.md) — Prepare local square photo with optional illumination correction, seam crossfade and authored or inferred relief.
- [`material.procedural`](recipes/material.procedural.md) — Stylized tileable grain, brushed metal or wood-like surface.
- [`material.surface`](recipes/material.surface.md) — Multi-scale tileable PBR surfaces with material-specific detail and metric normal scale.

## model (24)

- [`model.accessory_fit`](recipes/model.accessory_fit.md) — Rigid offline alignment of a static accessory using matched 3D landmarks.
- [`model.architecture`](recipes/model.architecture.md) — Modular doorway, solid stair or segmented masonry arch.
- [`model.assembly`](recipes/model.assembly.md) — Build multi-part GLB from parametric meshes with optional translation clips.
- [`model.blend`](recipes/model.blend.md) — Optional local Blender export of authored BLEND, preserving compatible material, rig and animation data.
- [`model.boolean`](recipes/model.boolean.md) — Blender exact CSG from boxes, cylinders and spheres, optional bevel and automatic UV.
- [`model.compose`](recipes/model.compose.md) — Compose reusable geometry and static GLB components with hierarchy, surface attachment, material regions and audited portable texture bindings.
- [`model.fern`](recipes/model.fern.md) — Arching fronds with paired geometric leaflets.
- [`model.fungus`](recipes/model.fungus.md) — Layered stylized mushroom with modeled stalk, cap and optional gills.
- [`model.gear`](recipes/model.gear.md) — Visual spur gear with true bore and trapezoidal teeth.
- [`model.import`](recipes/model.import.md) — Preserve self-contained GLB and inspect structure; no destructive re-export.
- [`model.industrial`](recipes/model.industrial.md) — Detailed modular industrial props with individual fasteners, bevels and mounting sockets.
- [`model.lod`](recipes/model.lod.md) — Decimate a local static GLB into separate LOD files without re-centering.
- [`model.mesh`](recipes/model.mesh.md) — Build arbitrary indexed mesh from local JSON (positions/triangles/UV/normals).
- [`model.optimize`](recipes/model.optimize.md) — Conservative core GLB compaction, deduplication and exact index narrowing.
- [`model.organic`](recipes/model.organic.md) — Author curved sweeps, ribbons and deterministic branches with static LOD, optional voxel fusion and reusable instance geometry.
- [`model.pipe`](recipes/model.pipe.md) — Continuous hollow pipe with rounded bends.
- [`model.profile`](recipes/model.profile.md) — Solid concave profile extrusion for I-beam/channel/angle or custom outline.
- [`model.prop`](recipes/model.prop.md) — Parametric crate, barrel, workbench or hammer.
- [`model.rock`](recipes/model.rock.md) — Seeded irregular rock with static LOD meshes and spherical UVs.
- [`model.solid`](recipes/model.solid.md) — Author solid geometry with real Boolean operations, optional edge finishing and optional material regions on the final CAD surface.
- [`model.step`](recipes/model.step.md) — Optional CadQuery STEP to metre-scale Y-up GLB tessellation.
- [`model.terrain`](recipes/model.terrain.md) — Static Y-up terrain mesh from local 8/16-bit height image.
- [`model.tree`](recipes/model.tree.md) — Curved branching broadleaf/conifer-inspired tree with clustered leaf geometry and static LODs.
- [`model.vegetation`](recipes/model.vegetation.md) — Stylized branching shrub with double-sided geometric leaves and static LODs.

## particle (3)

- [`particle.atlas`](recipes/particle.atlas.md) — Independent particle sprite variants; no emitter or simulation.
- [`particle.compose`](recipes/particle.compose.md) — Compose planar shaded sprite variants with independent seeded fields and optional isolated LDR emission.
- [`particle.detail`](recipes/particle.detail.md) — Shaded stone, metal, ember, ash, spark and droplet sprite variations.

## rig (3)

- [`rig.bind`](recipes/rig.bind.md) — Create explicit skeleton and rigid or proximity skin weights from a static GLB.
- [`rig.hierarchy`](recipes/rig.hierarchy.md) — Bind static hierarchical GLB with explicitly oriented joints, rigid or smooth parts and joint-bound authored markers.
- [`rig.robot`](recipes/rig.robot.md) — Bind AMT modular robot to its named sockets.

## texture (4)

- [`texture.bake_ao`](recipes/texture.bake_ao.md) — Bake static ambient occlusion to a grayscale map using Blender Cycles.
- [`texture.bake_normal`](recipes/texture.bake_normal.md) — Blender Cycles selected-to-active tangent normal bake from aligned static high/low GLB meshes.
- [`texture.channels`](recipes/texture.channels.md) — Pack or invert explicit channels from local images, material ORM/texture dependencies and constants.
- [`texture.optimize`](recipes/texture.optimize.md) — Lossless PNG optimization or explicit role-aware downsampling.

## vfx (8)

- [`vfx.coherent`](recipes/vfx.coherent.md) — Temporally coherent one-shot smoke, dust, steam, fire, flash and shockwave texture atlas.
- [`vfx.compose`](recipes/vfx.compose.md) — Layer offline planar and gas-volume artwork with explicit playback and synchronized RGBA, surface and emission atlases.
- [`vfx.electric`](recipes/vfx.electric.md) — Coherent branching arc flipbook with core/glow and optional cyclic motion.
- [`vfx.flipbook`](recipes/vfx.flipbook.md) — Authored RGBA frame atlas or designed smoke/fire/spark/ring one-shot; no particle runtime.
- [`vfx.mesh`](recipes/vfx.mesh.md) — Static UV-mapped ring or planar ribbon substrate, GLB.
- [`vfx.optimize`](recipes/vfx.optimize.md) — Repack synchronized VFX passes, with optional per-tile role-aware resizing.
- [`vfx.prepare`](recipes/vfx.prepare.md) — Prepare external RGBA frames with linear-light alpha-aware resampling and loop diagnostics.
- [`vfx.volume`](recipes/vfx.volume.md) — Offline 3D gas simulation and volume-rendered smoke, plume, steam, dust, fire or explosion; PNG atlas.
