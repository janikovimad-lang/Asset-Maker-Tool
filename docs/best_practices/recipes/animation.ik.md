# animation.ik — Best practices

Bake analytic two-bone IK to local rotation keyframes.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../RIGGING.md) · [source](../../../amt/animation_ik.py)

## Decision and authoring strategy

**Use when:** Bake a reachable direct two-bone chain with fixed pole on simple rest bases.

**Limitations:** Avoid for rotated/animated parent bases, multi-chain constraints or obstacle avoidance.

**Parameter strategy:** Specify matching world targets/times, noncollinear pole and chain names; avoid singular stretch.

**Acceptance checks:** Sample between keys and inspect elbow direction; key accuracy not continuous contact.

**Alternatives and composition:** animation.constrain for moving base; external solver for complex IK.

## Actual interface

**Outputs:** GLB with baked rotations

**Limits:** Offline two-bone IK, exact at keys only; no runtime IK.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB; mutually exclusive with asset |
| `asset` | Optional; conditional as applicable | declared GLB dependency; mutually exclusive with source |
| `license` | Optional; conditional as applicable | required for local source |
| `credit` | Optional; `""` | optional local attribution |
| `name` | Required | new clip |
| `chain` | Required | three direct joint names |
| `times` | Required | seconds |
| `targets` | Required | World XYZ target metres, one per time key; reachable and nonsingular. |
| `pole` | Required | world XYZ metres |

### Conditional requirements

- Exactly one of source or asset. Local source requires license; dependency uses depends and inherits provenance (omit license/credit).

## Nested authoring operations

### `chain`

Exactly 3 direct parent-child joint names; translation-only rest bases.

**Practice:** Choose exact direct parent-child-child chain and reachable, nonsingular targets; verify rest/animated basis restrictions and sampled elbow orientation.

### `times_targets`

Matching key times and world-space metre XYZ targets. Fixed world XYZ pole must not be collinear.

**Practice:** Give paired strictly increasing keys and reachable world-space targets; sample between keys rather than assuming exact constraint through interpolation.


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
      "id": "reach",
      "kind": "animation.ik",
      "depends": [
        "rigged"
      ],
      "params": {
        "asset": "rigged",
        "name": "reach",
        "chain": [
          "rig_right_shoulder",
          "rig_right_elbow",
          "rig_right_wrist"
        ],
        "times": [
          0,
          0.6,
          1.2,
          1.8,
          2.4
        ],
        "targets": [
          [
            0.46,
            0.95,
            0.12
          ],
          [
            0.65,
            1.12,
            0.25
          ],
          [
            0.69,
            1.35,
            0.2
          ],
          [
            0.65,
            1.12,
            0.25
          ],
          [
            0.46,
            0.95,
            0.12
          ]
        ],
        "pole": [
          0.9,
          0.9,
          -0.4
        ]
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/animation.json --ids reach --out output/animation_ik
```

**Review:** animation-inspect; compare sampled poses and actual playback; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
