# audio.impact — Best practices

Designed impact/UI sound variations, not real recordings.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/audio.py)

## Decision and authoring strategy

**Use when:** Cheap stylized short contact or UI sound with compatible preset.

**Limitations:** Avoid for material-specific realism or when an existing recording already sounds right.

**Parameter strategy:** Tune duration to event, seed/variants to avoid repetition and peak_db to leave headroom; do not make contact artificially long to sound large.

**Acceptance checks:** Listen at matched level; check transient and tail, especially repeated playback.

**Alternatives and composition:** audio.layered_impact or audio.compose for separate modal and contact layers; licensed recordings.

## Actual interface

**Outputs:** WAV takes

**Limits:** Synthetic sound, not measured acoustics.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | metal/wood/stone/ui |
| `duration` | Optional; `0.5` | seconds (direct bound: number 0.05–3) |
| `seed` | Optional; `0` | integer |
| `variants` | Optional; `3` | 1..16 (direct bound: integer 1–16) |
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
      "id": "wood_hit",
      "kind": "audio.impact",
      "params": {
        "style": "wood",
        "variants": 2,
        "seed": 5
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/workshop.json --ids wood_hit --out output/audio_impact
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
