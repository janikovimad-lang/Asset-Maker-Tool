# model.terrain — Best practices

Static Y-up terrain mesh from local 8/16-bit height image.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/custom_mesh.py)

## Decision and authoring strategy

**Use when:** Static heightfield mesh from authored height image.

**Limitations:** Not caves, overhangs, terrain streaming or collision runtime.

**Parameter strategy:** Keep 16-bit heights if precision matters; choose XZ size and vertical height in metres; start with moderate grid resolution.

**Acceptance checks:** Inspect steep slopes, flat-normal fallback count, +Z row orientation and height scale.

**Alternatives and composition:** External terrain authoring for complex topology; keep height texture if target supports native terrain.

## Actual interface

**Outputs:** GLB

**Limits:** Static open surface, no terrain runtime or collision generation. Very steep triangles can use local flat-normal fallback; count recorded in grid.flat_normal_fallback_triangles.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | height image |
| `license` | Required | required |
| `size` | Required | XZ metres (direct bound: vec 0.01–100000) |
| `height` | Required | vertical scale in metres (direct bound: number 0.001–10000) |
| `resolution` | Optional; `129` | 3..513 (direct bound: integer 3–513) |
| `material` | Optional; `"steel"` | preset or dependency |
| `origin` | Optional; `"authored"` | authored/ground/center |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Nested authoring operations

### `material`

Preset wood/steel/paint/rubber, declared material asset ID, or inline object with name, linear RGBA color, roughness, metallic (0..1). Declare every material asset in depends. Preset names are reserved.

**Practice:** Use independent material slots when physical components differ; use linear inline GLB factors vs sRGB authored texture colors. Declare dependencies and verify actual target tangents.


## Reproducible starting point

Write manifest beside your actual inputs. Replace placeholder input paths and license with your actual licensed source. Run preflight, then build/deliver.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example",
      "kind": "model.terrain",
      "params": {
        "source": "inputs/height.png",
        "license": "REPLACE_WITH_SOURCE_LICENSE",
        "size": [
          10,
          10
        ],
        "height": 2
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/model_terrain
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success. Review steep slopes and the reported flat-normal fallback count.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
