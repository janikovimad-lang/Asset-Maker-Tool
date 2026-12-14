# material.layered — Best practices

Compose opaque PBR dependencies with noise, image or constant masks in linear color space.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MATERIAL_MAPS.md) · [source](../../../amt/material_composite.py)

## Decision and authoring strategy

**Use when:** Blend compatible existing opaque material tiles with masks.

**Limitations:** Avoid mismatched physical scales, alpha-dependent materials or physically layered BSDF expectations.

**Parameter strategy:** Match tile_m, order layers bottom-to-top, tune opacity and mask before height offset; use physical heights when available.

**Acceptance checks:** Review blend boundary, normal recomputation/fallback, ORM and tiling.

**Alternatives and composition:** material.compose for arbitrary partial-channel fields; target shader for dynamic wetness or layered BSDF.

## Actual interface

**Outputs:** Composited PBR PNG and masks

**Limits:** Only supported opaque materials; not a runtime material graph.

| Parameter | Presence/default | Contract |
|---|---|---|
| `base` | Required | material dependency |
| `layers` | Required | 1..8 {material,mask,opacity?,height_offset_mm?} |
| `size` | Optional; `512` | 64..2048 (direct bound: integer 64–2048) |
| `tile_m` | Optional; `1` | matching metres per repeat (direct bound: number 0.05–20) |

### Conditional requirements

- Declare base and each layer material in depends; local image masks require license.

## Nested authoring operations

### `layers`

1..8 objects {material: dependency ID, mask: object, opacity?:0..1 default 1, height_offset_mm?:-100..100 default 0; nonzero requires both height maps}

**Practice:** Order layers deliberately: material and VFX bottom-to-top, animation in declared blend order, audio by timing. Review independent components before mixing; avoid stacking redundant detail.

### `mask`

```json
{
  "uniform": "coverage 0..1 default .5",
  "noise": "coverage 0..1 default .5, seed uint32 default 0, scale 2..128 default 12, softness .01..2 default .2",
  "image": "file + license; square grayscale input"
}
```


**Practice:** Use constant for a uniform blend, noise for procedural variation or authored image for designed placement; check scale and edge transition. Masks are linear scalar data.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "rusted_steel",
      "kind": "material.detail",
      "params": {
        "style": "rusted_steel",
        "size": 512,
        "seed": 42,
        "tile_m": 1,
        "cells": 6
      }
    },
    {
      "id": "painted_metal",
      "kind": "material.detail",
      "params": {
        "style": "painted_metal",
        "size": 512,
        "seed": 42,
        "tile_m": 1,
        "cells": 6
      }
    },
    {
      "id": "weathered_panels",
      "kind": "material.layered",
      "depends": [
        "painted_metal",
        "rusted_steel"
      ],
      "params": {
        "base": "painted_metal",
        "size": 512,
        "tile_m": 1,
        "layers": [
          {
            "material": "rusted_steel",
            "mask": {
              "kind": "noise",
              "coverage": 0.28,
              "scale": 12,
              "seed": 49,
              "softness": 0.4
            },
            "height_offset_mm": -0.6
          }
        ]
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/materials.json --ids weathered_panels --out output/material_layered
```

**Review:** material-preview; inspect repeating texture and final material; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
