# audio.variations — Best practices

Seeded pitch and level variants from a single source.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../AUDIO.md) · [source](../../../amt/audio_authoring.py)

## Decision and authoring strategy

**Use when:** Derive multiple pitch/gain variants of a useful source WAV.

**Limitations:** Avoid if pitch changes break semantic character or exact timing.

**Parameter strategy:** Use narrow pitch_range, moderate gain_range, fixed seed for comparisons; account for normalization masking gain changes.

**Acceptance checks:** Listen to extreme variants, verify duration/loop and avoid repetitive artifacts.

**Alternatives and composition:** audio.compose for structural rather than pitch-only variation.

## Actual interface

**Outputs:** WAV variants

**Limits:** Pitch and duration are coupled; no independent time stretch.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | object: file+license or declared audio asset+take; optional trim_seconds |
| `variants` | Optional; `4` | 1..16 (direct bound: integer 1–16) |
| `seed` | Optional; `0` | integer |
| `pitch_range` | Optional; `[-2,2]` | two semitone bounds -12..12 |
| `gain_range` | Optional; `[-3,0]` | two dB bounds -18..0 |
| `loop_crossfade_ms` | Optional; `0` | 0..5000 (direct bound: number 0–5000) |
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

### `source`

```json
{
  "local": "{file,license,credit?,trim_seconds?:[start,end]}",
  "dependency": "{asset,take?:1-based index,trim_seconds?:[start,end]}; declare depends; provenance inherited, omit license/credit"
}
```


**Practice:** Use licensed local WAV or explicitly declared dependency with correct take; preserve provenance and original duration. For external material/geometry use compatible format; no implicit converter.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "source_variants",
      "kind": "audio.variations",
      "params": {
        "source": {
          "file": "fixture.wav",
          "license": "CC0-1.0; original synthetic AMT fixture"
        },
        "variants": 3,
        "seed": 8,
        "pitch_range": [
          -2,
          2
        ],
        "gain_range": [
          -5,
          0
        ],
        "master": {
          "peak_db": -3
        }
      }
    }
  ]
}
```

Setup (only if needed):
```sh
python examples/audio_fixture.py
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audio.json --ids source_variants --out output/audio_variations
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
