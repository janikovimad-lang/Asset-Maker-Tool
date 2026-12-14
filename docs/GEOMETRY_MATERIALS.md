# Materials on geometry

In model.compose, bind a material to the definition or instance. Use slots for individual faces or regions. Override a source binding for instance-specific tint and map strengths. repeat.finishes cycles through material and slot overrides. An empty override leaves the base finish intact.

## Bind a surface

```json
{
  "material": "steel",
  "slots": {
    "cover": {
      "source": "painted_shell",
      "color": [0.85, 0.9, 1, 1],
      "normal_strength": 0.8,
      "require_maps": ["basecolor", "orm", "normal"]
    }
  },
  "regions": [
    {"slot": "cover", "normal": {"axis": [0, 1, 0], "angle_deg": 2}}
  ],
  "uv": {"cover": {"mode": "planar", "axes": "zx"}}
}
```

Supply geometry and add painted_shell to the model dependencies. Check the maps exported by material.detail, material.compose, material.optimize or material.pbr. Use require_maps to enforce required channels.

## Regions and masks

Define regions on the part. Narrow a selection using from_slots, height_m or edge_deg. For model.solid the optional surfaces block groups regions, slots and UV settings. Feed local AO or contact masks into the material as separate data.

## UVs and export

Use existing UVs with scale, offset and rotation_deg or planar projection on axes such as xz. For metric projection, supply tile_m or inherit it from the material. Check tangent direction and handedness on mirrored UVs for slots with normal maps.

The audit reads the actual GLB bindings, image hashes, PBR values, normals, UVs and tangents. Use material_distinct to compare real appearance data and material_matches to enforce an expected binding. Changing a name alone does not establish a different appearance.

```sh
python -m amt deliver examples/geometry_materials.json --out model-review --strict --quality-report
python -m amt render model-review/build/assets/instrument/model.glb --out instrument.png
```

See [model.compose](best_practices/recipes/model.compose.md) and [model.solid](best_practices/recipes/model.solid.md).
