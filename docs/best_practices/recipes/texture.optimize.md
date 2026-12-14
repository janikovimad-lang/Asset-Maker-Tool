# texture.optimize — Best practices

Lossless PNG optimization or explicit role-aware downsampling.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../OPTIMIZATION.md) · [source](../../../amt/asset_optimize.py)

## Decision and authoring strategy

**Use when:** Pixel-exact PNG compaction or deliberate role-aware resize.

**Limitations:** Not atlas-aware resizing, 16-bit downsampling or GPU texture compression.

**Parameter strategy:** Set role=color/normal/data correctly; omit max_size for lossless; preserve metadata-bearing source.

**Acceptance checks:** Check pixel equality when lossless, normalized normals when resized, actual bytes and seams.

**Alternatives and composition:** material.optimize for coherent maps; regenerate atlases with updated rects rather than resize alone.

## Actual interface

**Outputs:** texture.png and optimization.json

**Limits:** 16-bit resizing not supported; metadata-bearing images may be preserved/rejected.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | PNG |
| `license` | Required | required |
| `max_size` | Optional; conditional as applicable | Optional maximum edge, 1..16384; explicit lossy resizing; preserve aspect ratio. (direct bound: integer 1–16384) |
| `role` | Optional; `"data"` | color/normal/data |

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
      "kind": "texture.optimize",
      "params": {
        "source": "inputs/color.png",
        "license": "REPLACE_WITH_SOURCE_LICENSE",
        "role": "color"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/texture_optimize
```

**Review:** review maps and compare pixels/normal direction; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
