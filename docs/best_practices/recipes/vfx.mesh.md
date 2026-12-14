# vfx.mesh — Best practices

Static UV-mapped ring or planar ribbon substrate, GLB.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VFX.md) · [source](../../../amt/vfx_mesh.py)

## Decision and authoring strategy

**Use when:** Author spatial ring or planar ribbon-like effect geometry where billboard is insufficient.

**Limitations:** Not particles, collision volume or finished dynamic shader.

**Parameter strategy:** Set width/radius/segments or path points to actual spatial scale; select alpha color intentionally.

**Acceptance checks:** Inspect winding, UV flow, transparency sorting and camera angles.

**Alternatives and composition:** vfx.compose for image effects; model.compose for arbitrary geometry; target shader for runtime animation.

## Actual interface

**Outputs:** GLB

**Limits:** Open static mesh with placeholder material, not collision or shader runtime.

| Parameter | Presence/default | Contract |
|---|---|---|
| `style` | Required | ring/ribbon |
| `radius` | Optional; `1` | m (direct bound: number 0.01–100) |
| `width` | Optional; `0.15` | m (direct bound: number 0.001–100) |
| `segments` | Optional; `64` | 8..256 (direct bound: integer 8–256) |
| `points` | Optional; `[[-1,0],[0,0.25],[1,0]]` | 2..256 XY metre points for ribbon |
| `color` | Optional; `[0.6,0.8,1,0.65]` | RGBA 0..1 (direct bound: vec 0–1) |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "ring",
      "kind": "vfx.mesh",
      "params": {
        "style": "ring",
        "radius": 1.2,
        "width": 0.24,
        "segments": 96
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/vfx_extra.json --ids ring --out output/vfx_mesh
```

**Review:** vfx-preview for flipbooks; inspect/render for mesh; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
