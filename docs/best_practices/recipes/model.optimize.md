# model.optimize — Best practices

Conservative core GLB compaction, deduplication and exact index narrowing.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../OPTIMIZATION.md) · [source](../../../amt/asset_optimize.py)

## Decision and authoring strategy

**Use when:** Compact supported core GLB without changing source; optional image resize.

**Limitations:** Avoid assuming fewer bytes equals faster rendering or optimizing entire LOD set automatically.

**Parameter strategy:** Start without max_texture_size; use smaller maps only against explicit texel budget; preserve source and extras contract.

**Acceptance checks:** Compare real bytes, geometry/materials and clips; check normal maps and motion contracts after processing.

**Alternatives and composition:** optimize-target for candidate selection; model.lod for geometry reduction.

## Actual interface

**Outputs:** GLB and optimization.json

**Limits:** Core uncompressed GLB only; no Draco/Meshopt/KTX2; texture resize is lossy.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB; mutually exclusive with asset |
| `asset` | Optional; conditional as applicable | declared GLB dependency; mutually exclusive with source |
| `license` | Optional; conditional as applicable | required for local source |
| `credit` | Optional; `""` | optional local attribution |
| `max_texture_size` | Optional; conditional as applicable | optional lossy embedded image edge; skipped images reported (direct bound: integer 16–16384) |

### Conditional requirements

- Exactly one of source or asset. Local source requires license; dependency uses depends and inherits provenance (omit license/credit).
- Only the main GLB is optimized; auxiliary LOD files are not regenerated. Preserve/optimize separate LODs intentionally.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "steel",
      "kind": "material.detail",
      "params": {
        "style": "rusted_steel",
        "size": 128
      }
    },
    {
      "id": "crate",
      "kind": "model.prop",
      "params": {
        "style": "crate",
        "origin": "center",
        "accent": "steel"
      },
      "depends": [
        "steel"
      ]
    },
    {
      "id": "small_model",
      "kind": "model.optimize",
      "params": {
        "asset": "crate"
      },
      "depends": [
        "crate"
      ]
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audit.json --ids small_model --out output/model_optimize
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success. Compare source and output, including sampled animated poses if applicable.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
