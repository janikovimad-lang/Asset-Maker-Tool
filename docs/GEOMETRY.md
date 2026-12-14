# Collision and geometry

## Collision radius

Use `particles.advance(p, dt, target=mesh, radius=.02, max_hits=4)` for a radius in metres. Supply a constant, per-particle array, ParticleSet callback or radius attribute. Sprite size is independent. A callback runs once at the start of the step. Zero radius with one hit gives point contact. With repeated hits, motion stops at the last contact when the budget is exhausted.

Start outside the collider. Planes are one-sided. Mesh tests cover both sides, edges and vertices and can be costly on dense meshes. Sampled signed distances may miss thin barriers. For a custom collision function with positive radius, accept radius as the fourth argument. Return distance travelled by the centre and a unit normal, or None.

Contact events carry position on the surface, center and collision_radius. Choose the visible footprint separately.

## Geometry

- planar.triangulate(rings, normal) fills nested planar loops by depth parity. Use XYZ points without repeating the first point. Avoid touching or crossing rings and thin ambiguous regions.
- fracture.split accepts multiple sections and holes. atelier.panel supports concavity and holes with zero inset and bevel. Use convex input for rounding, inset and Voronoi partitioning.
- planar.repair(mesh) merges near-coincident positions while preserving UV seams. Use returned face IDs to filter slots. Check remaining holes and self-intersections.
- planar.voxelize(clean, .02) approximates a closed mesh with a signed field of up to four million samples. Sub-cell features may disappear. planar.convex_cells(f) approximates occupancy with disjoint boxes.
- Construct Volume(f, f.spacing[0], origin=f.origin) for editing. Extract mesh(key) for initial keys and pop_dirty() after changes. Rebuild UV and material assignments after conversion.
