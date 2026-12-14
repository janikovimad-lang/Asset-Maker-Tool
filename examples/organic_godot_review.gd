# Run inside an empty Godot project with canopy_fused.glb, flex_motion.glb,
# and the AMT flex_motion motion_report.json after a standard GLB import.
extends SceneTree

var issues: Array[String] = []

func _initialize() -> void:
    call_deferred("_run")

func require_that(value: bool, message: String) -> void:
    if not value:
        issues.append(message)

func _run() -> void:
    var canopy = load("res://canopy_fused.glb").instantiate()
    root.add_child(canopy)
    var leaves := 0
    var library := {}
    for node in canopy.find_children("blade_*", "MeshInstance3D", true, false):
        leaves += 1
        library[node.mesh.get_instance_id()] = true
    require_that(leaves == 300 and library.size() < leaves, "Instanced leaves or shared mesh resources missing")
    require_that(canopy.find_child("canopy_wood", true, false) is MeshInstance3D, "Missing fused wood mesh")
    var importer := GLTFDocument.new()
    var state := GLTFState.new()
    require_that(importer.append_from_file("res://flex_motion.glb",state)==OK,"GLTFDocument import failed")
    var direct: Dictionary = await _measure(importer.generate_scene(state,24.0,false,false))
    var editor: Dictionary = await _measure(load("res://flex_motion.glb").instantiate())
    require_that(direct.max_marker_error_m < 0.00002 and direct.max_base_drift_m < 0.00002,
        "Direct GLTFDocument marker trajectory differs from AMT")
    print(JSON.stringify({"leaf_instances":leaves,"unique_leaf_meshes":library.size(),
        "direct":direct,"editor":editor}))
    for issue in issues:
        push_error(issue)
    quit(0 if issues.is_empty() else 1)

func _measure(scene: Node) -> Dictionary:
    root.add_child(scene)
    var player := scene.find_child("AnimationPlayer", true, false) as AnimationPlayer
    var anchor := scene.find_child("base_contact", true, false) as Node3D
    var tool := scene.find_child("tool_socket", true, false) as Node3D
    var report: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://motion_report.json"))
    var max_error := 0.0
    var base_error := 0.0
    player.play("controlled_flex")
    player.pause()
    for t in [0.0, 1.0, 2.0]:
        player.seek(t, true)
        await process_frame
        var ix: int = report.times_s.find(t)
        var p: Array = report.trajectories.tool_socket.positions_m[ix]
        max_error = maxf(max_error, tool.global_position.distance_to(Vector3(p[0],p[1],p[2])))
        base_error = maxf(base_error,anchor.global_position.length())
    scene.free()
    return {"max_marker_error_m":max_error,"max_base_drift_m":base_error}
