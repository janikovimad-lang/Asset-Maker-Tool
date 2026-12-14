# vfx.coherent — Best practices

Temporally coherent one-shot smoke, dust, steam, fire, flash and shockwave texture atlas.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VALIDATION.md) · [source](../../../amt/effect_art.py)

## Decision and authoring strategy

**Use when:** Quick coherent stylized one-shot effect.

**Limitations:** Not a physically simulated volume or a guaranteed loop.

**Parameter strategy:** Set kind and fps for intended visual timing; fix seed while adjusting size/frames; leave padding.

**Acceptance checks:** Review first/last alpha and temporal motion on contrasting backgrounds.

**Alternatives and composition:** vfx.compose for independent layers; vfx.volume for offline volumetric silhouette.

## Actual interface

**Outputs:** RGBA flipbook atlas

**Limits:** 2D noise art, not a 3D fluid simulation.

| Parameter | Presence/default | Contract |
|---|---|---|
| `kind` | Required | smoke/dust/steam/fire/flash/shockwave |
| `size` | Optional; `192` | 32..512 (direct bound: integer 32–512) |
| `frames` | Optional; `24` | 4..64 (direct bound: integer 4–64) |
| `columns` | Optional; `6` | 1..32 (direct bound: integer 1–32) |
| `padding` | Optional; `2` | 1..16 (direct bound: integer 1–16) |
| `fps` | Optional; `24` | 1..120 (direct bound: number 1–120) |
| `seed` | Optional; `0` | integer |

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
      "id": "dust",
      "kind": "vfx.coherent",
      "params": {
        "kind": "dust",
        "size": 128,
        "frames": 16,
        "columns": 4,
        "seed": 2
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/quality.json --ids dust --out output/vfx_coherent
```

**Review:** vfx-preview for flipbooks; inspect/render for mesh; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
