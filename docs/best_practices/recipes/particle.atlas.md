# particle.atlas — Best practices

Independent particle sprite variants; no emitter or simulation.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VALIDATION.md) · [source](../../../amt/effect_art.py)

## Decision and authoring strategy

**Use when:** Generate several distinct particle sprites quickly.

**Limitations:** Do not play variant tiles as animation or rely on AMT for emitter physics.

**Parameter strategy:** Tune variants for actual repetition, columns/padding for atlas filtering and size for on-screen scale.

**Acceptance checks:** Inspect every sprite on dark/light and in motion at target size.

**Alternatives and composition:** particle.detail or particle.compose for richer authored variations.

## Actual interface

**Outputs:** RGBA atlas

**Limits:** Independent sprites, not animation or emitters.

| Parameter | Presence/default | Contract |
|---|---|---|
| `kind` | Required | spark/ember/debris/dust/smoke |
| `size` | Optional; `128` | 32..256 (direct bound: integer 32–256) |
| `variants` | Optional; `8` | 1..32 (direct bound: integer 1–32) |
| `columns` | Optional; `4` | 1..32 (direct bound: integer 1–32) |
| `padding` | Optional; `2` | 1..16 (direct bound: integer 1–16) |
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
      "id": "particle_dust",
      "kind": "particle.atlas",
      "params": {
        "kind": "dust",
        "size": 96,
        "variants": 8,
        "seed": 4
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/quality.json --ids particle_dust --out output/particle_atlas
```

**Review:** review atlas on contrasting backgrounds; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
