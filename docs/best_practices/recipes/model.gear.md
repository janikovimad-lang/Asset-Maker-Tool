# model.gear — Best practices

Visual spur gear with true bore and trapezoidal teeth.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MESH_TOOLS.md) · [source](../../../amt/advanced_models.py)

## Decision and authoring strategy

**Use when:** Visual toothed wheel with a real central bore.

**Limitations:** Not involute engineering, contact solver or printable certified gear.

**Parameter strategy:** Set tooth count, radius, depth and bore to visual scale; leave enough material between bore and root.

**Acceptance checks:** Inspect bore and tooth silhouette; test mating appearance manually, not inferred from teeth count.

**Alternatives and composition:** model.solid or external CAD for exact tooth profiles; model.compose for gear assemblies.

## Actual interface

**Outputs:** GLB

**Limits:** Visual trapezoidal teeth, not certified involute gearing or a meshing simulation.

| Parameter | Presence/default | Contract |
|---|---|---|
| `teeth` | Optional; `24` | 8..96 (direct bound: integer 8–96) |
| `radius` | Optional; `0.25` | m (direct bound: number 0.02–10) |
| `bore_radius` | Optional; conditional as applicable | Radius of actual bore in metres, 0.001..0.8*(radius-tooth_depth). |
| `thickness` | Optional; `0.05` | m (direct bound: number 0.001–10) |
| `tooth_depth` | Optional; conditional as applicable | Radial tooth depth in metres, 0.02*radius..0.30*radius. |
| `material` | Optional; `"steel"` | preset/dependency |
| `origin` | Optional; `"ground"` | ground/center/authored |
| `tile_m` | Optional; `1` | m |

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
      "id": "gear",
      "kind": "model.gear",
      "params": {
        "teeth": 24,
        "radius": 0.28,
        "bore_radius": 0.075,
        "thickness": 0.06,
        "material": {
          "name": "machined_steel",
          "color": [
            0.3,
            0.33,
            0.36,
            1
          ],
          "metallic": 0.8,
          "roughness": 0.36
        },
        "tile_m": 0.6
      },
      "depends": []
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/modeling.json --ids gear --out output/model_gear
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
