# AMT · Asset Maker Tool

![AMT flagship assets: knight, throne and cat](comparisons/flagship/previews/hero.png)

**Build game-ready assets with reusable operations instead of rebuilding the asset pipeline for every prompt.**

AMT is an offline, engine-neutral toolkit for AI-assisted asset production. It provides more than 600 discoverable Python operations for geometry, materials, spatial assembly, animation review, particles, audio, fluids, destruction, validation and export. Use one operation, compose a custom workflow or build a repeatable manifest. The runtime bridge is optional.

[Get started](GETTING_STARTED.md) · [Browse operations](docs/OPERATIONS.md) · [See the bridge](docs/BRIDGE.md) · [Read the topic guides](docs/best_practices/README.md)

```sh
python -m pip install .
python -m amt doctor
python -m amt find "attach armour to a curved surface"
python -m amt describe amt.joinery.fit --brief
```

## Why AMT exists

AI can describe an asset quickly. Production work is everything that comes next: stable topology, coordinate conventions, reusable geometry, contact-aware placement, materials, export, validation and engine handoff. AMT turns that repeated low-level work into a local vocabulary an agent can discover and combine.

| Without a shared toolkit | With AMT |
|---|---|
| Reimplement primitives, sweeps and exporters per task | Reuse typed, validated operations |
| Spend context explaining file formats and coordinate rules | Work in metres, XYZ and Y-up by contract |
| Discover broken assets after import | Inspect bounds, topology, materials and delivery before handoff |
| Couple authoring to one engine | Export portable data for JavaScript, WebGL, WebGPU and Godot |
| Lose the process after one generation | Rebuild from Python or a versioned JSON manifest |

AMT is not a hosted model, a prompt wrapper or a mandatory runtime. It runs locally and does not use the network.

## Flagship comparison

These are real exported GLBs produced from the repository. Each pair uses the same brief, dimensions, palette, part requirements, camera and renderer. The independent baseline uses NumPy, SciPy and trimesh; it does not import AMT.

### 01 · The Iron Warden

![Complex plate knight without AMT and with AMT](comparisons/flagship/previews/knight.png)

A 78-part display character with plate armour, layered pauldrons, articulated limbs, visor slits, plume, shield hardware and sword.

[Download without AMT](comparisons/flagship/without_amt/knight.glb) · [Download with AMT](comparisons/flagship/with_amt/knight.glb)

### 02 · Royal carved throne

![Complex throne without AMT and with AMT](comparisons/flagship/previews/throne.png)

A 43-part furniture asset with turned legs and posts, upholstered panels, arm pads, joinery, finials, tufting and a continuous gothic crest.

[Download without AMT](comparisons/flagship/without_amt/throne.glb) · [Download with AMT](comparisons/flagship/with_amt/throne.glb)

### 03 · Ginger studio cat

![Complex stylized cat without AMT and with AMT](comparisons/flagship/previews/cat.png)

A 53-part stylized organic model with facial layers, eyes and pupils, inner ears, paws and toes, whiskers, markings and a tapered curved tail.

[Download without AMT](comparisons/flagship/without_amt/cat.glb) · [Download with AMT](comparisons/flagship/with_amt/cat.glb)

## Measured result

| Asset | Parts | Triangles without AMT | Triangles with AMT | Triangle reduction | GLB reduction |
|---|---:|---:|---:|---:|---:|
| Iron Warden | 78 / 78 | 50,912 | **28,132** | **44.7%** | **6.7%** |
| Royal throne | 43 / 43 | 30,444 | **19,456** | **36.1%** | −0.1% |
| Ginger cat | 53 / 53 | 33,968 | **15,432** | **54.6%** | **22.4%** |
| **Combined** | **174 / 174** | **115,324** | **63,020** | **45.4%** | **11.3%** |

AMT preserves the same logical part count while using purpose-sized tessellation, shared geometry and a compact GLB pass. File size does not automatically follow triangle count: the throne is effectively tied because its repeated geometry and metadata compress differently in the two writers.

### Authoring work and token claim

| Task-specific source | Without AMT | With AMT | Reduction |
|---|---:|---:|---:|
| UTF-8 source bytes | 11,671 | **10,667** | **8.6%** |
| Python lexical tokens | 4,851 | **4,406** | **9.2%** |

The source count includes all three model builders and their path-specific helper code. Shared design values and the review script are excluded from both sides.

**Python lexical tokens are a reproducible source-complexity proxy, not LLM usage.** Actual model input, output, cached and reasoning tokens were not exposed for separate matched runs, so this repository does not claim an LLM-token or cost reduction. A valid AI benchmark would require independent sessions using the same model, prompt, context budget, quality target and stopping rule, while charging the AMT path for documentation lookup and tool interaction. The raw report deliberately records usage tokens as `null`.

[Raw metrics](comparisons/flagship/metrics.json) · [AMT source](comparisons/source/showcase_with_amt.py) · [Independent source](comparisons/source/showcase_without_amt.py) · [Review source](comparisons/source/showcase_review.py)

## What AMT covers

| Area | Production building blocks |
|---|---|
| Modeling | Primitives, lofts, curves, sweeps, planar work, hard-surface parts and custom meshes |
| Organic assets | Stable curve frames, tapered profiles, ribbons, branching and surface attachment |
| Assembly | On/under/against/along placement, contact checks, clearance, fit and joinery |
| Materials | PBR channels, procedural fields, detail composition, baking and optimization |
| Motion | Rig inspection, IK utilities, motion authoring, quality checks and animation review |
| Audio | Synthesis, DSP graphs, Foley layers, loudness checks and spatial event data |
| VFX and fluids | Particles, fields, atlases, volume data, fluid surfaces and motion review |
| Destruction | Volume edits, fracture, support relationships, reactions and material-aware events |
| Delivery | Preflight, GLB inspection, optimization, publication and engine-neutral bridge packages |

Find operations by intent rather than memorizing module names:

```sh
python -m amt find "smooth tapered tail" --why
python -m amt find "wood impact audio layers" --why
python -m amt overview --operations --query "in:scalar_field" --limit 6
python -m amt describe amt.geometry.box --brief
```

## Two ways to build

Call operations directly when the workflow is custom:

```python
from amt.geometry import box
from amt.glb import Writer

writer = Writer()
writer.add(
    "body",
    box([1.0, 0.6, 0.4], bevel=0.04),
    {"color": [0.18, 0.22, 0.28, 1], "metallic": 0.75, "roughness": 0.3},
)
writer.write("body.glb")
```

Use a manifest when the build must be reviewable and repeatable:

```sh
python -m amt preflight examples/surface_mount.json
python -m amt deliver examples/surface_mount.json --out output/mount
python -m amt asset-contract output/mount/build body --role model
```

## Reproduce the flagship benchmark

From the repository root with Python 3.11 or later:

```sh
python -m pip install ".[validation]"
python comparisons/source/showcase_without_amt.py comparisons/rebuild/without_amt
python comparisons/source/showcase_with_amt.py comparisons/rebuild/with_amt
python comparisons/source/showcase_review.py comparisons/rebuild
```

Use a fresh rebuild directory when comparing results. The review stage uses AMT only to inspect and render both output sets with identical settings. It does not modify either model.

### Benchmark scope

This is a transparent authored comparison, not an independent model benchmark. One assistant created both paths during one working session. The paths share the same visual requirements but not identical algorithms: the baseline uses trimesh primitives and a custom piecewise-linear sweep; AMT uses validated primitives, cubic curves with transported frames, reusable geometry and its optimizer. Neither path was tuned to equal geometric error. A more specialized baseline or a different asset can narrow, remove or reverse any individual advantage.

## Smaller geometry studies

The repository also includes the original coral and industrial-hose studies. They isolate continuous sweeps and compact repeated geometry with fewer artistic variables.

![Branching coral comparison](comparisons/previews/coral.png)

![Industrial hose comparison](comparisons/previews/hoses.png)

[Legacy raw metrics](comparisons/metrics.json) · [Shared design](comparisons/source/design.py) · [AMT path](comparisons/source/with_amt.py) · [Independent path](comparisons/source/without_amt.py)

## Installation and development

AMT requires Python 3.11 or later with NumPy, Pillow and SciPy.

```sh
python -m pip install .
python -m amt doctor
```

For offline installation, supply a local wheel directory:

```sh
python -m pip install --no-index --find-links WHEELHOUSE .
```

Optional extras include CAD support, trimesh validation and Vorbis checks. Blender, FFmpeg, Node.js and Godot are used only by the workflows that need them.

```sh
python -m pip install ".[dev]"
python scripts/reindex.py
python -m pytest -q
```

Start with [Getting started](GETTING_STARTED.md), then use the [working guide](AGENTS.md), [operation reference](docs/OPERATIONS.md), [assembly and delivery guide](docs/ASSEMBLY-BRIDGE.md) and [bridge documentation](docs/BRIDGE.md).
