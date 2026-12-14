"""Generate a fresh offline Godot project. Run with python -m examples.godot_demo DIRECTORY."""

from pathlib import Path
import sys
import numpy as np
from amt import geometry, relations, diagnostics, foley, forces, godot


def build(path):
    root = Path(path)
    root.mkdir(parents=True, exist_ok=False)
    bodies = relations.arrange(
        {
            "plinth": geometry.box([2, 0.18, 2], 0.02),
            "core": geometry.cylinder(0.22, 0.3),
        },
        [dict(op="flush", part="core", target="plinth", axis="y")],
    )
    check = relations.joint(bodies["core"], bodies["plinth"])
    if not check["ok"]:
        raise ValueError(check)
    field = forces.field(
        dict(kind="vortex", radius=2, strength=3),
        dict(kind="radial", center=[0, 0.6, 0], radius=2, strength=-2),
    )
    rng = np.random.default_rng(42)
    start = rng.normal(size=(512, 3)) * [0.16, 0.06, 0.16] + [0, 0.53, 0]
    frames = forces.cache(
        field,
        start,
        rng.normal(size=start.shape) * 0.35 + [0, 1.3, 0],
        1.6,
        fps=40,
        substeps=2,
    )
    godot.publish(
        root / "bridge",
        parts=bodies,
        materials={
            "plinth": {"color": [0.12, 0.25, 0.35]},
            "core": {"color": [0.8, 0.47, 0.12], "metallic": 0.48},
        },
        forces=field,
        grid=forces.bake(field, [-2] * 3, [2] * 3, [16] * 3),
        cache=frames,
        extra={"contact": check, "sound": foley.contact("brass", "wood", duration=0.8)},
    )
    (root / "project.godot").write_text("""config_version=5
[application]
config/name="AMT Bridge"
run/main_scene="res://main.tscn"
[rendering]
renderer/rendering_method="gl_compatibility"
""")
    (root / "main.tscn").write_text("""[gd_scene format=3]
[ext_resource type="Script" path="res://show.gd" id="1"]
[node name="Example" type="Node3D"]
script = ExtResource("1")
[node name="Camera" type="Camera3D" parent="."]
position = Vector3(0, 2.2, 4)
rotation_degrees = Vector3(-17, 0, 0)
[node name="Key" type="DirectionalLight3D" parent="."]
rotation_degrees = Vector3(-47, -38, 0)
""")
    (root / "show.gd").write_text("""extends Node3D
const B=preload("res://bridge/amt_bridge.gd")
func _ready():
 var bundle=B.read_runtime("res://bridge/bridge.json")
 var assembly=B.make_assembly(bundle.assembly)
 add_child(assembly)
 var dot=SphereMesh.new()
 dot.radial_segments=8
 dot.rings=4
 dot.radius=0.018
 dot.height=0.036
 var glow=StandardMaterial3D.new()
 glow.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
 glow.albedo_color=Color("f3bb6a")
 dot.material=glow
 var player=B.particle_player(bundle.cache,dot)
 add_child(player)
 var audio=AudioStreamPlayer.new()
 add_child(audio)
 audio.stream=B.audio_stream(bundle.sound)
 audio.play()
 print("AMT demo ",assembly.get_child_count()," parts / ",player.multimesh.instance_count," particles")
""")
    (root / "export_presets.cfg").write_text("""[preset.0]
name="Windows Desktop"
platform="Windows Desktop"
runnable=true
export_filter="all_resources"
include_filter="bridge/runtime.bin,bridge/bridge.json,bridge/amt_bridge.gdshaderinc"
exclude_filter=""
[preset.0.options]
binary_format/architecture="x86_64"
""")
    print(
        diagnostics.inspect(root / "bridge")["status"],
        godot.preflight(root, root / "bridge"),
    )


if __name__ == "__main__":
    build(sys.argv[1])
