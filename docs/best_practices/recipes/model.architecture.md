# model.architecture — Best practices

Modular doorway, solid stair or segmented masonry arch.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MESH_TOOLS.md) · [source](../../../amt/advanced_models.py)

## Decision and authoring strategy

**Use when:** Simple opening, stairs or arch with useful dimensions.

**Limitations:** Not a building generator, code compliance or navigation/collision system.

**Parameter strategy:** Set opening/steps/segments only as relevant to style; choose material and accent and actual world dimensions.

**Acceptance checks:** Verify clearance, tread proportions, opening and pivot in target scene.

**Alternatives and composition:** model.compose or custom CAD/mesh for arbitrary architectural layout.

## Actual interface

**Outputs:** GLB

**Limits:** Limited presets, no building code or structural certification.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | doorway/stairs/arch |
| `size` | Optional; `[2.4,2.6,0.24]` | XYZ metres (direct bound: vec 0.05–100) |
| `opening` | Optional; conditional as applicable | Doorway [width,height] in metres, fits wall; arch [ring_thickness] in metres; ignored for stairs. (direct bound: vec 0.02–100) |
| `steps` | Optional; `10` | 2..64 (direct bound: integer 2–64) |
| `segments` | Optional; `13` | 5..41 (direct bound: integer 5–41) |
| `material` | Optional; `{"name":"concrete","color":[0.42,0.4,0.37,1],"roughness":0.92}` | preset/dependency |
| `accent` | Optional; conditional as applicable | preset/dependency |
| `origin` | Optional; `"ground"` | ground/center/authored |
| `tile_m` | Optional; `1` | m (direct bound: number 0.01–100) |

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
      "id": "stone",
      "kind": "material.surface",
      "params": {
        "style": "concrete",
        "size": 256,
        "seed": 20,
        "tile_m": 1,
        "color": [
          0.32,
          0.3,
          0.27
        ],
        "relief_mm": 5
      },
      "depends": []
    },
    {
      "id": "stairs",
      "kind": "model.architecture",
      "params": {
        "style": "stairs",
        "size": [
          1.4,
          1.2,
          2.4
        ],
        "steps": 8,
        "material": "stone"
      },
      "depends": [
        "stone"
      ]
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/modeling.json --ids stairs --out output/model_architecture
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
