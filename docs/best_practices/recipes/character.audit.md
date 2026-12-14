# character.audit — Best practices

Preserve licensed skinned GLB and validate joint indices, weight sums, bind matrices, morph targets and required clips.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../CHARACTERS.md) · [source](../../../amt/character_assets.py)

## Decision and authoring strategy

**Use when:** Preserve an existing licensed rig with required joints/clips.

**Limitations:** Not repair, character creation or anatomy certification.

**Parameter strategy:** Declare exact required joint and clip names, retain source unchanged and inspect expected animation set.

**Acceptance checks:** Inspect normalized weights, pose behavior, morphs and target-engine importer.

**Alternatives and composition:** character.morph for existing morph defaults; external rigging for repair.

## Actual interface

**Outputs:** Original GLB and diagnostic metadata

**Limits:** No generation of realistic anatomy, no repair or artistic certification.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local GLB |
| `license` | Required | required |
| `credit` | Optional; `""` | optional |
| `required_joints` | Optional; `[]` | names |
| `required_clips` | Optional; `[]` | names |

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
      "id": "character_fixture",
      "kind": "character.audit",
      "params": {
        "source": "character_fixture.glb",
        "license": "AMT original synthetic example fixture",
        "required_joints": [
          "root_joint",
          "upper_joint"
        ],
        "required_clips": [
          "test_motion"
        ]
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
python -m amt deliver examples/character.json --ids character_fixture --out output/character_audit
```

**Review:** character-inspect; visual pose review; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
