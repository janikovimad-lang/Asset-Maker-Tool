# Spatial assembly and attachment

In model.compose choose a stable construction reference before positioning a part.

| Placement | Attachment fields |
|---|---|
| Named construction point | part and socket |
| Explicit local mounting frame | part and frame with up and forward |
| Point on a slope or curved surface | part and surface |
| Preserve the part angle | align set to keep |
| Manual local transform | parent, position and rotation |

Select own_socket or own_frame on the moving part. Use frame alignment to match orientation and surface.offset_m for an intentional gap. Choose the front side or both sides according to winding.

```json
{
  "name": "pin",
  "definition": "stud",
  "attach": {
    "part": "plate",
    "own_socket": "foot",
    "surface": {
      "origin": [-0.325, 0.26, -0.18],
      "direction": [0, -1, 0],
      "max_distance_m": 0.75,
      "tangent": [0, 0, 1],
      "offset_m": -0.004
    }
  },
  "repeat": {
    "mode": "surface",
    "counts": [4, 2],
    "step_u": [0.212, 0, 0],
    "step_v": [0, 0, 0.36],
    "seed": 127,
    "jitter": 0.023
  }
}
```

Express the ray and tangent in the target part's local frame. Test the chosen face at the smallest planned size.

For a regular surface pattern use repeat mode surface with counts, step_u and step_v. Control jitter to avoid edges. Use repeat.points for irregular ray origins. For transitions between profiles, choose the loft cap mode to avoid hidden overlapping faces.

## Measure contact

Use aabb_clearance and aabb_overlap for bounds, socket_distance for anchor spacing and surface_gap for geometry. Set range_m according to the joint and document the intended contact. Inspect rotated parts from several sides.

```sh
python -m amt deliver examples/spatial_assembly.json --out assembly-review --strict --quality-report
python -m amt render assembly-review/build/assets/fixture_refit/model.glb --out fixture.png
```

The audit reloads GLB nodes and parents, compares transforms and measures declared contacts again. The authored, ground and center pivot choices move the assembly as a whole. See [model.compose](best_practices/recipes/model.compose.md).
