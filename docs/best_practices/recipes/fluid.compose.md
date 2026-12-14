# fluid.compose — Best practices

Offline liquid artwork, authored channels/falls/ballistic jets or conservative pool cache; synchronized maps, GLB and engine-neutral integration manifest.

**Role:** Composable offline liquid authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../FLUIDS.md) · [source](../../../amt/fluid_authoring.py)

## Decision and authoring strategy

**Use when:** Author prescribed liquid path/fall/jet or finite pool cache with synchronized maps and neutral integration hints.

**Limitations:** Not live CFD, changing obstacles, physical jet breakup, terrain adaptation or real refraction.

**Parameter strategy:** Select mode by behavior; specify density, viscosity and speed separately; set coherent appearance and source/sink; for pool set capacity/rates/depth and valid boundary; preserve frame contract.

**Acceptance checks:** Run fluid-inspect, verify pool ledger and decoded height, watch playback/loop or final hold, check shader data color space and real target refraction/particles.

**Alternatives and composition:** material.compose for source maps, particle.compose/vfx.compose for independent foam/mist; engine fluid solver for interactive dynamics.

## Actual interface

**Outputs:** Synchronized RGBA atlas, tangent normal, foam/crust/emission masks, RG velocity map, optional emission and 16-bit pool depth, GLB proxy, integration.json, optional droplet sprite atlas and emitter data. Optional signed 16-bit ripple displacement for paths.

**Limits:** No runtime CFD, terrain interaction, physical wetting, collision, interactive accumulation, calibrated viscosity or engine shader. Path speed is explicit. Pool uses conservative approximate height diffusion. Preview has no real refraction.

| Parameter | Presence/default | Contract |
|---|---|---|
| `mode` | Required | channel/fall/jet/pool |
| `physical` | Optional; conditional as applicable | independent density, viscosity, speed and gravity |
| `appearance` | Optional; conditional as applicable | color, dielectric response, foam, crust, emission and absorption |
| `path` | Optional; conditional as applicable | path or ballistic geometry; required except pool |
| `pool` | Optional; conditional as applicable | bounded volume accumulation; pool only |
| `splash` | Optional; conditional as applicable | optional droplet emitter samples and sprite atlas |
| `size` | Optional; `128` | 32..256 |
| `frames` | Optional; `24` | 4..64 |
| `columns` | Optional; `6` | 1..32 |
| `padding` | Optional; `4` | 1..16 |
| `duration_s` | Optional; `2` | .1..60; fps 1..120 |
| `seed` | Optional; `0` | uint32 |
| `material_asset` | Optional; conditional as applicable | optional declared PBR material dependency; color and normal retiled into the liquid |

### Conditional requirements

- mode pool requires pool and rejects path; all other modes require path and reject pool.
- material_asset must name declared material dependency.
- Frame rate 1..120; max 5M frame pixels; atlas <=8192.

## Nested authoring operations

### `physical`

density_kg_m3 1..30000 default 1000; viscosity_pa_s 1e-6..1e8 default .001; speed_m_s .001..100 default 1; gravity_m_s2 0..100 default 9.81; cohesion and turbulence 0..1 defaults .5/.25.

**Practice:** Density, dynamic viscosity and speed are independent; only pool mobility uses viscosity/density, path speed is explicit. Gravity affects jet trajectory, not authored fall or pool solver; do not claim physical calibration.

### `appearance`

color and secondary_color sRGB RGB 0..1; opacity .02..1, roughness 0..1, ior 1..3, relief 0..0.3 artistic UV relief; turbulence, foam, crust 0..1; foam_color, crust_color, emission_color RGB 0..1; emission_strength 0..32 linear multiplier; absorption_rgb_m_inv RGB 0..100; texture_mix 0..1; pattern_scale and flow_stretch integer 1..4. See reference for defaults. breakup 0..0.95 and displacement_m 0..1 are path-only, default 0. breakup_mode: patches (default) or coherent longitudinal bands, path only when breakup is active.

**Practice:** Tune opacity, dielectric roughness and absorption separately from emission. Use crust and foam as surface artwork; avoid double application of baked colors. For opaque hot liquid use opacity 1; for clear liquid test scene-depth refraction in target.

### `path`

width_m .002..100, depth_m .001..100 required. channel/fall points 2..64 XYZ; jet origin, direction, flight_s .03..5. Optional profile [[t,width,depth],...] positive dimensions spanning normalized 0..1; steps 4..256, sides 6..64, up XYZ; channel edge_wave 0..0.3. Optional section {skew} on channel, or {lobes,relief,twist_turns} on fall/jet. Tube lobes need at least eight sides per lobe.

**Practice:** Author smooth distinct points in metres and enough room for bends. Fluid paths are prescribed, not terrain-following; jet trajectory is ballistic, organic curve sample density affects shape. Inspect curve and frames.

### `pool`

extent_m XZ, inflow_m3_s 0..100, capacity_m3, max_depth_m required. Source/drain normalized UV and compact support radius in m; optional inflow_until_s, drain_m3_s, mobility_m2_s, slope XZ, boundary rectangle/ellipse/polygon; polygon_uv required only for polygon. Starts dry. physical_normals: optional metric gradient for the exported depth contribution to normals. Decoded footprints are tracked independently from alpha. Optional obstacles_uv: up to 32 solid polygons in normalized UV; bed_m: finite size×size elevation grid in metres; spill_policy: local (default) or redistribute to adjacent unblocked capacity before overflow.

**Practice:** Set extent, allowed boundary and depth before capacity; rates in m³/s, source/drain radius must hit grid cells. Check ledger and quantized depth; hold final state, don't loop growing spill.

### `splash`

count 1..128, rate_per_s .1..10000, radius_m .0001..1, speed_m_s .01..100, direction XYZ, spread_deg 0..85, lifetime_s .05..10, drag 0..20; origin source/sink or XYZ. Samples are advisory emitter inputs, not coupled to pool volume. schedule transport on paths uses count per period and optional normalized phase, plus optional 2..32 trajectory_samples. Initial batch remains the default. Free flight uses gravity and linear drag.

**Practice:** Set emitter position and direction from source/sink or explicit metres; tune spread, radius, rate and lifetime independently; droplets are advisory samples, not volume-coupled particles. Test runtime collisions yourself.


## Choosing specific operations

**`channel`:** Use prescribed centreline for persistent open surface. Set width/depth/profile and explicit speed, frame up vector, periodic atlas; no terrain seeking or conservation solver.

**`fall`:** Use prescribed centreline and elliptical tube with full diameters; gravity is metadata here. For changing free fall use jet or engine solver; inspect cap/sink placement.

**`jet`:** Use ballistic origin/direction/speed/gravity/flight time; width/depth may vary as art control. Breakup is alpha artwork, not physical collision or pressure.

**`pool`:** Use finite offline cache for accumulation; set inflow, depth, capacity and slope, source/drain radius, valid boundary; hold last sample. For live changing rates or obstacles use runtime fluid system.

**`boundary.rectangle`:** Use for axis-aligned allowed pool extent; verify cell area/capacity and source/drain fit.

**`boundary.ellipse`:** Use bounded curved mask; boundary area differs from rectangular extent; capacity must fit actual allowed area.

**`boundary.polygon`:** Use normalized UV polygon for irregular static allowed area; inspect grid mask and compact source/drain support; no dynamic obstacle solver.

**`breakup`:** Use coherent opacity modulation for a visible broken stream, not physical fragmentation. Check blend/sorting and use droplet samples only if wanted.

**`displacement`:** Decode signed 16-bit ripple with documented amplitude; use adequate subdivision, don't displace unadapted proxy and claim correct fluid thickness.

**`flow_decode`:** Sample linear RG and decode (2*sample-1)*scale; +V downstream path, +X/+Z pool axes; do not scroll an already animated atlas twice.

**`emission_decode`:** Decode isolated sRGB tint once, then multiply by emission_strength; don't multiply by mask B a second time; HDR is target shader responsibility.

**`shader_setup`:** Use optional Fresnel/refraction/absorption for translucent dielectric, opaque rough lit base plus emission for hot fluid. Respect straight alpha, tile-local filtering and map color spaces; no supplied engine shader.


## Reproducible starting point

Use the bundled manifest.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "fluid_sample",
      "kind": "fluid.compose",
      "params": {
        "mode": "channel",
        "size": 48,
        "frames": 8,
        "columns": 4,
        "duration_s": 1,
        "physical": {
          "speed_m_s": 0.3
        },
        "path": {
          "points": [
            [
              0,
              0,
              0
            ],
            [
              0.6,
              0,
              0.1
            ],
            [
              1,
              0.02,
              0.4
            ]
          ],
          "width_m": 0.2,
          "depth_m": 0.035
        }
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/fluid_catalog.json --out output/liquid --quality-report
```

**Review:** Use fluid-inspect, audit, and quality-report. Inspect liquid.gif, flow/depth map layout, mass ledger, and target-engine shader integration.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
