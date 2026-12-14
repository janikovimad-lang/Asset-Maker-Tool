# audio.machine — Best practices

Mechanical harmonic/noise sound design with loop/start/stop modes.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../AUDIO.md) · [source](../../../amt/audio_authoring.py)

## Decision and authoring strategy

**Use when:** Synthesized machine-like loop or event with rpm/load controls.

**Limitations:** Not a runtime motor simulation or calibrated mechanical recording.

**Parameter strategy:** Choose mode, rpm/load, duration and variants to match intended machine state; leave headroom for mixing.

**Acceptance checks:** Check loop seam, tonal progression and repeated listening at target level.

**Alternatives and composition:** audio.compose for custom harmonic/noise sources; implement dynamic rpm in target engine.

## Actual interface

**Outputs:** WAV variants

**Limits:** No runtime transitions; synthetic machinery, not recordings.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | motor/fan/hydraulic/gearbox/compressor/servo |
| `mode` | Optional; `"loop"` | loop/start/stop |
| `rpm` | Optional; `1200` | 60..12000 (direct bound: number 60–12000) |
| `load` | Optional; `0.6` | 0..1 (direct bound: number 0–1) |
| `duration` | Optional; `4` | Seconds 0.15..30, loop minimum 1 second. |
| `seed` | Optional; `0` | integer |
| `variants` | Optional; `3` | 1..16 |
| `master` | Optional; `{}` | object: highpass_hz, lowpass_hz, eq, compressor, peak_db, rms_db, bits (16/24) |

### Conditional requirements

- Loop minimum duration 1 s; start/stop are not phase-locked to loop.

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
      "id": "motor",
      "kind": "audio.machine",
      "params": {
        "style": "motor",
        "mode": "loop",
        "duration": 1.5
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audit.json --ids motor --out output/audio_machine
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
