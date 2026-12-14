# audio.prepare — Best practices

Prepare selected licensed WAV takes, resample, normalize, trim and optionally crossfade loops.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/audio.py)

## Decision and authoring strategy

**Use when:** Clean and normalize licensed WAV takes without inventing their acoustic content.

**Limitations:** Do not use as a recording substitute or for an exact-duration loop if crossfade shortens it.

**Parameter strategy:** Trim deliberately, retain stereo if it matters, use short fades for clicks; leave headroom and record crossfade duration change.

**Acceptance checks:** Listen to all takes and repeat loops; check decoded channels, frame count, clipping and source license.

**Alternatives and composition:** audio.loudness for measured level; audio.compress only after retaining PCM masters.

## Actual interface

**Outputs:** PCM16 48 kHz WAV takes

**Limits:** Crossfade shortens the output; numerical checks do not replace listening.

| Parameter | Presence/default | Contract |
|---|---|---|
| `sources` | Required | local WAV list |
| `license` | Required | required |
| `credit` | Optional; `""` | optional attribution |
| `mono` | Optional; `false` | bool |
| `peak_db` | Optional; `-3` | -30..-.1 (direct bound: number -30–-0.1) |
| `fade_ms` | Optional; `5` | 0..1000 (direct bound: number 0–1000) |
| `loop_crossfade_ms` | Optional; `0` | 0..5000 (direct bound: number 0–5000) |
| `trim_seconds` | Optional; conditional as applicable | [start,end] |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Reproducible starting point

Write manifest beside your actual inputs. Replace placeholder input paths and license with your actual licensed source. Run preflight, then build/deliver.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example",
      "kind": "audio.prepare",
      "params": {
        "sources": [
          "inputs/impact.wav"
        ],
        "license": "REPLACE_WITH_SOURCE_LICENSE"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/audio_prepare
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
