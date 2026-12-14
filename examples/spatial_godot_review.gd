# Run inside a temporary Godot 4 project after importing the fixture GLBs.
# Each asset ID needs an ID.glb and the exported asset.json copied to ID.json.
extends SceneTree

var failures: Array[String] = []

func _initialize() -> void:
    call_deferred("_run")

func require_that(condition: bool, message: String) -> void:
    if not condition:
        failures.append(message)

func v3(value: Array) -> Vector3:
    return Vector3(value[0], value[1], value[2])

func basis(value: Array) -> Basis:
    return Basis(Quaternion(value[0], value[1], value[2], value[3]))

func collect_meshes(node: Node, target: String, meshes: Array[MeshInstance3D]) -> void:
    if node is MeshInstance3D:
        meshes.append(node)
    for child in node.get_children():
        if String(child.name).begins_with(target + "__"):
            collect_meshes(child, target, meshes)

func nearest_hit(meshes: Array[MeshInstance3D], point: Vector3, axis: Vector3, reach: float) -> float:
    var best: float = INF
    for instance in meshes:
        for i in instance.mesh.get_surface_count():
            var arrays: Array = instance.mesh.surface_get_arrays(i)
            var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
            var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
            var count: int = vertices.size() if indices.is_empty() else indices.size()
            for tri in range(0, count, 3):
                var a: Vector3 = instance.global_transform * vertices[tri if indices.is_empty() else indices[tri]]
                var b: Vector3 = instance.global_transform * vertices[tri+1 if indices.is_empty() else indices[tri+1]]
                var c: Vector3 = instance.global_transform * vertices[tri+2 if indices.is_empty() else indices[tri+2]]
                var hit: Variant = Geometry3D.segment_intersects_triangle(point-axis*reach, point+axis*reach, a, b, c)
                if hit != null:
                    var signed_distance: float = (point-hit).dot(axis)
                    if absf(signed_distance) < absf(best):
                        best = signed_distance
    return best

func check_asset(id: String) -> void:
    var scene := load("res://%s.glb" % id) as PackedScene
    var metadata: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://%s.json" % id))
    var composition: Dictionary = metadata.composition
    var model := scene.instantiate()
    root.add_child(model)
    var position_error := 0.0
    var axis_error := 0.0
    var probe_error := 0.0
    var checked := 0
    for name in composition.parts:
        var part: Dictionary = composition.parts[name]
        var node := model.find_child(name, true, false) as Node3D
        if node == null:
            require_that(false, "Missing imported part " + name)
            continue
        if part.parent != null:
            require_that(String(node.get_parent().name) == part.parent, "Wrong parent of " + name)
        position_error = maxf(position_error, node.global_position.distance_to(v3(part.world_translation)))
        var expected: Basis = basis(part.world_rotation_xyzw)
        axis_error = maxf(axis_error, node.global_basis.y.distance_to(expected.y))
        axis_error = maxf(axis_error, node.global_basis.z.distance_to(expected.z))
    for part in composition.socket_frames:
        for name in composition.socket_frames[part]:
            var frame: Dictionary = composition.socket_frames[part][name]
            var node := model.find_child(part + "__socket__" + name, true, false) as Node3D
            if node == null:
                require_that(false, "Missing imported socket " + name)
                continue
            position_error = maxf(position_error, node.global_position.distance_to(v3(frame.position)))
            axis_error = maxf(axis_error, node.global_basis.y.distance_to(basis(frame.rotation_xyzw).y))
    for check in composition.checks:
        if check.kind != "surface_gap":
            continue
        var target := model.find_child(check.target, true, false)
        var probe := model.find_child(check.probe[0] + "__socket__" + check.probe[1], true, false) as Node3D
        if target == null or probe == null:
            require_that(false, "Missing probe or target in " + id)
            continue
        var meshes: Array[MeshInstance3D] = []
        collect_meshes(target, check.target, meshes)
        var value := nearest_hit(meshes, probe.global_position, probe.global_basis.y.normalized(), check.search_m)
        probe_error = maxf(probe_error, absf(value-float(check.value)))
        checked += 1
    require_that(position_error < 0.000002 and axis_error < 0.000002 and probe_error < 0.000002, "Imported transform or probe error for " + id)
    print(JSON.stringify({"asset":id, "position_error_m":position_error, "axis_error":axis_error, "probe_error_m":probe_error, "gap_probes":checked}))
    model.free()

func _run() -> void:
    for asset in ["fixture_original", "fixture_refit", "fixture_refit_opt", "curved_assembly"]:
        check_asset(asset)
    for failure in failures:
        push_error(failure)
    quit(0 if failures.is_empty() else 1)
