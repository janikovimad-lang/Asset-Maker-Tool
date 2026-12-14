// Engine-neutral GLSL ES 3 / Godot shader-compatible functions. No uniforms or material policy.
// Pass metadata-derived atlas size and frame rectangle (top-left xywh, in pixels).
// Map UV into a frame with half-texel inset and optional repetition.
vec2 amt_atlas_uv(vec2 uv, vec4 rect, vec2 atlas_size, bool repeat_uv) {
    vec2 local = repeat_uv ? fract(uv) : clamp(uv, 0.0, 1.0);
    return (rect.xy + vec2(0.5) + local * (rect.zw - vec2(1.0))) / atlas_size;
}
// Linear texture samples only; no color conversion. Do not round interpolated bytes.
// Reconstruct a unit scalar from high and low linear texture bytes.
float amt_packed16(vec2 rg) { return dot(rg, vec2(65280.0, 255.0)) / 65535.0; }
// Decode a scaled scalar sample with additive offset.
float amt_scalar(float unorm_value, float offset, float scale) { return offset + unorm_value * scale; }
// Restore signed flow velocity from a normalized RG sample.
vec2 amt_velocity(vec2 rg, float scale) { return (2.0 * rg - vec2(1.0)) * scale; }
// Predict particle centre with constant velocity over dt seconds.
vec3 amt_particle_center(vec3 p, vec3 velocity, float dt) { return p + velocity * dt; }
// Accumulate resisted load into a damage fraction capped at one.
float amt_damage(float old, float load, float resistance, float protect) { return min(1.0, old + load * (1.0-protect) / resistance); }
