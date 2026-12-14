# Continuous organic surfaces and deformation

In model.organic, keep authoring parts named even when several contribute to one surface. Choose which junctions need continuous skin and which should retain a visible separation.

## Surface groups

```json
{
  "fusion": [{
    "name": "connected_body",
    "parts": ["main", "arm_01", "arm_02"],
    "voxel_m": 0.008,
    "smooth_steps": 3,
    "material": "paint"
  }],
  "instance_repeats": true,
  "budget": {
    "max_parts": 400,
    "max_triangles": 300000,
    "max_vertices": 280000
  }
}
```

Fusion uses a local Blender installation. Group only the parts that should share a remeshed surface. Choose resolution for the thinnest tip and leave at least two cells across it. Assign the fused surface its own material and check tile_m. Inspect narrow gaps where adjacent surfaces could bridge.

Use instance_repeats to share repeated geometry. budget.max_parts controls logical part count, with a default limit of 256. Measure memory as well as triangle count.

## Rigid and flexible regions

For rig.hierarchy in hybrid mode, define mapping for rigid parts and smooth_overrides for blended regions. Adjust radius_m locally. Inspect the extremes of rotation_deg and use markers to compare intended and actual motion.

## Motion checks

Use animation.compose, animation.constrain and motion-inspect to inspect sampled poses. vertex_contact measures the nearest mesh vertex to a target. plane_penetration measures the deepest vertex beyond a plane defined by normal and offset_m. Scope the check to a node and time range. Compare the maximum error with your tolerance. Sparse samples can miss brief intersections.

```sh
python -m amt deliver examples/advanced_organic.json --out organic-review --quality-report
python -m amt motion-inspect organic-review/build/assets/flex_motion/model.glb --clip controlled_flex --samples 61
```

See [the organic recipe](best_practices/recipes/model.organic.md) and [rigging](RIGGING.md).
