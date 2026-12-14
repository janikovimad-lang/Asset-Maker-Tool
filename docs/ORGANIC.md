# Organic geometry

`model.organic` is a static authoring recipe, not a species generator. It combines independent curved sweeps, integral radial ribs, cambered thin ribbons and repeatable attachments with separately assigned materials.

See [the exact manifest contract](best_practices/recipes/model.organic.md) and `examples/organic_composition.json` for a branching growth, curved ribbon structure and fluted pod. Geometry is in metres, Y up. A natural cubic spline and PCHIP profile define each shape. Rotation-minimizing frames are computed on a fixed sampled path; repeated parts are seeded by name. LODs resample the same design and retain every part and material choice. No runtime is required.

Sweep surfaces are closed individually with split cap normals and a duplicated UV seam with matching normals. Ridges are radial modulation of the same continuous surface. Branch connections are overlapping separate surfaces, not watertight Boolean unions. A sampled inward-fold check is not a global self-intersection test. Ribbons use a double-sided material and zero thickness. The path sampling is approximate and narrow profile features can be missed; inspect mesh resolution and bounds. Attachment fractions are relative to the analytic parent surface, not a mesh collision constraint.

```
python -m amt deliver examples/organic_composition.json --out output/organic --ids ribbon_algae fluted_pod branching_growth growth_compact --quality-report
```

The technical audit reopens GLBs and validates part sets, per-part triangle counts, per-part material consistency, anchor coordinates, closed edge-manifold sweep surfaces after welding exact vertex positions, and ribbon sidedness for each LOD. The AMT quality report supplies orthographic geometry comparisons. Artistic appearance, watertight junctions, target-engine import and performance are not certified. Texture dependencies use the existing material pipeline; UVs are normalized across the sweep/ribbon, not guaranteed uniform world texel density.

Python geometry API: `Curve`, `Profile`, `sweep`, `ribbon`, `attach_frame` in `amt.organic_geometry`. `organic(ctx, params)` is the manifest adapter in `amt.organic_authoring`. No additional mandatory packages.

Optional external diagnostic preview: `python examples/organic_preview.py MODEL.glb PREVIEW.png --basecolor` (requires Trimesh and VTK; base color only, no PBR). `model.optimize` operates on the main GLB only; it does not automatically optimize or copy all LOD files. Select the original organic asset if all LODs are needed.
