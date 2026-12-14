# particle.detail — Best practices

Shaded stone, metal, ember, ash, spark and droplet sprite variations.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VFX.md) · [source](../../../amt/vfx_artwork.py)

## Decision and authoring strategy

**Use when:** More structured independent particle sprite variants.

**Limitations:** Not a sprite simulation or real droplet optics.

**Parameter strategy:** Choose kind to fit shape, size to match on-screen footprint and variants to break repetition; retain padding.

**Acceptance checks:** Inspect alpha fringe, small-scale legibility and variations in target emitter.

**Alternatives and composition:** particle.compose for custom layered shape; source sprites when real photos are better.

## Actual interface

**Outputs:** RGBA atlas

**Limits:** Stylized sprite art; no particles simulation.

| Parameter | Presence/default | Contract |
|---|---|---|
| `kind` | Required | stone/metal/ember/ash/spark/droplet |
| `size` | Optional; `128` | 32..512 |
| `variants` | Optional; `12` | 1..32 (direct bound: integer 1–32) |
| `columns` | Optional; `6` | 1..32 |
| `padding` | Optional; `4` | 1..16 |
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
      "id": "ash",
      "kind": "particle.detail",
      "params": {
        "kind": "ash",
        "variants": 12,
        "seed": 8
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/vfx.json --ids ash --out output/particle_detail
```

**Review:** review atlas on contrasting backgrounds; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
