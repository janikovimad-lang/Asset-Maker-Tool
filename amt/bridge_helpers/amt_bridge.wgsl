// Stateless WGSL helpers, no binding slots or pipeline policy.
// Map UV into a frame with half-texel inset and optional repetition.
fn amt_atlas_uv(uv: vec2<f32>, rect: vec4<f32>, atlas_size: vec2<f32>, repeat_uv: bool) -> vec2<f32> {
    let local = select(clamp(uv, vec2<f32>(0.0), vec2<f32>(1.0)), fract(uv), repeat_uv);
    return (rect.xy + vec2<f32>(0.5) + local * (rect.zw - vec2<f32>(1.0))) / atlas_size;
}
// Reconstruct a unit scalar from high and low linear texture bytes.
fn amt_packed16(rg: vec2<f32>) -> f32 { return dot(rg, vec2<f32>(65280.0,255.0)) / 65535.0; }
// Decode a scaled scalar sample with additive offset.
fn amt_scalar(unorm_value: f32, offset: f32, scale: f32) -> f32 { return offset + unorm_value * scale; }
// Restore signed flow velocity from a normalized RG sample.
fn amt_velocity(rg: vec2<f32>, scale: f32) -> vec2<f32> { return (2.0 * rg - vec2<f32>(1.0)) * scale; }
// Predict particle centre with constant velocity over dt seconds.
fn amt_particle_center(p: vec3<f32>, velocity: vec3<f32>, dt: f32) -> vec3<f32> { return p + velocity * dt; }
// Accumulate resisted load into a damage fraction capped at one.
fn amt_damage(old: f32, load: f32, resistance: f32, protect: f32) -> f32 { return min(1.0, old + load * (1.0-protect) / resistance); }
