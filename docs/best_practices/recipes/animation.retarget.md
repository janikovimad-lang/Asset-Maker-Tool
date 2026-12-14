# animation.retarget — Best practices

Transfer explicit local rotation deltas between rigs.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../RIGGING.md) · [source](../../../amt/animation_tools.py)

## Decision and authoring strategy

**Use when:** Transfer local rotation deltas between explicitly mapped rest frames.

**Limitations:** Not automatic humanoid mapping, root motion transfer or foot locking.

**Parameter strategy:** Map unique joints and verify rest axes; add explicit axis corrections; test a single known pose before whole clip.

**Acceptance checks:** Inspect left/right orientation, contact drift and deformation; don't trust names alone.

**Alternatives and composition:** animation.constrain for supported contact correction; external retargeter for complex rigs.

## Actual interface

**Outputs:** GLB with transferred clip

**Limits:** Rotation-only, no root motion, automatic humanoid mapping or foot locking.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB; mutually exclusive with asset |
| `asset` | Optional; conditional as applicable | declared GLB dependency; mutually exclusive with source |
| `license` | Optional; conditional as applicable | required for local source |
| `credit` | Optional; `""` | optional local attribution |
| `motion_source` | Optional; conditional as applicable | local GLB |
| `motion_asset` | Optional; conditional as applicable | declared motion dependency (instead of motion_source) |
| `motion_license` | Optional; conditional as applicable | license |
| `clip` | Required | source clip |
| `name` | Required | new clip |
| `mapping` | Required | source -> target node names |
| `axis_corrections` | Optional; `{}` | source local to target local Euler XYZ degrees |

### Conditional requirements

- Exactly one of source or asset. Local source requires license; dependency uses depends and inherits provenance (omit license/credit).
- Exactly one of motion_source or motion_asset; local motion requires motion_license, dependency requires depends and no motion_license.

## Nested authoring operations

### `mapping`

Unique source node names to unique target node names.

**Practice:** Map unique exact source names to intended target nodes; for rigid skin include all required mesh nodes. Validate left/right and rest orientation; no name-based anatomical inference.

### `axis_corrections`

Optional source node name -> Euler XYZ degrees describing axis correction.

**Practice:** Determine local rest axes with one known pose before transferring all motion. Don't use arbitrary Euler corrections to hide mismatched anatomy.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "robot",
      "kind": "character.robot",
      "params": {
        "height": 1.8
      }
    },
    {
      "id": "rigged",
      "kind": "rig.robot",
      "depends": [
        "robot"
      ],
      "params": {
        "asset": "robot"
      }
    },
    {
      "id": "animated",
      "kind": "animation.author",
      "depends": [
        "rigged"
      ],
      "params": {
        "asset": "rigged",
        "clips": [
          {
            "name": "wave",
            "tracks": [
              {
                "node": "rig_right_shoulder",
                "path": "rotation_deg",
                "times": [
                  0,
                  0.5,
                  1.5,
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
                    0,
                    135
                  ],
                  [
                    0,
                    0,
                    135
                  ],
                  [
                    0,
                    0,
                    0
                  ]
                ]
              },
              {
                "node": "rig_right_elbow",
                "path": "rotation_deg",
                "times": [
                  0,
                  0.5,
                  0.75,
                  1,
                  1.25,
                  1.5,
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
                    0,
                    25
                  ],
                  [
                    0,
                    0,
                    65
                  ],
                  [
                    0,
                    0,
                    25
                  ],
                  [
                    0,
                    0,
                    65
                  ],
                  [
                    0,
                    0,
                    25
                  ],
                  [
                    0,
                    0,
                    0
                  ]
                ]
              },
              {
                "node": "rig_head",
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
                    15,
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
            "name": "idle",
            "tracks": [
              {
                "node": "rig_torso",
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
                    0,
                    2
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
      }
    },
    {
      "id": "retargeted",
      "kind": "animation.retarget",
      "depends": [
        "rigged",
        "animated"
      ],
      "params": {
        "asset": "rigged",
        "motion_asset": "animated",
        "clip": "wave",
        "name": "left_wave",
        "mapping": {
          "rig_right_shoulder": "rig_left_shoulder",
          "rig_right_elbow": "rig_left_elbow"
        },
        "axis_corrections": {
          "rig_right_shoulder": [
            0,
            180,
            0
          ],
          "rig_right_elbow": [
            0,
            180,
            0
          ]
        }
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/animation.json --ids retargeted --out output/animation_retarget
```

**Review:** animation-inspect; compare sampled poses and actual playback; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
