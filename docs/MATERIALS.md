# Universal Material System

## Authoring model

1. Choose square tile dimensions (`tile_m`, metres per repeat) and pixel resolution (64–2048). A texel spans `tile_m / size` metres.
2. Define named scalar fields in [0,1]: periodic value noise, anisotropic lattices, jittered cells, warped bands, constants, licensed grayscale images, remap, inversion and arithmetic combinations. Forward references are allowed; cycles and unknown fields are rejected. The same seed/name/effective lattice defines the same continuous procedural pattern across resolutions. Fields and masks are sampled at pixel centres. Opposite texels are adjacent, not duplicates.
3. Set base surface channels independently. Color endpoints are authored in sRGB and blended in linear light; metallic, roughness and AO are linear scalar quantities. Physical relief is authored in millimetres, not relative grayscale amplitude. Base color required, defaults roughness .65, metallic 0, AO 1, flat height.
4. Add up to 16 layers, ordered bottom-to-top. A mask is a field name or scalar 0..1, multiplied by opacity. Partial inline layers change only specified channels. `height_mode: replace` blends physical heights; `add` adds a weighted height offset. Nonzero detail at multiple scales can coexist without changing other channels. Mixed metallic values approximate partial coverage at a texel; this is not a layered BSDF.
5. Request exactly the output maps needed. `basecolor` and `orm` are mandatory for AMT material compatibility. Optional `normal`, `height`, `ao`, `roughness`, `metallic`. A physical-height normal uses the wrapped derivative in metres and OpenGL +Y convention. Height is auxiliary 16-bit linear PNG with encoding min/max metres in asset.json; no automatic displacement shader. Separate scalar maps are exact channels of ORM, not separately synthesized.

## Scale and input boundaries

`noise.scale_m` is scalar or `[x,y]` metres per lattice cell; `cells.scale_m` is isotropic. The whole-cell count is rounded to the closest positive integer per repeat, and effective scale and texels per cell are reported. At least four texels per cell and at most 256 cells/axis are required. This is a conservative lattice sampling check, not a proof of band-limited texture: hard masks, cells and warped bands can produce higher frequencies. Choose larger resolution or coarser scale when unresolved. `bands.cycles` is a signed integer vector per repeat, with optional phase and a named warp field. Details in the individual recipe contracts.

`base` and layers can reference an opaque square material dependency with explicit `tile_m`. Output tile must be an integer multiple (1–16) of source tile and output pixels must divide evenly, >=16 pixels per source repeat. Heights are retained in physical units. If physical height is absent, only an explicit `missing_height: flat` permits use; in AMT independent tangent normal detail is approximately preserved as a slope residual relative to the source height. A QA warning requests review of recomposition and missing height when applicable. Local scalar masks require a license and source hash. Input image or source material seamlessness cannot be guaranteed. `save_masks` deliberately includes authoring mask PNGs; use false (default) for a map-only asset.

## Coherent optimization

`material.optimize` consumes a declared material dependency. Default retains every existing map and does not upscale. Optional `max_size` caps longest edge, resizing all maps together. Optional `outputs` explicitly selects roles; normal/height must exist in source, while AO/roughness/metallic can be extracted from ORM. No missing normal or height is invented. Same-size retained maps are pixel-exact and preserve original PNG when recompression is not smaller. For resize, sRGB color is filtered in linear light with alpha premultiplication, packed data independently, normal vectors renormalized, and 16-bit physical height box-filtered without resetting encoding endpoints. For height-derived normals with physical source height, normals are rebuilt at the new texel size. Otherwise normals are filtered. Bytes in optimization.json count map files, not metadata or authoring masks. Source masks are not copied. Resizing is lossy and not quality-neutral.

## QA and review

Audit reads actual images, verifies map role/dimension/type contract, physical height encoding and exact correspondence of separate maps to ORM. Source provenance is in metadata. `quality-report` generates a CPU shaded sphere and 2x2 tile for opaque materials, plus existing contact sheets. The CPU preview uses fixed direct GGX lighting and approximate ambient, with no IBL, displacement or target-engine certification. Edge metrics compare opposite-edge adjacent texel differences with ordinary interior differences; they are descriptive, not a proof of seamlessness. Review normal maps in target engine, check UV scale and tangent basis. Warnings are not artistic scores.

## Executable examples

```
python -m amt describe material.compose
python -m amt describe material.optimize
python -m amt deliver examples/material_composition.json --out output/materials23 --ids woven_composite veined_mineral weathered_enamel machined_alloy sealed_mineral enamel_compact composite_exact sample_fixture --quality-report
```

The manifest contains distinct authored designs from the same general operations, a dependency repeated in a larger tile, coherent downsampling, lossless compaction, and a material applied to a model composed. See `docs/best_practices/recipes/material.compose.md` and `docs/best_practices/recipes/material.optimize.md` for exact schemas.
