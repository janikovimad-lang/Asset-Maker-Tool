# model.accessory_fit — Best practices

Rigid offline alignment of a static accessory using matched 3D landmarks.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../CHARACTERS.md) · [source](../../../amt/character_assets.py)

## Decision and authoring strategy

**Use when:** Rigidly align compatible static accessory by matched landmarks.

**Limitations:** Not clothing fitting, draping, rigging or collision detection.

**Parameter strategy:** Use widely separated noncollinear paired points in correct frames; disallow scale if size must remain fixed; choose residual tolerance from need.

**Acceptance checks:** Review residual, orientation and visual penetration, not just RMS fit.

**Alternatives and composition:** model.compose sockets for authored attachments; external skinning/cloth authoring for deformable fit.

## Actual interface

**Outputs:** Aligned static GLB

**Limits:** Rigid alignment only; no clothing drape, skin or intersection checks.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local static GLB |
| `license` | Required | required |
| `credit` | Optional; `""` | optional |
| `source_points` | Required | 3..32 XYZ m |
| `target_points` | Required | 3..32 XYZ m |
| `allow_scale` | Optional; `true` | bool |
| `max_error_m` | Optional; `0.01` | m (direct bound: number 0–10) |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "visor_fitted",
      "kind": "model.accessory_fit",
      "params": {
        "source": "accessory_fixture.glb",
        "license": "AMT original synthetic example fixture",
        "source_points": [
          [
            0,
            0,
            0
          ],
          [
            0.1,
            0,
            0
          ],
          [
            0,
            0.04,
            0
          ]
        ],
        "target_points": [
          [
            0,
            1.66,
            0.15
          ],
          [
            0.12,
            1.66,
            0.15
          ],
          [
            0,
            1.708,
            0.15
          ]
        ],
        "max_error_m": 0.0001
      }
    }
  ]
}
```

Setup (only if needed):
```sh
python -m examples.character_fixture examples/character_fixture.glb examples/accessory_fixture.glb
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/character.json --ids visor_fitted --out output/model_accessory_fit
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
