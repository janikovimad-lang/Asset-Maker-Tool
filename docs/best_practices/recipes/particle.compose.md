# particle.compose — Best practices

Compose planar shaded sprite variants with independent seeded fields and optional isolated LDR emission.

**Role:** Composable offline effect artwork. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../EFFECTS.md) · [source](../../../amt/effect_composition.py)

## Decision and authoring strategy

**Use when:** Create custom sprite variants with independent planar material/light layers.

**Limitations:** Not animated particles, gas simulation or runtime motion.

**Parameter strategy:** Design readable shape at final pixel size; use fixed seed, modest angle/scale jitter and compatible colors; time fields evaluate only at zero.

**Acceptance checks:** Inspect all tiles for visibility and variation; check alpha and emission on actual blend modes.

**Alternatives and composition:** particle.detail for quick preset; vfx.compose for temporal effect; fluid.compose for synchronized droplet hints.

## Actual interface

**Outputs:** RGBA atlas.png and rect metadata; optional RGB emission.png (isolated integrated LDR emission, beauty already contains emission).

**Limits:** One-shot flipbooks only; front orthographic volume and planar screen-space layers without shared depth; approximate gas and LDR artwork, not calibrated CFD, combustion, HDR, runtime particles or artistic approval. Particle layers evaluate at t=0; animation fields have no effect on variants.

| Parameter | Presence/default | Contract |
|---|---|---|
| `layers` | Required | 1..12 ordered planar layers |
| `size` | Optional; `128` | 32..512 |
| `variants` | Optional; `8` | 1..32 |
| `columns` | Optional; `6` | 1..32 |
| `padding` | Optional; `4` | 1..16 |
| `seed` | Optional; `0` | uint32 |
| `scale_jitter` | Optional; `0.12` | 0..0.5 |
| `angle_jitter` | Optional; `20` | 0..180 degrees |
| `emission` | Optional; `false` | boolean |

### Conditional requirements

- Layer order is back to front. Max 12 layers, max 2 volume in vfx.compose; particle.compose planar only.
- Atlas <=8192 per edge, <=20M frame pixels, <=80M layer pixels; volume <=180M voxel-steps, dt<=.15.

## Nested authoring operations

### `color`

RGB sRGB 0..1, default planar [.55,.55,.55], volume [.65,.65,.65]

**Practice:** Use sRGB endpoint colors for effect artwork, not arbitrary HDR values. Compare in linear-light composition and on target background.

### `hot_color`

RGB sRGB 0..1; planar default color, volume [1,.75,.22]

**Practice:** Reserve contrast for intended hot/light core; inspect shape after compositing rather than increasing glow alone.

### `opacity`

0..1 default 1

**Practice:** Use only needed visibility, keep alpha convention explicit; check dark/light backgrounds. Avoid hiding bad shape by lowering all opacity.

### `emission`

0..8 linear artistic gain, default 0

**Practice:** Only use for luminous regions; keep base/emission alignment. VFX beauty includes emission already; isolated LDR atlas is not a second automatically additive layer.

### `envelope`

2..32 [normalized time,amplitude] keys from 0 to 1, increasing time, linear interpolation, default constant 1

**Practice:** Place explicit start/end keys with deliberate amplitude; for a one-shot fade to zero if intended. Audio envelope is layer-relative, animation layer envelope relative to its interval; particle variant evaluates at zero.

### `planar`

type planar; shape required ellipse/ring/streak/plume/cloud/filament. center/end_center XY [-2,2], default [0,0]/center; scale/end_scale XY .015..2 default [.5,.5]/scale; angle -360..360 default 0; spin -720..720 default 0; softness .01..1 default .2; noise 0..1 default .25; frequency 1..32 default 5; flow XY -4..4 default [0,-.4]; warp 0.. .75 default .12; core .05.. .95 default .4; ring_width .015.. .8 default .15; shading 0..1 default 0. XY in normalized screen coords (+Y down). Colors interpolate by interior mask; shading is approximate height lighting.

**Practice:** Start with silhouette (ellipse/ring/streak/plume/cloud), softness and scale; add coherent noise and flow after motion reads. Use normalized +Y down; particle layers evaluate at t=0.


### `emission_profile`

Planar emission may be core (default), edge, or layer. Color and alpha remain independently authored.

**Practice:** Choose a bright center, a luminous rim, or a full luminous layer. Inspect emission separately and use only one declared compositing path.

### `filament`

When shape is filament, provide filament:{paths,width?,halo?,flutter?,cycles?,taper?}. 1..8 paths with 2..16 XY points each in normalized local coordinates. Width is a radius; cycles are integer; topology and taper are coherent over time.

**Practice:** Use directed paths for strands, wide translucent ribbons, or branches. Start with few paths and inspect anti-aliased edges at target resolution.

## Choosing specific operations

**`planar.ellipse`:** Use for soft round sprite; choose scale and shading before fine noise; inspect all variants.

**`planar.ring`:** Use for hollow particle mark, not evolving ring animation; evaluate appearance at t=0.

**`planar.streak`:** Use for elongated sprite aligned later by engine; inspect thin pixels, angle jitter and alpha.

**`planar.plume`:** Use for tapered static sprite; no evolving advection in particle variants; engine handles motion.

**`planar.cloud`:** Use for irregular mote/cloud sprite; moderate jitter, avoid completely invisible variants.


## Reproducible starting point

Use bundled manifest.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "chips",
      "kind": "particle.compose",
      "params": {
        "size": 64,
        "variants": 4,
        "columns": 4,
        "seed": 13,
        "layers": [
          {
            "type": "planar",
            "shape": "ellipse",
            "scale": [
              0.5,
              0.6
            ],
            "noise": 0.6,
            "shading": 0.8
          }
        ]
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/effects_catalog.json --ids chips --out output/chips --quality-report
```

**Review:** Inspect actual animation on light and dark backgrounds, edge fade, alpha timeline, particle variants and emission. Technical QA does not assess aesthetics.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
