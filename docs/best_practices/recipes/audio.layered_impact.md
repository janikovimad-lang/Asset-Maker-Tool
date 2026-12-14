# audio.layered_impact — Best practices

Layered modal resonances, transient, low body and material-dependent secondary debris.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VALIDATION.md) · [source](../../../amt/sound_design.py)

## Decision and authoring strategy

**Use when:** Material-themed designed contact with more complex timbre than basic impact.

**Limitations:** Avoid if incidental debris changes the intended material sound or recording realism is essential.

**Parameter strategy:** Tune intensity and duration at equal peak; compare variants rather than assuming material name is enough.

**Acceptance checks:** Listen for unwanted gravel-like secondary clicks, attack and natural decay.

**Alternatives and composition:** audio.compose separates modal/noise/bursts explicitly; recordings for specific real contacts.

## Actual interface

**Outputs:** PCM16 WAV variants

**Limits:** Synthetic, not recorded; listen before acceptance.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | metal/wood/concrete/glass/rubber/gravel |
| `duration` | Optional; `0.8` | 0.1..4 s (direct bound: number 0.1–4) |
| `variants` | Optional; `3` | 1..16 (direct bound: integer 1–16) |
| `seed` | Optional; `0` | integer |
| `intensity` | Optional; `0.7` | 0.1..1 (direct bound: number 0.1–1) |
| `peak_db` | Optional; `-4` | -30..-.1 (direct bound: number -30–-0.1) |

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
      "id": "hit_wood",
      "kind": "audio.layered_impact",
      "params": {
        "style": "wood",
        "variants": 2,
        "duration": 0.55,
        "seed": 2
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/quality.json --ids hit_wood --out output/audio_layered_impact
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
