# vfx.electric — Best practices

Coherent branching arc flipbook with core/glow and optional cyclic motion.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VFX.md) · [source](../../../amt/vfx_artwork.py)

## Decision and authoring strategy

**Use when:** Coherent stylized electric arc flipbook.

**Limitations:** Not physical electricity, collision-aware beam or arbitrary path routing.

**Parameter strategy:** Set branches, color, frames and fps to desired scale/time; use loop only after checking seam.

**Acceptance checks:** Inspect line thickness at final size and first-last temporal continuity; avoid excessive bloom.

**Alternatives and composition:** vfx.mesh for spatial ribbon; vfx.compose for multi-layer flashes.

## Actual interface

**Outputs:** RGBA flipbook atlas

**Limits:** Stylized electricity, not physical plasma simulation.

| Parameter | Presence/default | Contract |
|---|---|---|
| `size` | Optional; `192` | 32..512 |
| `frames` | Optional; `24` | 4..64 (direct bound: integer 4–64) |
| `columns` | Optional; `6` | 1..32 |
| `padding` | Optional; `4` | 1..16 |
| `seed` | Optional; `0` | integer |
| `fps` | Optional; `24` | 1..120 (direct bound: number 1–120) |
| `branches` | Optional; `5` | 0..12 (direct bound: integer 0–12) |
| `color` | Optional; `[0.2,0.5,1]` | RGB 0..1 (direct bound: vec 0–1) |
| `loop` | Optional; `true` | boolean |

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
      "id": "electric",
      "kind": "vfx.electric",
      "params": {
        "size": 128,
        "frames": 8
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audit.json --ids electric --out output/vfx_electric
```

**Review:** vfx-preview for flipbooks; inspect/render for mesh; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
