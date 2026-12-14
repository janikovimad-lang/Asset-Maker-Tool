# model.industrial — Best practices

Detailed modular industrial props with individual fasteners, bevels and mounting sockets.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VALIDATION.md) · [source](../../../amt/hard_surface.py)

## Decision and authoring strategy

**Use when:** Efficient compatible industrial prop silhouette and multiple materials.

**Limitations:** Avoid treating nominal dimensions as precise machinery or forcing preset detail onto a custom design.

**Parameter strategy:** Use independent material/accent, set actual scale and select lowest detail that reads at viewing distance.

**Acceptance checks:** Inspect slots, grilles/openings, mount positions, final bounds and texture scale.

**Alternatives and composition:** model.compose for designed layout; model.solid for genuine machined cutouts.

## Actual interface

**Outputs:** GLB and mounting metadata

**Limits:** Nominal dimensions; decorative fasteners are not engineering components.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | vent_grille/control_box/pipe_flange/tool_cabinet |
| `size` | Optional; conditional as applicable | nominal XYZ metres (details can extend) (direct bound: vec 0.04–10) |
| `material` | Optional; `"paint"` | preset or dependency |
| `accent` | Optional; `"steel"` | preset or dependency |
| `origin` | Optional; `"ground"` | ground/center/authored |
| `detail` | Optional; `2` | 1..3 (direct bound: integer 1–3) |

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
      "id": "painted_steel",
      "kind": "material.surface",
      "params": {
        "style": "painted_steel",
        "size": 256,
        "seed": 11,
        "wear": 0.6,
        "tile_m": 1
      }
    },
    {
      "id": "brushed_steel",
      "kind": "material.surface",
      "params": {
        "style": "brushed_steel",
        "size": 256,
        "seed": 13,
        "wear": 0.6,
        "tile_m": 1
      }
    },
    {
      "id": "vent_grille",
      "kind": "model.industrial",
      "params": {
        "style": "vent_grille",
        "material": "painted_steel",
        "accent": "brushed_steel"
      },
      "depends": [
        "painted_steel",
        "brushed_steel"
      ],
      "budget": {
        "max_bytes": 1500000,
        "max_triangles": 30000
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/quality.json --ids vent_grille --out output/model_industrial
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
