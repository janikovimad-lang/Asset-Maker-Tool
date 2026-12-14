# Offline sound design

## Recipes

- audio.event combines resonant modes, contact noise, a low body and timed secondary impacts. Choose impact, fracture, footstep, explosion or energy. Set duration to 0.15–8 s, intensity to 0.1–1, size to 0.35–3 and variants to 1–16. Normalization can reduce level differences. Size is an artistic control.
- audio.machine supports motor, fan, hydraulic, gearbox, compressor and servo. Set loop, start or stop, 60–12000 rpm, load in [0,1] and duration of 0.15–30 s. Loops require at least one second. Starts and stops are separate recordings with no guaranteed phase alignment.
- audio.environment generates wind, rain, fire, steam, factory or water ambience for 2–30 seconds. Set stereo_width from zero for mono to one.
- audio.mix accepts 1–32 layers. Each has a source, offset_s, gain_db, pitch_semitones, pan and fade_ms. Check the summed peaks.
- audio.master processes a source with optional fade and loop crossfade. audio.variations generates 1–16 seeded takes with pitch and gain ranges.

## Source and provenance

Use licensed local mono or stereo WAV files at 8–192 kHz. Supply provenance with a file or select a declared dependency and take. Take numbering starts at one.

## Mastering

```json
{"highpass_hz":25,"lowpass_hz":18000,"eq":[{"hz":350,"db":-3,"q":1.2}],"compressor":{"threshold_db":-18,"ratio":3,"attack_ms":8,"release_ms":90},"peak_db":-2,"rms_db":-20,"bits":24}
```

Processing removes DC and supports Butterworth filtering and EQ. The high-pass defaults to 20 Hz. Zero disables it. The offline compressor links channels. Tune attack and release to retain the contact transient.

Peak gain is static. The default ceiling is −2 dB with an allowed range from −30 to −0.1 dB. An RMS target may reduce gain further. Output is 48 kHz PCM16 or packed PCM24 without dither. A raised-cosine loop crossfade shortens the output by the overlap.

## Verification

Check duration, frames, channels and peak measurements in asset.json. Use audio-inspect and listen at the intended playback gain.

```json
{"schema":1,"assets":[{"id":"hit","kind":"audio.event","params":{"style":"impact","material":"steel","variants":4,"seed":18,"master":{"peak_db":-4}}},{"id":"mix","kind":"audio.mix","depends":["hit"],"params":{"layers":[{"source":{"asset":"hit","take":1},"pan":-0.25},{"source":{"asset":"hit","take":2},"offset_s":0.045,"gain_db":-9,"pitch_semitones":-3,"pan":0.25}]}}]}
```

See examples/audio.json and examples/audio_fixture.py for reproducible input.
