# Run inside an empty Godot project. Copy AMT build/assets as res://assets.
# Reads raw PNGs and metadata with the Godot image decoder.
extends SceneTree

var issues: Array[String] = []

func _initialize() -> void:
    call_deferred("_run")

func require_that(value: bool, message: String) -> void:
    if not value:
        issues.append(message)

func _run() -> void:
    var count := 0
    var names := ["veil_loop","lumen_burst","mist_cache","charged_volume","matter_chips","veil_compact"]
    for id in names:
        var root_path: String = "res://assets/" + id + "/"
        var metadata: Variant = JSON.parse_string(FileAccess.get_file_as_string(root_path + "asset.json")) if FileAccess.file_exists(root_path + "asset.json") else null
        require_that(metadata is Dictionary, "Missing asset metadata " + id)
        if not metadata is Dictionary:
            continue
        var asset: Dictionary = metadata
        var contract: Dictionary = asset.atlas_contract
        var rects: Array = asset.get("frames",asset.get("sprites",[]))
        for role in contract.roles:
            var spec: Dictionary = contract.roles[role]
            var image := Image.load_from_file(root_path + spec.file)
            require_that(image != null, "Missing " + id + "." + role)
            if image == null:
                continue
            image.convert(Image.FORMAT_RGBA8 if spec.mode == "RGBA" else Image.FORMAT_RGB8)
            require_that(image.get_width() == asset.size[0] and image.get_height() == asset.size[1],
                        "Size mismatch " + id + "." + role)
            for i in rects.size():
                var q: Array = rects[i].xywh
                var tile := image.get_region(Rect2i(q[0],q[1],q[2],q[3]))
                var hash := HashingContext.new()
                hash.start(HashingContext.HASH_SHA256)
                hash.update(tile.get_data())
                require_that(hash.finish().hex_encode() == contract.tile_sha256[role][i],
                        "Tile mismatch %s.%s[%s]" % [id,role,i])
                count += 1
        var timeline: Variant = contract.timeline
        if timeline != null:
            require_that(is_equal_approx(timeline.duration_s, rects.size()/float(asset.fps)),
                        "Mismatched duration " + id)
        print(JSON.stringify({"asset":id,"roles":contract.roles.size(),"tiles":rects.size(),
            "playback":timeline.mode if timeline != null else "variants"}))
    print("Decoded and compared %s tiles" % count)
    for issue in issues:
        push_error(issue)
    quit(0 if issues.is_empty() else 1)
