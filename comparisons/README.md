# AMT 1.0.0 — Side-by-side asset creation studies

Four reproducible, offline authoring exercises using the same design brief with two implementation paths: AMT 1.0.0 and an independent NumPy/SciPy/Pillow/trimesh baseline. These are actual generated game asset files, not AI-generated illustrations. All code and generated samples are included.

**[Watch the 23-second A/B demo (MP4)](previews/demo.mp4)** · **[Listen to the A/B audio sequence (WAV)](previews/audio_ab.wav)** · **[Raw measurements](metrics.json)**

## 01 / Industrial valve

**Brief:** Create a 1.45 m wide industrial valve with a teal cast housing, bolted steel flanges, red handwheel, brass bypass pipe, mounting feet and an identification plate. Export a Y-up GLB with PBR materials.

![Industrial valve comparison](previews/valve.png)

[Without AMT GLB](without_amt/valve.glb) · [With AMT GLB](with_amt/valve.glb)

Both use the exact same component dimensions, layout and color targets. AMT uses `geometry.box`, `geometry.lathe`, `geometry.pipe`, `atelier.add_to`, and `glb.Writer`. The baseline constructs rounded boxes with convex hulls, revolved profiles, and a custom annular pipe sweep in trimesh. Baseline smoothing gives a smoother cast housing and handwheel; AMT's lathe preserves profile segment boundaries. AMT uses 8.7% fewer triangles here but the file is larger.

## 02 / Voronoi fracture

**Brief:** Partition a 1 m cube at nine fixed Voronoi sites; preserve exterior and expose a differently colored interior. Render the same exploded layout and report the sum of original piece volumes.

![Voronoi fracture comparison](previews/fracture.png)

[Without AMT GLB](without_amt/fracture.glb) · [With AMT GLB](with_amt/fracture.glb)

AMT uses `fracture.partition`, `Piece.measure`, and `atelier.select/split`. The baseline independently intersects halfspaces, triangulates convex hulls, and classifies original outer faces. Both produce nine fragments with total volume 1 m³ within floating-point precision. AMT preserves cut provenance internally, but its export has substantially more triangles. This is static fractured geometry, not a runtime destruction simulation; the GLBs are exploded visualization meshes split by material, not separate closed collision bodies.

## 03 / Weathered enamel

**Brief:** Generate a tileable 512 × 512 weathered teal enamel surface, with paint chips, exposed metal, correlated color, roughness, metallic, occlusion and physical relief. Repeat every 0.4 m; export base color, packed ORM, OpenGL +Y normal and 16-bit height.

![Weathered enamel comparison](previews/material.png)

[Without AMT maps](without_amt/material/) · [With AMT maps](with_amt/material/)

Both use the same channel targets, Gaussian-filtered periodic noise and masking logic; the RNG implementation differs, so the exact pattern is not pixel-identical. AMT uses `material_fields.periodic_noise`, `patina.finish`, `patina.paint` and `Surface.publish`; the baseline implements channel blending, sRGB encoding and wrapped physical normal derivation directly. Both provide four maps. The preview is a shared approximate CPU shader, not a target-engine render.

## 04 / Material impact audio

**Brief:** Synthesize one steel impact on each of steel, concrete and wood. Use 1.2 s, 48 kHz mono, no recordings, and one sample-peak normalization target for listening.

![Impact spectrograms](previews/audio.png)

| Impact | Without AMT | With AMT |
|---|---|---|
| Steel on steel | [WAV](without_amt/audio/steel_on_steel.wav) | [WAV](with_amt/audio/steel_on_steel.wav) |
| Steel on concrete | [WAV](without_amt/audio/steel_on_concrete.wav) | [WAV](with_amt/audio/steel_on_concrete.wav) |
| Steel on wood | [WAV](without_amt/audio/steel_on_wood.wav) | [WAV](with_amt/audio/steel_on_wood.wav) |

AMT uses `foley.body`, `foley.contact` and `audio_graph.export_stems`. The baseline uses damped modal synthesis and filtered noise. The master WAVs are normalized independently to -2 dBFS sample peak, not equal perceived loudness; stem WAVs are aligned PCM24 pre-master layers with their own shared gain metadata. Spectrograms use identical frequency, time and color limits. No recording reference or listening panel was used; spectral differences are not evidence of superior realism.

## Measured output

| Metric | Without AMT | With AMT |
|---|---:|---:|
| Valve triangles | 11,756 | 10,732 |
| Valve GLB | 327.8 KiB | 487.8 KiB |
| Fracture triangles | 196 | 904 |
| Fracture GLB | 26.9 KiB | 110.4 KiB |
| Fragments | 9 | 9 |
| Fragment volume sum | 1.000 m³ | 1.000 m³ |
| Material maps | 4 × 512² | 4 × 512² |
| Material map bytes | 1,059,318 | 981,322 |
| Impact sounds | 3 | 3 + editable stems |
| Authoring implementation lines | 106 | 65 |

The AMT implementation uses 38.7% fewer physical source lines (excluding 37 shared design lines, review and video scripts). This includes imports, comments, blank lines and entry points, and depends on formatting; it is **not** a measurement of LLM tokens, cost or time. The baseline uses established third-party libraries; it is not intentionally restricted to hand-written primitives. The common review script uses AMT's rendering and GLB inspection for both sides, only *after* asset generation. Runtime JSONs record single, uncontrolled runs, not a performance benchmark.

## Reproduce locally

Place `comparisons/` at the AMT 1.0.0 repository root. From that root, using Windows CMD (Python 3.11+):

```cmd
py -m pip install .
py -m pip install numpy scipy Pillow trimesh matplotlib
mkdir comparisons\rebuild
py comparisons\source\without_amt.py comparisons\rebuild\without_amt
py comparisons\source\with_amt.py comparisons\rebuild\with_amt
py comparisons\source\review.py comparisons\rebuild
py comparisons\source\video.py comparisons\rebuild
```

The final step requires FFmpeg on PATH. Use a fresh `rebuild` directory for every run; AMT will refuse to overwrite some outputs. On Linux/macOS, substitute `python` for `py` and forward slashes for backslashes. Generated PNG previews require no external game engine; fonts fall back to Pillow defaults if DejaVu Sans is absent.

Baseline generation has no AMT import and can be run in an environment without AMT installed. The review stage requires AMT as a common renderer/inspector. See `source/design.py` for shared constraints and `metrics.json` for environment versions. Raw `.npy` audio arrays are included to reproduce the peak-matched mastering.

## What these studies do and do not establish

One assistant authored both implementations with access to the common design and full test scope. The results are **illustrative engineering comparisons**, not independent blinded AI experiments. They do not prove a general quality, token, latency, or performance advantage. The file/triangle counts are descriptive, and the rendering previews are not game-engine certification. A stronger study would use separate fresh sessions, identical prompts, predeclared budgets, multiple model/seed repetitions, independent review and a fixed evaluation rubric. These examples intentionally include cases where AMT produces larger files or more triangles.
