# model.solid — Best practices

Author solid geometry with real Boolean operations, optional edge finishing and optional material regions on the final CAD surface.

**Role:** Composable solid authoring / optional CAD. **Backends:** cadquery.

**Technical reference:** [feature documentation](../../MODEL_COMPOSITION.md) · [source](../../../amt/solid_modeling.py)

[Geometry & Materials](../../GEOMETRY_MATERIALS.md)

## Decision and authoring strategy

**Use when:** Make closed CAD geometry with real Boolean holes and edge finishing.

**Limitations:** Avoid for manufacturing guarantees, arbitrary artistic unwraps or unavailable CadQuery.

**Parameter strategy:** Choose metres for design, mm for tessellation tolerance; avoid tangent/coincident operands; finish edges after cuts; explicitly allow disconnected bodies only when intended.

**Acceptance checks:** Check B-rep volume/body count, exported watertightness/bores, tessellation bounds and projection UVs.

**Alternatives and composition:** model.compose for assembly; model.boolean or external CAD for unsupported operations.

## Actual interface

**Outputs:** model.glb with analytic normals where valid; asset.json with measured CAD volume, solid count, operation history, edge finishing, bounds and tessellation statistics.

**Limits:** CadQuery required. Boolean and edge finishing can fail on invalid geometry; no fallback. Broad edge selectors are not persistent CAD topology names. UV is per-triangle dominant-axis metric projection, not a production unwrap. No manufacturing or engineering certification.

| Parameter | Presence/default | Contract |
|---|---|---|
| `base` | Required | Box, cylinder, sphere or simple extruded polygon with dimensions and optional transform |
| `operations` | Optional; `[]` | 0..32 Boolean operation/tool objects |
| `edge_finish` | Optional; `null` | Optional fillet/chamfer radius in metres and edge selector |
| `allow_disconnected` | Optional; `false` | Explicitly retain disconnected solids |
| `tolerance_mm` | Optional; `0.1` | CAD tessellation tolerance 0.005..10 mm |
| `angular_tolerance` | Optional; `0.15` | CAD tessellation angular tolerance 0.01..1 rad |
| `tile_m` | Optional; `1` | Metric UV projection scale 0.001..100 m |
| `material` | Optional; `"steel"` | Inline PBR, preset or declared material dependency |
| `origin` | Optional; `"ground"` | authored/ground/center |
| `surfaces` | Optional | Optional region selectors, region slots and UV charts on final CAD surfaces |

### Conditional requirements

- See nested contracts for shape-specific required fields and combinations.

## Nested authoring operations

### `primitive`

shape: box size XYZ; cylinder radius/height along Y; sphere radius; extrude polygon XZ and height. Optional position and Euler XYZ rotation; dimensions metres.

**Practice:** Choose supported primitive in actual metres and compatible axes; review closedness and UV mapping. Prefer external mesh/CAD for unsupported topology.

### `operation`

{operation: difference/union/intersection,tool: primitive}. Ordered. Invalid or empty results fail; nonchanging volume is reported.

**Practice:** Choose union for connected bodies, difference for holes, intersection for common volume. Inspect after each difficult step; avoid tangencies and coincident surfaces.

### `edge_finish`

{kind:fillet/chamfer,radius:m,edges?:all/linear/circular}. Applied after Boolean operations; failure aborts.

**Practice:** Apply modest fillet/chamfer after Boolean operations; select edges deliberately and review failure instead of silently removing the operation. CAD topology selectors are not persistent names.

### `allow_disconnected`

false by default; true keeps all valid solids.

**Practice:** Leave false for a single intended solid; enable only for deliberate distinct bodies, then verify every body is present.

### `tessellation`

max 500,000 triangles; CAD units internally mm; GLB Y-up metres; UV per triangle and no guaranteed seamless texture unwrap.

**Practice:** Use mm tolerance and angular tolerance to resolve curved CAD silhouette; start moderate, compare true geometry and exported bounds/triangle budget. No engineering guarantee.


### `surfaces`

Optional {regions:[model.compose region selectors],slots:{slot:material},uv:{slot_or_*:chart}}. Initial slot is surface. Select on final tessellation after Boolean and edge operations. Uses the same binding, UV and provenance contracts as model.compose.

**Practice:** Select final faces by geometry after fusion, then apply portable materials. Compare the resulting slot boundaries after substantial shape changes.

## Choosing specific operations

**`operation.difference`:** Use subtractive closed solid to make real holes. Extend cutter beyond wall for through-hole; avoid coincident faces; verify section and removed volume.

**`operation.union`:** Join overlapping solids; allow disconnected output only intentionally. Check volume and body count before finishing edges.

**`operation.intersection`:** Retain common volume only; ensure nonempty overlap before applying. Check result volume and boundaries.

**`edge_finish.fillet`:** Use actual rounded B-rep edge; choose radius below local clearance, finish after cuts and inspect topology failure.

**`edge_finish.chamfer`:** Use sloped bevel when sharper mechanical edge is intended; choose radius and edge selector deliberately, verify all expected edges.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example_solid",
      "kind": "model.solid",
      "params": {
        "base": {
          "shape": "box",
          "size": [
            0.2,
            0.03,
            0.16
          ]
        },
        "operations": [
          {
            "operation": "difference",
            "tool": {
              "shape": "cylinder",
              "radius": 0.03,
              "height": 0.08
            }
          }
        ],
        "edge_finish": {
          "kind": "chamfer",
          "radius": 0.002,
          "edges": "linear"
        }
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/composition_catalog.json --ids example_solid --out output/example_solid
```

**Review:** Use quality-report and audit; review actual import, materials, bounds, sockets and silhouette. Technical success is not artistic approval.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)

## Output review

Use quality-report and audit; review actual import, materials, bounds, sockets and silhouette. Technical success is not artistic approval.

See [Modeling 2.2](../../MODEL_COMPOSITION.md).
