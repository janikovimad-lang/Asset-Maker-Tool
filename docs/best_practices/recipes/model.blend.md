# model.blend — Best practices

Optional local Blender export of authored BLEND, preserving compatible material, rig and animation data.

**Role:** Source-driven / processing. **Backends:** blender_executable.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/blender_backend.py)

## Decision and authoring strategy

**Use when:** Convert a local Blender-authored asset with needed objects and clips.

**Limitations:** Avoid if Blender is missing or source uses untrusted executable content; no need to convert an already usable GLB.

**Parameter strategy:** Select required objects including parents/armature; ensure textures are locally resolvable; choose animations only if needed.

**Acceptance checks:** Inspect exported objects, materials, clips, axes and target import; compare against original Blender viewport.

**Alternatives and composition:** model.import for existing GLB; explicit trusted Blender script for custom authoring.

## Actual interface

**Outputs:** GLB

**Limits:** Requires Blender; export supports compatible glTF features, not every Blender shader/constraint.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local BLEND |
| `license` | Required | required |
| `credit` | Optional; `""` | optional |
| `objects` | Optional; `[]` | optional object names incl. needed parents/armature |
| `animations` | Optional; `true` | bool |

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
      "kind": "model.blend",
      "params": {
        "source": "inputs/character.blend",
        "license": "REPLACE_WITH_SOURCE_LICENSE",
        "animations": true
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/model_blend
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
