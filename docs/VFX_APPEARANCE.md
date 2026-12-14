# VFX appearance and playback

## Layer design

Use vfx.compose and particle.compose to combine existing shapes. Vary width and color across translucent paths. Layer ellipse, ring and filament elements to separate a bright core, soft halo and edge. A filament accepts 1–8 paths with 2–16 XY points each. Tune width, halo, flutter, cycles and taper. Use zero warp when the silhouette must follow the authored path.

For gas, balance density, rise, dissipation and turbulence. For dense illuminated volumes compare extinction, shadow and temperature. For fragments inspect shape, coverage and rotation at the intended size.

## Timeline

| Mode | Samples | After the last frame |
|---|---|---|
| one_shot | Both endpoints | Hide |
| periodic | [0,1) | Blend into the first frame |
| finite_hold | Both endpoints | Hold the final frame |

Check fps, duration and the final transform. Use the exported atlas_contract, xywh rectangles, top-left UV convention and tile hashes.

## Compositing

Beauty is ready for standard transparency. RGB uses sRGB and alpha is linear straight coverage. Beauty includes the visible emission. With emission enabled, the additional RGB map stores LDR light using 1 − exp(−E). Enable separate as well to obtain a non-emissive surface. Blend that surface normally, then add emission once. Multiplying isolated emission by alpha applies coverage twice. This path can differ from the combined LDR image.

```sh
python -m amt deliver examples/vfx_appearance.json --out vfx-review --strict --quality-report
python -m amt vfx-preview vfx-review/build/assets/veil_loop --out veil.gif --background checker
python -m amt vfx-preview vfx-review/build/assets/veil_loop --out emission.gif --channel emission
python -m amt vfx-preview vfx-review/build/assets/veil_loop --out alpha.gif --channel alpha
python -m examples.vfx_review_video vfx-review appearance.mp4
```

Use beauty, alpha, emission, surface or split to inspect individual playback channels.
