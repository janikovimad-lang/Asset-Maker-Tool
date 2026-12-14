# animation.bake — Best practices

Trim and resample LINEAR/STEP TRS clip.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../RIGGING.md) · [source](../../../amt/animation_tools.py)

## Decision and authoring strategy

**Use when:** Trim/resample supported existing LINEAR/STEP TRS clip.

**Limitations:** Not a generic baking engine for constraints, cubic curves or morph targets.

**Parameter strategy:** Choose interval within clip, fps based on fast movement; preserve STEP discontinuities; use unique output name.

**Acceptance checks:** Compare original and baked poses near keys and discontinuities; check end time.

**Alternatives and composition:** External authoring backend for unsupported channels; animation.reduce after baking if needed.

## Actual interface

**Outputs:** GLB with baked clip

**Limits:** LINEAR/STEP TRS only; no cubic spline or morph tracks.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB; mutually exclusive with asset |
| `asset` | Optional; conditional as applicable | declared GLB dependency; mutually exclusive with source |
| `license` | Optional; conditional as applicable | required for local source |
| `credit` | Optional; `""` | optional local attribution |
| `clip` | Required | source name |
| `name` | Required | new clip |
| `start` | Required | Required source start in seconds, within clip interval. |
| `end` | Required | Required source end in seconds, greater than start and within clip interval. |
| `fps` | Optional; `30` | target sample rate (direct bound: integer 1–120) |

### Conditional requirements

- Exactly one of source or asset. Local source requires license; dependency uses depends and inherits provenance (omit license/credit).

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
      "id": "baked",
      "kind": "animation.bake",
      "depends": [
        "animated"
      ],
      "params": {
        "asset": "animated",
        "clip": "wave",
        "name": "wave_30fps",
        "start": 0,
        "end": 2,
        "fps": 30
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/animation.json --ids baked --out output/animation_bake
```

**Review:** animation-inspect; compare sampled poses and actual playback; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
