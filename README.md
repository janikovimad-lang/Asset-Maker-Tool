# AMT 1.0.0 · Asset Maker Tool

[Getting started](GETTING_STARTED.md) · [Operation reference](docs/OPERATIONS.md) · [Topic guides](docs/best_practices/README.md) · [Bridge](docs/BRIDGE.md)

AMT is an offline toolkit for creating meshes, materials, audio, particle effects and spatial layouts. Call individual Python operations for custom workflows or use JSON manifests for repeatable builds. Bridge is optional.

## AMT in action — side-by-side showcases

AMT is designed to give AI agents reusable asset-authoring operations instead of making them reimplement low-level geometry, topology, materials and export logic for every task. The following examples demonstrate one concrete workflow: authoring smooth tapered meshes and compact, portable GLB assets.

Both authoring paths use the same shared design stations, radii, material colors and component requirements. The previews below are rendered from the actual exported GLBs using the same renderer, view direction, focus and lighting (camera distance is automatically fitted per asset).

### 01 · Branching coral sculpture

![Branching coral: independent baseline versus AMT](comparisons/previews/coral.png)

AMT uses continuous cubic curves, transported cross-section frames and smooth taper profiles to avoid the angular bends of a piecewise-linear sweep. The branches are separate intersecting meshes, not a fused watertight solid.

[Without AMT — GLB](comparisons/without_amt/coral.glb) · [With AMT — GLB](comparisons/with_amt/coral.glb)

### 02 · Industrial hose assembly

![Industrial hoses: independent baseline versus AMT](comparisons/previews/hoses.png)

The AMT implementation creates continuous curved hoses, compact fittings and reusable geometry. It uses fewer mesh samples and shares repeated connector meshes instead of storing a separate geometry payload for every fitting. This is a static decorative assembly, not an engineering-certified hose system.

[Without AMT — GLB](comparisons/without_amt/hoses.glb) · [With AMT — GLB](comparisons/with_amt/hoses.glb)

### Measured results

| Metric | Without AMT | With AMT | Reduction |
|---|---:|---:|---:|
| Coral — scene triangles | 10,912 | **3,440** | **68.5%** |
| Coral — GLB size | 211.4 KiB | **65.6 KiB** | **69.0%** |
| Hoses — scene triangles | 5,416 | **2,676** | **50.6%** |
| Hoses — GLB size | 111.7 KiB | **42.2 KiB** | **62.2%** |
| Authoring code — UTF-8 bytes | 3,912 | **1,828** | **53.3%** |
| Authoring code — Python lexical tokens | 1,316 | **591** | **55.1%** |

Scene triangles include every mesh instance as rendered, not just unique stored geometry. GLB sizes are the actual uncompressed self-contained files, excluding previews and scripts. Both GLBs are untextured and omit unused UV attributes. No structural warnings were reported by the AMT GLB inspector.

The shorter authoring implementation demonstrates less custom source to write. **Python lexical tokens are not LLM tokens.** Counts exclude whitespace, comments, structural tokens and shared design/review code. Actual LLM input, output, cached and reasoning token usage was not available and has not been estimated or claimed. A real LLM token comparison requires separate measured runs with the same model, task, budgets and available context; the cost of AMT documentation and tool interaction must also be included.

### Reproduce the showcases

[Shared design](comparisons/source/design.py) · [Independent source](comparisons/source/without_amt.py) · [AMT source](comparisons/source/with_amt.py) · [Review script](comparisons/source/review.py) · [Raw metrics](comparisons/metrics.json)

From the repository root, with Python 3.11 or later:

```sh
python -m pip install .
python -m pip install trimesh
python comparisons/source/without_amt.py comparisons/rebuild/without_amt
python comparisons/source/with_amt.py comparisons/rebuild/with_amt
python comparisons/source/review.py comparisons/rebuild
```

Use a new rebuild directory if rerunning. The independent generation script does not import AMT; the shared review stage uses AMT only to inspect and render both sets of files.

**Scope:** These are selected illustrative showcases, not an independent LLM benchmark. The baseline uses NumPy, SciPy and trimesh with a piecewise-linear centerline, smoothly shaded indexed rings, 32 radial segments and five samples per station span. AMT uses a cubic centerline with continuous transported frames and asset-specific sampling (12–20 radial segments). AMT's core GLB optimizer compacts indices and redundant buffers; its writer shares identical fitting meshes. The two paths were authored by one assistant, are not tuned to equal geometric error or optimization budgets, and use slightly different interpolation and tessellation choices. A baseline using spline sweeps, lower tessellation, shared geometry and its own optimizer could narrow or eliminate the differences. The visual comparison shows smoother bends in these examples, not a measured general quality advantage. Results do not establish that AMT always produces smaller assets or consumes fewer AI tokens.

## Installation

Use Python 3.11 or later with NumPy, Pillow and SciPy. Run these commands from the extracted project root.

```sh
python -m pip install .
python -m amt doctor
python -m amt find "attach irregular surface"
python -m amt describe amt.joinery.fit --brief
```

For offline installation, supply a local wheel directory with `python -m pip install --no-index --find-links WHEELHOUSE .`. The amt.cmd and amt.sh launchers respect AMT_PYTHON.

## First build

The surface mounting example places details on a model. Inspect the exported model role before importing it into a game.

```sh
python -m amt preflight examples/surface_mount.json
python -m amt deliver examples/surface_mount.json --out output/mount
python -m amt asset-contract output/mount/build body --role model
```

## Choose a starting point

- [Build parts](docs/MODELING.md), [check contacts](docs/ASSEMBLY-BRIDGE.md) and [arrange objects](docs/LAYOUT.md).
- [Author materials](docs/MATERIALS.md) and [inspect surface maps](docs/MATERIAL_MAPS.md).
- [Design contact audio](docs/FOLEY.md) or [connect particles to events](docs/PARTICLES.md).
- [Edit volumes and fracture geometry](docs/DESTRUCTION.md).
- [Check output quality](docs/VALIDATION.md) and [export to multiple platforms](docs/BRIDGE.md).

## Optional dependencies and tests

Use `python -m pip install ".[cad]"` for CAD support, AMT_BLENDER for an external Blender executable and the vorbis-validation extra for Vorbis checks. Run `python -m amt doctor` to check availability.

```sh
python -m pip install ".[dev]"
python -m pytest -q
```

Use Node.js for JavaScript tests and a Godot 4 editor on PATH for live Godot tests. Some media examples use FFmpeg. See [the working guide](AGENTS.md) for indexing and release checks.
