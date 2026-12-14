# audio.environment — Best practices

Periodic synthetic environmental sound beds, optional stereo.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../AUDIO.md) · [source](../../../amt/audio_authoring.py)

## Decision and authoring strategy

**Use when:** Designed stereo or mono-like ambient bed with controlled width.

**Limitations:** Not a spatial room impulse response or location recording.

**Parameter strategy:** Tune duration, stereo_width and variations for scene density; avoid extreme widening before mono check.

**Acceptance checks:** Listen in stereo and mono, examine loop/peak and repetitive patterns.

**Alternatives and composition:** audio.compose for independent layers; licensed ambience for authenticity.

## Actual interface

**Outputs:** WAV variants

**Limits:** Synthetic ambience, not field recording.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | wind/rain/fire/steam/factory/water |
| `duration` | Optional; `6` | 2..30 s |
| `seed` | Optional; `0` | integer |
| `variants` | Optional; `3` | 1..16 |
| `stereo_width` | Optional; `0.5` | 0 mono; >0 stereo decorrelation, not binaural. (direct bound: number 0–1) |
| `master` | Optional; `{}` | object: highpass_hz, lowpass_hz, eq, compressor, peak_db, rms_db, bits (16/24) |

### Conditional requirements

- Minimum duration 2 s.

## Nested authoring operations

### `master`

```json
{
  "highpass_hz": "default 20, 0 disables",
  "lowpass_hz": "default 22000 (disabled)",
  "eq": "up to 8 objects {hz:20..20000, db:-18..18, q:.2..12}",
  "compressor": "{threshold_db,ratio,attack_ms,release_ms}; see AUDIO.md for offline envelope semantics",
  "peak_db": "-30..-.1 default -2, estimated true-peak ceiling",
  "rms_db": "optional -60..-3 target bounded by peak",
  "bits": "16 or 24, default 16"
}
```


**Practice:** Leave headroom and avoid unnecessary EQ/compression. Peak/RMS and integrated LUFS are distinct contracts; check actual decoded output, short-clip and peak-ceiling limits.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "wind_bed",
      "kind": "audio.environment",
      "params": {
        "style": "wind",
        "duration": 6,
        "variants": 1,
        "stereo_width": 0.55,
        "seed": 400,
        "master": {
          "peak_db": -4,
          "rms_db": -20
        }
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audio.json --ids wind_bed --out output/audio_environment
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
