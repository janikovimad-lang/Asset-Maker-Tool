# Spatial composition

Use `python -m amt layout tools --compact`, `python -m amt layout help solve` or `python -m amt find "wall"`. Run `python -m examples.layout` for a complete example.

## Placement

```python
from amt import layout as L

zone = L.Box((0, 0, 0), (6, 3, 4))
table = L.attach(zone, (1.4, .75, .8), "floor", asset="table")
cup = L.on(table, (.09, .12, .09), uv=(.2, .5), parent="table")
panel = L.against(zone, (1, .6, .05), "inner_left")
row = L.along(zone, (.8, 1, .4), 4, "inner_back")
light = L.attach(zone, (.4, .2, .4), "ceiling")
```

Each placement function computes a candidate. Use cup.place(mesh) to apply a placement and L.bounds(mesh).size() to measure the source. Keep all dimensions in metres.

- Use on for a supporting surface and under(shelf, size) for the underside.
- Use against(wall, size, "front") for an exterior face. For the inside of a zone use against(zone, size, "inner_left", uv=(.5, 0)).
- Generate alternatives with sites(zone, size, "floor", grid=(5, 3)). Reserve approach space as well as the object footprint.

## Zones and access

divide(zone, "x", [2,3,1], gap=0) partitions space by relative weights. Use adjacent(zones, width) for potential links and reachable(zone, start, end, obstacles, width, height) for clearance along a route. Check visible separately. A sight line does not guarantee passage.

## Constraint search

Supply candidate functions taking (scene, rng). solve accepts tasks, seed, zone, blocked and fixed placements. Use check(key, box, scene) for local rules, accept(scene) for complete layouts and score(key, box, scene) for preferences. Put dependencies before their consumers. Set a finite search budget and inspect the trace when no layout is found.

## Repeatability and diversity

Derive independent streams with stream(seed, "zone", zone_id, "finish") or subseed. Use weighted(items, weights, rng) and exclude repeated variants where appropriate. Compare fingerprint(scene) values to detect duplicate solutions. Distinct seeds can converge on the same valid arrangement.

## Precision and delivery

Bounds are an approximation. Use joinery.contact and joinery.fit on real meshes before final placement. Serialize result["trace"] for debugging and export resolved transforms when target engines use different random generators.
