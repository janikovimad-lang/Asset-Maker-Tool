# animation.author — Best practices

Append authored local TRS clips.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../RIGGING.md) · [source](../../../amt/animation_tools.py)

## Decision and authoring strategy

**Use when:** Create explicit local TRS key tracks on existing named nodes.

**Limitations:** Avoid treating rotation_deg as absolute world rotation or as runtime state transitions.

**Parameter strategy:** Use unique clip/node names; strictly increasing times, translation delta in parent frame; insert intermediate rotation keys for intended long turns.

**Acceptance checks:** Sample poses and loops, verify axes and actual duration; check deformation.

**Alternatives and composition:** animation.compose for layers, animation.constrain for reach, external authoring for morph/cubic.

## Actual interface

**Outputs:** GLB with appended clips

**Limits:** No state machine or constraints; only authored tracks.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB; mutually exclusive with asset |
| `asset` | Optional; conditional as applicable | declared GLB dependency; mutually exclusive with source |
| `license` | Optional; conditional as applicable | required for local source |
| `credit` | Optional; `""` | optional local attribution |
| `clips` | Required | 1..32 named clip objects with explicit tracks. See nested_contracts. |

### Conditional requirements

- Exactly one of source or asset. Local source requires license; dependency uses depends and inherits provenance (omit license/credit).

## Nested authoring operations

### `clips`

[{name,tracks:[{node,path,times,values,interpolation?}]}]

**Practice:** Use unique names and explicit local node tracks; avoid accidental replacement assumptions. Inspect all retained and appended clips.

### `tracks`

```json
{
  "node": "unique named node",
  "path": "rotation_deg / translation_delta / scale",
  "times": "1..10000 strictly increasing finite seconds, 0..600",
  "values": "one XYZ vector per key; relative Euler degrees, relative parent-space metres, or absolute positive scale",
  "interpolation": "LINEAR default or STEP"
}
```


**Practice:** Use exact named node and local path; relative rotation/translation vs absolute scale; add intermediate keys for long turns and preserve STEP intent where supported.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "hose",
      "kind": "rig.bind",
      "params": {
        "source": "hose.glb",
        "license": "original synthetic AMT fixture",
        "mode": "smooth",
        "blend_radius": 0.22,
        "joints": [
          {
            "name": "base",
            "position": [
              0,
              0,
              0
            ]
          },
          {
            "name": "mid",
            "parent": "base",
            "position": [
              0,
              0.7,
              0
            ]
          },
          {
            "name": "tip",
            "parent": "mid",
            "position": [
              0,
              1.4,
              0
            ]
          }
        ]
      }
    },
    {
      "id": "bend",
      "kind": "animation.author",
      "depends": [
        "hose"
      ],
      "params": {
        "asset": "hose",
        "clips": [
          {
            "name": "bend",
            "tracks": [
              {
                "node": "mid",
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
                    -45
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
    }
  ]
}
```

Setup (only if needed):
```sh
python -m examples.animation_fixture examples/hose.glb
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/animation_smooth.json --ids bend --out output/animation_author
```

**Review:** animation-inspect; compare sampled poses and actual playback; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
