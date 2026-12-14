extends SceneTree
const Bridge = preload("amt_bridge.gd")

func _initialize() -> void:
	var path := "res://bridge.json"
	var d := Bridge.read_runtime(path)
	assert(not d.is_empty())
	assert(d.unsigned.values[0]==4294967295 and d.signed.values[0]==-21)
	assert(d.empty.values.is_empty() and d.scalar.values[0]==2.5)
	assert(Bridge.particle_frame(d.particles,0).count==2)
	assert(Bridge.particle_frame(d.particles,1).position==PackedFloat32Array([1,1,0]))
	assert(Bridge.particle_frame(d.particles,2).is_empty())
	assert(Bridge.sample_track(d.timeline.tracks.t,0.25)==0.5)
	assert(Bridge.events_between(d.events,0,.1).is_empty())
	assert(Bridge.events_between(d.events,.1,.2).size()==1)
	var stream := Bridge.audio_stream(d.sound)
	assert(stream.mix_rate==48000 and stream.get_length()>0)
	var arrays := Bridge.mesh_arrays(d.part.mesh)
	assert(arrays[Mesh.ARRAY_INDEX][1]==d.part.mesh.triangles.values[2])
	var model := ArrayMesh.new()
	model.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	assert(model.get_surface_count()==1)
	var pcm := Bridge.mix_layers(d.sound)
	assert(not pcm.is_empty() and (pcm.to_byte_array().count(0)<pcm.size()*4))
	assert(d.part.mesh.triangles.values.size()>0 and d.terrain.indices.shape[0]>0)
	assert(d.mask.values.shape.size()==3)
	assert(Bridge.support_groups(d.graph).filter(func(g): return not g.supported).size()==1)
	d.graph.damage.values[0]=0
	assert(Bridge.support_groups(d.graph).size()==1)
	assert(Bridge.load_bonds(d.graph,1).broken.size()==1)
	assert(Bridge.load_bonds(d.graph,1).broken.size()==0)
	assert(Bridge.local_to_world(d.item,Vector3.ZERO).is_equal_approx(Vector3(.05,1.5,2)))
	var meta := Bridge.read_manifest(path)
	var raw := FileAccess.get_file_as_bytes("res://runtime.bin")
	raw[0] ^= 1
	assert(Bridge.decode_runtime(meta,raw).is_empty())
	raw[0] ^= 1
	meta.runtime.data.signed.offset = 1
	assert(Bridge.decode_runtime(meta,raw).is_empty())
	meta.runtime.data.signed.offset = 0
	meta.runtime.data.signed.shape = [raw.size()+1]
	assert(Bridge.decode_runtime(meta,raw).is_empty())
	assert(Bridge.read_runtime("res://tree/bridge.json").ok)
	print("AMT_GODOT_OK")
	quit()
