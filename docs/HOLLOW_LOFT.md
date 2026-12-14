# Hollow lofts

Add wall_m to a loft definition in model.compose to produce a through shell.

```json
{
  "geometry": {
    "shape": "loft",
    "outline": [[-0.18, -0.12], [0.18, -0.12], [0.18, 0.12], [-0.18, 0.12]],
    "wall_m": 0.012,
    "corner_cut": 0.40,
    "sections": [
      {"y": 0.0, "wall_m": 0.017, "socket": "inlet"},
      {"y": 0.3, "scale": [0.8, 0.9], "offset": [0.06, 0.0], "rotation": 12},
      {"y": 0.45, "scale": [0.75, 0.88], "offset": [0.14, 0.0], "rotation": 20, "socket": "outlet"}
    ]
  },
  "material": "paint",
  "slots": {"inner": "steel", "top": "steel", "bottom": "rubber"}
}
```

geometry.wall_m sets thickness in metres from 0.00001 to 1000. sections[].wall_m overrides it at one section. Missing entries use the geometry default. Intermediate thickness follows the loft interpolation mode.

The side slot or named bands control the outside. inner covers the inward-facing wall with independent UVs. bottom and top cover the rims. Sockets keep the section orientation.

Use a simple convex outline. Excess thickness collapses an inner section and produces an error at the affected height. Try a thinner wall, a larger corner radius or a different outline. Check the narrowest section after changing the taper.

## Verification

```sh
python -m amt describe model.compose
python -m amt deliver examples/hollow_lofts.json --out output/hollow_lofts
python -m unittest discover -s tests -p '*loft.py' -v
```

Compare solid and hollow examples in section view. Check both rims, winding, inner UVs and attachment frames. For side openings consider model.solid.
