# character.morph — Best practices

Set defaults of existing authored morph targets without changing binary geometry or animation.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../CHARACTERS.md) · [source](../../../amt/character_assets.py)

## Decision and authoring strategy

**Use when:** Adjust defaults of existing named morph targets.

**Limitations:** Cannot create missing expression/shape or guarantee no collisions.

**Parameter strategy:** Select exact mesh and target names; adjust one weight at a time; check clips that animate weights.

**Acceptance checks:** Inspect default and animated pose in morph-capable renderer; base bounds not final shape.

**Alternatives and composition:** External shape-key authoring for new targets; character.audit to preserve rig.

## Actual interface

**Outputs:** GLB with updated defaults

**Limits:** Does not create new shapes; bounds describe base mesh.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local GLB |
| `license` | Required | required |
| `credit` | Optional; `""` | optional |
| `required_joints` | Optional; `[]` | names |
| `required_clips` | Optional; `[]` | names |
| `mesh` | Required | mesh index |
| `weights` | Required | target names to 0..1 |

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
      "id": "morph_fixture",
      "kind": "character.morph",
      "params": {
        "source": "character_fixture.glb",
        "license": "AMT original synthetic example fixture",
        "mesh": 0,
        "weights": {
          "width": 0.75
        }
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
python -m amt deliver examples/character.json --ids morph_fixture --out output/character_morph
```

**Review:** character-inspect; visual pose review; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
