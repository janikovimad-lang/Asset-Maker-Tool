# layered offline VFX and particles

`vfx.compose` creates an authored one-shot RGBA flipbook; `particle.compose` creates independently seeded sprite variants using the same planar primitives. No engine runtime, no scene or emitter code. Existing recipes remain available unchanged. See `describe vfx.compose`, `describe particle.compose`, and their nested contracts for all parameters.

## Layers

Ordered back-to-front. Planar ellipse, streak, plume, cloud and ring shapes combine coherent advected multiscale noise, shape warping, optional approximate height shading, color gradients and independent emission. Transform endpoints interpolate over normalized time; amplitude curves are piecewise linear. Particle variants evaluate at time zero with shared local scale and angle jitter (centers fixed) and independently seeded detail. Each layer has explicit opacity and emission gain. Colors supplied as sRGB are converted to linear light before premultiplied composition.

Volume layers use seeded Eulerian gas transport and approximate pressure projection from the existing solver. Injection, velocity, density, heat, buoyancy, cooling, turbulence, dissipation, extinction, overhead shadow and detail are independently adjustable. Source coordinates are normalized XYZ right/down/depth. This is artistic simulation, not calibrated CFD or combustion. Grid domain borders absorb gas. Rendering is a front orthographic emission/absorption approximation, not volumetric shadows in a game or true HDR. Planar layers and volume layers have no shared depth; ordered screen-space compositing is deliberate. `duration` is simulation art time; playback is `frames/fps` seconds. Frame sample times include normalized endpoints 0 and 1. No seamless loop guarantee; use `vfx.prepare` for authored loops.

## Export and inspection

RGBA straight-alpha sRGB beauty atlas with padded rects and top-left UVs, optional separate RGB LDR integrated emission atlas with identical rects. Beauty includes emission: do not automatically add the separate emission map to it. Isolated emission is attenuated by foreground opacity; it is not raw HDR radiance. Border fade is explicit and measured as the fraction of alpha mass removed. Audit checks atlas dimensions, actual pixel metrics, transparent borders, visibility, emission peaks and adjacent premultiplied linear RGBA changes; warnings flag a >2.5% edge fade and one-shot ending still visible. These are diagnostics, not aesthetic scores. Use `deliver --quality-report` to produce GIFs on dark/light backgrounds and an alpha timeline for flipbooks, contact sheets for particles, and an isolated emission contact sheet when supplied. GIF is palette-limited; engine blend/timing must be tested separately.

```sh
python -m amt deliver examples/effects.json --out output/effects --quality-report
```
