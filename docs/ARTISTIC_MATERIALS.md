# Authoring materials

## Start with an editable base

Choose an initial surface, physical repeat size and seed. Separate large material structure from small surface detail so that each can be revised independently.

```json
{
  "schema": 1,
  "assets": [{
    "id": "enamel",
    "kind": "material.compose",
    "params": {
      "tile_m": 0.32,
      "base": {
        "detail": {
          "style": "painted_metal",
          "color": [0.09, 0.3, 0.34],
          "wear": 0.36,
          "relief_mm": 0.34
        }
      }
    }
  }]
}
```

base.detail uses the material.detail controls, including size, seed and tile_m. Try rusted_steel, plaster, asphalt, cobblestone, ceramic_tiles, wood_planks or slate. Check supported parameters with `python -m amt describe material.detail`.

## Build a surface from fields

| Field | Controls and uses |
|---|---|
| blocks | Pitch, row offset, joint width and edge transition. Separate face, variation and relief. |
| weave | Thread pitch, width and alternating warp and weft. Use coverage and relief independently. |
| marks | Length, width, count, orientation and scatter of marks in physical units. |
| cells, remap, combine | Isolate cell edges, tune their width and combine with local masks. |
| bands, noise | Add periodic patterns and controlled directional distortion. |
| image | Import a licensed local 8-bit or 16-bit grayscale map and retain its source hash. |

Use [0,1] fields for masks. Choose additive height for small detail and replacement where a layer changes the underlying surface. Inspect combinations in both flat and grazing light.

## Scale and transfer

Keep tile_m and texel_m consistent. Inspect asset.json for exported map roles. Distinguish surface opacity from the strength of a layer. Check the cutoff when using MASK. A color image and a data map need different decoding even when they share coordinates.

## Check the actual maps

```sh
python -m amt deliver examples/artistic_materials.json --out material-review --quality-report
python -m amt material-preview material-review/build/assets/enamel_worn --out preview-enamel.png --shape sphere --repeats 2
python -m amt material-preview material-review/build/assets/fired_blocks --out preview-joints.png --shape plane --repeats 2 --light-angle 105
python -m amt material-preview material-review/build/assets/woven_canvas --out preview-fabric.png --shape plane --resolution 440
```

material-preview requires Blender. Compare the exported normal, roughness and height maps at the intended viewing distance. Strong relief can hide a well-defined pattern.
