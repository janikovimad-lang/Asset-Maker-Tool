# Profile loft

Set geometry.shape to loft in model.compose. Use a series of sections to define a solid with a changing silhouette.

## Minimal definition

```json
{
  "geometry": {
    "shape": "loft",
    "outline": [[-0.1, -0.06], [0.1, -0.06], [0.1, 0.06], [-0.1, 0.06]],
    "sections": [
      {"y": 0.0, "socket": "foot", "slot": "trim"},
      {"y": 0.03, "scale": [1.05, 1.05]},
      {"y": 0.32, "scale": [0.6, 0.75], "offset": [0.12, -0.02], "rotation": 25, "socket": "mount"}
    ],
    "corner_cut": 0.24
  },
  "material": "paint",
  "slots": {"trim": "steel", "top": "steel"}
}
```

| Parameter | Meaning |
|---|---|
| outline | 3–32 [x,z] points in metres. Omit the repeated closing point. |
| sections | 2–32 sections in increasing y order. |
| scale | A pair of positive dimensionless factors. |
| offset | Translation in metres after scaling and rotation. Default [0,0]. |
| rotation | Degrees about +Y from −720 to 720. Interpolation follows the specified twist. |
| slot | Material from this section to the next. Default side. Caps use bottom and top. |
| socket | Named local section origin with translation and rotation. +Y follows the loft axis. |
| interpolation | Shape-preserving cubic smooth or piecewise linear. Default smooth. |
| steps | Minimum 1–64 subdivisions per band, default 8. Add samples for large twists. |
| corner_cut | Quadratic rounding as a fraction of the shorter adjoining edge, 0–0.45. Zero retains sharp corners. |
| corner_segments | 2–7 samples for the rounded corner, default 4. |
| tile_m | UV repeat in metres, 0.001–1000. Side U follows initial perimeter and V follows height. Caps have planar UVs. |

Use extrude for a constant cross-section or lathe for rotational symmetry. Add a narrow band for a lip or material transition. Corner rounding acts in the outline plane. Inspect the hard cap edge separately. Stay within 250,000 triangles before instancing.

## Examples and checks

```sh
python -m amt describe model.compose
python -m amt deliver examples/artistic_lofts.json --out output/lofts
python -m unittest discover -s tests -p test_loft.py -v
```

Compare silhouettes from several views. Check UV density on narrow bands, socket alignment and possible intersections under extreme twist. See [curved paths](ARTISTIC_MODELING.md) and [hollow profiles](HOLLOW_LOFT.md).
