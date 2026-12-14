# Contact audio and fluids

## Contact events

A contact layer in audio.compose can model two responding bodies. Control transient length with contact_ms and describe modes as frequency in Hz, weight and decay time in seconds. Adjust gain, damping, attack and friction. Schedule impacts with pairs of time offset and strength. Check edge_fade_ms against the shortest transient.

```sh
python -m amt audio-compare FIRST.wav SECOND.wav
python -m amt audio-compare FIRST_LOOP.wav SECOND_LOOP.wav --loop
```

Compare spectral shape in logarithmic bands independently of the coarse amplitude envelope. Listen for action timing after matching levels.

## Shape and timing

Use channel, fall, jet or pool. A path section can vary skew, lobes, relief, twist_turns and profile. Coherent breakup changes the visible outline over time. A transport splash schedule spreads launches across a period. Check phase, count and trajectory_samples. Physical pool normals use the actual cell size.

## Decode an export

Read decode and timeline from integration.json. Sample adjacent frames in linear space using each role's declared format.

```text
time = wrap(time, period_s)  # periodic flow
time = min(time, hold_from_s)  # finite pool
(i, j, weight) = bracket(time, timeline.sample_times_s)
uv = tile_uv  # repeat along the path or clamp in the pool
texel = tile.xy + uv * (tile.wh - 1) + 0.5
height = interpolate(linear_scalar / 65535) * scale + offset
coverage = interpolate(linear_alpha_from_color_map)
normal = normalize(interpolate(decoded_signed_RGB))
flow = (RG / 255 * 2 - 1) * velocity_scale_m_s
emission = sRGB_to_linear(RGB / 255) * linear_gain
```

Interpolate coverage separately from color. Renormalize normals after blending. Use the [reference reader](../examples/fluid_decode.py) and supply --fallback-height PATH.png where needed.

```sh
python -m amt deliver examples/audio_fluid.json --out audio-fluid-review --strict --quality-report
python -m examples.fluid_decode audio-fluid-review/build/assets/basin_cache
python -m examples.audio_fluid_review audio-fluid-review/build audio-fluid.mp4
```

Check playback at the boundary between the last and first samples and after a finite pool reaches its final state.
