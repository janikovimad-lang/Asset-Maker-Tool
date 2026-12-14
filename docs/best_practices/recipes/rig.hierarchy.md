# rig.hierarchy — Best practices

Bind static hierarchical GLB with explicitly oriented joints, rigid, smooth or hybrid parts and joint-bound authored markers.

**Role:** Hierarchical static binding. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../ANIMATION.md) · [source](../../../amt/hierarchical_rig.py)

## Decision and authoring strategy

**Use when:** Bind an authored static hierarchy with absolute world-oriented rest joints.

**Limitations:** Avoid existing skin, morphs, animations and expecting original nonmesh sockets to survive.

**Parameter strategy:** Use parent-first joints and exact source node mapping; choose rigid for hard surfaces, proximity smooth only after test bends; keep rest transforms explicit.

**Acceptance checks:** Compare pre/post rest geometry/materials, verify joint orientations/weights and sampled deformations.

**Alternatives and composition:** rig.bind for simple flat models; external anatomical rigging for realistic characters.

## Actual interface

**Outputs:** Self-contained GLB with skin or new baked clip; JSON rig/motion report and asset metadata.

**Limits:** Source world transforms baked into vertices. Original node hierarchy and nonmesh sockets are discarded. Explicit markers can be authored with joint-relative output. Smooth weights are based on segment proximity and must be checked under motion.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB |
| `asset` | Optional; conditional as applicable | model dependency |
| `license` | Optional; conditional as applicable | required for external input |
| `credit` | Optional; conditional as applicable | optional attribution |
| `joints` | Required | parent-first world positions and optional world Euler rotations |
| `mode` | Required | rigid, smooth or hybrid |
| `mapping` | Optional; conditional as applicable | Mesh node to joint for rigid parts; partial coverage in hybrid |
| `blend_radius` | Optional; `0.1` | smooth proximity radius in metres |
| `markers` | Optional | Joint-bound named rest-space frames |
| `smooth_overrides` | Optional | Per-mesh influence joints and radius |

### Conditional requirements

- Choose source or declared model asset; external source requires license.

## Nested authoring operations

### `joints`

1..128 parent-first joints; name, parent (omit at root), position world XYZ metres, optional rotation_deg world XYZ Euler degrees. Joint frame orientation is absolute, converted to parent-local TRS.

**Practice:** Use parent-first exact names and world rest positions; for hierarchy use absolute orientation. Check rest-pose invariance and influence assignments before animating.

### `mapping`

Rigid mode maps every source mesh to a joint. Smooth has no mapping. Hybrid maps a nonempty proper subset rigidly and binds the remaining meshes smoothly.

**Practice:** Map unique exact source names to intended target nodes; for rigid skin include all required mesh nodes. Validate left/right and rest orientation; no name-based anatomical inference.

### `source restrictions`

Single static GLB scene, no existing skins, animations, morphs, compressed geometry, required extensions, singular or orientation-reversing mesh transforms. Up to 500000 scene vertices. Nonmesh markers/cameras and original hierarchy removed; mesh geometry/materials/UV retained.

**Practice:** Check source hierarchy, skin/morph/animation state and TRS constraints before building. Use external authoring rather than coercing incompatible source.


### `markers`

Map marker name to {joint,position:[XYZ in world rest metres],rotation_deg?:[XYZ Euler degrees]}. Exported as an ordinary child node of that joint.

**Practice:** Use a stable rest-space marker for rigid mounts, contact or sockets. Verify its measured trajectory after GLB export.

### `smooth_overrides`

Map smooth node name to {joints?:[permitted joint names],radius_m?:positive meters}. Existing normalized weights use at most four influences.

**Practice:** Limit each smooth mesh to relevant chains to reduce cross-influence. Tune proximity radius at multiple poses and inspect the deformation.

## Choosing specific operations

**`rigid`:** Use for hard articulated parts, complete exact mapping; check rest geometry and rigid motion.

**`smooth`:** Use for initial proximity-based weights on flexible mesh; inspect bend deformation and transitions; external anatomical weights for realistic bodies.


## Reproducible starting point

Use bundled manifest.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "assembly",
      "kind": "model.compose",
      "params": {
        "definitions": {
          "foot": {
            "geometry": {
              "shape": "box",
              "size": [
                0.68,
                0.16,
                0.55
              ],
              "bevel": 0.012
            },
            "material": {
              "color": [
                0.13,
                0.19,
                0.24,
                1
              ],
              "metallic": 0.4,
              "roughness": 0.4
            }
          },
          "upper": {
            "geometry": {
              "shape": "box",
              "size": [
                0.12,
                0.6,
                0.14
              ],
              "bevel": 0.012
            },
            "material": {
              "color": [
                0.62,
                0.35,
                0.08,
                1
              ],
              "metallic": 0.4,
              "roughness": 0.4
            }
          },
          "lower": {
            "geometry": {
              "shape": "box",
              "size": [
                0.1,
                0.5,
                0.12
              ],
              "bevel": 0.012
            },
            "material": {
              "color": [
                0.2,
                0.46,
                0.54,
                1
              ],
              "metallic": 0.4,
              "roughness": 0.4
            }
          },
          "probe": {
            "geometry": {
              "shape": "box",
              "size": [
                0.17,
                0.12,
                0.17
              ],
              "bevel": 0.012
            },
            "material": {
              "color": [
                0.72,
                0.75,
                0.8,
                1
              ],
              "metallic": 0.4,
              "roughness": 0.4
            }
          },
          "pivot": {
            "geometry": {
              "shape": "sphere",
              "radius": 0.1
            },
            "material": {
              "color": [
                0.26,
                0.28,
                0.32,
                1
              ],
              "metallic": 0.8,
              "roughness": 0.3
            }
          }
        },
        "parts": [
          {
            "name": "base",
            "definition": "foot",
            "position": [
              0,
              0.08,
              0
            ]
          },
          {
            "name": "tower",
            "parent": "base",
            "position": [
              0,
              0.17,
              0
            ]
          },
          {
            "name": "upper_link",
            "definition": "upper",
            "parent": "tower",
            "position": [
              0,
              0.3,
              0
            ]
          },
          {
            "name": "mid_hub",
            "definition": "pivot",
            "parent": "upper_link",
            "position": [
              0,
              0.3,
              0
            ]
          },
          {
            "name": "lower_link",
            "definition": "lower",
            "parent": "mid_hub",
            "position": [
              0,
              0.25,
              0
            ]
          },
          {
            "name": "tip",
            "definition": "probe",
            "parent": "lower_link",
            "position": [
              0,
              0.25,
              0
            ]
          },
          {
            "name": "base_hub",
            "definition": "pivot",
            "parent": "tower"
          }
        ],
        "origin": "authored"
      },
      "depends": []
    },
    {
      "id": "rigged",
      "kind": "rig.hierarchy",
      "params": {
        "asset": "assembly",
        "joints": [
          {
            "name": "root",
            "position": [
              0,
              0.08,
              0
            ],
            "rotation_deg": [
              0,
              10,
              0
            ]
          },
          {
            "name": "shoulder",
            "parent": "root",
            "position": [
              0,
              0.25,
              0
            ],
            "rotation_deg": [
              0,
              0,
              20
            ]
          },
          {
            "name": "elbow",
            "parent": "shoulder",
            "position": [
              0,
              0.85,
              0
            ],
            "rotation_deg": [
              0,
              0,
              -15
            ]
          },
          {
            "name": "sensor",
            "parent": "elbow",
            "position": [
              0,
              1.35,
              0
            ],
            "rotation_deg": [
              0,
              20,
              0
            ]
          }
        ],
        "mode": "rigid",
        "mapping": {
          "base": "root",
          "upper_link": "shoulder",
          "base_hub": "shoulder",
          "mid_hub": "elbow",
          "lower_link": "elbow",
          "tip": "sensor"
        }
      },
      "depends": [
        "assembly"
      ]
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/motion.json --ids rigged --out output/rigged --quality-report
```

**Review:** Inspect actual sampled poses, deformation, trajectory and contact error. Verify target importer; sampled technical checks do not certify natural motion or physical contacts.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
