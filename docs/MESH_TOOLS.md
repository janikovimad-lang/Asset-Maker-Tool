# Advanced modeling

## Recipe selection

- model.rock takes XYZ size in metres, 1–5 subdivisions, roughness from 0 to 0.85, a seed and faceting controls.
- model.vegetation controls height, spread, 4–24 branches and 4–16 leaves. Compare lower detail silhouettes.
- model.profile extrudes an I-beam, channel, angle or custom profile along Y. Check thickness against cross-section dimensions.
- model.gear takes 8–96 teeth and metric radius, bore_radius, thickness and tooth_depth. Inspect the hole and tooth silhouette.
- model.architecture supports doorway, stairs and arch. Check opening dimensions against the outer bounds.
- model.boolean uses Blender's Exact solver. Begin with a base primitive and inspect intermediate cuts for slivers and coincident surfaces.
- model.lod requires a licensed self-contained static GLB. Choose 1–4 descending ratios from 0.02 to 0.95. LOD0 stays unchanged. Each reduced version starts from the original mesh. Skin, animation clips and morph targets are rejected.
- texture.bake_normal uses Cycles CPU selected-to-active baking. Align high and low GLB inputs in the same frame. Each needs one static mesh and the low mesh needs unique UVs in [0,1]. Set ray_distance and cage_extrusion in metres and margin in pixels. Use a power-of-two size from 64 to 2048. Import the tangent-space +Y PNG as linear data on the original low mesh.

## Export and budgets

model.glb is the main model. lod1.glb and later files are independent static alternatives. Read asset.json for names, actual triangle counts and bounds. lod_total_triangles covers all levels. max_triangles checks the main mesh and max_bytes covers the asset. Native LODs share the LOD0 origin shift. Blender preserves the imported origin. The application chooses when to switch levels.

## Review

Inspect silhouette, shading, UV seams and padding. An apparently non-flat bake can still miss parts of the surface. See the [recipe index](best_practices/RECIPE_INDEX.md) for executable examples.
