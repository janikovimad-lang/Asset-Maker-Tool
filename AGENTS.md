# AMT · Working guide
Use find with --why for matched terms, discovery.contract(id) and diagnostics.validate(id, params) across all namespaces. Run python scripts/reindex.py after source edits. See [catalogue guide](GETTING_STARTED.md).
Use `python -m amt diagnose --coverage` for catalogue checks and `python -m amt diagnose FILE` for a compact asset review.

Start with `python -m amt find "intent"` for up to five signatures. Use `python -m amt describe amt.geometry.box --brief` for one operation or `python -m amt describe model.compose` for a recipe. For typed filters use `python -m amt overview --operations --query "in:scalar_field" --limit 6`. Full descriptions suggest operations with matching data families.

Work in metres, XYZ with Y up, seconds. Check shape, units and axis order when sharing arrays. Inspect one representative result before scaling up.

| Task | Entry points |
|---|---|
| Form and material | atelier, planar, patina, lookdev |
| Place and verify | layout.on, under, against, along, solve, joinery.contact, fit |
| Audio and effects | foley, EventStream, particles, reactions, Field |
| Damage and separation | fracture.split, Support, volume.Volume |
| JavaScript / Godot handoff | `python -m amt find "godot runtime"`, `python -m amt find "js particles"`, runtime.export, integration.export_bridge |

Call Python operations directly for custom workflows. For a manifest run preflight, deliver to a fresh directory, then inspect selected roles with asset-contract. Use `bridge --cache` for particle recordings. [Module guides](docs/best_practices/README.md) · [Bridge](docs/BRIDGE.md)

Read [assembly and delivery](docs/ASSEMBLY-BRIDGE.md) for constraints, Foley and portable fields. For changes, review changes to tests/catalog.json. Provide documented examples, typed contracts, diagnostics, discovery terms, an export path and a regression exercising the feature. Run scripts/reindex.py and the full test suite. A local Godot 4 editor is required to exercise the live delivery tests.
