# Quality Intelligence & Optimization

## `optimize-target`: explicit goals and optional constraints

```sh
python -m amt optimize-target part.glb --goal bytes --license 'YOUR ACTUAL SOURCE LICENSE' --out authoring/part_candidates --previews
python -m amt optimize-target part.glb --goal triangles --maximum 5000 --max-bytes 500000 --lod-ratio 0.5 --min-silhouette-iou 0.95 --license 'YOUR ACTUAL SOURCE LICENSE' --out authoring/part_lod
python -m amt optimize-target texture.png --goal texture_edge --maximum 256 --texture-size 256 --role color --license 'YOUR ACTUAL SOURCE LICENSE' --out authoring/texture_candidates --previews
python -m amt optimize-target character.glb --goal animation_keys --rotation-tolerance 0.1 --translation-tolerance 0.0001 --license 'YOUR ACTUAL SOURCE LICENSE' --out authoring/animation_candidates --previews
python -m amt optimize-target motor.wav --goal bytes --license 'YOUR ACTUAL SOURCE LICENSE' --out authoring/audio_candidates --previews
```

These are command templates; replace paths, budgets and source license with the real input. All input paths are ordinary local files. Output must be a fresh directory outside any protected build. All four goal names are measured on the resulting file, not estimated from recipe parameters. `--maximum` is a maximum for the selected goal; `--max-bytes`, `--max-triangles`, `--max-texture-edge` and `--max-animation-keys` are additional simultaneous constraints. Unknown measurements cannot satisfy a constraint. Bytes mean actual file size, not archive or GPU memory. Triangles count scene instances; keys count sampler inputs per channel. Texture edge is the largest known image edge in pixels (0 for GLB without images; unknown when any image size is unavailable). These metrics are not interchangeable.

| Input | Default candidates | Optional candidates |
| --- | --- | --- |
| GLB | original, compact | textures (`--texture-size`), animation (explicit local tolerances), lod and lod-compact (`--lod-ratio`, requires Blender) |
| PNG | original, compact | textures (`--texture-size`, `--role` required) |
| WAV | original, FLAC | Vorbis (`--audio-format ogg`, optional `--vorbis-quality`) |

No decimation, texture resizing, lossy audio or animation simplification is inferred from a failed budget. All must be explicitly permitted. For GLB, existing core-glTF restrictions remain. Static LOD excludes animated/skinned/morph models. Blender failures are recorded in the report instead of silently claiming the operation was successful. The two LOD variants are generated from one decimation; subsequent compaction does not reduce geometry. Optional candidates are individual alternatives, not an exhaustive Cartesian search over all options. `--min-silhouette-iou` is optional and automatically enables previews; requires a measurable silhouette in all three views, and cannot certify appearance. It compares minimum sampled raster IoU to the requested threshold. `--previews` makes comparative sheets for successful candidates. Audio compressed waveform requires optional libsndfile. `--audio-format ogg` requests an extra lossy candidate and does not prohibit FLAC or force selection of Vorbis.

### Report contract

`optimization-report.json` schema 1 records source hash and license, goal, constraints, original and candidate file metrics, per-metric before/after/delta/percent, successful and failed operations, declared loss policy, numerical ranking (`suggested`) and a nullable `selection`. Candidates that fail the goal or any constraint are not suggested. Lower primary metric ranks first; byte size breaks ties; an unchanged source wins an exact tie. `goal_unmet` means no eligible candidate; CLI exits nonzero while preserving the report. An unchanged candidate may be suggested if the original already meets the limits and no variant improves the goal. The rank is advisory, never an artistic judgement. The original source is not modified; all candidates including a copy of the original are authoring intermediates, not an automatic game export.

Record the actual decision after review:

```sh
python -m amt select-variant authoring/part_candidates compact --reason 'File size reduced; geometry unchanged; appearance reviewed separately.' --out authoring/part_selection.json
```

Use the actual chosen ID and actual reason, not the sample assertion. The selection sidecar binds the candidate file hash and optimization report hash, records constraint compliance and does not rewrite the report or existing asset manifests. Selecting a measured but noncompliant candidate is permitted and explicitly marked. Integrate only the chosen candidate's file into your own pipeline. Do not copy the candidate directory wholesale into a game.

## `compare-assets`: compare independently produced variants

```sh
python -m amt compare-assets original.glb reduced.glb --out authoring/comparison
python -m amt compare-assets original.png reduced.png --out authoring/texture_comparison
python -m amt compare-assets original.wav encoded.flac --out authoring/audio_comparison
```

`comparison.json` includes measured metrics and changes. GLB: matching orthographic framing in three directions, wireframes, sampled silhouette intersection over union (IoU); animated files with matching clip count/order/names also get a before/after pose sheet at 0, 50 and 100% of each clip. Pose times are normalized, and durations are reported separately. PNG: common display size with pixel equality only for same mode and dimensions. WAV/FLAC/Ogg: common time/amplitude waveform, exact decoded sample equality when the sample grids match; no temporal alignment or subjective listening certification. For optional or unsupported review operations the report contains a warning instead of making up data. Geometry previews only support ordinary triangle primitives, not morph targets or required glTF extensions; max 150,000 scene triangles, with limits on the combined animated comparison. No PBR, transparency, surface deviation, intersection or continuous motion guarantee. A high silhouette score is not a guarantee of matching materials, topology or motion.

## `quality-report`: one build review

```sh
python -m amt quality-report output/build --out authoring/review
python -m amt quality-report output/build --ids final_id --no-previews --out authoring/metrics_only
python -m amt deliver examples/quality_pipeline.json --out authoring/demo --quality-report --ids gear_compact boulder steam compressor
```

The report verifies the build before reading it, uses the existing technical audit, and provides per-asset metadata, dependencies, hashes, measured file metrics, warnings, authoring reports and relative preview paths. `qa_summary` covers the full verified build even with a selected review subset. `review_summary` covers the selected assets. `index.md` links the previews. `--no-previews` suppresses images/GIFs, not measured metrics or sampled animation inspection. `--animation-samples` controls the inspection sample count (2–121). In a delivery, `--quality-report` adds a `quality/` folder beside `assets.zip`; the package still contains only selected asset files. Errors in the existing technical audit are not replaced with pass by this workflow. Optional previews and unsupported analyses are separately reported; no artistic score is inferred from numerical checks.

Included review types:
- Geometry, wireframes, orthographic LOD silhouette comparison at identical world scale, sampled pose bounds and contact sheets. Explicit `model.optimize` / `animation.reduce` single-dependency pairs get before/after comparison. Other pairs can be compared explicitly using `compare-assets`.
- PBR source maps and height availability (not a PBR render; use existing Blender preview separately if installed).
- VFX contact sheets, dark/light animated GIF playback and alpha coverage / mean-alpha timeline. GIF timing is quantized; the source fps remains authoritative. No guarantee of subjective temporal coherence.
- Audio waveform/spectrogram, numerical signal analysis and loop measurements for WAV takes. Audio analysis uses existing 48 kHz review pipeline; source format, rate, frames and duration are separately recorded from file metadata. Compressed formats retain independent decoder limitations.

## Python interface

`amt.quality_metrics.file_metrics(path)`, `metric_changes(before, after)`; `amt.target_optimization.optimize_target(source, out, **options)`, `compare_assets(before, after, out)`, `record_selection(directory, candidate, reason, out)`; `amt.production_review.quality_report(root, out, previews=True, animation_samples=17, ids=None)`. All return JSON-compatible dictionaries; directory publication is atomic no-replace. `deliver(..., quality_report_enabled=True)` is opt-in. The existing 63 recipe IDs, authoring formats, catalog contracts and old CLI remain available.
