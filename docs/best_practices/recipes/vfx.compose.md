# vfx.compose — Best practices

Layer offline planar and gas-volume artwork with explicit playback and synchronized RGBA, surface and emission atlases.

**Role:** Composable offline effect artwork. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../EFFECTS.md) · [source](../../../amt/effect_composition.py)

## Decision and authoring strategy

**Use when:** Create custom ordered planar and offline gas layers with independent envelopes and emission.

**Limitations:** Not runtime fluid, shared 3D depth, seamless loop or HDR pyro.

**Parameter strategy:** Start with a readable silhouette and envelope; add coherent noise and hot core sparingly, use volume only when depth cue improves result; separate simulation duration from playback.

**Acceptance checks:** Review GIFs on contrasting backgrounds, alpha timeline, border loss, temporal delta and isolated emission; don't add beauty emission twice.

**Alternatives and composition:** vfx.prepare for authored loops; vfx.volume for extra views; external sim for hero pyro.

## Actual interface

**Outputs:** Straight RGBA beauty and optional synchronized isolated RGB emission and non-emissive RGBA surface, tile rectangles, decoded atlas checks and timeline metadata.

**Limits:** Offline front orthographic artwork; no shared depth buffer, HDR pipeline or runtime emitter. Dissipative gas transport supports one-shot and finite hold only. The split path and ready-made beauty use different LDR compression.

| Parameter | Presence/default | Contract |
|---|---|---|
| `layers` | Required | 1..12 ordered layers; max 2 volume |
| `size` | Optional; `192` | 32..512 |
| `frames` | Optional; `24` | 4..64 |
| `columns` | Optional; `6` | 1..32 |
| `padding` | Optional; `4` | 1..16 |
| `seed` | Optional; `0` | uint32 |
| `fps` | Optional; `24` | 1..120 |
| `duration` | Optional; `1.5` | .1..5 art units |
| `substeps` | Optional; `3` | 1..12 |
| `emission` | Optional; `false` | boolean |
| `playback` | Optional | one_shot, periodic or finite_hold |
| `separate` | Optional | export non-emissive surface pass |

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

### `volume`

type volume; grid 24..80 default 40; source_center XYZ -.85.. .85 default [0,.55,0]; source_radius XYZ .04.. .8 default [.22,.16,.22]; velocity XYZ -3..3 default [0,-.9,0]; density 0..15 default 5; temperature 0..15 default 4; buoyancy -2..3 default .7; turbulence 0..3 default 1; dissipation 0..8 default .8; cooling 0..8 default 2; extinction .1..20 default 4; detail 0..1.5 default .65; injection normalized curve default [[0,1],[.6,1],[1,0]]; light 0..12 default 5. XYZ right/down/depth. Gas art units, not calibrated fluid or combustion. Source fixed; heat and density transported separately. Front orthographic projection only.

**Practice:** Start with small grid, coherent source radius and injection; tune density, heat, dissipation and extinction independently. No shared layer depth or calibrated CFD; inspect domain clipping and actual timing.


### `atlas_roles`

beauty combines surface and emission in LDR. With emission true, emission is isolated encoded integrated light. With separate true, use surface plus emission as an alternative approximate portable blend.

**Practice:** Use beauty alone, or split surface and emission. Review linear alpha and blend assumptions in the target without adding emission twice.

### `emission_profile`

Planar emission may be core (default), edge, or layer. Color and alpha remain independently authored.

**Practice:** Choose a bright center, a luminous rim, or a full luminous layer. Inspect emission separately and use only one declared compositing path.

### `filament`

When shape is filament, provide filament:{paths,width?,halo?,flutter?,cycles?,taper?}. 1..8 paths with 2..16 XY points each in normalized local coordinates. Width is a radius; cycles are integer; topology and taper are coherent over time.

**Practice:** Use directed paths for strands, wide translucent ribbons, or branches. Start with few paths and inspect anti-aliased edges at target resolution.

### `playback`

one_shot hides after the final frame; finite_hold retains the final frame; periodic uses [0,1), closed planar evolution, matching envelope endpoints and integer full turns of spin. No duplicated endpoint. fps controls presentation; duration controls transport simulation.

**Practice:** Choose wrap only for intentionally periodic motion. Keep dissipative motion finite; inspect seam relative to adjacent frames.

## Choosing specific operations

**`playback.periodic`:** Author closed envelopes and a planar drift. Compare the wrap step against real neighboring decoded frames.

**`planar.ellipse`:** Use soft localized body or core; size and softness first, avoid perfectly circular silhouettes for irregular gases unless intended.

**`planar.ring`:** Use an expanding pressure or energy front; vary ring_width and scale over time; avoid solid disk if hollow ring desired.

**`planar.streak`:** Use narrow elongated trace with directional flow; inspect at actual pixel scale to avoid aliasing.

**`planar.plume`:** Use tapered directional body; tune flow and warp for readable shape, not independent random frame noise.

**`planar.cloud`:** Use irregular diffuse body; add coherent noise and soft edge, check alpha mass and clipping.

**`volume`:** Use only when offline gas depth cues improve effect; tune density/temperature/injection separately, keep domain margin and inspect temporal sequence.


## Reproducible starting point

Use bundled manifest.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "pulse",
      "kind": "vfx.compose",
      "params": {
        "size": 64,
        "frames": 8,
        "columns": 4,
        "fps": 24,
        "seed": 21,
        "emission": true,
        "layers": [
          {
            "type": "planar",
            "shape": "ring",
            "scale": [
              0.2,
              0.2
            ],
            "end_scale": [
              0.75,
              0.75
            ],
            "envelope": [
              [
                0,
                0
              ],
              [
                0.12,
                1
              ],
              [
                0.55,
                0.9
              ],
              [
                1,
                0
              ]
            ],
            "color": [
              0.3,
              0.7,
              1
            ],
            "hot_color": [
              0.9,
              1,
              1
            ],
            "emission": 2
          }
        ]
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/effects_catalog.json --ids pulse --out output/pulse --quality-report
```

**Review:** Inspect actual animation on light and dark backgrounds, edge fade, alpha timeline, particle variants and emission. Technical QA does not assess aesthetics.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
