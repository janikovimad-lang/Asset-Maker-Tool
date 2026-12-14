# Artistic modeling

Choose a geometric operation according to what changes along the part.

- Use model.compose with a loft for taper, asymmetry, twist, fluting or a changing section. Add wall_m for a through shell.
- Set an outline per section to transition between shapes. Use path for a curved centreline.
- Set crease on an intermediate section for a sharp shading transition. Use repeat mode path for repeated details along a curve.
- Use model.solid operations and edge_finish for CAD cutouts and edge treatment. For explicit topology use model.mesh.

## Variable outlines and curved paths

```json
{
  "shape": "loft",
  "outline": [[-0.09, -0.06], [0.09, -0.06], [0.09, 0.06], [-0.09, 0.06]],
  "wall_m": 0.008,
  "steps": 16,
  "sections": [
    {"y": 0, "socket": "inlet", "slot": "rim"},
    {"y": 0.13, "crease": true},
    {"y": 1, "outline": [[-0.08,-0.05],[0,-0.08],[0.08,-0.05],[0.08,0.05],[0,0.08],[-0.08,0.05]], "socket": "outlet"}
  ],
  "path": {"points": [[0, 0, 0], [0.09, 0.25, 0], [0.35, 0.42, 0.06]], "reference": [1, 0, 0]}
}
```

A missing sections[].outline falls back to geometry.outline. Check point correspondence and winding before choosing smooth or linear interpolation. Inspect the path.points and reference direction to avoid frame flips. Section offsets and rotations act in the moving frame.

Wall thickness is measured in the section plane. Compare it with the local radius of curvature. Use corner_cut for rounding within the outline and crease for hard shading between bands. Check UV density and sampling at tight bends. For repeated components, choose whether orient should follow the path or preserve a fixed orientation.

## Review variations

```sh
python -m amt describe model.compose
python -m amt deliver examples/artistic_modeling.json --out output/modeling
python -m amt render output/modeling/build/assets/curved_transition/model.glb --out output/transition.png
python -m unittest discover -s tests -p '*loft.py' -v
python -m unittest discover -s tests -p 'test_artistic_modeling.py' -v
```

Compare variants from the same camera and light. Check silhouette, continuity, highlights and material bands. See [loft basics](LOFT.md) and [hollow sections](HOLLOW_LOFT.md).
