# VFX and particles

## Volumetric effects

vfx.volume supports smoke, plume, steam, dust, fire and explosion. Choose a grid of 24–96 cells per axis, default 48. Frame size ranges from 32 to 512 pixels. Use 4–64 frames, 1–32 columns and 1–16 pixels of padding. Keep each atlas dimension within 8192 pixels. The product of grid cubed, frames and substeps must stay within 180 million.

Hold the seed constant while adjusting turbulence, extinction and emission_gain. Inspect front, side and back views. Read xywh and uv_top_left from the metadata before sampling. The atlas contains rendered views of the volume.

## Other recipes

- vfx.electric supports looping arcs and single discharges.
- particle.detail provides stone, metal, ember, ash, spark and droplet shapes.
- vfx.prepare imports licensed frames. Inspect edge bleed before packing.
- vfx.mesh provides ring and ribbon geometry.

## Review

Start at low resolution. Use amt review and amt vfx-preview on contrasting backgrounds. Check target texture limits, mip bleeding, alpha blending, UVs and playback speed before increasing grid resolution. GIF previews have palette and timing limits. Inspect the PNG atlas too. Use amt pack to select assets for delivery. See [appearance and playback](VFX_APPEARANCE.md).
