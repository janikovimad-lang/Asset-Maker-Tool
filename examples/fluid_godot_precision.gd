extends SceneTree
func _initialize():
    var img := Image.load_from_file("res://height.png")
    if img == null:
        quit(1)
        return
    print(JSON.stringify({"format":img.get_format(),"bytes":img.get_data().size(),"size":[img.get_width(),img.get_height()],"bytes_per_texel":float(img.get_data().size())/(img.get_width()*img.get_height())}))
    quit()
