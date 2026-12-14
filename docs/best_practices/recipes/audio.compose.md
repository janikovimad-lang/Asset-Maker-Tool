# audio.compose — Best practices

Compose independent modal, noise, harmonic, burst and licensed source layers with time curves and variants.

**Role:** Composable sound authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../SOUND_DESIGN.md) · [source](../../../amt/audio_composition.py)

## Decision and authoring strategy

**Use when:** Build custom sound from independent modal/noise/harmonic/burst/source layers.

**Limitations:** Not recorded realism, runtime acoustics or physical material calibration.

**Parameter strategy:** Design transient, resonances and tail separately; set layer-relative envelopes, offsets and frequency bands; avoid aliasing; use licensed sources; normalize only after mix.

**Acceptance checks:** Listen at matched level, solo layers to diagnose unwanted noise, check variant differences, clipping and loop length.

**Alternatives and composition:** audio.loudness for final level; audio.mix for existing stems; real recordings if synthesis falls short.

## Actual interface

**Outputs:** 48 kHz mono/stereo PCM16 or PCM24 WAV takes; measured loudness and layer provenance in asset metadata.

**Limits:** Synthetic sounds are not recordings; no spatial runtime. Integrated loudness unavailable for clips shorter than 400 ms or below absolute gate. Estimated true peak, not certified. Gain-only target may be unreachable; non-strict reports REVIEW, strict rejects.

| Parameter | Presence/default | Contract |
|---|---|---|
| `duration` | Required | .02..30 seconds |
| `layers` | Required | 1..24 named layers |
| `stereo` | Optional; `false` | bool |
| `variants` | Optional; `1` | 1..16 |
| `seed` | Optional; `0` | uint32 |
| `loop_crossfade_ms` | Optional; `0` | 0..5000 |
| `master` | Optional; `{}` | target_lufs, peak_db, bits, strict, tolerance_lu, optional processing EQ/dynamics |
| `edge_fade_ms` | Optional | Final non-loop fade in ms, 0..100 |
| `export_stems` | Optional; `false` | Aligned pre-master PCM24 WAV layers with common gain, optional |

### Conditional requirements

- 24 layers max, 16 variants max, 240 mono-seconds equivalent layer sample budget.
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

### `layer`

Required unique name and type modal/noise/harmonic/bursts/source/contact. offset_s default 0, duration defaults to remaining clip for synthesis; source uses native/trimmed duration. gain_db -60..18 default 0; pan -1..1 default 0 (requires stereo unless centered). envelope 2..32 [normalized time, amplitude 0..2] keys from 0 to 1, default unity. pitch_jitter 0..6 semitones, gain_jitter_db 0..12, both default 0. Deterministic independent variant/layer RNG. 2 ms layer fade.

**Practice:** Give each audio layer a unique name, gain and intended role. Set offset/duration and relative envelope before master; solo it when diagnosing the mix.

### `modal`

design: exactly one material (steel/aluminum/wood/concrete/glass/rubber/gravel/ceramic/plastic/ice/brass/bronze/porcelain/stone/leather/fabric/paper/sand) or modes (1..32 [Hz 10..20000, amplitude 0..1, decay_s .001..10]); size .35..3 default 1; decay_scale .1..8 default 1; contact_ms .1..100 default 2. Modal only; no automatic debris/contact noise.

**Practice:** Use one material or custom modes, not both; choose decay and contact width by timbre. Add separate noise only if needed; listen for undesirable secondary sounds.

### `noise`

design: band_hz [5..20000,5..20000] increasing default [100,6000]; slope -1..2 default .5. Spectral shaping, not brick-wall cutoff.

**Practice:** For surfaces select scale/lattice and anisotropy relative to texels; for audio set spectral band/slope relative to intended friction or ambience. Neither is measured material response.

### `harmonic`

design: frequency_hz 10..10000 required; frequency_curve keys multiplier .05..4 default unity; partials 1..32 [ratio .1..64, amplitude 0..1] default [[1,1],[2,.3],[3,.12]]; am_hz 0..2000 default 0; am_depth 0..1 default 0. Reject partials reaching 22 kHz after variation.

**Practice:** Define base frequency and partials with headroom below the validated frequency ceiling, including jitter; use modulation for desired mechanical variation, not uncontrolled aliasing.

### `bursts`

design: band_hz default [300,8000]; exactly one times_s (1..512 times within layer) or rate_hz .1..100 (max 512 events); jitter_s 0...1 default 0; decay_ms .5..150 default 10; amplitude_variation 0..1 default .3. Events clipped to layer boundaries; band limits apply after pitch variation.

**Practice:** Use sparse events for contact/grit, dense only when intended. Choose either times or rate, respect clip boundaries and listen for unintended rattling.

### `source_layer`

source object instead of design; duration prohibited; use trim_seconds. Pitch jitter changes duration, reserve worst-case space in clip.

**Practice:** Use trim for controlled duration, not synthetic duration field; pitch variation changes sample length. Leave space for worst-case tail and verify decoded clip.


### `contact`

design:{contact_ms:0.15..120,bodies?:up to two {modes:[[Hz,weight,decay_s]],gain?,damping?},attack?:{band_hz,duration_ms,gain?},friction?:{band_hz,duration_s,gain?,slip_hz?,start_s?},impacts?:up to 16 [offset_s,strength] pairs}. A force envelope excites both authored bodies; gain and timing distinguish the interaction.

Start with contact time and independent resonances, then add a short attack or slip. Compare the resulting transient and resonance at matched loudness.

## Choosing specific operations

**`modal`:** Use for resonance; choose material OR custom modes, decay and contact width; add distinct friction/noise layers only if wanted.

**`noise`:** Use for continuous broadband flow or friction; define band and slope then envelope; avoid unintended tonal or granular texture.

**`harmonic`:** Use for tonal rotating/electrical/mechanical layers; choose partials and frequency curve with frequency headroom after jitter.

**`bursts`:** Use for independently timed contact/grit events; select rate OR explicit times and ensure events fit duration.

**`source`:** Use real WAV when recognizability matters; trim, reserve pitch-jitter duration and preserve provenance. Do not pass compressed file directly.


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
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audio_catalog.json --ids tone --out output/tone --quality-report
```

**Review:** Listen to level-matched variants; inspect waveform, spectrum, peak and gated loudness. Check loop seam and target status; technical QA is not listening approval.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
