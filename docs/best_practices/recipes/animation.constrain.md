# animation.constrain — Best practices

Bake two-bone IK over an existing animated base clip.

**Role:** Animated-parent two-bone IK. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../ANIMATION.md) · [source](../../../amt/motion_authoring.py)

## Decision and authoring strategy

**Use when:** Bake a reach/contact on a moving supported two-bone chain.

**Limitations:** Not multi-limb IK, joint limits, obstacle avoidance or physical contact.

**Parameter strategy:** Choose reachable targets in world metres and stable pole; use fps and review_samples independently; set contact tolerance from use case.

**Acceptance checks:** Check maximum between-key sampled error, pole flips, deformation and optimized output; strict rejects declared failures.

**Alternatives and composition:** animation.ik for simple rest chain; external IK for complex interaction.

## Actual interface

**Outputs:** Self-contained GLB with skin or new baked clip; JSON rig/motion report and asset metadata.

**Limits:** One direct two-bone chain; no angle limits, obstacle avoidance, contact physics or guaranteed between-key accuracy. LINEAR TRS only.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB |
| `asset` | Optional; conditional as applicable | model dependency |
| `license` | Optional; conditional as applicable | required for external source |
| `credit` | Optional; conditional as applicable | optional attribution |
| `name` | Required | new clip name |
| `fps` | Optional; `30` | bake sample rate, 1..120 |
| `checks` | Optional; `[]` | sampled motion limits |
| `review_nodes` | Optional; `[]` | trajectory node names |
| `review_samples` | Optional; `61` | 2..121 uniform samples plus authored keys for trajectories |
| `strict` | Optional; `false` | reject failed motion checks |
| `clip` | Required | base clip selector |
| `chain` | Required | three direct joint names |
| `times` | Required | world target times spanning base clip |
| `targets` | Required | world XYZ metres |
| `pole` | Required | fixed world XYZ pole |

### Conditional requirements

- Choose source or declared model asset; external source requires license.

## Nested authoring operations

### `checks`

Up to 32 explicit sampled limits: contact(node, target XYZ m, start/end s optional, maximum m); speed(node, start/end optional, maximum m/s); acceleration(node, start/end optional, maximum m/s², at least 3 uniform samples); loop(node, start/end optional, maximum m); collapsed_triangles(maximum count); area_ratio(maximum ratio). Deformation limits require triangle lists without morph targets. Optional plane_penetration (mesh node, plane:{normal,offset_m}, maximum m) and vertex_contact (mesh node, target XYZ m, maximum m), with optional start/end. Both sample deformed vertices; neither is continuous collision.

**Practice:** Choose measurable tolerances from the actual asset requirements, not arbitrary zero; inspect failure details. Spatial checks use bounds or sockets, motion checks sampled poses, neither guarantees physical collisions.

### `review_nodes`

Up to 32 unique node names; trajectory sample budget 500000 node poses, 10000 time samples.

**Practice:** Select endpoints, contacts and representative moving joints rather than every node indiscriminately; unique names. Use deformation checks separately.

### `review_samples`

2..121 uniform samples; trajectory grid additionally includes original keys and check boundaries; deformation checks use uniform grid.

**Practice:** Use denser samples near fast changes and review source keys/boundaries; finite samples are not a continuous bound. Check deformation sample grid separately.

### `strict`

Boolean; false reports REVIEW if any explicit threshold fails; true rejects build.

**Practice:** Use to reject explicitly mandatory limits after preview iteration; don't confuse strict technical success with artistic approval. Read failures and fix cause, not just threshold.

### `chain`

Three distinct direct parent-child-child TRS node names with rigid, right-handed world bases throughout clip; animated ancestors may rotate/translate, not scale.

**Practice:** Choose exact direct parent-child-child chain and reachable, nonsingular targets; verify rest/animated basis restrictions and sampled elbow orientation.

### `times/targets`

2..10000 strictly increasing times spanning source clip, paired world XYZ target positions in metres, linearly interpolated. Targets must remain nonsingular and reachable at all bake samples.

**Practice:** Give matching increasing world-space targets over source clip; include meaningful key poses and check intermediate reachability.

### `pole`

Fixed world XYZ point, noncollinear with reach direction.

**Practice:** Choose fixed world point away from collinearity with target direction; sample through entire reach to avoid flips. No obstacle or joint-angle guarantee.

### `fps`

1..120; max 10000 baked times, 500000 node/channel samples.

**Practice:** Choose sufficient temporal resolution to capture fast motions, then measure; increasing samples does not guarantee continuous collision/contact accuracy.


## Choosing specific operations

**`contact`:** Measure node-origin error against target XYZ, not surface contact. Set tolerances from visual/use requirement; inspect intermediate poses.

**`speed`:** Set sampled speed ceiling for appropriate node and time range; not continuous motion bound.

**`acceleration`:** Use at least three uniform samples and meaningful time range; sensitive to sampling. Inspect discontinuities visually.

**`loop`:** Measure start/end node-origin position, not orientation or full pose equality; inspect full pose and motion continuity.

**`collapsed_triangles`:** Use triangle-list geometry without morphs; choose maximum count from deformation requirement; sampled checks not intersection test.

**`area_ratio`:** Inspect excessive sampled triangle stretch against base pose; doesn't detect every fold, intersection or aesthetic defect.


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
    },
    {
      "id": "clips",
      "kind": "animation.author",
      "params": {
        "asset": "rigged",
        "clips": [
          {
            "name": "travel",
            "tracks": [
              {
                "node": "root",
                "path": "translation_delta",
                "times": [
                  0,
                  1,
                  2
                ],
                "values": [
                  [
                    0,
                    0,
                    0
                  ],
                  [
                    0.12,
                    0,
                    0
                  ],
                  [
                    0,
                    0,
                    0
                  ]
                ]
              },
              {
                "node": "root",
                "path": "rotation_deg",
                "times": [
                  0,
                  1,
                  2
                ],
                "values": [
                  [
                    0,
                    0,
                    0
                  ],
                  [
                    0,
                    22,
                    0
                  ],
                  [
                    0,
                    0,
                    0
                  ]
                ]
              }
            ]
          },
          {
            "name": "gesture",
            "tracks": [
              {
                "node": "shoulder",
                "path": "rotation_deg",
                "times": [
                  0,
                  1,
                  2
                ],
                "values": [
                  [
                    0,
                    0,
                    0
                  ],
                  [
                    15,
                    0,
                    -20
                  ],
                  [
                    0,
                    0,
                    0
                  ]
                ]
              },
              {
                "node": "sensor",
                "path": "rotation_deg",
                "times": [
                  0,
                  1,
                  2
                ],
                "values": [
                  [
                    0,
                    0,
                    0
                  ],
                  [
                    0,
                    25,
                    0
                  ],
                  [
                    0,
                    0,
                    0
                  ]
                ]
              }
            ]
          }
        ]
      },
      "depends": [
        "rigged"
      ]
    },
    {
      "id": "layered",
      "kind": "animation.compose",
      "params": {
        "asset": "clips",
        "name": "combined",
        "duration": 2,
        "fps": 24,
        "layers": [
          {
            "clip": "travel"
          },
          {
            "clip": "gesture",
            "mode": "additive",
            "weight": 0.75,
            "envelope": [
              [
                0,
                0
              ],
              [
                0.25,
                1
              ],
              [
                0.75,
                1
              ],
              [
                1,
                0
              ]
            ]
          }
        ],
        "review_nodes": [
          "root",
          "shoulder",
          "sensor"
        ],
        "checks": [
          {
            "kind": "loop",
            "node": "sensor",
            "maximum": 0.0001
          }
        ],
        "strict": true
      },
      "depends": [
        "clips"
      ]
    },
    {
      "id": "locked",
      "kind": "animation.constrain",
      "params": {
        "asset": "layered",
        "clip": "combined",
        "name": "locked_probe",
        "chain": [
          "shoulder",
          "elbow",
          "sensor"
        ],
        "times": [
          0,
          2
        ],
        "targets": [
          [
            0.55,
            0.65,
            0.1
          ],
          [
            0.55,
            0.65,
            0.1
          ]
        ],
        "pole": [
          0,
          0.7,
          1
        ],
        "fps": 48,
        "checks": [
          {
            "kind": "contact",
            "node": "sensor",
            "target": [
              0.55,
              0.65,
              0.1
            ],
            "maximum": 0.002
          },
          {
            "kind": "loop",
            "node": "sensor",
            "maximum": 0.0001
          },
          {
            "kind": "collapsed_triangles",
            "maximum": 0
          },
          {
            "kind": "area_ratio",
            "maximum": 1.001
          }
        ],
        "review_nodes": [
          "root",
          "elbow",
          "sensor"
        ],
        "strict": true
      },
      "depends": [
        "layered"
      ]
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/motion.json --ids locked --out output/locked --quality-report
```

**Review:** Inspect actual sampled poses, deformation, trajectory and contact error. Verify target importer; sampled technical checks do not certify natural motion or physical contacts.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
