# AMT 1.0.0 · Asset Maker Tool

[Getting started](GETTING_STARTED.md) · [Operation reference](docs/OPERATIONS.md) · [Topic guides](docs/best_practices/README.md) · [Bridge](docs/BRIDGE.md)

AMT is an offline toolkit for creating meshes, materials, audio, particle effects and spatial layouts. Call individual Python operations for custom workflows or use JSON manifests for repeatable builds. Bridge is optional.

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
