# material.surface — Best practices

Multi-scale tileable PBR surfaces with material-specific detail and metric normal scale.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VALIDATION.md) · [source](../../../amt/surfaces.py)

## Decision and authoring strategy

**Use when:** Metric stylized surface preset with quick wear and relief control.

**Limitations:** Avoid for arbitrary measured reflectance or a surface not represented by the preset.

**Parameter strategy:** Pick tile_m before relief_mm and size; tune wear independently from normal strength; check at actual UV repeat scale.

**Acceptance checks:** Inspect 2x2 repeats, roughness and silhouette of lighting rather than just base color.

**Alternatives and composition:** material.compose for custom structure; material.pbr for measured maps.

## Actual interface

**Outputs:** PNG PBR maps

**Limits:** Stylized periodic synthetic detail.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | concrete/painted_steel/oak/brushed_steel/brick/rubber |
| `size` | Optional; `512` | 64..2048 (direct bound: integer 64–2048) |
| `seed` | Optional; `0` | integer |
| `color` | Optional; conditional as applicable | optional sRGB RGB (direct bound: vec 0–1) |
| `wear` | Optional; `0.3` | 0..1 (direct bound: number 0–1) |
| `tile_m` | Optional; `1` | metres per repeat (direct bound: number 0.05–20) |
| `relief_mm` | Optional; `2` | 0..30 (direct bound: number 0–30) |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "oak",
      "kind": "material.surface",
      "params": {
        "style": "oak",
        "size": 256,
        "seed": 12,
        "wear": 0.6,
        "tile_m": 1
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/quality.json --ids oak --out output/material_surface
```

**Review:** material-preview; inspect repeating texture and final material; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
