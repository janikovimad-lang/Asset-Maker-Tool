# Shared data fields

## Targeted semantic discovery

- `python -m amt overview --operations --query "in:scalar_field" --limit 8`
- `python -m amt overview --operations --query "out:mesh pipe"`
- `python -m amt describe amt.data_core.Field.sample --brief`

All documented operations have input and output families, parameter names/defaults, individual semantic parameter descriptions, return structure, source location and guidance. Classes/methods specify the receiver in the input family where applicable. `none` denotes operations returning no value (the result contract records mutation/publication). The non-brief response suggests candidate next operations by matching non-generic output/input families. These are not verified direct connections, automatic conversions or a runtime type checker. Inspect shape, unit, ownership, indexing, backend and tuple/dict extraction. The full catalog is machine-readable (`amt/authoring_guidance.json`); the CLI returns only selected entries. `in:` and `out:` filter exact family labels; other terms are case-insensitive keyword searches.

## Shared data core

`Field` samples are truly read-only, with explicit axis names, first-sample center, spacing and data unit. `sample` accepts one point or batched points, optional `points_axes`, nearest/linear interpolation, and explicit boundary. Returned vector components retain source-axis order; callers must reorder them if needed. Large requests are processed in chunks. `gradient` and `smooth` support periodic boundaries; gradient unit `/m` assumes metre coordinates. `advect(...,method='midpoint')` uses a second-order backtrace for a stationary velocity field; this is still semi-Lagrangian, not conservative. Existing `euler` is retained. Field interchange remains float64 or explicit float32, little-endian, integrity-checked.

## Materials: shared data rather than look-alike procedural masks

`surface_fields.evaluate_fields` and `universal_material.compose` accept optional `shared_fields={'damage': field}` for direct Python composition. The existing scalar DAG can sample a 2D field or plane of a 3D scalar field using `kind: shared`; use `axes` in row/column/(slice) order, `origin`, `span` (row/column lengths, signed), `range` (low/high) and `boundary`. Texture samples use pixel centers. For a recipe/manifest, specify `file: relative/path/field.json` and `license` instead of `name`, and include the sibling `field.bin`. Source metadata and binary hashes are retained. No arbitrary Python in manifests. Use a single shared field for a mesh displacement, surface mask and/or gas source. Nonperiodic shared fields use non-wrapping height derivatives; explicitly periodic shared sources can choose grid-wrap. Derived normals and physical height stay in sync when the material is optimized.

Material dependency resampling uses linear-space aligned filtering of color, scalars and normal vectors (area low-pass when downsampling). The general material composer preserves independent forward-facing tangent normal details as residual slopes relative to the source physical height; known height-derived normals are not counted twice. Layer height replace/add controls the residual combination. Near-grazing/inverted normal details are bounded approximations; inspect the actual tangent frame. The old specialized layer recipe still exists. Surface publication checks shape, finite values, and nonzero normalized normals. No new materials/presets or shader runtime.

## VFX depth

Both `GasGrid.step` and `VolumeLayer.step` accept shared `Field` objects as external density, heat and force sources, or native arrays. The gas grid is normalized [-1,1], axes z/y/x, and units are artistic, not physical metres. Scalar Fields may have different resolution and reordered axes; vector Field components must follow the Field axes. The solver resamples into the gas domain; outside the field is zero. This uses the already existing heat quantity in gas artwork, not a new thermal-fluid solver. Midpoint backtracing is the default for gas (`transport='euler'` available at low-level call sites); numerical behavior and visuals may change. The planar warp samples both displacement components at the same pre-warp coordinates. Volume rendering validates finite nonnegative densities and uses stable exclusive optical-depth integration. The existing effect audit measures the last-to-first seam for periodic sequences as well as interior temporal differences; this remains a diagnostic, not artistic approval.

See `examples/shared_field.py` for one complete reproducible workflow. No Godot/WebGL/WebGPU runtime is required for these offline operations. Engine rendering, visual acceptance and production-scale performance are not established by unit tests.
