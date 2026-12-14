# model.pipe — Best practices

Continuous hollow pipe with rounded bends.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/models.py)

## Decision and authoring strategy

**Use when:** A continuous hollow circular route with authored bends.

**Limitations:** Avoid where cross section is noncircular, bends are impossible or physical flow simulation is needed.

**Parameter strategy:** Lay out centreline in metres; leave straight length for bend_radius, keep wall below radius and use enough segments for silhouette.

**Acceptance checks:** Inspect ends, bore, bend continuity, self-intersections and exact installation positions.

**Alternatives and composition:** model.compose for connected assemblies, model.solid for CAD junctions; fluid.compose for liquid artwork, not pipe physics.

## Actual interface

**Outputs:** GLB and spatial metadata

**Limits:** Not a general self-intersection or piping engineering solver.

| Parameter | Presence/default | Contract |
|---|---|---|
| `points` | Required | XYZ metre points |
| `radius` | Required | metres |
| `wall` | Required | metres |
| `bend_radius` | Required | metres |
| `segments` | Optional; `48` | 8..128 |
| `material` | Optional; `"steel"` | material ID or preset |
| `origin` | Optional; `"authored"` | authored/ground/center |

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
      "id": "steel_brush",
      "kind": "material.procedural",
      "params": {
        "color": [
          0.58,
          0.61,
          0.65
        ],
        "pattern": "brushed",
        "metallic": 0.8,
        "roughness": 0.32,
        "size": 128,
        "seed": 11
      }
    },
    {
      "id": "duct",
      "kind": "model.pipe",
      "depends": [
        "steel_brush"
      ],
      "params": {
        "points": [
          [
            0,
            0,
            0
          ],
          [
            1.5,
            0,
            0
          ],
          [
            1.5,
            0,
            1.3
          ],
          [
            1.5,
            1,
            1.3
          ]
        ],
        "radius": 0.12,
        "wall": 0.012,
        "bend_radius": 0.25,
        "material": "steel_brush"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/workshop.json --ids duct --out output/model_pipe
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
