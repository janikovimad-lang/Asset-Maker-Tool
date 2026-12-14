# Getting started with AMT 1.0.0

Install the dependencies listed in [README](README.md). To generate an independent Godot project, run `python -m examples.godot_demo ../demo` with a fresh destination. See [assembly and delivery](docs/ASSEMBLY-BRIDGE.md).

## From intent to a call

```sh
python -m amt find "collapse"
python -m amt find "loop seam check" --why --limit 3
python -m amt find "kind:recipe texture"
python -m amt find "kind:bridge godot"
python -m amt describe amt.particles.simulate --brief
python -m amt find fracture.split --to reactions.audio_from_events
python -m amt diagnose --coverage
```

Search runs locally. Use --why for matching terms and --to to inspect a possible data path. Check units, axes and data shape at each step. An exact ID can identify a Python operation, recipe, CLI command, DSP node or native helper.

```python
from amt import diagnostics, discovery, geometry

op = "amt.geometry.box"
params = {"size": [1, 2, 3]}
contract = discovery.contract(op)
check = diagnostics.validate(op, params)
if check["ok"]:
    mesh = geometry.box(**params)
    print(diagnostics.inspect(mesh, operation=op))
else:
    print(check["issues"])
```

Use discovery.contract and diagnostics.validate with the same ID. Parameter checks do not run the operation.

## Reviewing results

Use `python -m amt diagnose take.wav --reference reference.wav --loop --detail` for spectral, temporal and seam checks. Listen to the result before changing a deliberately stable tone. Specify kind="audio" or kind="texture" for ambiguous arrays. Open boundaries can be intentional on sheets. Review assemblies with named meshes, explicit joints and representative views. An OK report means the checks performed found no issues.

[API details](docs/EXTENSIONS.md) cover deformation transfer, mass checks and incremental builds. Declare tile and neighbour dependencies explicitly. Run godot.preflight before exporting and godot.check_pack on a trusted PCK afterwards.

## Maintenance

Run `python scripts/reindex.py` after source changes, then `python -m pytest -q`. The suite checks exact lookup, parameter validation and contracts across the inventory, including internal symbols. Live pack tests require the Godot editor and cover complete and deliberately incomplete packs.

## Narrow a search

```sh
python -m amt find "module:geometry param:segments param:bevel" --why
python -m amt find "kind:dsp param:hz"
python -m amt find "kind:bridge param:device"
python -m amt find "multiplatfrm" --why
python -m amt diagnose --coverage --detail
```

Filters intersect. Parameter names match whole names. For a single unmatched word of at least five characters, --why can show a spelling suggestion. Suggestions never execute automatically. Use `python -m amt describe ID` for details and `python -m amt diagnose --coverage --detail` for module counts. In [the reference](docs/OPERATIONS.md), required lists named inputs. DSP connections are separate. Source evidence can include conditional branches.
