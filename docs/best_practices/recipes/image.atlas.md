# image.atlas — Best practices

Pack named authored sprites into padded RGBA atlas.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/images.py)

## Decision and authoring strategy

**Use when:** Pack independent sprites for shared texture binding.

**Limitations:** Not a temporal sequence or an automatic animation system.

**Parameter strategy:** Use stable names, tile size sized for largest useful sprite, padding for filtering and reasonable columns to avoid wasted space.

**Acceptance checks:** Inspect every rect, gutters, crop/aspect and sampling at lower mip levels.

**Alternatives and composition:** vfx.prepare for temporal RGBA frames; particle.compose for generated variants.

## Actual interface

**Outputs:** RGBA atlas and sprite rectangles

**Limits:** Regular tile atlas, not optimal irregular packing.

| Parameter | Presence/default | Contract |
|---|---|---|
| `sources` | Required | name -> local image path |
| `license` | Required | required |
| `tile_size` | Optional; `128` | 16..512 (direct bound: integer 16–512) |
| `columns` | Optional; `4` | 1..32 (direct bound: integer 1–32) |
| `padding` | Optional; `2` | 1..16 (direct bound: integer 1–16) |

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
      "kind": "image.atlas",
      "params": {
        "sources": {
          "icon_a": "inputs/a.png",
          "icon_b": "inputs/b.png"
        },
        "license": "REPLACE_WITH_SOURCE_LICENSE"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/image_atlas
```

**Review:** review; inspect alpha, cropping and rects; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
