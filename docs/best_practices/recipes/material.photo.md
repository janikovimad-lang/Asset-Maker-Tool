# material.photo — Best practices

Prepare local square photo with optional illumination correction, seam crossfade and authored or inferred relief.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MATERIAL_MAPS.md) · [source](../../../amt/material_composite.py)

## Decision and authoring strategy

**Use when:** Use an appropriate licensed square photo as a surface starting point.

**Limitations:** Avoid pretending de-lighted photo is calibrated albedo or inferring relief without justification.

**Parameter strategy:** Start delight at zero; tune seam_width only as needed; supply aligned height_source or explicitly choose luminance inference, never both.

**Acceptance checks:** Check repeated seams, blurred joins, residual baked shadows and invented relief.

**Alternatives and composition:** material.pbr for measured maps; hand-author missing channels when image inference fails.

## Actual interface

**Outputs:** PBR PNG plus height where applicable

**Limits:** Delighting and seams are approximations; luminance-derived height is not measured.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | square local image |
| `license` | Required | required |
| `credit` | Optional; `""` | optional |
| `size` | Optional; `512` | 64..2048 (direct bound: integer 64–2048) |
| `tile_m` | Optional; `1` | metres (direct bound: number 0.05–20) |
| `seam_width` | Optional; `0.22` | 0.05..0.48 (direct bound: number 0.05–0.48) |
| `delight` | Optional; `0` | 0..1 (direct bound: number 0–1) |
| `roughness` | Optional; `0.75` | 0..1 (direct bound: number 0–1) |
| `metallic` | Optional; `0` | 0..1 (direct bound: number 0–1) |
| `height_source` | Optional; conditional as applicable | optional aligned gray image |
| `height_from_luminance` | Optional; `false` | bool, optional estimate |
| `relief_mm` | Optional; `2` | 0..100 (direct bound: number 0–100) |

### Conditional requirements

- height_source and height_from_luminance=true are mutually exclusive.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "photo_intake",
      "kind": "material.photo",
      "params": {
        "source": "synthetic_source.png",
        "height_source": "synthetic_height.png",
        "license": "AMT synthetic test fixture",
        "size": 512,
        "tile_m": 1,
        "delight": 0.8,
        "roughness": 0.82
      }
    }
  ]
}
```

Setup (only if needed):
```sh
python examples/material_fixture.py
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/materials.json --ids photo_intake --out output/material_photo
```

**Review:** material-preview; inspect repeating texture and final material; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
