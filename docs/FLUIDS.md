# Fluid Authoring System

AMT authors liquid assets offline. It does not supply a game runtime, engine shader, live fluid simulation or physics solver. The same recipe works with arbitrary density, viscosity, color, emission, path and source/sink definitions. Density (kg/m³), dynamic viscosity (Pa·s) and velocity (m/s) are separate. High density does not imply slow motion. Dynamic viscosity divided by density gives kinematic viscosity (m²/s); only the approximate pool mobility uses this ratio. Path velocity is explicitly authored.

## Commands

`python -m amt describe fluid.compose` exposes the machine-readable contract.

`python -m amt deliver examples/fluids.json --out output/fluids --quality-report`

`python -m amt fluid-inspect output/fluids/build/assets/bounded_spill`

The selected ZIP includes all production maps, GLB, integration manifest and optional emitter data. Diagnostic GIFs are separate in `quality/`. No external dependencies beyond existing NumPy, SciPy, Pillow.

## Modes and physical meanings

- `channel`: prescribed 3D centreline spline and crowned open surface. Set `path.points` XYZ metres, `width_m` full width and `depth_m` centre surface height. Optional profile `[normalized path parameter, full width, depth]` from 0 to 1, `steps` 4..256, `sides` 6..64, `up` XYZ frame reference, `edge_wave` 0..0.3 (default .06). Path does not find terrain or solve a hydraulic gradient. Source/sink at ends. Slow/high-viscosity flows use explicitly slow speed and authored cohesion/width.
- `fall`: prescribed 3D centreline and elliptical tube. Width/depth are full diameters; same profile and frame options without edge_wave. Gravity is an integration parameter, not used to derive this authored path. End caps are static geometry, not animated volume boundaries.
- `jet`: ballistic centreline from `origin` (default [0,0,0]), normalized `direction` (default [1,0,0]), speed and gravity; `flight_s` .03..5 (default .6). Uses elliptical sweep and optional width/depth profile. No collision, pressure solver, automatic jet breakup or drag on main centreline. Optional droplets can start at source, sink or explicit XYZ. Choose multiple assets for multiple emitters. No engine-specific code.
- `pool`: starts dry, offline height diffusion on a bounded XZ grid. `extent_m` [X,Z] .05..100; `inflow_m3_s` and `capacity_m3`, `max_depth_m` required. `source_uv` [0..1] default [.5,.5], compact-support source radius default 7% of smaller extent; `inflow_until_s` default beyond cache, `drain_m3_s` default 0, `drain_uv` default source, `drain_radius_m` default source radius. `boundary` rectangle (default), ellipse, or polygon (3..64 normalized `polygon_uv` vertices). `slope` [dY/dX,dY/dZ] default [0,0], `mobility_m2_s` 1e-6..10 default .03. Capacity may not exceed allowed area × max depth. Explicit overflow accounts for local depth clipping and global capacity removal; excess is not hidden. Pairwise transfer is conservative and positivity-limited. No momentum, surface tension, contact angle, dynamic obstacles, fluid coupling or physically calibrated mobility. Physical gravity/speed do not alter pool solver; mobility, viscosity/density, slope and rates do. The pool plane is an integration proxy; use decoded height plus the specified slope for displacement/ground alignment. End state holds; do not loop an accumulating pool. If source/drain radius misses all grid centres, increase radius/resolution.

Physical defaults: density 1000, dynamic viscosity .001, speed 1, gravity 9.81, cohesion .5, turbulence .25. Cohesion and turbulence adjust appearance detail; neither is a calibrated constitutive model. Path nominal flux is section × authored speed, not an actual conservation measurement; varying profiles and the ballistic centreline are art controls.

## Appearance

`appearance` overrides arbitrary sRGB `color` [.08,.32,.42], `secondary_color` [.26,.55,.65], `opacity` .65, `roughness` .12, `ior` 1.333, UV-space `relief` .045, `turbulence` .55, `foam` .15, `foam_color` [.85,.94,1], `crust` 0, `crust_color` [.045,.035,.025], `emission_color` [1,.3,.04], `emission_strength` 0 (linear gain up to 32), `absorption_rgb_m_inv` [.3,.12,.08], `pattern_scale` 1 and `flow_stretch` 1 (integers 1..4), `texture_mix` .5. `breakup` 0..0.95 (default 0, paths only) modulates alpha with coherent structure; this is artwork, not physical breakup. `displacement_m` 0..1 (default 0, paths only) exports an optional signed 16-bit ripple atlas, centered at .5 and scaled by the specified amplitude. Foam and crust are procedural masks, not physical bubbles or thermal solidification. Emission color is encoded LDR separately; target shader can apply HDR gain. This does not imply actual emitted lighting in engine. The optional `material_asset` consumes a declared material's basecolor and normal maps, retiles them to liquid UV, and blends with authored structure. Other PBR inputs are not inherited; use appearance controls. User may choose their own texture design without using a fixed preset.

## Integration manifest (schema 1)

`integration.json` is a compact portable contract with `physical`, `appearance`, `material_source`, `mesh`, `maps`, frame rectangles, sample times, `motion`, optional `splash`, and `shader_setup`. Coordinates are metres Y-up, +V downstream for channel/fall/jet; pool UV axes +X/+Z. Each atlas shares identical top-left pixel rectangles and padding. No implicit engine axis, alpha or gamma conversion. `atlas.png` is unlit sRGB base color with straight alpha. `normal.png`, `masks.png` and `flow.png` are linear data. Masks: R foam, G crust, B emission weight; foam and crust are already baked into basecolor. `emission.png` (optional) is isolated sRGB tint, multiply after decoding by appearance.emission_strength; do not multiply by mask B a second time. `ripple.png` (optional path displacement) is uint16 linear; decode `(sample/65535*2-1)*amplitude_m`. Use on a sufficiently subdivided surface, not as a physical fluid boundary. `height.png` (pool only) is uint16 depth, decode using `scale_m`. Flow RG encodes signed components with `(sample * 2 - 1) * scale_m_s` where sample is normalized linear channel; B encodes magnitude relative to sqrt(2)*scale. Pool flow is the last substep's approximate cell transport, not a velocity field certified for physics. Path flow is constant authored downstream speed. Both maps use the same frame rectangles.

Path period = duration_s, physical longitudinal texture tile length = speed × period. Use fractional local UV before atlas sampling (wrap U,V; edge seam is periodic), clamp pool UV. Sample frames at `fps` and interpolate decoded neighboring frames; frame N wraps to 0 only for path. Pool sample span = duration_s, final sample at duration_s, hold it thereafter. Alpha ramps with depth up to 1 mm in pool. A material sampler must use tile-local filtering and not bleed into adjacent tiles; avoid global mip generation without appropriate per-frame gutters. The static GLB intentionally has only a simple proxy material; assign your own liquid shader, not just an unmodified GLB. Use the actual mesh UVs and tangent basis; invert normal Y if needed by target engine.

### Recommended engine-neutral shader algorithm (not executable runtime)

```
localUV = path ? fract(meshUV) : clamp(meshUV, 0, 1)
frame0, frame1, weight = selectFrames(timeSeconds, manifest)
base = interpolate(linearizeSrgb(sampleColor(frame0, localUV)), ...)
normalTS = normalize(interpolate(decodeNormal(frame0, localUV), ...))
normalWorld = tangentBasis * normalTS
foam, crust, emissionWeight = sampleLinearMasks(...)
f0 = ((ior - 1) / (ior + 1))^2
fresnel = f0 + (1 - f0) * (1 - saturate(dot(normalWorld, view)))^5
surfaceReflection = environmentReflection(normalWorld, roughness)
transmission = sceneColorWithRefraction(normalWorld, ior, depth)
transmission *= exp(-absorptionRGB * opticalDepthMetres)
liquid = mix(transmission * base.rgb, surfaceReflection, fresnel)
liquid = mix(liquid, roughLitBaseColor, max(foam, crust))
liquid += decodeSrgb(emissionAtlas) * emissionStrength  // optional, once
// Choose blend/depth policy for target engine; do not double premultiply.
// Pool: decode uint16 height, discard dry pixels, optionally displace a subdivided grid.
```

Actual refraction, reflections, depth sorting, scene collision, particles, continuous inflow, accumulation beyond cache and drain are the host engine's responsibility. The atlas already contains authored advection; do not scroll it again unless deliberately using an alternative static-map workflow. Transparent bodies are not solid PBR metals. For opaque hot liquid use opacity 1, emission plus dielectric roughness, not transparent water shader defaults. For reflective translucent water, use scene depth and reflection/refraction with sensible roughness and absorption. No engine-specific code or mandatory setup. Integration advice is optional; AI chooses.

Optional `splash` exports `droplets.json` (velocity samples, radii, spawn phases, gravity, drag, lifetime and position) and `droplets.png` (eight generic colored droplet sprite variations with padded rects). `count` is sample count, `rate_per_s` suggested emission rate, not measured volume flux. Droplets are not coupled to the main body volume; engine must implement their physical behavior. CPU preview shows sample ballistic paths without collisions; sprites outside the viewing area are clipped, not deleted from data.

## Quality and limits

`fluid-inspect` validates actual exported image layout, normal lengths, flow encoding, mesh count, optional droplets, pool quantized volume and ledger; not file hash verification (use `verify` on build). `audit` performs the same after integrity validation. `quality-report` generates mesh/atlas GIF under approximate lighting, atlas contact sheets and alpha timeline; no real refraction, engine import, dynamic collision or artistic approval. Periodic textures use coherent wrapped fields rather than independent random frames. Temporal color delta is a diagnostic only. Review actual animation in target engine; don't judge quality from a still image. Maximum frame pixel count 5M; atlas edges <=8192; pool work <=90M grid-cell steps.
