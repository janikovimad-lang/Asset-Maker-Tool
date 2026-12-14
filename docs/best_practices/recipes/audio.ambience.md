# audio.ambience — Best practices

Periodic designed machine and environmental ambience.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VALIDATION.md) · [source](../../../amt/sound_design.py)

## Decision and authoring strategy

**Use when:** Simple synthesized periodic fan/motor/steam/fire ambience.

**Limitations:** Avoid as measured location ambience or when target needs independent spatial stems.

**Parameter strategy:** Choose duration long enough to disguise repetition; keep headroom and compare seed variants.

**Acceptance checks:** Repeat loop several times and check discontinuity, spectrum and repetitive tonal artifacts.

**Alternatives and composition:** audio.environment for stereo design; audio.compose or licensed environmental recordings.

## Actual interface

**Outputs:** PCM16 WAV

**Limits:** Synthetic mono loop, not a field recording.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | fan/motor/steam/fire |
| `duration` | Optional; `4` | 1..15 s (direct bound: number 1–15) |
| `seed` | Optional; `0` | integer |
| `peak_db` | Optional; `-8` | -30..-.1 (direct bound: number -30–-0.1) |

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
      "id": "loop_fan",
      "kind": "audio.ambience",
      "params": {
        "style": "fan",
        "duration": 3,
        "seed": 1
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/quality.json --ids loop_fan --out output/audio_ambience
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
