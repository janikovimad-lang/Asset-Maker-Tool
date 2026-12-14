# Assemblies, Foley and portable fields

## Part relationships

`amt.relations.arrange` translates copies of named meshes in one coordinate system. Keep the rules with the dimensions and rerun after changes. Assign at most one rule per part and axis. Cycles, missing parts, conflicts and insufficient space raise errors. Use Joinery to check rotated surfaces after aligning world bounds.

```python
from amt import geometry as g, relations as r, diagnostics as d
parts = {"base": g.box([1,.2,1]), "cap": g.box([.35,.2,.3])}
rules = [
    dict(op="align", axis="x", part="cap", target="base", anchor="center"),
    dict(op="flush", axis="y", part="cap", target="base", side=1)
]
placed = r.arrange(parts, rules)
audit = d.inspect(placed, joints=[dict(source="cap", target="base")])
print(audit["metrics"]["joints"])
```

- align matches min, center or max anchors.
- flush seats opposing faces using side 1 or −1 and a gap.
- between positions a part between left and right neighbours.
- distribute spaces an ordered list of parts.

`amt.relations.joint` checks closed, consistently oriented meshes in metres. Choose required, optional or forbidden contact. penetration_max defaults to zero. Set allowed_faces to target triangle indices or an Atelier selection on that target. Shared edges count. Supply the cavity as protected_volume or reference a named part in an assembly. wall_min sets its minimum clearance from the source.

```python
from amt import geometry as g, relations as r
skin = g.box([1,.1,1])
part = g.box([.1,.2,.1]).moved([0,.148,0])
inside = g.box([.9,.4,.9]).moved([0,-.25,0])
report = r.joint(part, skin, direction=[0,-1,0], penetration_max=.003,
                 protected_volume=inside, wall_min=.09)
assert report["ok"], report
```

Triangle pairs, intersections and oriented solid angles establish contact and containment. Directional probes estimate maximum penetration. Local extremes can escape sampling. Inspect incomplete_probes and allow for a null clearance_m when no candidate lies within range. Wall clearance depends on the supplied reference volume. Each containment test allows 40 million point–triangle pairs. For dense geometry, use a closed local approximation.

`amt.relations.trim` caps and retains the positive side of a plane through a closed convex part. For seating, alignment or surface adaptation, try joinery.fit with seat, flush or conform. Recheck the new mesh. Arbitrary concave Boolean cuts are outside trim's scope.

## Foley

Profiles include steel, aluminum, wood, concrete, glass, rubber, gravel, ceramic, plastic, ice, brass, bronze, porcelain, stone, leather, fabric, paper and sand. They shape spectrum, decay and noise bandwidth. Body dimensions and timing still affect perceived identity. List tools with `python -m amt audio tools --compact`. Pass a Sound such as `foley.contact("ice", "stone", "fracture")` through extra and play it with audio_stream.

## One field description

`amt.forces.field` combines 1–64 uniform, radial or vortex terms. Uniform acceleration follows a normalized axis. Radial terms point away from the centre and vortex terms circle the axis. Negative strength reverses direction. Local terms use quadratic falloff and vanish at their singularity. Use XYZ metres and m/s². Only declarative data travels with the field.

```python
from amt import forces as f, geometry as g, godot, foley
wind = f.field(dict(kind="uniform",strength=-2),
               dict(kind="vortex",axis=[0,1,0],radius=2,strength=8))
positions = [[.2,0,0],[.5,0,0]]
a = f.evaluate(wind, positions)
grid = f.bake(wind, [-2]*3, [2]*3, [32]*3)
cache = f.cache(wind, positions, [0,1,0], 2, fps=30, substeps=2)
code = f.shader(wind, "godot")
godot.publish("bridge", parts={"base":g.box([1,.2,1])},
              materials={"base":{"color":[.4,.6,.8],"metallic":.3}},
              forces=wind, grid=grid, cache=cache,
              extra={"hit":foley.contact("brass","wood")})
```

- `amt.forces.evaluate` returns N × 3 accelerations. Pass a callback such as acceleration=lambda p: f.evaluate(wind,p.position) to particles.simulate.
- `amt.forces.bake` samples inclusive bounds at XYZ counts and stores XYZ vectors in a Z,Y,X,3 Field. Use data_core.export_field for a standalone field.
- `amt.forces.shader` emits amt_force for godot, glsl or wgsl. Insert the source before its caller.
- `amt.forces.cache` uses semi-implicit Euler for a fixed population. It records times, offsets, id and position up to five million samples. For changing counts use runtime.particles on simulation frames. For large populations consider sampling the field live.

## Godot 4

`amt.godot.assembly` exports each shared Mesh once. Map children to parents and use local 4 × 4 matrices with column vectors. Arranged meshes already share a frame. Avoid applying translations twice. Color and emission use triples in [0,1]. Roughness and metallic are scalars.

`amt.godot.publish` writes optional channels through runtime.export into a new directory. Attach this script to a Node3D in the project containing the exported data. Playback requires no Python installation.

```gdscript
extends Node3D
const B = preload("res://bridge/amt_bridge.gd")
func _ready():
    var data = B.read_runtime("res://bridge/bridge.json")
    assert(not data.is_empty())
    add_child(B.make_assembly(data.assembly))
    var dot = SphereMesh.new()
    dot.radius = 0.02
    dot.height = 0.04
    var player = B.particle_player(data.cache, dot)
    add_child(player)
    player.seek(0.5)
```

| Helper | Result |
|---|---|
| `gd.make_mesh` | ArrayMesh with converted winding |
| `gd.make_assembly` | Node3D with shared meshes and optional named material overrides |
| `gd.acceleration` | Acceleration at a query point |
| `gd.advance_particles` | CPU step mutating two PackedVector3Array buffers. Match the time step for comparable paths. |
| `gd.vector_texture` | RGBF ImageTexture3D. Sample texel centres at (index + 0.5) / count. |
| `gd.particle_player` | MultiMeshInstance3D sized for the largest frame. Set paused, speed and repeat or call seek in seconds. Playback uses discrete positions without cached colors or rotations. |

Include bridge/bridge.json, bridge/runtime.bin and bridge/amt_bridge.gdshaderinc in export filters. Use godot.preflight and godot.check_pack with a trusted pack. The host supplies shader integration.

## Catalogue maintenance

Inspect required inputs, families, source_evidence and potential writes via discovery.contract. Undeclared side effects remain marked not_declared. Update scripts/contracts.py, tests/catalog.json, tests/test_release_gate.py, examples and regression coverage together. Reindex before running pytest.

## Runnable demo

Run `python -m examples.godot_demo ../demo` with a fresh folder and open project.godot in Godot 4.7.2. The demo exports two parts, 512 particles, audio, a field, samples, shader source and cached playback. For live simulation use advance_particles or a GPU implementation.

## Multiple platforms

`amt.runtime.multiplatform` packs data once and copies the binary to independent target folders. The optional force argument reserves the force key. JavaScript receives the expression. Godot, WebGL and WebGPU also receive an amt_force function. Supply positions in the same frame and units.

```python
from amt import runtime, geometry, forces, diagnostics
field = forces.field({"kind":"uniform","strength":-9.81})
report = runtime.multiplatform("dist-demo", {"shape": geometry.box([1,2,1])},
                               targets=["godot","webgpu"], force=field)
assert diagnostics.inspect("dist-demo")["status"] == "ok"
```

Omit targets to include all four platforms. Deploy the entire target folder. Keep platforms.json at the root for batch verification. Hash and range checks assume a trusted manifest and do not compile shaders. Choose a new destination.
