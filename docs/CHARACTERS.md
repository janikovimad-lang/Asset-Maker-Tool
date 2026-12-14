# Organic Models & Characters

## Botanical geometry

`model.tree`: height 1..30 m, nominal crown 0.4..25 m, 6..32 branches, 8..48 foliage elements per twig, broadleaf or conifer-inspired. Curved capped sweep solids with transported frame, metric length UV, roots, branches and smaller twigs. Three material groups for foliage; folded leaves or four-strip needle sprays. All foliage uses single surface geometry and doubleSided glTF materials. Lower LODs retain branch structure, reduce radial segments, thin foliage and simplify each foliage element. Bounds and crown density may differ between LODs; use measured bounds. No precise botanical species, seasonal/wind system, root Boolean union or scanned detail.

`model.fern`: 4..24 fronds, 4..20 paired leaflets, height/spread nominal. `model.fungus`: parasol or bolete style, layered solids with optional modeled gill ribs. No claim of biological accuracy. Material presets are intentionally stylized and may be replaced by existing AMT material dependencies. The size of an asset can be bounded with manifest budgets.

`character.robot`: a static hard-surface service robot with 14 named mounting points, angular armor, optics and separate mesh nodes. No rig, skin, animation, IK or physics. Height is nominal; inspect measured bounds. Use the existing authoring Blender backend for more complex custom models.

## Authored human and creature assets

Use actual authored/licensed GLB sources rather than claiming AMT creates realistic anatomy. `character.audit` preserves original file bytes, checks joint index range, joint uniqueness per skin, paired JOINTS/WEIGHTS sets, normalized integer or float weights (max 0.02 sum tolerance), inverse-bind dimensions and nonsingularity when present, morph-accessor sizes and required joint/clip names. It is not full glTF validation and cannot certify skin deformation, source anatomy, visual fit, animation quality or physical dimensions. Supported inputs: self-contained, uncompressed GLB with explicit, non-sparse accessors compatible with AMT inspector. Names may be duplicate; report includes duplicate joint names per skin. The report is portable JSON.

`character.morph`: same supported input, plus mesh index and map of target names to weights 0..1. Modifies authored default weights, including existing node overrides for selected targets. Preserves BIN chunk bytes, skin/animation records, and original source. Does not generate morph geometry, guarantee the resulting shape is anatomically plausible, evaluate deformed bounds or override animation-driven morph channels. Inputs outside the supported GLB subset are rejected. Only standard JSON/BIN chunks are written.

`model.accessory_fit`: static single-scene GLB, 3..32 matched noncollinear points in source and target world coordinate frames, optional uniform scale. Proper rotation (no reflection), translation, optional uniform scale via SVD. Rejects fit when max landmark residual exceeds `max_error_m` (default 0.01 m). Does not detect landmarks, collisions, garment fit, skin or attach anything at runtime. Export remains independent; source BIN chunk preserved. Use this e.g. for a helmet or visor with explicit mounting landmarks. The target frame may be defined by an authored character, but target mesh is not modified.

## Reproduction

From the AMT root (installed dependencies or `PYTHONPATH=.` when running example scripts):

```sh
python -m amt build examples/organic.json --out output/organic
python -m amt verify output/organic
PYTHONPATH=. python examples/character_fixture.py examples/character_fixture.glb examples/accessory_fixture.glb
python -m amt build examples/character.json --out output/character
python -m amt character-inspect examples/character_fixture.glb --joints root_joint upper_joint --clips test_motion
```

The fixture is a synthetic weighted panel to verify the contracts, **not** a realistic humanoid. The accessory is a synthetic visor plate. All examples can be generated without Blender. `examples/organic_preview.py` uses optional external Trimesh and VTK for geometry-only previews, independent of the actual GLB writer. It is not a PBR renderer: texture sampling, skin and morph deformation are not evaluated. For Blender PBR preview use the original `amt render` command with a local Blender install.

Example pack contains seven visual model assets, a preserved skin fixture, a morph-default fixture, and a fitted static visor; the manifest tracks generated files. No third-party character files from prior projects are redistributed.
