# material.pbr — Best practices

Prepare local authored PBR maps; pack ORM, preserve provenance.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/materials.py)

## Decision and authoring strategy

**Use when:** Preserve a credible authored or measured surface rather than regenerate it.

**Limitations:** Use neither arbitrary luminance-as-height nor guessed metallic to repair poor source art.

**Parameter strategy:** Align all maps to the same UV domain; choose normal OR height, set metallic by material identity, and retain source resolution until the texel budget is known.

**Acceptance checks:** Check ORM channels individually, normal +Y orientation, alpha mode, repeat seams and actual target lighting.

**Alternatives and composition:** material.compose for designed opaque structure; external scans or hand-painted maps when source quality is insufficient.

## Actual interface

**Outputs:** PNG basecolor, ORM, optional normal; asset.json

**Limits:** No automatic recovery of physical properties; normal and height are mutually exclusive.

| Parameter | Presence/default | Contract |
|---|---|---|
| `basecolor` | Required | path |
| `roughness` | Required | Required scalar 0..1 or local grayscale image path. |
| `metallic` | Required | Required scalar 0..1 or local grayscale image path. |
| `ao` | Optional; `1` | Optional scalar 0..1 or local grayscale image path; absent means 1. |
| `normal` | Optional; conditional as applicable | optional OpenGL normal OR height |
| `height` | Optional; conditional as applicable | optional height PNG (instead of normal) |
| `normal_strength` | Optional; `4` | 0..100 for height conversion (direct bound: number 0–100) |
| `size` | Optional; `512` | Maximum source image edge in pixels; never upscales (16..4096). (direct bound: integer 16–4096) |
| `alpha_mode` | Optional; `"OPAQUE"` | OPAQUE/MASK/BLEND |
| `alpha_cutoff` | Optional; `0.5` | 0..1 for MASK (direct bound: number 0–1) |
| `license` | Required | required source license |
| `credit` | Optional; `""` | optional attribution |

### Conditional requirements

- Choose normal or height, not both. roughness/metallic/ao scalar or local grayscale path.

## Reproducible starting point

Write manifest beside your actual inputs. Replace placeholder input paths and license with your actual licensed source. Run preflight, then build/deliver.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example",
      "kind": "material.pbr",
      "params": {
        "basecolor": "inputs/basecolor.png",
        "roughness": 0.65,
        "metallic": 0,
        "normal": "inputs/normal.png",
        "license": "REPLACE_WITH_SOURCE_LICENSE"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/material_pbr
```

**Review:** material-preview; inspect repeating texture and final material; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
