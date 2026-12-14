# texture.bake_normal — Best practices

Blender Cycles selected-to-active tangent normal bake from aligned static high/low GLB meshes.

**Role:** Source-driven / processing. **Backends:** blender_executable.

**Technical reference:** [feature documentation](../../MESH_TOOLS.md) · [source](../../../amt/modeling_backend.py)

## Decision and authoring strategy

**Use when:** Transfer geometric detail from aligned high to low static mesh.

**Limitations:** Avoid with overlapped low UVs, misaligned models or unavailable Blender.

**Parameter strategy:** Keep matching world frames; choose ray_distance/cage to reach high surface without crossing nearby parts; leave margin.

**Acceptance checks:** Check missed rays, seams, hard edges and tangent convention on low mesh in target.

**Alternatives and composition:** External baking for complex cages; material.compose for procedural normal unrelated to high mesh.

## Actual interface

**Outputs:** Tangent-space normal PNG

**Limits:** Requires Blender Cycles; no automatic retopology or guaranteed ray coverage.

| Parameter | Presence/default | Contract |
|---|---|---|
| `high` | Required | local high-poly GLB |
| `low` | Required | local UV-mapped low-poly GLB |
| `license` | Required | required |
| `size` | Optional; `512` | power of two 64..2048 (direct bound: integer 64–2048) |
| `ray_distance` | Required | m (direct bound: number 1e-05–10) |
| `cage_extrusion` | Optional; `0.005` | m (direct bound: number 0–10) |
| `margin` | Optional; `8` | pixels (direct bound: integer 1–32) |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder. Replace blender with the installed executable.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "baked_normal",
      "kind": "texture.bake_normal",
      "params": {
        "high": "high.glb",
        "low": "low.glb",
        "license": "AMT procedural example",
        "ray_distance": 0.2,
        "cage_extrusion": 0.03,
        "size": 256
      }
    }
  ]
}
```

Setup (only if needed):
```sh
blender --background --python examples/bake_source.py -- examples
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/modeling_blender.json --ids baked_normal --out output/texture_bake_normal
```

**Review:** review maps and compare pixels/normal direction; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
