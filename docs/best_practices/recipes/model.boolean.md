# model.boolean — Best practices

Blender exact CSG from boxes, cylinders and spheres, optional bevel and automatic UV.

**Role:** Source-driven / processing. **Backends:** blender_executable.

**Technical reference:** [feature documentation](../../MESH_TOOLS.md) · [source](../../../amt/modeling_backend.py)

## Decision and authoring strategy

**Use when:** Blender exact CSG from supported primitives with optional bevel.

**Limitations:** Avoid without Blender or for unsupported complex source forms; don't assume all booleans succeed.

**Parameter strategy:** Use overlapping closed operands, avoid coincident faces; stage cuts, use restrained bevel and keep source coordinates stable.

**Acceptance checks:** Check holes, manifoldness, small faces and normals; inspect texture suitability.

**Alternatives and composition:** model.solid for CadQuery B-rep operations, trusted Blender authoring for arbitrary mesh booleans.

## Actual interface

**Outputs:** GLB

**Limits:** Supported primitives only; requires Blender; automatic UV is not guaranteed optimal.

| Parameter | Presence/default | Contract |
|---|---|---|
| `base` | Required | primitive |
| `operations` | Required | 1..32 {operation,tool} |
| `bevel` | Optional; `0` | m (direct bound: number 0–1) |
| `bevel_segments` | Optional; `3` | 1..8 (direct bound: integer 1–8) |
| `color` | Optional; `[0.28,0.32,0.36,1]` | RGBA (direct bound: vec 0–1) |
| `metallic` | Optional; `0.65` | 0..1 (direct bound: number 0–1) |
| `roughness` | Optional; `0.36` | 0..1 (direct bound: number 0–1) |
| `origin` | Optional; `"ground"` | ground/center/authored |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Nested authoring operations

### `base`

```json
{
  "shapes": {
    "box": "size XYZ",
    "cylinder": "radius,height,segments?",
    "sphere": "radius,segments?"
  },
  "common": "position XYZ metres, rotation XYZ degrees optional"
}
```


**Practice:** Start with the intended substrate or primary solid before adding operations. Keep its coordinate frame/physical tile scale consistent with every dependent layer or tool.

### `operations`

1..32 objects {operation: difference/union/intersection, tool: primitive}

**Practice:** Order CSG operations intentionally because results depend on sequence; check resulting body count and holes before bevel. Do not replace failed true cut with a painted hole without disclosure.


## Choosing specific operations

**`operations.difference`:** Use supported Blender closed primitive cutter, extend through target for hole. Inspect actual mesh, not just silhouette.

**`operations.union`:** Use overlapping operands; avoid coincident surfaces, verify manifoldness and export normals.

**`operations.intersection`:** Keep actual shared region; check nonempty result and normals before applying bevel.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "plate",
      "kind": "model.boolean",
      "params": {
        "base": {
          "shape": "box",
          "size": [
            0.65,
            0.12,
            0.42
          ]
        },
        "operations": [
          {
            "operation": "difference",
            "tool": {
              "shape": "cylinder",
              "radius": 0.1,
              "height": 0.3
            }
          },
          {
            "operation": "difference",
            "tool": {
              "shape": "cylinder",
              "radius": 0.025,
              "height": 0.3,
              "position": [
                -0.24,
                0,
                -0.14
              ]
            }
          },
          {
            "operation": "difference",
            "tool": {
              "shape": "cylinder",
              "radius": 0.025,
              "height": 0.3,
              "position": [
                -0.24,
                0,
                0.14
              ]
            }
          },
          {
            "operation": "difference",
            "tool": {
              "shape": "cylinder",
              "radius": 0.025,
              "height": 0.3,
              "position": [
                0.24,
                0,
                -0.14
              ]
            }
          },
          {
            "operation": "difference",
            "tool": {
              "shape": "cylinder",
              "radius": 0.025,
              "height": 0.3,
              "position": [
                0.24,
                0,
                0.14
              ]
            }
          }
        ],
        "bevel": 0.004
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/modeling_blender.json --ids plate --out output/model_boolean
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
