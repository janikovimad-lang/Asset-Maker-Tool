# model.compose — Best practices

Compose reusable geometry and static GLB components with hierarchy, surface attachment, material regions and audited portable texture bindings.

**Role:** Composable static authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../SPATIAL_ASSEMBLY.md) · [source](../../../amt/composition.py)

[Geometry & Materials](../../GEOMETRY_MATERIALS.md)

## Decision and authoring strategy

**Use when:** Design reusable static components with explicit hierarchy and attach them by mounting frame, socket or projected position.

**Limitations:** Not a physics assembly solver, skin/morph import or exact collision engine.

**Parameter strategy:** Define geometry once; use unique part/socket names, parent-local transforms and oriented attach frames; test arrays on small counts.

**Acceptance checks:** Verify exported node and socket poses and choose signed probes or actual triangle distance for contact-critical joins. Check target import and close-up framing.

**Alternatives and composition:** model.solid for genuine cuts; model.organic for curved biological surfaces; custom GLB for unsupported geometry.

## Actual interface

**Outputs:** model.glb with named hierarchy, authored material regions and socket markers; asset.json with spatial checks, material roles, provenance and UV metrics for audited slots.

**Limits:** Static core GLB only. AABB checks screen bounds; mesh_clearance measures minimum triangle surface distance. Zero can indicate contact or intersection, while complete containment can have positive surface distance. Signed probes measure a local direction at a named point. No runtime dynamics or skin/morph import. Normal-mapped parts without tangents require target importer review.

| Parameter | Presence/default | Contract |
|---|---|---|
| `definitions` | Required | 1..128 named objects: geometry, optional material, slots and sockets |
| `parts` | Required | 1..512 named instances or groups, including expanded repeats |
| `materials` | Optional; `{}` | Optional name-to-inline/preset/material dependency aliases |
| `origin` | Optional; `"ground"` | authored/ground/center; shared origin offset applied to root nodes |
| `checks` | Optional; `[]` | Explicit socket, AABB, triangle distance and material assertions |

### Conditional requirements

- See nested contracts for shape-specific required fields and combinations.

See [Artistic Modeling](../../ARTISTIC_MODELING.md), [loft authoring and limitations](../../LOFT.md) and [hollow lofts](../../HOLLOW_LOFT.md).

## Nested authoring operations

### `geometry`

```json
{
  "shape": "box/cylinder/lathe/loft/pipe/extrude/ring/sphere/mesh/asset",
  "box": "size; optional bevel, segments, tile_m",
  "cylinder": "radius, height; optional segments",
  "lathe": "simple closed profile [radius,y] metres; optional segments",
  "loft": "XZ outline with increasing section y; section scale/offset/rotation, slot, socket, outline override and crease; optional interpolation, steps, corner_cut, corner_segments, tile_m, wall_m and path {points,reference}; solid loft caps?: both/start/end/none (default both)",
  "pipe": "points, radius, wall, bend_radius; optional segments",
  "extrude": "simple XZ polygon, height; optional tile_m",
  "ring": "outer_radius, inner_radius, height; optional segments",
  "sphere": "radius; optional segments, rings",
  "mesh": "positions, triangles, uv; optional normals, face_slots (one per triangle)",
  "asset": "asset: declared static core GLB model dependency; existing materials preserved"
}
```


**Practice:** Choose primitive by actual topology: closed profile, ring, sphere, open source geometry as needed. Match UV and axis conventions, not just silhouette.

### `definition`

geometry required; optional material, slots, sockets. Slots: box x_pos/x_neg/y_pos/y_neg/z_pos/z_neg/surface where present; cylinder/lathe/loft/ring/extrude top/bottom/side where present; loft top/bottom plus named section bands (side default), hollow loft adds inner; mesh explicit labels or surface; pipe/sphere surface. Unused definitions are not instantiated.

**Practice:** Reuse one named definition across compatible parts; split only where geometry or material slot needs differ. Avoid copying identical mesh payloads.

### `part`

name required; definition optional for group. Optional parent OR attach, position, rotation, material, slots, sockets, repeat. Part overrides definition slots; named aliases resolve once. uv overrides the selected chart per slot.

**Practice:** Place parent-relative parts, use stable names and explicit material aliases; inspect world transforms and pivot after origin shift.

### `socket`

name -> {position:[x,y,z], rotation?:[x,y,z] degrees OR up and forward direction vectors}; complete rigid frame in component-local coordinates.

**Practice:** Give explicit local pose and orientation; use stable names, verify export after origin change. Socket is a coordinate frame, not physics joint.

### `attach`

{part, exactly one of socket/frame/surface, at most one of own_socket/own_frame, align?:frame/keep}. The default aligns +Y to the surface normal and +Z to the projected tangent. keep solves the mount position while preserving the explicit parent-local rotation.

**Practice:** Define a stable parent frame and check the child mounting orientation; don't manually apply the same parent transform twice. For organic attachment sample the parent surface, not a physical constraint; inspect joins after LOD.

### `repeat`

linear {mode,count,step}; radial {mode,count,center,axis,step_degrees?}; path {mode,count,points,reference?,orient?}; surface {mode,points} OR {mode,counts:[columns,rows],step_u,step_v,jitter?,seed?}. Surface repeats require attach.surface, explicit points replace origin while grids use origin. Each copy independently projects, including the first; expands one definition, 2..128 copies. finishes optionally cycles material/slots overrides in expansion order.

**Practice:** Choose modest counts and spacing/angular step; use deterministic seed variation only where useful. Check name expansion, attachment positions, overlaps and budget.

### `checks`

socket_distance and AABB assertions as before. surface_gap {probe:[part,socket],target,range_m:[min,max],search_m,intent?}; surface_distance uses same fields without search_m. mesh_clearance {a,b,range_m,intent?} measures unsigned triangle distance. Failed checks abort the build. material_distinct compares effective PBR and map digests. material_matches compares a slot to a declared reference assembly with source or embedded map comparison.

**Practice:** Choose tolerances and explicit contact intent. Use AABB for screening, signed gaps for selected mount points and triangle clearance for bounded surface pairs.

### `limits`

512 expanded parts, 1 million scene triangles, 3 million instance vertices and 4096 nodes. 24 million triangle visits for surface projections and probes. Mesh clearance allows 300,000 triangle pairs per unique mesh pair and 1,200,000 in total.

**Practice:** Treat sample and triangle budgets as rejection thresholds, not target quality. Prototype at small counts and raise only after reviewing actual results.


### `surface`

attach.surface {origin,direction,max_distance_m,tangent?,offset_m?,side?:front/both}; target-local ray, nearest hit, signed normal offset in metres. tangent defines local +Z, offset positive leaves a gap, negative inserts the mounting point.

**Practice:** Project from the target-local frame. Aim at the intended face and measure near the mounting point. Give a tangent hint when orientation is important.

### `binding`

A preset, inline material, declared material name, or {source,name?,color?,roughness?,metallic?,emissive_factor?,normal_strength?,ao_strength?,require_maps?}. Factors multiply the PBR texture samples. require_maps checks original roles.

**Practice:** Keep source maps unchanged when changing factors. Use explicit map requirements to prevent silent loss of normal or emissive channels.

### `regions`

Ordered definition selectors {slot,from_slots?,normal?:{axis,angle_deg},height_m?:[lo,hi],edge_deg?,mask?:{file,license,threshold?,wrap?}}. Entire triangles are assigned, and later selectors may refine prior slots.

**Practice:** Select surfaces by local orientation, height, sharp mesh adjacency or a grayscale mask on original UVs. Check coarse tessellation before depending on region boundaries.

### `uv`

Definition or part maps slot names or * to {mode:existing/planar/box,axes?,tile_m?,scale?,offset?,rotation_deg?}. Metric modes can inherit the source material tile_m. Normal map bindings get exported tangents.

**Practice:** Select an authored chart per slot and keep its metre scale aligned to the material tile. Inspect projection seams on slopes and round forms.

## Choosing specific operations

**`checks.material_distinct`:** Require different effective factors/map bytes for two selected slots. A renamed material alone does not satisfy this assertion.

**`checks.material_matches`:** Require a named material slot to preserve factors and source maps across a separately authored LOD or variation. Use embedded to also require exact current texture bytes.

**`repeat.finishes`:** Cycle explicit overrides across repeated parts, keeping shared geometry buffers where the UV chart is identical.

**`attach.surface`:** Use an actual target-local ray for sloped or curved geometry. Inspect chosen face and finite ray extent after surface edits.

**`repeat.surface`:** Use explicit ray origins for irregular layouts, or a seeded grid for variants. Each copy conforms to its own hit and normal.

**`geometry.loft.caps`:** Build a shaped open section connector by omitting one or both caps. Use matching profile sizes and socket orientations to fit neighboring parts.

**`checks.surface_gap`:** Use the probe socket positive Y as the signed clearance axis. Set a negative range for insertion and a positive range for separation.

**`checks.surface_distance`:** Measure minimum Euclidean distance from a named socket point to the target triangles. Hit orientation has no effect on the result.

**`checks.mesh_clearance`:** Use minimum triangle surface distance for bounded mesh pairs. A zero value includes touching and crossing; use probes to quantify local insertion.

**`geometry.box`:** Use for rectilinear bodies with optional bevel. Keep bevel below the smallest half extent; choose face slots for contrasting panels; inspect edges and UV repeat.

**`geometry.cylinder`:** Use for radial solid parts with independent top/bottom/side slots; choose segment count by projected silhouette; inspect caps and seam.

**`geometry.lathe`:** Use for authored radial profiles instead of stacking cylinders. Supply simple closed radius/Y profile; check winding, narrow rings and axial poles.

**`geometry.loft`:** Use loft for changes of outline, taper, twist or offset. To follow a 3D path, inspect the frame and material bands after edits. Use section sockets for stable attachment and creases for designed hard transitions.

**`geometry.pipe`:** Use for hollow circular curved paths; reserve bend space and wall thickness. Inspect bore and self-intersection; not fluid solver.

**`geometry.extrude`:** Use for noncircular constant-section plate or profile; simple XZ polygon, actual height; inspect polygon winding and cap topology.

**`geometry.ring`:** Use for circular through-hole with inner/outer radius and height. Do not model arbitrary offset cuts this way; inspect bore and wall.

**`geometry.sphere`:** Use for radial round component with analytic normals. Balance rings/segments; inspect poles and UV seam.

**`geometry.mesh`:** Use own indexed triangle data for exact custom shape. Face slots must match triangle count; split hard edges and UV seams; validate geometry before composition.

**`geometry.asset`:** Reuse compatible static core GLB to preserve its existing materials; not skin, animation or morph import. Check source origin and hierarchy restrictions.

**`repeat.linear`:** Use regularly spaced copies in parent coordinates. Count includes original; inspect endpoint position and repeated geometry sharing.

**`repeat.radial`:** Use circumferential copies around specified center/axis; choose explicit angular step if not full circle; check overlap and local orientation.

**`repeat.path`:** Use path repeat for approximately equal spacing along an authored curve. Choose whether +Y follows the tangent, place the first point deliberately, and inspect local offsets and contact in the assembly.

**`checks.socket_distance`:** Use when two authored frames must meet within metre tolerance; measures distance, not rotational constraint or contact force.

**`checks.aabb_clearance`:** Use conservative bounds separation test; a rotated object may have overlapping boxes without mesh collision. Do not call it exact clearance.

**`checks.aabb_overlap`:** Use upper bound on AABB overlap volume in m³ to screen unexpected overlaps; check real meshes separately.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example_composition",
      "kind": "model.compose",
      "params": {
        "definitions": {
          "foot": {
            "geometry": {
              "shape": "box",
              "size": [
                0.3,
                0.04,
                0.3
              ],
              "bevel": 0.005
            },
            "material": "paint",
            "sockets": {
              "top": {
                "position": [
                  0,
                  0.02,
                  0
                ]
              }
            }
          },
          "post": {
            "geometry": {
              "shape": "cylinder",
              "radius": 0.03,
              "height": 0.22
            },
            "material": "steel",
            "sockets": {
              "bottom": {
                "position": [
                  0,
                  -0.11,
                  0
                ]
              }
            },
            "slots": {
              "top": "rubber"
            }
          },
          "pin": {
            "geometry": {
              "shape": "ring",
              "outer_radius": 0.02,
              "inner_radius": 0.01,
              "height": 0.01
            },
            "material": "steel"
          }
        },
        "parts": [
          {
            "name": "foot",
            "definition": "foot"
          },
          {
            "name": "post",
            "definition": "post",
            "attach": {
              "part": "foot",
              "socket": "top",
              "own_socket": "bottom"
            }
          },
          {
            "name": "pin",
            "definition": "pin",
            "position": [
              0.1,
              0.03,
              0
            ],
            "repeat": {
              "mode": "radial",
              "count": 4,
              "center": [
                0,
                0,
                0
              ],
              "axis": [
                0,
                1,
                0
              ]
            }
          }
        ],
        "checks": [
          {
            "kind": "socket_distance",
            "a": [
              "foot",
              "top"
            ],
            "b": [
              "post",
              "bottom"
            ],
            "maximum": 0
          }
        ]
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/composition_catalog.json --ids example_composition --out output/example_composition
```

**Review:** Use quality-report and audit; review actual import, materials, bounds, sockets and silhouette. Technical success is not artistic approval.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)

## Output review

Use quality-report and audit; review actual import, materials, bounds, sockets and silhouette. Technical success is not artistic approval.

See [Modeling 2.2](../../MODEL_COMPOSITION.md).
