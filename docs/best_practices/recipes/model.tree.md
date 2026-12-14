# model.tree — Best practices

Curved branching broadleaf/conifer-inspired tree with clustered leaf geometry and static LODs.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../CHARACTERS.md) · [source](../../../amt/nature.py)

## Decision and authoring strategy

**Use when:** Stylized tree with independently colored trunk and foliage.

**Limitations:** Not botanical simulation, photoreal canopy or wind.

**Parameter strategy:** Set height/crown first, choose branch/leaf density and foliage palette, use LODs deliberately.

**Acceptance checks:** Inspect crown silhouette, trunk joins, foliage variation and LOD coverage.

**Alternatives and composition:** model.organic for custom branches; authored assets for recognizable species realism.

## Actual interface

**Outputs:** GLB and static LODs

**Limits:** Stylized vegetation, no wind/foliage runtime or botanical accuracy.

| Parameter | Presence/default | Contract |
|---|---|---|
| `height` | Optional; `5` | m (direct bound: number 1–30) |
| `crown` | Optional; conditional as applicable | nominal width m (direct bound: number 0.4–25) |
| `seed` | Optional; `0` | uint32 |
| `branches` | Optional; `16` | 6..32 (direct bound: integer 6–32) |
| `leaves` | Optional; `24` | 8..48 per twig (direct bound: integer 8–48) |
| `lod_count` | Optional; `2` | 0..2 (direct bound: integer 0–2) |
| `bark` | Optional; `{"name":"bark","color":[0.2,0.105,0.052,1],"roughness":0.95}` | material |
| `foliage` | Optional; `[{"name":"foliage","color":[0.11,0.29,0.055,1],"roughness":0.85},{"name":"new_growth","color":[0.23,0.4,0.09,1],"roughness":0.82},{"name":"shade_leaves","color":[0.055,0.16,0.032,1],"roughness":0.88}]` | Exactly three material specs for foliage color variation. |
| `origin` | Optional; `"ground"` | ground/center/authored |
| `style` | Optional; `"broadleaf"` | broadleaf/conifer |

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
      "id": "oak_like",
      "kind": "model.tree",
      "params": {
        "height": 5,
        "crown": 4.2,
        "branches": 22,
        "leaves": 40,
        "seed": 14,
        "lod_count": 2
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/organic.json --ids oak_like --out output/model_tree
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
