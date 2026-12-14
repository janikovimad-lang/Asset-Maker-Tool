# texture.bake_ao — Best practices

Bake static ambient occlusion to a grayscale map using Blender Cycles.

**Role:** Source-driven / processing. **Backends:** blender_executable.

**Technical reference:** [feature documentation](../../MATERIAL_MAPS.md) · [source](../../../amt/material_bake.py)

## Decision and authoring strategy

**Use when:** Bake static local occlusion from supported mesh UVs.

**Limitations:** Not dynamic shadows, global illumination or AO for arbitrary overlapping islands.

**Parameter strategy:** Prepare unique in-range UV islands; set margin and samples for seams/noise; keep aligned geometry.

**Acceptance checks:** Inspect UV bleed, shadow artifacts and use AO as a linear scalar in target.

**Alternatives and composition:** External bake for complex scenes; use AO=1 rather than inventing unsupported occlusion.

## Actual interface

**Outputs:** AO PNG

**Limits:** Blender Cycles required; no dynamic AO.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local static GLB (one mesh with unique UVs) |
| `license` | Required | required |
| `size` | Optional; `512` | power of two 64..2048 (direct bound: integer 64–2048) |
| `margin` | Optional; `8` | 1..32 pixels (direct bound: integer 1–32) |
| `samples` | Optional; `16` | 1..128 (direct bound: integer 1–128) |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Reproducible starting point

Write manifest beside your actual inputs. Replace placeholder input paths and license with your actual licensed source. Run preflight, then build/deliver.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example",
      "kind": "texture.bake_ao",
      "params": {
        "source": "inputs/low.glb",
        "license": "REPLACE_WITH_SOURCE_LICENSE",
        "size": 256
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/texture_bake_ao
```

**Review:** review maps and compare pixels/normal direction; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
