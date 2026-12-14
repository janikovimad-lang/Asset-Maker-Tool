# audio.loudness — Best practices

Master a selected WAV using gated K-weighted loudness and estimated true peak constraints.

**Role:** Measured gain-based mastering. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../SOUND_DESIGN.md) · [source](../../../amt/audio_composition.py)

## Decision and authoring strategy

**Use when:** Match decoded WAV loudness with explicit peak ceiling.

**Limitations:** Avoid integrated LUFS for short or silent clips and claiming certified true peak.

**Parameter strategy:** Choose target_lufs with headroom; use peak-only for under 400 ms; optional EQ/compression deliberate; strict only when target is truly mandatory.

**Acceptance checks:** Read actual quantized PCM metrics and missed-target warning; compare against independent meter and listen.

**Alternatives and composition:** audio.master for peak/DSP; external limiter if explicitly required, not hidden clipping.

## Actual interface

**Outputs:** 48 kHz mono/stereo PCM16 or PCM24 WAV takes; measured loudness and layer provenance in asset metadata.

**Limits:** Synthetic sounds are not recordings; no spatial runtime. Integrated loudness unavailable for clips shorter than 400 ms or below absolute gate. Estimated true peak, not certified. Gain-only target may be unreachable; non-strict reports REVIEW, strict rejects.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | local WAV + license or declared audio asset + take |
| `master` | Required | target_lufs, peak_db, bits, strict, tolerance_lu, optional processing EQ/dynamics |
| `loop_crossfade_ms` | Optional; `0` | 0..5000 |
| `fade_ms` | Optional; `5` | 0..1000 |

### Conditional requirements

- Source must be a WAV; declare dependency for asset source.
- Positive loop crossfade shortens clip; short clips must use peak-only mastering.

## Nested authoring operations

### `master`

target_lufs optional -45..-8, peak_db -30..-.1 default -2 estimated dBTP, bits 16/24 default 24, strict bool default false, tolerance_lu .05..3 default .3; optional processing object highpass_hz, lowpass_hz, eq, compressor (same contract as audio.master). No automatic limiter; gain only unless processing requested.

**Practice:** Leave headroom and avoid unnecessary EQ/compression. Peak/RMS and integrated LUFS are distinct contracts; check actual decoded output, short-clip and peak-ceiling limits.

### `source`

Local WAV with file+license (+credit), or declared audio asset+take (1-based); optional trim_seconds [start,end]. WAV only.

**Practice:** Use licensed local WAV or explicitly declared dependency with correct take; preserve provenance and original duration. For external material/geometry use compatible format; no implicit converter.

### `loop_crossfade_ms`

0 disables loop; positive crossfade requires overlap shorter than half clip; output shortened by overlap. Existing loop status not inherited.

**Practice:** Use only for an intended repeated clip, preserve PCM original and account for shortened length. Repeated listening is required; crossfade is not automatic loop certification.


## Choosing specific operations

**`peak_only`:** Omit target_lufs for short impacts or absolute-gate silence; ceiling has priority, inspect peak estimate and listen.

**`integrated`:** Use target_lufs for sufficiently long non-silent clips; strict only for mandatory tolerance. If missed due to ceiling, revise target or explicitly use dynamics.


## Reproducible starting point

Use bundled manifest.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "tone",
      "kind": "audio.compose",
      "params": {
        "duration": 1.0,
        "layers": [
          {
            "name": "fundamental",
            "type": "harmonic",
            "design": {
              "frequency_hz": 440,
              "partials": [
                [
                  1,
                  1
                ],
                [
                  2,
                  0.2
                ]
              ]
            },
            "gain_db": -6
          },
          {
            "name": "contact",
            "type": "modal",
            "design": {
              "material": "wood"
            },
            "duration": 0.2,
            "gain_db": -12
          }
        ],
        "seed": 26,
        "master": {
          "target_lufs": -23
        }
      }
    },
    {
      "id": "tone_master",
      "kind": "audio.loudness",
      "depends": [
        "tone"
      ],
      "params": {
        "source": {
          "asset": "tone",
          "take": 1
        },
        "master": {
          "target_lufs": -25,
          "peak_db": -2,
          "bits": 24
        }
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audio_catalog.json --ids tone_master --out output/tone_master --quality-report
```

**Review:** Listen to level-matched variants; inspect waveform, spectrum, peak and gated loudness. Check loop seam and target status; technical QA is not listening approval.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
