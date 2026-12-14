# From selection to finished model

See [planar geometry](GEOMETRY.md) for triangulation and repair. Mesh, Field and Surface provide complementary representations of shape, spatial samples and appearance.

## Find a small working set

```sh
python -m amt geometry tools --compact
python -m amt material tools --compact
python -m amt find "connect two different outlines"
python -m amt geometry help contact
python -m amt describe amt.joinery.fit --brief
python -m examples.radio output/radio
python -m amt geometry preview output/radio/radio.glb --out output/clay.png --mode clay --views perspective front
```

Run the commands from the extracted root. Use exact IDs to inspect input types and coordinate conventions.

## 1. Select and export a part

```python
from amt import atelier as g, joinery as j, patina as p, lookdev
from amt.geometry import box
from amt.glb import Writer

case = box([.32, .20, .12])
front = g.select(case, normal=[0, 0, 1], tolerance=2)
outline = front.boundary()[0]
edited = g.panel(front, inset=.012, depth=-.008, bevel=.002)
definition = {"geometry": g.geometry_spec(edited)}
lookdev.render(edited, "output/panel.png", mode="clay")
```

- select filters faces by geometry. Inspect Selection.faces, vertices and edges. Use combine for set operations, grow for neighbourhoods, weights for falloff and boundary for outlines.
- panel supports a convex region with inset and bevel. For concave outlines and holes, set both to zero.
- deform changes selected geometry. Use split(selection) to extract a region and merge(meshes) to collect parts. Check winding and boundaries after shell or trim.
- geometry_spec(mesh, slots) prepares a model.compose definition. Keep face slots synchronized with triangles.

## 2. Inspect contact before fitting

```python
from amt import joinery as j
from amt.geometry import box, rotation_xyz

floor = box([1,.1,1]).moved([0,-.05,0])
plate = box([.2,.04,.1]).moved([.1,.02,0])
tilted = plate.rotated(rotation_xyz([0,0,3]))
print(j.contact(tilted,floor))
aligned = j.fit(tilted,floor,mode="flush")
print(j.contact(aligned,floor))
```

contact measures the designated region. Restrict it with region=g.select(...) when only a mounting patch should touch. fit returns a new mesh. Choose seat, flush or conform according to which vertices may move. Use fit_inside for volume limits and gap_map for directional distances.

diagnose(parts,links) reports assembly issues. Review proposed edits before apply_fixes(parts,approved). Recheck against the full scene and use [protected volumes](ASSEMBLY-BRIDGE.md) for cavities.

## 3. Build from outlines

Use section(mesh,point,normal) or intersection(mesh,target), then chains(segments) to order curves. Use path for routes on a surface and between for a connector profile. Check transported frames before sweeping with a chosen up vector, closure and caps. Use bridge or transition to join outlines. repeat supports named placements and overrides.

## 4. Derive material data

```python
from amt import atelier as g, patina as p, lookdev
from amt.geometry import box
from amt.glb import Writer

part = box([.4,.2,.3], bevel=.005)
mapped = p.atlas(part)
samples = p.bake(mapped, 256)
d = p.edge_map(part, samples["position"], angle=45, radius=.01)
wear = p.mask(d, 0, .003, invert=True)
layer = p.finish(256, [.035,.21,.2])
layer = p.paint(layer, wear, color=[.55,.37,.18], metallic=.86,
                roughness=.32, height=-.00015)
spec = p.publish(layer, "output/panel_maps", tile=.9)
writer = Writer()
g.add_to(writer, "case", mapped, spec)
writer.write("output/case.glb")
lookdev.render("output/case.glb", "output/case.png")
```

field samples geometry at vertices. Use atlas and bake for local texture coordinates and maps. Derive wear from edge_map, distance or proximity. Use mask and paint for 2D edits, stroke for spatial marks, project for directional application and transfer to reuse existing data.

publish writes maps into a new folder. Use add_to to integrate them into the build. Inspect UV seams, scale and normal orientation.

## 5. Inspect the result

Use lookdev.render from several views and at the intended display size. Inspect the silhouette, contact shadows, material separation and exposed seams. Compare against source dimensions after export.
