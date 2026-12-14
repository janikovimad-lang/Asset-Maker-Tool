# model.profile — Best practices

Solid concave profile extrusion for I-beam/channel/angle or custom outline.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MESH_TOOLS.md) · [source](../../../amt/advanced_models.py)

## Decision and authoring strategy

**Use when:** Extrude a structural cross-section, including custom polygon.

**Limitations:** Avoid if section varies along length or manufacturing tolerances must be certified.

**Parameter strategy:** Choose size/thickness or valid simple custom polygon; set tile_m for surface scale; maintain actual installation origin.

**Acceptance checks:** Inspect cross-section, end caps, winding, dimensions and UV repeat.

**Alternatives and composition:** model.compose extrude for assemblies; model.solid for cutouts and machined edge treatment.

## Actual interface

**Outputs:** GLB

**Limits:** Not a structural engineering or tolerance solver.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Optional; `"i_beam"` | i_beam/channel/angle/custom |
| `size` | Optional; `[0.24,2.4,0.36]` | XYZ m, Y extrusion (direct bound: vec 0.01–100) |
| `thickness` | Optional; conditional as applicable | m |
| `polygon` | Optional; conditional as applicable | For custom style: simple closed XZ outline, list of 2D coordinates in metres (no holes; closure implicit). |
| `material` | Optional; `"steel"` | preset/dependency |
| `origin` | Optional; `"ground"` | ground/center/authored |
| `tile_m` | Optional; `1` | m |

### Conditional requirements

- Custom style requires polygon; other styles use size/thickness.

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
      "id": "angle",
      "kind": "model.profile",
      "params": {
        "style": "angle",
        "size": [
          0.16,
          1.4,
          0.16
        ]
      },
      "depends": []
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/modeling.json --ids angle --out output/model_profile
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
