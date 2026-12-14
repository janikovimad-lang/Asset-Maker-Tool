# model.organic — Best practices

Author curved sweeps, ribbons and deterministic branches with static LOD, optional voxel fusion and reusable instance geometry.

**Role:** Composable static organic modeling. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../ORGANIC.md) · [source](../../../amt/organic_authoring.py)

## Decision and authoring strategy

**Use when:** Create custom curves, tapered volumes, ribbons, ribs and branches with stable LOD identities.

**Limitations:** Not welded branching manifold, anatomical model, wind or zero-intersection guarantee.

**Parameter strategy:** Author path/profile first, then frame reference/ridges and attachments; resolve narrow features at enough samples; seed variation by part design.

**Acceptance checks:** Inspect branch joints, ridge silhouette, ribbon sidedness, closed individual sweeps and common-scale LODs.

**Alternatives and composition:** model.compose for rigid assembly; external sculpt/remesh when welded junctions or biology matter.

## Actual interface

**Outputs:** model.glb plus optional lod1.glb/lod2.glb; per-part attachment, material variant, sampled length and resolution metadata in asset.json.

**Limits:** Static geometry. Voxel fusion requires Blender and regenerates topology and UVs for selected closed sweeps. Unfused parts remain separate. Ribbons have zero thickness. Sampled curves and LODs may miss narrow profile details. No full global self-intersection check.

| Parameter | Presence/default | Contract |
|---|---|---|
| `parts` | Required | Ordered organic surface definitions; see nested contracts |
| `anchors` | Optional | Named mounting points {name: {part, uv:[u,v]}} on the LOD0 lateral surface of unfused sweeps (default {}) |
| `seed` | Optional; `0` | uint32 |
| `lod_count` | Optional; `0` | 0..2 |
| `origin` | Optional; `"ground"` | ground/center/authored |
| `budget` | Optional | Expanded part, vertex and triangle limits |
| `fusion` | Optional | Optional bounded Blender voxel groups |
| `instance_repeats` | Optional | Share local geometry across repeated components |

### Conditional requirements

- Declare all material dependency IDs. Attachments reference an earlier named sweep instance, not a ribbon. Repeat requires attach and cannot use attach.t. Choose material or materials, not both.

## Nested authoring operations

### `parts`

Ordered list of 1..128 definitions. Defaults allow 256 expanded parts and 1,000,000 triangles summed over all LODs. Required name, kind, path, profile. Names are portable identifiers.

**Practice:** Design a small representative component first, then expand hierarchy or repetition. Verify naming, attachment and geometry budget; don't assume all overlaps are intended.

### `path`

2..64 distinct consecutive XYZ points, metres, coordinate range -1000..1000. Natural cubic spline through points with chord-length parameter t. Attached path starts at [0,0,0], expressed in parent-local attachment frame.

**Practice:** Author smooth distinct points in metres and enough room for bends. Fluid paths are prescribed, not terrain-following; jet trajectory is ballistic, organic curve sample density affects shape. Inspect curve and frames.

### `frame_reference`

Initial cross-section U direction projected perpendicular to initial tangent; default [1,0,0]; must not be parallel to tangent. V = tangent cross U. Rotation-minimizing sampled frames.

**Practice:** Select a nondegenerate up/reference vector and inspect twist around tight curves. Avoid unstable frame choices near parallel directions.

### `profile`

Sweep: 2..32 ordered keys [t,radius_u_m,radius_v_m]. Ribbon: [t,half_width_m]. t begins at 0 and ends at 1, strictly increasing. All dimensions .0001..100 m (including after variation). PCHIP interpolated, no zero tips.

**Practice:** Define positive continuous dimensions over required normalized span; keep narrow changes resolvable. For lathe/custom polygon verify closed non-self-intersecting section; inspect actual sampled silhouette.

### `steps`

8..256 longitudinal segments at LOD0, default 32; approximate equal arc-length spacing. Reduced by half each LOD subject to feature sampling floors.

**Practice:** Choose curve or path sampling to resolve curvature and cross-section changes; increase only where silhouette improves; inspect coarse and final LOD.

### `sweep`

kind sweep, sides 8..256 default 24; closed elliptic surface, cap vertices split for hard normals, UV seam normals shared.

**Practice:** Choose taper and elliptic cross-section before detailing; cap ends and inspect UV seam/normals. Branch joins are separate overlaps, not welded manifold.

### `ridges`

Optional on sweep {count:1..32,depth:0..0.35,twist_turns?:-2..2 default 0,end_fade?:0..0.5 default .15}. Multiplicative continuous radial modulation; require >=8 angular samples/ridge and >=8 longitudinal samples per twist cycle at LOD0. LOD floor 4 samples/ridge and twist cycle.

**Practice:** Modulate existing sweep surface with moderate depth and enough sides; taper near endpoints, inspect folds and avoid decorative intersecting ribs.

### `ribbon`

kind ribbon, across 2..32 default 4, camber -1..1 default .15, optional edge_wave {amplitude:0..0.4,cycles:1..32}; at least 8 longitudinal samples per wave cycle at LOD0. Double-sided PBR, no thickness.

**Practice:** Choose width profile, camber and edge wave for desired thin silhouette; inspect both sides, zero thickness is intentional, not a solid.

### `attach`

{parent,t?:0..1 default .5,angle?:degrees -360..360 default 0,surface_fraction?:0..1 default .8}. Parent must be earlier sweep instance. Local +X is radial outward, +Y parent tangent, +Z = X cross Y. Anchor interpolated along parent curve, surface_fraction scales actual elliptical/ridged radius.

**Practice:** Define a stable parent frame and check the child mounting orientation; don't manually apply the same parent transform twice. For organic attachment sample the parent surface, not a physical constraint; inspect joins after LOD.

### `repeat`

{count:2..128 by default; up to 512 within budget.max_parts,range:[lo,hi] within 0..1 strictly increasing,angle_step?:-360..360 default 137.508,angle_jitter?:0..90 default 0,scale_jitter?:0..0.5 default 0}. Requires attach without t. Expanded names name_000 etc.; angle and uniform scale variation deterministic per name/seed.

**Practice:** Choose modest counts and spacing/angular step; use deterministic seed variation only where useful. Check name expansion, attachment positions, overlaps and budget.

### `material`

Standard material preset, declared material dependency, or inline {name,color,roughness,metallic}; alternatively materials list of 1..16 choices selected deterministically per expanded part. Default muted organic green.

**Practice:** Use independent material slots when physical components differ; use linear inline GLB factors vs sRGB authored texture colors. Declare dependencies and verify actual target tangents.

### `lod_count`

0..2. Same authored curves, attachments and selected materials across LOD. Reduction by sampling density; no component deletion. If total count cannot strictly decrease, reject. LOD0 origin shift shared. Not a continuous error bound.

**Practice:** Choose levels from target distance; compare actual geometry and silhouettes at identical origin and scale. Do not discard material variants or mount points inadvertently.


### `budget`

Optional {max_parts?:1..2048 default 256,max_triangles?:1..3000000 default 1000000,max_vertices?:1..3000000 default 1500000}. Geometry limits cover input and output totals over all LODs. Voxel groups also have a bounded grid and mesh output.

**Practice:** Check expansion counts across all LODs before raising budgets. Render targeted junctions and verify actual exported geometry counts.

### `fusion`

Array of up to 8 groups {name,parts,voxel_m,material,smooth_steps?,tile_m?}. Each group lists 2..128 unique expanded sweep names. Optional Blender voxel union; output must be a single consistently oriented closed surface. Each LOD doubles voxel size. New tile_m provides metric box UV; original UVs/material assignments are discarded only inside the group.

**Practice:** Use on intersecting closed sweeps where a continuous junction matters. Leave ribbons and separate accessories out of the group; inspect under-resolved tips and new UV seams.

### `instance_repeats`

Boolean opt-in. Non-fused repeats export local geometry and per-node rotation/scale/translation. Shared mesh geometry requires the same definition and material variant.

**Practice:** Enable for dense repetition. Check how many mesh payloads are shared and keep alternate material descriptors independent.

## Choosing specific operations

**`fusion`:** Choose voxel size relative to the smallest cross-section and highest required LOD. Confirm connectivity, exterior bounds and visible profile after remesh.

**`sweep`:** Use for closed tapered volume; positive elliptical radii and adequate longitudinal/angular samples, no welded junction guarantee.

**`ribbon`:** Use for thin cambered or wavy leaf-like surface; double-sided and zero thickness, not solid. Inspect side angles.

**`ridges`:** Use continuous radial modulation, not added sticks. Sample at least eight angular samples/ridge and longitudinal samples per twist cycle at LOD0; inspect LOD floors.

**`attach.repeat`:** Use repeated parent fractions and angle step for branches; vary deterministic scale/angle only as needed and inspect every join.


## Reproducible starting point

Use bundled manifest.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "organic_sample",
      "kind": "model.organic",
      "params": {
        "seed": 7,
        "lod_count": 1,
        "parts": [
          {
            "name": "stem",
            "kind": "sweep",
            "path": [
              [
                0,
                0,
                0
              ],
              [
                0,
                0.35,
                0
              ],
              [
                0.06,
                0.7,
                0.02
              ]
            ],
            "profile": [
              [
                0,
                0.04,
                0.035
              ],
              [
                1,
                0.009,
                0.009
              ]
            ],
            "steps": 24,
            "sides": 16,
            "material": "rubber"
          },
          {
            "name": "blade",
            "kind": "ribbon",
            "path": [
              [
                0,
                0,
                0
              ],
              [
                0.17,
                0.13,
                0.02
              ],
              [
                0.34,
                0.19,
                0.04
              ]
            ],
            "profile": [
              [
                0,
                0.006
              ],
              [
                0.4,
                0.07
              ],
              [
                1,
                0.002
              ]
            ],
            "frame_reference": [
              0,
              0,
              1
            ],
            "steps": 24,
            "across": 4,
            "attach": {
              "parent": "stem"
            },
            "repeat": {
              "count": 4,
              "range": [
                0.25,
                0.8
              ],
              "scale_jitter": 0.15
            },
            "materials": [
              {
                "name": "green",
                "color": [
                  0.2,
                  0.35,
                  0.06,
                  1
                ],
                "roughness": 0.8,
                "metallic": 0
              },
              {
                "name": "light",
                "color": [
                  0.34,
                  0.48,
                  0.12,
                  1
                ],
                "roughness": 0.8,
                "metallic": 0
              }
            ]
          }
        ]
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/organic_catalog.json --ids organic_sample --out output/organic_sample --quality-report
```

**Review:** Inspect shaded model in target renderer, component material contrast, joint penetration, silhouette and wireframe at each LOD. Confirm curvature and ridge sampling. Technical audit is not artistic approval.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
