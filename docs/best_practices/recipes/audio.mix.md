# audio.mix — Best practices

Offline source-based sound layering with provenance.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../AUDIO.md) · [source](../../../amt/audio_authoring.py)

## Decision and authoring strategy

**Use when:** Combine existing WAV takes with explicit timing and gains.

**Limitations:** Avoid as runtime mixer or spatial acoustics; don't mix compressed assets as if PCM.

**Parameter strategy:** Choose layer source/take, offset, gain and pan before mastering; define duration deliberately to avoid truncation.

**Acceptance checks:** Listen to solo and combined layers, check clipping, stereo balance and tail.

**Alternatives and composition:** audio.compose for mixing synthetic and recorded layers; engine mixer for dynamic gameplay.

## Actual interface

**Outputs:** WAV and source provenance

**Limits:** Offline mix only, pitch changes duration, no runtime mixer.

| Parameter | Presence/default | Contract |
|---|---|---|
| `layers` | Required | 1..32 objects: source, offset_s, gain_db, pitch_semitones, pan, fade_ms |
| `duration` | Optional; conditional as applicable | optional total seconds (direct bound: number 0.02–120) |
| `stereo` | Optional; `true` | bool |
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

### `layers`

```json
{
  "required": [
    "source"
  ],
  "optional": {
    "offset_s": "0..60 default 0",
    "gain_db": "-60..18 default 0",
    "pitch_semitones": "-12..12 default 0",
    "pan": "-1..1 default 0; stereo only",
    "fade_ms": "0..1000; default 5"
  },
  "duration": "optional total length up to 120 seconds; cannot truncate layers"
}
```


**Practice:** Order layers deliberately: material and VFX bottom-to-top, animation in declared blend order, audio by timing. Review independent components before mixing; avoid stacking redundant detail.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "steel_hit",
      "kind": "audio.event",
      "params": {
        "style": "impact",
        "material": "steel",
        "duration": 1.1,
        "variants": 3,
        "seed": 100,
        "master": {
          "peak_db": -3
        }
      }
    },
    {
      "id": "concrete_hit",
      "kind": "audio.event",
      "params": {
        "style": "impact",
        "material": "concrete",
        "duration": 1.1,
        "variants": 3,
        "seed": 103,
        "master": {
          "peak_db": -3
        }
      }
    },
    {
      "id": "source_master",
      "kind": "audio.master",
      "params": {
        "source": {
          "file": "fixture.wav",
          "license": "CC0-1.0; original synthetic AMT fixture",
          "credit": "AMT"
        },
        "master": {
          "eq": [
            {
              "hz": 117,
              "db": -5,
              "q": 2
            },
            {
              "hz": 370,
              "db": 3
            }
          ],
          "compressor": {
            "threshold_db": -20,
            "ratio": 2.5
          },
          "peak_db": -2,
          "bits": 24
        }
      }
    },
    {
      "id": "machine_impact",
      "kind": "audio.mix",
      "params": {
        "layers": [
          {
            "source": {
              "asset": "steel_hit",
              "take": 1
            },
            "gain_db": -5,
            "pan": -0.3
          },
          {
            "source": {
              "asset": "source_master",
              "take": 1
            },
            "offset_s": 0.035,
            "gain_db": -10,
            "pitch_semitones": -3,
            "pan": 0.35
          },
          {
            "source": {
              "asset": "concrete_hit",
              "take": 2
            },
            "offset_s": 0.09,
            "gain_db": -11
          }
        ],
        "master": {
          "peak_db": -2,
          "compressor": {
            "threshold_db": -15,
            "ratio": 2
          }
        }
      },
      "depends": [
        "steel_hit",
        "source_master",
        "concrete_hit"
      ]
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
python -m amt deliver examples/audio.json --ids machine_impact --out output/audio_mix
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
