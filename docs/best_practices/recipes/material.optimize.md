# material.optimize — Best practices

Optimize a complete material map bundle coherently; preserve physical height scale and report per-map before/after metrics.

**Role:** Material processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MATERIALS.md) · [source](../../../amt/material_optimize.py)

## Decision and authoring strategy

**Use when:** Reduce coherent PBR bundle size with explicit roles and physical scale preservation.

**Limitations:** Avoid discarding required height/normal or downsampling before visual acceptance.

**Parameter strategy:** Start without max_size; retain all maps unless intentionally omitting; use smaller resolution only after screen/texel budget review.

**Acceptance checks:** Compare matched roles, original height endpoints, pixel equality for lossless and normal/ORM quality for resize.

**Alternatives and composition:** texture.optimize for a standalone map; external GPU compression if target needs it.

## Actual interface

**Outputs:** Complete material map bundle plus optimization.json with before/after dimensions, per-map byte sizes, pixel equality for same-resolution maps, normal method and explicit role changes.

**Limits:** No upscaling. Downsizing is lossy; no automatic GPU compression or mipmaps. Physical height keeps original encoding endpoints; independent normal maps filtered and renormalized. No normal/height inference. Source authoring masks are not copied.

| Parameter | Presence/default | Contract |
|---|---|---|
| `material` | Required | declared material dependency |
| `max_size` | Optional; conditional as applicable | 16..4096 maximum edge; no upscaling |
| `outputs` | Optional; conditional as applicable | optional explicit map roles; only existing maps or ORM channel extraction |

### Conditional requirements

- material must name declared material dependency.

## Nested authoring operations

### `outputs`

If omitted retain all source map roles. Must include basecolor and orm. Optional emission, normal and height must already exist; separate roughness, metallic, ao may be extracted from ORM. Explicit role omission drops maps.

**Practice:** Request mandatory basecolor/ORM plus only useful roles; omission is deliberate loss. Preserve originals and verify actual roles, dimensions and ORM channels.

### `max_size`

Maximum longest edge 16..4096; default source longest edge, no upscaling. All maps resize together. Color filtered in linear light with premultiplied alpha; data maps linearly filtered; physical uint16 height box-filtered without re-normalization. Height-derived normal rebuilt if physical source height is available. Same-resolution retained maps pixel exact.

**Practice:** Omit for pixel-exact compaction; choose explicit resolution cap only after establishing visual budget. Check all retained roles and physical scale after resize.


## Reproducible starting point

Use bundled manifest and selected ID; embedded manifest is its transitive dependency closure.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "surface_demo",
      "kind": "material.compose",
      "params": {
        "tile_m": 0.32,
        "size": 128,
        "seed": 3,
        "fields": {
          "macro": {
            "kind": "noise",
            "scale_m": 0.08
          },
          "fine": {
            "kind": "noise",
            "scale_m": 0.02
          },
          "wear": {
            "kind": "remap",
            "field": "macro",
            "input": [
              0.64,
              0.94
            ]
          }
        },
        "base": {
          "surface": {
            "color": {
              "field": "macro",
              "low": [
                0.13,
                0.26,
                0.34
              ],
              "high": [
                0.25,
                0.45,
                0.52
              ]
            },
            "roughness": 0.32,
            "metallic": 0,
            "height_mm": {
              "field": "fine",
              "range": [
                -0.08,
                0.08
              ]
            }
          }
        },
        "layers": [
          {
            "mask": "wear",
            "surface": {
              "color": [
                0.5,
                0.51,
                0.48
              ],
              "metallic": 0.9,
              "roughness": 0.4,
              "height_mm": -0.12
            }
          }
        ],
        "outputs": [
          "basecolor",
          "orm",
          "normal",
          "height",
          "roughness",
          "metallic",
          "ao"
        ]
      }
    },
    {
      "id": "surface_small",
      "kind": "material.optimize",
      "params": {
        "material": "surface_demo",
        "max_size": 64
      },
      "depends": [
        "surface_demo"
      ]
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/material_catalog.json --ids surface_small --out output/surface_small --quality-report
```

**Review:** Compare size/bytes, physical height range, CPU shaded preview and actual target appearance. File size reduction does not guarantee render quality.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
