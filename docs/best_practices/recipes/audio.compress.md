# audio.compress — Best practices

Encode PCM WAV as verified FLAC or opt-in Ogg Vorbis.

**Role:** Source-driven / processing. **Backends:** ffmpeg_executable.

**Technical reference:** [feature documentation](../../OPTIMIZATION.md) · [source](../../../amt/asset_optimize.py)

## Decision and authoring strategy

**Use when:** Create FLAC or intentionally lossy Ogg from licensed WAV.

**Limitations:** Avoid when exact playback decoder support is unknown or original is already compressed.

**Parameter strategy:** Prefer FLAC for exact PCM; specify Ogg quality/SNR only for Ogg; keep original master and loop metadata.

**Acceptance checks:** Compare decoded sample grid, FFmpeg warning and optional libsndfile result; listen to lossy audio and test target decoder.

**Alternatives and composition:** Keep WAV if size acceptable; audio.loudness before encoding, not after.

## Actual interface

**Outputs:** audio.flac or audio.ogg and optimization.json

**Limits:** Requires FFmpeg; SNR not perceived quality; loop metadata not transferred. For Vorbis decode-length mismatches, optional soundfile/libsndfile validates original encoded stream; FFmpeg discrepancy is reported and target compatibility remains unverified.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Required | PCM WAV |
| `license` | Required | required |
| `format` | Optional; `"flac"` | flac/ogg |
| `quality` | Optional; `5` | Vorbis 0..10 (direct bound: number 0–10) |
| `min_snr_db` | Optional; `15` | Ogg only; reject decoded SNR below threshold 0..100 dB. Not a listening-quality measure. (direct bound: number 0–100) |

### Conditional requirements

- FLAC rejects quality and min_snr_db; these apply to Ogg only.
- If FFmpeg decodes a different frame count, install optional soundfile (pip install .[vorbis-validation]) or choose FLAC.

## Reproducible starting point

Write manifest beside your actual inputs. Replace placeholder input paths and license with your actual licensed source. Run preflight, then build/deliver.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example",
      "kind": "audio.compress",
      "params": {
        "source": "inputs/ambience.wav",
        "license": "REPLACE_WITH_SOURCE_LICENSE",
        "format": "flac"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/audio_compress
```

**Review:** audio-inspect for WAV, audio-preview and listen; inspect compression report for compressed output; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success. Inspect decoder_warning, decoded_frames and edge_error_rms; prefer FLAC where decoder-independent exact PCM is required.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
