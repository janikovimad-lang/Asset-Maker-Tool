# material.detail — Best practices

Periodic multi-scale PBR with physical 16-bit relief and material-specific structures.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MATERIAL_MAPS.md) · [source](../../../amt/detail_surfaces.py)

## Decision and authoring strategy

**Use when:** Metric preset with physical 16-bit height and fine structure.

**Limitations:** Not arbitrary scan or independent multi-layer design.

**Parameter strategy:** Set tile_m and relief_mm to match actual surface; choose size for cells and fine detail; wear changes character not physics.

**Acceptance checks:** Inspect height encoding, normal strength at real scale, repeats and roughness.

**Alternatives and composition:** material.compose for custom fields; material.photo for licensed source imagery.

## Actual interface

**Outputs:** PBR PNG plus 16-bit height

**Limits:** Procedural stylized relief, not physically scanned properties.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | rusted_steel/plaster/asphalt/cobblestone/ceramic_tiles/wood_planks/slate/painted_metal |
| `size` | Optional; `512` | 64..2048 (direct bound: integer 64–2048) |
| `seed` | Optional; `0` | integer |
| `color` | Optional; conditional as applicable | optional sRGB RGB (direct bound: vec 0–1) |
| `tile_m` | Optional; `1` | metres (direct bound: number 0.05–20) |
| `relief_mm` | Optional; conditional as applicable | 0..100 (direct bound: number 0–100) |
| `wear` | Optional; `0.5` | 0..1 (direct bound: number 0–1) |
| `cells` | Optional; `6` | 2..24 (direct bound: integer 2–24) |

### Conditional requirements

- wood_planks uses even cells; relief default is style-dependent.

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
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audit.json --ids steel --out output/material_detail
```

**Review:** material-preview; inspect repeating texture and final material; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
