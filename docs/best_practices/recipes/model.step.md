# model.step — Best practices

Optional CadQuery STEP to metre-scale Y-up GLB tessellation.

**Role:** Source-driven / processing. **Backends:** cadquery.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/cad.py)

## Decision and authoring strategy

**Use when:** Turn existing CAD STEP bodies into visual geometry.

**Limitations:** Avoid for editable CAD delivery, manufacturing certification or preserving STEP assembly semantics/materials.

**Parameter strategy:** Declare mm units explicitly; start with moderate tolerance_mm and angular_tolerance; tighten for visible curved silhouettes only.

**Acceptance checks:** Check all bodies survived, visual bounds after axis conversion, hole geometry, normals and triangle count.

**Alternatives and composition:** model.solid for authored primitives/booleans; external CAD for precise engineering data.

## Actual interface

**Outputs:** Y-up GLB in metres

**Limits:** Faceted mesh; CAD materials and hierarchy are not preserved. No engineering certification. All tessellatable STEP roots are included; QA compares source and exported bounds within tessellation tolerance.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | STEP path |
| `license` | Required | required |
| `credit` | Optional; `""` | optional attribution |
| `units` | Required | mm |
| `tolerance_mm` | Optional; `0.1` | 0.005..10 (direct bound: number 0.005–10) |
| `angular_tolerance` | Optional; `0.15` | 0.01..1 (direct bound: number 0.01–1) |
| `color` | Optional; `[0.48,0.5,0.53,1]` | linear RGBA (direct bound: vec 0–1) |
| `origin` | Optional; `"ground"` | ground/center/authored |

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
      "kind": "model.step",
      "params": {
        "source": "inputs/part.step",
        "license": "REPLACE_WITH_SOURCE_LICENSE",
        "units": "mm"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/model_step
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
