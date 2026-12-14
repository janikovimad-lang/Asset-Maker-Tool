# rig.robot — Best practices

Bind AMT modular robot to its named sockets.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../RIGGING.md) · [source](../../../amt/rigging.py)

## Decision and authoring strategy

**Use when:** Create compatible rigid rig for character.robot output.

**Limitations:** Not a generic auto-rig for similarly named external robots.

**Parameter strategy:** Declare actual robot dependency; preserve its part and socket names; inspect default rest pose before animating.

**Acceptance checks:** Verify expected joints/weights and representative rotations.

**Alternatives and composition:** rig.hierarchy for custom mechanical skeletons.

## Actual interface

**Outputs:** 15-joint skinned GLB

**Limits:** Specific modular AMT robot, not a generic humanoid auto-rig.

| Parameter | Presence/default | Contract |
|---|---|---|
| `asset` | Required | character.robot dependency |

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
      "id": "robot",
      "kind": "character.robot",
      "params": {}
    },
    {
      "id": "rigged",
      "kind": "rig.robot",
      "params": {
        "asset": "robot"
      },
      "depends": [
        "robot"
      ]
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audit.json --ids rigged --out output/rig_robot
```

**Review:** character-inspect and animation-inspect for clips; visual deformation review; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
