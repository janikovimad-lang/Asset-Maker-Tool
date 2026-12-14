# audio.master — Best practices

Master a selected recording or generated WAV with offline EQ, dynamics and level constraints.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../AUDIO.md) · [source](../../../amt/audio_authoring.py)

## Decision and authoring strategy

**Use when:** Apply offline EQ/compression/peak mastering to existing WAV.

**Limitations:** Not a LUFS match or a way to repair severe distortion.

**Parameter strategy:** Start with minimal EQ/compressor and preserve headroom; set fade/crossfade deliberately.

**Acceptance checks:** Compare source and result at matched loudness; check shortened loop length and transient loss.

**Alternatives and composition:** audio.loudness when integrated loudness is required; external mastering for advanced processing.

## Actual interface

**Outputs:** WAV PCM16/24

**Limits:** True peak is estimated, not LUFS certification. Crossfade shortens length.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | object: file+license or declared audio asset+take; optional trim_seconds |
| `master` | Optional; `{}` | object: highpass_hz, lowpass_hz, eq, compressor, peak_db, rms_db, bits (16/24) |
| `loop_crossfade_ms` | Optional; `0` | 0..5000 (direct bound: number 0–5000) |
| `fade_ms` | Optional; `5` | 0..1000 (direct bound: number 0–1000) |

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
      "id": "source_loop",
      "kind": "audio.master",
      "params": {
        "source": {
          "file": "fixture.wav",
          "license": "CC0-1.0; original synthetic AMT fixture"
        },
        "loop_crossfade_ms": 120,
        "master": {
          "rms_db": -18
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
python -m amt deliver examples/audio.json --ids source_loop --out output/audio_master
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
