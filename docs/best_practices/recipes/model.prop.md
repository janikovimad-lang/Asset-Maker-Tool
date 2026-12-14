# model.prop — Best practices

Parametric crate, barrel, workbench or hammer.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/models.py)

## Decision and authoring strategy

**Use when:** Rapid stylized prop when the built-in silhouette fits the design.

**Limitations:** Do not force a crate/barrel/workbench/hammer preset to impersonate an unrelated object.

**Parameter strategy:** Set size and origin deliberately; choose body/accent surfaces separately; retain default dimensions only if they fit the scene scale.

**Acceptance checks:** Compare actual bounds, grip/top metadata and visible seams; check barrel diameter constraints.

**Alternatives and composition:** model.compose or a custom mesh for unique shapes; source-driven model.import for authored hero assets.

## Actual interface

**Outputs:** GLB, bounds and anchors

**Limits:** Preset geometry only; use custom mesh/Blender for distinctive hero props.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | crate/barrel/workbench/hammer |
| `size` | Optional; conditional as applicable | Nominal X/Y/Z dimensions in metres (0.05..30 each); actual bounds may differ with protrusions. (direct bound: vec 0.05–30) |
| `material` | Optional; conditional as applicable | material ID or preset |
| `accent` | Optional; `"steel"` | material ID or preset |
| `origin` | Optional; `"ground"` | ground/center/authored |

### Conditional requirements

- barrel requires equal X and Z dimensions.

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
      "id": "hammer",
      "kind": "model.prop",
      "params": {
        "style": "hammer"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/workshop.json --ids hammer --out output/model_prop
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
