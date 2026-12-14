# model.mesh — Best practices

Build arbitrary indexed mesh from local JSON (positions/triangles/UV/normals).

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/custom_mesh.py)

## Decision and authoring strategy

**Use when:** Export custom indexed triangle data without a preset.

**Limitations:** Avoid for geometry requiring automatic topology/unwrap or when source already has richer GLB data.

**Parameter strategy:** Use consistent winding, UV per vertex, split hard edges/UV seams; give explicit normals when intended shading matters.

**Acceptance checks:** Validate degeneracy, triangle orientation, seams, UV, bounds and silhouette from several views.

**Alternatives and composition:** model.compose mesh definition for component reuse; external mesh tools for remeshing.

## Actual interface

**Outputs:** GLB

**Limits:** No automatic UV unwrap or retopology.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | Local JSON object: positions Nx3, triangles Mx3 integer indices, uv Nx2, optional normals Nx3; metre-space Y-up. |
| `license` | Required | required |
| `material` | Optional; `"steel"` | preset or dependency |
| `origin` | Optional; `"ground"` | ground/center/authored |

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
      "kind": "model.mesh",
      "params": {
        "source": "inputs/mesh.json",
        "license": "REPLACE_WITH_SOURCE_LICENSE"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/model_mesh
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
