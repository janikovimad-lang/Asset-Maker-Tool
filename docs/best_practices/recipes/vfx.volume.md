# vfx.volume — Best practices

Offline 3D gas simulation and volume-rendered smoke, plume, steam, dust, fire or explosion; PNG atlas.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VFX.md) · [source](../../../amt/vfx_volume.py)

## Decision and authoring strategy

**Use when:** Offline stylized gas volume frames with optional multiple views.

**Limitations:** Not fluid-liquid simulation, true HDR or calibrated fire/CFD.

**Parameter strategy:** Prototype low grid and size; tune substeps, turbulence, extinction and duration separately from playback fps; choose needed views only.

**Acceptance checks:** Check borders, temporal changes, emission alignment and view consistency; test alpha blend.

**Alternatives and composition:** vfx.compose for ordered planar+gas layers; external fluid sim for production pyro.

## Actual interface

**Outputs:** RGBA flipbook atlas, optional LDR emission and alternate views

**Limits:** Artistic offline gas solver; not calibrated CFD/combustion, one-shot, no HDR or runtime.

| Parameter | Presence/default | Contract |
|---|---|---|
| `kind` | Required | smoke/plume/steam/dust/fire/explosion |
| `grid` | Optional; `48` | 24..96 (direct bound: integer 24–96) |
| `size` | Optional; `192` | 32..512 (direct bound: integer 32–512) |
| `frames` | Optional; `24` | 4..64 (direct bound: integer 4–64) |
| `columns` | Optional; `6` | 1..32 (direct bound: integer 1–32) |
| `padding` | Optional; `4` | 1..16 (direct bound: integer 1–16) |
| `fps` | Optional; `24` | 1..120 (direct bound: number 1–120) |
| `seed` | Optional; `0` | integer |
| `duration` | Optional; `2` | .3..5 art units (direct bound: number 0.3–5) |
| `substeps` | Optional; `3` | 1..12 (direct bound: integer 1–12) |
| `turbulence` | Optional; `1` | 0..3 (direct bound: number 0–3) |
| `extinction` | Optional; `7` | .5..20 (direct bound: number 0.5–20) |
| `views` | Optional; `["front"]` | front/side/back list |
| `emission_gain` | Optional; `1` | 0..4 (direct bound: number 0–4) |
| `emission` | Optional; conditional as applicable | boolean |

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
      "id": "smoke",
      "kind": "vfx.volume",
      "params": {
        "kind": "smoke",
        "grid": 32,
        "size": 96,
        "frames": 8,
        "columns": 4,
        "substeps": 3,
        "duration": 1.4
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audit.json --ids smoke --out output/vfx_volume
```

**Review:** vfx-preview for flipbooks; inspect/render for mesh; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
