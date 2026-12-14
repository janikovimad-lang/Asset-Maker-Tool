# image.sprite — Best practices

Trim and fit authored RGBA image with source-relative pivot.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/images.py)

## Decision and authoring strategy

**Use when:** Prepare a single licensed sprite with meaningful pivot.

**Limitations:** Avoid when original pixel dimensions or exact pivot must survive trimming without conversion.

**Parameter strategy:** Decide trim and margin before size; specify pivot in source pixels; allow transparent gutter for filtering.

**Acceptance checks:** Check visible silhouette, transformed pivot metadata, alpha fringe and placement in target.

**Alternatives and composition:** image.atlas for collections; keep untouched art when preprocessing brings no benefit.

## Actual interface

**Outputs:** PNG sprite and pivot metadata

**Limits:** Not a generator of original artwork; check visual cropping.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | path |
| `size` | Optional; `256` | 16..4096 (direct bound: integer 16–4096) |
| `margin` | Optional; `8` | pixels (default capped at floor(size/3)) |
| `license` | Required | required |
| `trim` | Optional; `true` | boolean |
| `pivot` | Optional; conditional as applicable | source XY pixels |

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
      "kind": "image.sprite",
      "params": {
        "source": "inputs/sprite.png",
        "license": "REPLACE_WITH_SOURCE_LICENSE"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/image_sprite
```

**Review:** review; inspect alpha, cropping and rects; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
