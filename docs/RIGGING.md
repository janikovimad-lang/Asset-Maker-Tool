# Rigging & Animation

## Scope and interchange

This version adds offline GLB authoring, no engine integration, player controls, animation state machines, runtime IK, physics or gameplay. Output is ordinary glTF 2.0 animation/skeleton data. Model, skin and clips are contained in `model.glb`; reports and manifests are authoring artifacts, not runtime requirements. Use external authoring tools when the operation is outside the documented subset.

## Workflow

```sh
python -m amt doctor
python -m amt describe rig.robot
python -m amt build examples/animation.json --out output/anim
python -m amt character-inspect output/anim/assets/rigged/model.glb
python -m amt animation-inspect output/anim/assets/animated/model.glb --clip wave --samples 33
python -m amt pack output/anim --out robot.zip --ids animated
```

The manifest builds a static robot, rigid skin, authored wave/idle, resampled wave, two-bone reach and left-arm retarget. Only `animated` is required if those two original clips are all the application needs. To reproduce the flexible test mesh, from AMT root run `python -m examples.animation_fixture examples/hose.glb`, then `python -m amt build examples/animation_smooth.json --out output/smooth`. The hose fixture is original synthetic geometry, not an anatomical model.

Optional VTK preview: `python -m examples.animation_preview output/anim/assets/animated/model.glb wave wave.gif --frames 9`. Requires VTK installed separately; saves GIF and a JPG contact sheet from actual CPU-deformed exported vertices with base-color factors, no PBR textures, normals or shadows. This is a geometry QA tool, not a game renderer.

## Rigging

Use one root; up to 128 named joints, ordered parent first, authored world positions in metres. The initial local rotation and scale are identity; local translation is computed from the parent world position. Inverse bind matrices are written column-major, inverse of joint world rest transforms, and the rest mesh positions are flattened into a common world space. `rig.bind` accepts only one flat scene with translation-only named mesh nodes, no existing skin/animation/morph/compressed primitive. It copies materials and binary source data, adding new position and skin accessors (unused source buffers can remain; no lossless compaction in this version).

Rigid binding assigns exactly one joint per vertex of a named part. Smooth mode computes distance to joint-to-child line segments, selects up to four nearest and normalizes proximity weights. `blend_radius` controls the falloff. This technique can cause cross-influences near close branches and collapse/stretch in complex models. Do not use it as an anatomical rigging solution; use the authored rest frame and dedicated external skinning for real people, clothes, complex meshes or custom joint orientations.

## Clips

An `animation.author` track refers to a unique node name, a path, increasing finite times in seconds and XYZ values. Relative XYZ Euler rotation is composed with the rest rotation and stored as normalized XYZW quaternions with sign continuity. Use intermediate keys for spins larger than 180 degrees. Translation offsets are in the parent's frame; scales are absolute and positive. Existing clips and material/mesh data are preserved. Duplicate clip names or duplicate channels are rejected. No automatic animation synthesis, motion capture or blending state machine.

`animation.bake` trims a source interval, resets time to zero and samples LINEAR/STEP using SLERP for rotation, component interpolation otherwise. It retains STEP jump times in addition to the uniform grid. Output fps is the target spacing; LINEAR resampling can approximate source paths between samples. Source clip remains present. Only TRS channels; CUBICSPLINE, morph-weight tracks and arbitrary matrix targets are rejected instead of approximated silently.

## Retargeting and IK

Retargeting is explicit: for source node rest rotation Rs and key rotation Ks, target rest Rt and optional local-axis correction C, output is Rt C (Rs^-1 Ks) C^-1. Source and target maps are unique; no translation/root motion transfer, scale adaptation, humanoid inference, foot locking or automatic joint-axis discovery. It does not automatically transfer missing tracks. Licenses/hashes for both external and dependent sources are recorded.

IK accepts a direct three-joint chain with identity world rest bases. Analytic triangle geometry places the middle joint in the plane selected by the pole. Unreachable, collinear-pole and singular fully extended/folded targets are rejected. It outputs local quaternion tracks for the first two joints, not a live constraint. Targets are exact at the authored keys; interpolation between keys may miss desired targets. It does not solve twist limits, collisions or simultaneous constraints.

## Quality checks

`animation-inspect` reads the real GLB accessors, evaluates scene transforms and linear blend skinning at uniformly sampled times, and measures world-space vertex displacement, bounds, first/last mismatch and triangle area ratios (collapsed samples defined as less than 5% of rest area). It does not evaluate morph targets, transformed normals, self intersections, all continuous extrema, rig/animation aesthetics or full Khronos glTF conformance. Bounds reported in ordinary `inspect` and asset metadata are rest geometry only; sampled animated bounds are in the animation report. Check the actual target-engine import before production release. No claim of Windows/macOS or engine compatibility test is made.
