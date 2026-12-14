# composable offline audio

`audio.compose` creates mono or stereo WAV from independent named layers. `audio.loudness` masters a WAV dependency or licensed local WAV without rebuilding its sound design.

## Technical contracts

The complete field and nested contracts are in [audio.compose](best_practices/recipes/audio.compose.md) and [audio.loudness](best_practices/recipes/audio.loudness.md). See `examples/audio_composition.json` for four independent designs and two matched levels. A layer's time envelope is relative to that layer, not the entire clip. Offsets are in seconds, converted to sample frames. Modal resonances contain no implicit debris or friction. Noise and bursts are separate layers. A source must be a licensed WAV or declared WAV-producing dependency; compressed sources need an explicit conversion outside this recipe. Source pitch variation changes duration; synthesis pitch variation does not. Variants are deterministic within the same numerical environment. Mono is the default; stereo is opt-in. Mixing uses equal-power panning for mono layers, balance for stereo sources.

Mastering uses 48 kHz K-weighting (two fixed biquads), 400 ms blocks with 100 ms hop, absolute -70 LUFS and relative -10 LU gates. Only complete blocks are measured. No integrated value is reported below 400 ms or below the absolute gate. True peak is a 4x oversampled estimate, not certified measurement. `target_lufs` is optional, and the peak ceiling always takes priority. Optional EQ and compression reuse the existing offline DSP. No hidden limiter, no silent clipping. A missed target is a REVIEW or rejection in strict mode. PCM is measured after quantization. `audio-inspect` and the unified quality report expose the same integrated meter for existing WAVs. Peak-only mastering is available for short sounds. The optional crossfade shortens the output by the overlap; loop status is not automatically inherited from a dependency.

```bash
python -m amt deliver examples/audio_composition.json --out output/audio --quality-report
python -m amt describe audio.compose
python -m amt describe audio.loudness
```

Layer gain and gain jitter describe the pre-master mix. Whole-clip normalization can cancel global gain changes, especially for single-layer designs; they are not a guarantee of output-level variation. The source path is resolved relative to the manifest. The sample budget counts full clip duration times layer count times variant count, conservatively, even if layers are shorter. No implicit acoustic simulation, measured material impulse response or physical engine. The per-layer metadata is pre-master, final metrics are measured on decoded PCM.
