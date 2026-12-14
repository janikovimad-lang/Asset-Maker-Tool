# texture.channels — Best practices

Pack or invert explicit channels from local images, material ORM/texture dependencies and constants.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MATERIAL_MAPS.md) · [source](../../../amt/texture_channels.py)

## Decision and authoring strategy

**Use when:** Pack explicitly chosen scalar channels from local files or dependencies.

**Limitations:** Not an automatic material converter; avoid mixing gamma-encoded color as data unknowingly.

**Parameter strategy:** Specify R/G/B or RGBA exactly, source channel and invert explicitly; for ORM use AO/Roughness/Metallic ordering.

**Acceptance checks:** Compare output channel pixels to intended source after resize; use non-color import.

**Alternatives and composition:** material.pbr or material.optimize when entire coherent PBR bundle is needed.

## Actual interface

**Outputs:** packed.png

**Limits:** Only square 8-bit L/RGB/RGBA inputs; no implicit gamma conversion.

| Parameter | Presence/default | Contract |
|---|---|---|
| `channels` | Required | RGB or RGBA object; each 0..1 or {file OR asset,channel:R/G/B/A/L,invert?} |
| `size` | Optional; `512` | 16..4096 (direct bound: integer 16–4096) |
| `license` | Optional; conditional as applicable | required for local files |

### Conditional requirements

- Local file channels require license; asset channels require depends. Exactly RGB or RGBA.

## Nested authoring operations

### `channels`

Object exactly R,G,B or R,G,B,A. Each value number 0..1 or {file OR asset, channel:R/G/B/A/L, invert?:bool}. Local file needs top-level license. Material dependency uses ORM; texture dependency uses file.

**Practice:** Define semantic channel mapping before packing; inspect each channel separately after resampling. Linear data, not a color image.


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
    },
    {
      "id": "custom_channels",
      "kind": "texture.channels",
      "depends": [
        "weathered_panels"
      ],
      "params": {
        "size": 512,
        "channels": {
          "R": {
            "asset": "weathered_panels",
            "channel": "B"
          },
          "G": {
            "asset": "weathered_panels",
            "channel": "R"
          },
          "B": 0,
          "A": {
            "asset": "weathered_panels",
            "channel": "G",
            "invert": true
          }
        }
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/materials.json --ids custom_channels --out output/texture_channels
```

**Review:** review maps and compare pixels/normal direction; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
