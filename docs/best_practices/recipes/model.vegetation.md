# model.vegetation — Best practices

Stylized branching shrub with double-sided geometric leaves and static LODs.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MESH_TOOLS.md) · [source](../../../amt/organic.py)

## Decision and authoring strategy

**Use when:** Simple stylized branch-and-leaf prop.

**Limitations:** Not photoreal foliage, wind or botanic accuracy.

**Parameter strategy:** Select height/spread and branch/leaf counts for silhouette; assign leaf/bark materials independently; avoid needless density.

**Acceptance checks:** Check coverage and LOD silhouette, leaf sidedness and scale in target.

**Alternatives and composition:** model.tree or model.organic for more custom branching; authored vegetation for hero use.

## Actual interface

**Outputs:** GLB and optional LODs

**Limits:** Stylized foliage, not a botanical simulation or photorealistic asset.

| Parameter | Presence/default | Contract |
|---|---|---|
| `height` | Optional; `1.2` | metres (direct bound: number 0.15–20) |
| `spread` | Optional; `0.8` | nominal metres (direct bound: number 0.1–20) |
| `seed` | Optional; `0` | uint32 |
| `branches` | Optional; `10` | 4..24 (direct bound: integer 4–24) |
| `leaves` | Optional; `8` | 4..16 per branch (direct bound: integer 4–16) |
| `material` | Optional; `{"name":"leaf","color":[0.1,0.28,0.045,1],"roughness":0.75}` | leaf material |
| `bark` | Optional; `{"name":"bark","color":[0.16,0.085,0.035,1],"roughness":0.95}` | bark material |
| `origin` | Optional; `"ground"` | ground/center/authored |
| `lod_count` | Optional; `1` | 0..2 (direct bound: integer 0–2) |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Nested authoring operations

### `material`

Preset wood/steel/paint/rubber, declared material asset ID, or inline object with name, linear RGBA color, roughness, metallic (0..1). Declare every material asset in depends. Preset names are reserved.

**Practice:** Use independent material slots when physical components differ; use linear inline GLB factors vs sRGB authored texture colors. Declare dependencies and verify actual target tangents.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "shrub",
      "kind": "model.vegetation",
      "params": {
        "height": 1.2,
        "spread": 0.9,
        "seed": 3,
        "branches": 12,
        "leaves": 10,
        "lod_count": 2
      },
      "depends": []
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/modeling.json --ids shrub --out output/model_vegetation
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
