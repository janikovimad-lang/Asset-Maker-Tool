# character.prepare — Best practices

Preserve existing skinned GLB with requested clips.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/importers.py)

## Decision and authoring strategy

**Use when:** Compatibility path for a licensed already-skinned GLB.

**Limitations:** Does not add a skeleton or fix weights/anatomy.

**Parameter strategy:** Supply required clip names exactly; inspect source rest pose and material compatibility before preparation.

**Acceptance checks:** Inspect weights, clips and representative deformations; check target rig import.

**Alternatives and composition:** character.audit for required joint names; rig.hierarchy only for a suitable unskinned source.

## Actual interface

**Outputs:** Original skinned GLB

**Limits:** Does not create a skin or repair weights.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local skinned GLB |
| `license` | Required | required |
| `credit` | Optional; `""` | optional |
| `required_clips` | Optional; `[]` | list |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Reproducible starting point

Write manifest beside your actual inputs. Replace placeholder input paths and license with your actual licensed source. Run preflight, then build/deliver.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example",
      "kind": "character.prepare",
      "params": {
        "source": "inputs/character.glb",
        "license": "REPLACE_WITH_SOURCE_LICENSE",
        "required_clips": [
          "idle"
        ]
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/character_prepare
```

**Review:** character-inspect; visual pose review; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
