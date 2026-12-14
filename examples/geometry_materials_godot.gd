# Run inside a temporary Godot 4 project after importing the four example GLBs.
# Each asset ID needs an ID.glb and the exported asset.json copied to ID.json.
extends SceneTree

var failures: Array[String] = []

func _initialize() -> void:
    call_deferred("_run")

func require_that(condition: bool, message: String) -> void:
    if not condition:
        failures.append(message)

func _glb_materials(path: String) -> Array:
    var file := FileAccess.open(path, FileAccess.READ)
    file.seek(12)
    var length := file.get_32()
    file.get_32()
    var gltf: Dictionary = JSON.parse_string(file.get_buffer(length).get_string_from_utf8())
    return gltf.materials

func _texture(tex: Texture2D, expected: Array) -> bool:
    return tex != null and tex.get_width() == expected[0] and tex.get_height() == expected[1]

func _asset(id: String) -> void:
    var path: String = "res://%s.glb" % id
    var scene := load(path) as PackedScene
    var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://%s.json" % id))
    var materials := _glb_materials(path)
    var model := scene.instantiate()
    root.add_child(model)
    var checked := 0
    var normal_count := 0
    var emissive_count := 0
    for part in info.composition.parts:
        var data: Dictionary = info.composition.parts[part]
        if not data.has("material_surfaces"):
            continue
        var node := model.find_child(part, true, false) as MeshInstance3D
        var slots: Array = data.material_surfaces.keys()
        slots.sort()
        if node == null or node.mesh.get_surface_count() != slots.size():
            require_that(false, "Missing imported primitive for " + part)
            continue
        for i in slots.size():
            var where: String = id + "/" + part + "/" + slots[i]
            var surface: Dictionary = data.material_surfaces[slots[i]]
            var exported: Dictionary = materials[int(surface.material)]
            var actual := node.mesh.surface_get_material(i) as StandardMaterial3D
            if actual == null:
                require_that(false, "Missing material " + where)
                continue
            checked += 1
            require_that(actual.resource_name == exported.name, "Wrong material " + where)
            var rgba: Array = exported.pbrMetallicRoughness.baseColorFactor
            var linear := actual.albedo_color.srgb_to_linear()
            var delta := Vector3(linear.r-rgba[0],linear.g-rgba[1],linear.b-rgba[2])
            require_that(delta.length() < 0.00001 and absf(actual.albedo_color.a-rgba[3]) < 0.00001,
                "Albedo factor changed " + where)
            require_that(absf(actual.roughness-exported.pbrMetallicRoughness.roughnessFactor) < 0.00001
                and absf(actual.metallic-exported.pbrMetallicRoughness.metallicFactor) < 0.00001,
                "Metallic or roughness factor changed " + where)
            var arrays := node.mesh.surface_get_arrays(i)
            if surface.maps.has("basecolor"):
                require_that(_texture(actual.albedo_texture,surface.maps.basecolor.size)
                    and arrays[Mesh.ARRAY_TEX_UV] != null,"Missing basecolor or UV " + where)
            if surface.maps.has("orm"):
                require_that(_texture(actual.roughness_texture,surface.maps.orm.size)
                    and _texture(actual.metallic_texture,surface.maps.orm.size), "Missing ORM " + where)
            if surface.maps.has("normal"):
                normal_count += 1
                require_that(actual.normal_enabled and _texture(actual.normal_texture,surface.maps.normal.size)
                    and arrays[Mesh.ARRAY_TANGENT] != null
                    and arrays[Mesh.ARRAY_TANGENT].size() == 4*arrays[Mesh.ARRAY_VERTEX].size(), "Missing normal or tangent " + where)
            if exported.has("emissiveFactor"):
                emissive_count += 1
                require_that(actual.emission_enabled,"Emissive factor lost " + where)
            if surface.maps.has("emission"):
                require_that(_texture(actual.emission_texture,surface.maps.emission.size),
                    "Missing emission texture " + where)
    var connector := model.find_child("connector__solid", true, false) as MeshInstance3D
    require_that(connector != null and connector.mesh.get_surface_count() == 2, "CAD material slots lost")
    print(JSON.stringify({"asset":id,"slots":checked,"normal_slots":normal_count,"emissive_slots":emissive_count}))
    model.free()

func _run() -> void:
    for asset in ["instrument", "instrument_recoat", "instrument_lod", "instrument_compact"]:
        _asset(asset)
    for failure in failures:
        push_error(failure)
    quit(0 if failures.is_empty() else 1)
