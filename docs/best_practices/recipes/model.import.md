# model.import — Best practices

Preserve self-contained GLB and inspect structure; no destructive re-export.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/importers.py)

## Decision and authoring strategy

**Use when:** Preserve an externally authored compatible self-contained GLB with minimal modification.

**Limitations:** Not a converter for arbitrary glTF extensions, external buffers or FBX; not a repair tool.

**Parameter strategy:** Specify required_clips and require_skin only if the target needs them; provide real provenance; preserve original file.

**Acceptance checks:** Verify hashes, expected scene, bounds and named clips, then actually import in the chosen engine.

**Alternatives and composition:** model.blend or external conversion for unsupported sources; character.audit for rig checks.

## Actual interface

**Outputs:** Original GLB and metadata

**Limits:** No re-export, retargeting or comprehensive glTF conformance certification. Triangle budgets count TRIANGLES, TRIANGLE_STRIP and TRIANGLE_FAN; normal-mapped primitives lacking tangents produce a QA review warning.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local GLB |
| `license` | Required | required |
| `credit` | Optional; `""` | optional |
| `required_clips` | Optional; `[]` | list |
| `require_skin` | Optional; `false` | bool |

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
      "kind": "model.import",
      "params": {
        "source": "inputs/model.glb",
        "license": "REPLACE_WITH_SOURCE_LICENSE"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/model_import
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
