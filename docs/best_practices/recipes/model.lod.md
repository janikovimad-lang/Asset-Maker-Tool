# model.lod — Best practices

Decimate a local static GLB into separate LOD files without re-centering.

**Role:** Source-driven / processing. **Backends:** blender_executable.

**Technical reference:** [feature documentation](../../MESH_TOOLS.md) · [source](../../../amt/modeling_backend.py)

## Decision and authoring strategy

**Use when:** Decimate a supported static GLB while keeping original LOD0.

**Limitations:** Avoid for skinned/morph/animated GLB or when material seams are critical without inspection.

**Parameter strategy:** Select decreasing ratios from target screen-size need, not maximum possible reduction; keep same pivot.

**Acceptance checks:** Compare triangle count, bytes, three-view silhouette and UV/normal damage for each LOD.

**Alternatives and composition:** model.organic native LOD or manual authored LOD; model.optimize for size without decimation.

## Actual interface

**Outputs:** Separate GLB LODs

**Limits:** No animated rig preservation guarantee; no measured global surface-error guarantee.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local static GLB |
| `license` | Required | required |
| `ratios` | Optional; `[0.5,0.25]` | decreasing 0.02..0.95 list |
| `credit` | Optional; `""` | optional |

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
      "id": "rock_decimated",
      "kind": "model.lod",
      "params": {
        "source": "modeling-out/assets/rock/model.glb",
        "license": "AMT procedural example",
        "ratios": [
          0.5,
          0.25
        ]
      }
    }
  ]
}
```

Setup (only if needed):
```sh
python -m amt build examples/modeling.json --out examples/modeling-out
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/modeling_blender.json --ids rock_decimated --out output/model_lod
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
