# audio.event — Best practices

Designed modal material impacts, fractures, footsteps, cinematic explosion and energy.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../AUDIO.md) · [source](../../../amt/audio_authoring.py)

## Decision and authoring strategy

**Use when:** Generate material-associated styled event as an editable starting point.

**Limitations:** Avoid treating preset as accurate acoustic measurement or adding unintended material noise.

**Parameter strategy:** Tune material, intensity, size and duration before master EQ; compare variants at similar loudness.

**Acceptance checks:** Listen for plausible impact/tail and repeated event fatigue; check peaks.

**Alternatives and composition:** audio.compose for explicit resonant/contact layers; licensed recording for exact event.

## Actual interface

**Outputs:** 48 kHz WAV variants

**Limits:** Artistic synthesis; normalized intensity does not imply louder output.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | impact/fracture/footstep/explosion/energy |
| `material` | Optional; `"concrete"` | steel/aluminum/wood/concrete/glass/rubber/gravel/ceramic/plastic/ice/brass/bronze/porcelain/stone/leather/fabric/paper/sand |
| `intensity` | Optional; `0.7` | 0.1..1 (direct bound: number 0.1–1) |
| `size` | Optional; `1` | Artistic timbre size multiplier 0.35..3, not physical metres. (direct bound: number 0.35–3) |
| `duration` | Optional; `1.2` | 0.15..8 s |
| `seed` | Optional; `0` | integer |
| `variants` | Optional; `3` | 1..16 |
| `master` | Optional; `{}` | object: highpass_hz, lowpass_hz, eq, compressor, peak_db, rms_db, bits (16/24) |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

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
      "id": "energy",
      "kind": "audio.event",
      "params": {
        "style": "energy",
        "duration": 1.3,
        "variants": 2,
        "seed": 15
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audio.json --ids energy --out output/audio_event
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
