# Optional Godot 4 helper; copy with bridge.json and assets. No scene or gameplay policy.
extends RefCounted

## Read a schema-1 Bridge manifest from a local path.
static func read_manifest(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("AMT: cannot open bridge manifest")
		return {}
	var data = JSON.parse_string(file.get_as_text())
	return data if data is Dictionary and data.get("schema") == 1 else {}

## Look up one bound asset role by binding ID and role name.
static func role(manifest: Dictionary, binding: String, name: String) -> Dictionary:
	return manifest.get("assets", {}).get(binding, {}).get("roles", {}).get(name, {})

## Resolve a role file beside the supplied manifest path.
static func role_path(manifest_path: String, spec: Dictionary) -> String:
	return manifest_path.get_base_dir().path_join(String(spec["path"]))

## Choose the atlas rectangle at playback time in seconds.
static func atlas_frame(spec: Dictionary, seconds: float) -> Dictionary:
	var n: int = spec.get("rects", []).size()
	var t = spec.get("timeline")
	if n == 0 or not t is Dictionary or not is_finite(seconds):
		return {}
	var mode: String = t.get("mode", "")
	if mode not in ["periodic", "one_shot", "finite_hold"]:
		return {}
	var times: Array = t.get("sample_times_s", []).duplicate()
	if times.is_empty():
		var interval: float = t.get("frame_interval_s", t.get("interval_s", 0.0))
		for i in range(n):
			times.append(i * interval)
	if times.size() != n:
		return {}
	for i in range(n):
		if not is_finite(float(times[i])) or (i > 0 and times[i] <= times[i - 1]):
			return {}
	var duration = t.get("period_s")
	if duration == null:
		duration = t.get("duration_s", times[n - 1])
	if mode == "periodic" and duration <= times[n - 1]:
		return {}
	if mode == "one_shot" and (seconds < 0.0 or seconds >= duration):
		return {"visible": false, "index": 0, "next": 0, "mix": 0.0}
	var time: float = fposmod(seconds, float(duration)) if mode == "periodic" else maxf(0.0, seconds)
	var i := 0
	while i + 1 < n and time >= times[i + 1]:
		i += 1
	var next := i + 1 if i + 1 < n else (0 if mode == "periodic" else i)
	var end: float = duration if next == 0 and i == n - 1 else times[next]
	var blend := 0.0 if i == next else clampf((time - float(times[i])) / (end - float(times[i])), 0.0, 1.0)
	return {"visible": true, "index": i, "next": next, "mix": blend}

## Map local UV to texel centres inside a top-left atlas rectangle.
static func atlas_uv(spec: Dictionary, index: int, uv: Vector2, repeat: bool = false) -> Vector2:
	var rect: Array = spec["rects"][index]["xywh"]
	var size: Array = spec["size_px"]
	var local := Vector2(fposmod(uv.x, 1.0), fposmod(uv.y, 1.0)) if repeat else uv.clamp(Vector2.ZERO, Vector2.ONE)
	return (Vector2(rect[0], rect[1]) + Vector2(0.5, 0.5) + local * Vector2(rect[2] - 1, rect[3] - 1)) / Vector2(size[0], size[1])

## Recover a physical scalar using the stored offset and scale.
static func decode_scalar(spec: Dictionary, unorm: float) -> float:
	return float(spec["offset"]) + unorm * float(spec["scale"])

## Extract texture decoding parameters from role metadata.
static func shader_parameters(spec: Dictionary) -> Dictionary:
	var result := {}
	if spec.has("size_px"):
		result["atlas_size_px"] = Vector2(spec["size_px"][0], spec["size_px"][1])
	if spec.has("rects"):
		var rects := PackedVector4Array()
		for item in spec["rects"]:
			var r: Array = item["xywh"]
			rects.append(Vector4(r[0],r[1],r[2],r[3]))
		result["rects_xywh"] = rects
	for key in ["timeline","scale","offset","velocity_scale_m_s","magnitude_unorm_divisor_m_s","linear_gain"]:
		if spec.has(key):
			result[key] = spec[key]
	return result

## Reconstruct one normalized scalar from two linear RG samples.
static func decode_packed16(rg: Vector2) -> float:
	return rg.dot(Vector2(65280.0, 255.0)) / 65535.0

## Decode two signed velocity components in metres per second.
static func decode_velocity(spec: Dictionary, rg: Vector2) -> Vector2:
	return (2.0 * rg - Vector2.ONE) * float(spec["velocity_scale_m_s"])

# Standalone field exchange. Preserve float64 unless caller explicitly converts to GPU format.
## Read a field from disk with its dimensional metadata.
static func read_field(directory: String) -> Dictionary:
	var meta = JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("field.json")))
	if not meta is Dictionary or meta.get("schema") != 1 or meta.get("endianness") != "little" or meta.get("order") != "C":
		return {}
	var dtype: String = meta.get("dtype", "")
	if dtype not in ["float32", "float64"]:
		return {}
	var shape = meta.get("shape", [])
	if not shape is Array or shape.size() < 2 or shape.size() > 4:
		return {}
	var n := 1
	for x in shape:
		if float(x) != floor(float(x)) or float(x) <= 0 or float(x) > 16000000:
			return {}
		n *= int(x)
		if n > 16000000:
			return {}
	var path := directory.path_join("field.bin")
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var width := 8 if dtype == "float64" else 4
	if file.get_length() != n * width or file.get_length() != int(meta.get("bytes", -1)) or FileAccess.get_sha256(path) != meta.get("sha256"):
		return {}
	var values := PackedFloat64Array()
	values.resize(n)
	file.big_endian = false
	for i in range(n):
		values[i] = file.get_double() if width == 8 else file.get_float()
		if not is_finite(values[i]):
			return {}
	return {"meta": meta, "values": values}

# Runtime schema 1. Validate all spans before exposing any channels.
static func _whole(value: Variant) -> bool:
	return (value is int or value is float) and value >= 0 and value <= 9007199254740991 and floor(value) == value

static func _unpack(value: Variant, data: PackedByteArray, status: Dictionary) -> Variant:
	if value is Dictionary and value.has("$array"):
		var shape = value.get("shape")
		var offset = value.get("offset")
		var fmt = value["$array"]
		if not shape is Array or not _whole(offset) or int(offset)%4 or offset > data.size() or fmt not in ["<f4","<i4","<u4"]:
			status.ok = false
			return null
		var dims := []
		for dim in shape:
			if not _whole(dim):
				status.ok = false
				return null
			dims.append(int(dim))
		var count := 0 if 0 in dims else 1
		for dim in dims:
			if count and dim > (data.size() - offset) / (4.0 * count):
				status.ok = false
				return null
			count *= dim
		if offset + count*4 > data.size():
			status.ok = false
			return null
		var raw := data.slice(int(offset), int(offset)+count*4)
		var values: Variant
		match fmt:
			"<f4": values = raw.to_float32_array()
			"<i4": values = raw.to_int32_array()
			"<u4":
				values = PackedInt64Array()
				values.resize(count)
				for i in count:
					values[i] = raw.decode_u32(i*4)
		return {"shape":dims, "values":values, "dtype":fmt}
	if value is Dictionary or value is Array:
		var result = value.duplicate()
		for key in (value.keys() if value is Dictionary else range(value.size())):
			result[key] = _unpack(value[key], data, status)
			if not status.ok: return null
		return result
	return value

## Unpack binary channels by dtype, byte offset and shape.
static func decode_runtime(manifest: Dictionary, data: PackedByteArray, verify: bool = true) -> Dictionary:
	var spec = manifest.get("runtime")
	if manifest.get("schema") != 1 or not spec is Dictionary or spec.get("schema") != 1:
		return {}
	if spec.get("path") != "runtime.bin" or spec.get("bytes") != data.size() or not spec.get("data") is Dictionary:
		return {}
	if verify:
		var hash_ctx := HashingContext.new()
		if hash_ctx.start(HashingContext.HASH_SHA256) != OK: return {}
		if not data.is_empty() and hash_ctx.update(data) != OK: return {}
		if hash_ctx.finish().hex_encode() != spec.get("sha256"): return {}
	var status := {"ok":true}
	var result = _unpack(spec.data, data, status)
	return result if status.ok else {}

## Read a Bridge manifest and decode its adjacent runtime buffer.
static func read_runtime(manifest_path: String, verify: bool = true) -> Dictionary:
	var manifest := read_manifest(manifest_path)
	var spec = manifest.get("runtime")
	if not spec is Dictionary or spec.get("path") != "runtime.bin": return {}
	var file := FileAccess.open(manifest_path.get_base_dir().path_join("runtime.bin"), FileAccess.READ)
	if file == null or file.get_length() != spec.get("bytes"): return {}
	return decode_runtime(manifest, file.get_buffer(file.get_length()), verify)

## Slice particle channels using frame offsets and a frame index.
static func particle_frame(cache: Dictionary, index: int) -> Dictionary:
	var offsets = cache.offsets.values
	if index < 0 or index+1 >= offsets.size() or index >= cache.times.values.size(): return {}
	var first: int = offsets[index]
	var last: int = offsets[index+1]
	if first < 0 or last < first: return {}
	var frame := {"time":cache.times.values[index], "count":last-first}
	for key in cache:
		if key in ["times","offsets"]: continue
		var channel = cache[key]
		if channel.shape.is_empty() or channel.shape[0] < last: return {}
		var stride := 1
		for dim in channel.shape.slice(1): stride *= dim
		frame[key] = channel.values.slice(first*stride, last*stride)
	return frame

## Sample a time track at the requested time in seconds.
static func sample_track(track: Dictionary, seconds: float) -> Variant:
	var keys: Array = track["keys"]
	if keys.is_empty(): return null
	var lo := 0
	var hi := keys.size()
	while lo < hi:
		var mid := (lo+hi)>>1
		if keys[mid][0] <= seconds: lo = mid+1
		else: hi = mid
	var a: Array = keys[maxi(0,lo-1)]
	var b: Array = keys[mini(lo,keys.size()-1)]
	var u: float = 0.0 if track.mode=="step" or a==b else (seconds-a[0])/(b[0]-a[0])
	var out := []
	for i in range(1,a.size()): out.append(lerpf(a[i],b[i],u))
	return out[0] if out.size()==1 else out

## Select events in the half-open time interval [start, end).
static func events_between(events: Array, start: float, end: float) -> Array:
	return events.filter(func(e): return e.time >= start and e.time < end)

## Mix named sound layers using caller-supplied gain overrides.
static func mix_layers(sound: Dictionary, gains: Dictionary = {}) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	var n := -1
	for key in sound.layers:
		var samples = sound.layers[key].values
		if n < 0:
			n = samples.size()
			out.resize(n)
		if samples.size()!=n: return PackedFloat32Array()
		var gain: float = gains.get(key,1.0)
		for i in n: out[i] += samples[i]*gain
	return out

static func _label(value: Variant) -> String:
	# JSON parses numeric IDs as floats while dictionary keys stay strings.
	if value is float and value==floor(value): return str(int(value))
	return str(value)

## Find connected support components after broken bonds are removed.
static func support_groups(graph: Dictionary) -> Array:
	var adj := {}
	for key in graph.centers: adj[key] = []
	var anchors := {}
	for key in graph.anchors: anchors[_label(key)] = true
	for i in graph.links.size():
		if graph.damage.values[i] >= 1: continue
		var a := _label(graph.links[i][0])
		var b := _label(graph.links[i][1])
		adj[a].append(b)
		adj[b].append(a)
	var seen := {}
	var groups := []
	for key in adj:
		if seen.has(key): continue
		var parts := []
		var stack := [key]
		var supported := false
		while not stack.is_empty():
			var current = stack.pop_back()
			if seen.has(current): continue
			seen[current] = true
			parts.append(current)
			supported = supported or anchors.has(current)
			stack.append_array(adj[current])
		groups.append({"parts":parts,"supported":supported})
	return groups

## Apply load to bond damage and identify newly broken links.
static func load_bonds(graph: Dictionary, loads: Variant) -> Dictionary:
	var damage: PackedFloat32Array = graph.damage.values.duplicate()
	var scalar := loads is int or loads is float
	if not scalar and (not (loads is Array or loads is PackedFloat32Array or loads is PackedFloat64Array) or loads.size()!=damage.size()): return {}
	var broken := []
	for i in damage.size():
		var force: float = loads if scalar else loads[i]
		var cap: float = graph.capacity.values[i]
		if force < 0 or not is_finite(force) or cap <= 0: return {}
		var old := damage[i]
		damage[i] = minf(1.0,old+force/cap)
		if old < 1 and damage[i] == 1: broken.append(graph.links[i])
	graph.damage.values = damage
	return {"broken":broken,"groups":support_groups(graph)}

## Map a local point into the placed box frame relative to its pivot.
static func local_to_world(box: Dictionary, point: Vector3, pivot: Vector3 = Vector3.ZERO) -> Vector3:
	var center := Vector3.ZERO
	for i in 3: center[i] = (box.low[i]+box.high[i])*0.5
	return center+(point-pivot).rotated(Vector3.UP,int(box.turn)*PI/2)

## Create a playable Godot audio stream from exported sound samples.
static func audio_stream(sound: Dictionary, gains: Dictionary = {}) -> AudioStreamWAV:
	var mono := mix_layers(sound, gains)
	if mono.is_empty(): return null
	var bytes := PackedByteArray()
	bytes.resize(mono.size()*2)
	for i in mono.size():
		bytes.encode_s16(i*2,roundi(clampf(mono[i],-1,1)*32767))
	var stream := AudioStreamWAV.new()
	stream.format = AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate = int(sound.rate)
	stream.stereo = false
	stream.data = bytes
	return stream

## Convert a decoded mesh to Godot ArrayMesh surface channels.
static func mesh_arrays(mesh: Dictionary, flip_winding: bool = true) -> Array:
	var positions = mesh.positions.values
	var triangles = mesh.triangles.values
	if positions.is_empty() or positions.size()%3 or triangles.is_empty() or triangles.size()%3: return []
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var indices := PackedInt32Array()
	for i in range(0,positions.size(),3):
		vertices.append(Vector3(positions[i],positions[i+1],positions[i+2]))
	if mesh.get("normals") != null:
		var n = mesh.normals.values
		if n.size()!=positions.size(): return []
		for i in range(0,n.size(),3): normals.append(Vector3(n[i],n[i+1],n[i+2]))
		arrays[Mesh.ARRAY_NORMAL] = normals
	if mesh.get("uv") != null:
		var tex = mesh.uv.values
		if tex.size()!=vertices.size()*2: return []
		for i in range(0,tex.size(),2): uv.append(Vector2(tex[i],tex[i+1]))
		arrays[Mesh.ARRAY_TEX_UV] = uv
	for index in triangles:
		if index<0 or index>=vertices.size(): return []
		indices.append(index)
	if flip_winding:
		for i in range(0,indices.size(),3):
			var tmp := indices[i+1]
			indices[i+1] = indices[i+2]
			indices[i+2] = tmp
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_INDEX] = indices
	return arrays

# Both frames map local coordinates into the same world, XYZ in metres.
## Transform points, vectors or normals between coordinate frames.
static func convert_frame(value: Vector3, source: Transform3D, target: Transform3D, kind: String = "point") -> Vector3:
	if absf(source.basis.determinant())<1e-12 or absf(target.basis.determinant())<1e-12:
		push_error("AMT: singular coordinate frame")
		return Vector3.ZERO
	var transform := target.affine_inverse() * source
	match kind:
		"point": return transform * value
		"vector": return transform.basis * value
		"normal": return (transform.basis.inverse().transposed() * value).normalized()
	push_error("AMT: unknown conversion kind")
	return Vector3.ZERO

## Create a reusable Godot mesh from a decoded Python Mesh.
static func make_mesh(spec: Dictionary) -> ArrayMesh:
	if not spec.has("positions") or not spec.has("triangles"): return null
	var arrays := mesh_arrays(spec)
	if arrays.is_empty(): return null
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return result

## Instantiate in parent order. Override individual material bindings by node name.
static func make_assembly(spec: Dictionary, overrides: Dictionary = {}) -> Node3D:
	if spec.get("kind") != "assembly": return null
	var root := Node3D.new()
	var parts := {"":root}
	var meshes := {}
	for key in spec.meshes:
		meshes[key] = make_mesh(spec.meshes[key])
		if meshes[key] == null:
			root.free()
			return null
	for row in spec.nodes:
		if not parts.has(row.parent) or parts.has(row.name) or not meshes.has(row.mesh) or row.matrix.size()!=12:
			root.free()
			return null
		var part := MeshInstance3D.new()
		part.name = row.name
		parts[row.parent].add_child(part)
		part.owner = root
		parts[row.name] = part
		part.mesh = meshes[row.mesh]
		var m = row.matrix
		part.transform = Transform3D(Vector3(m[0],m[4],m[8]),Vector3(m[1],m[5],m[9]),Vector3(m[2],m[6],m[10]),Vector3(m[3],m[7],m[11]))
		if overrides.has(row.name):
			part.material_override = overrides[row.name]
		elif not row.material.is_empty():
			var mat := StandardMaterial3D.new()
			var c = row.material.get("color",[1,1,1])
			mat.albedo_color = Color(c[0],c[1],c[2])
			mat.roughness = row.material.get("roughness",0.6)
			mat.metallic = row.material.get("metallic",0.0)
			if row.material.has("emission"):
				c = row.material.emission
				mat.emission_enabled = true
				mat.emission = Color(c[0],c[1],c[2])
			part.material_override = mat
	return root

## Upload RGB float slices, X fastest. Coordinates use the exported origin and spacing in ZYX order.
static func vector_texture(grid: Dictionary) -> ImageTexture3D:
	var dims = grid.values.shape
	if grid.axes != ["z","y","x"] or dims.size()!=4 or dims[3]!=3: return null
	var planes: Array[Image] = []
	var pixels: PackedFloat32Array = grid.values.values
	var stride: int = dims[1]*dims[2]*3
	if pixels.size()!=stride*dims[0]: return null
	for z in dims[0]:
		planes.append(Image.create_from_data(dims[2],dims[1],false,Image.FORMAT_RGBF,pixels.slice(z*stride,(z+1)*stride).to_byte_array()))
	var tex := ImageTexture3D.new()
	if tex.create(Image.FORMAT_RGBF,dims[2],dims[1],dims[0],false,planes)!=OK: return null
	return tex

## Evaluate the portable expression in local metres per second squared.
static func acceleration(spec: Dictionary, point: Vector3) -> Vector3:
	var total := Vector3.ZERO
	for term in spec.terms:
		var axis := Vector3.ZERO
		if term.has("axis"): axis = Vector3(term.axis[0],term.axis[1],term.axis[2])
		if term.kind=="uniform":
			total += axis*term.strength
			continue
		var q := point - Vector3(term.center[0],term.center[1],term.center[2])
		if term.kind=="vortex": q=axis.cross(q)
		var d := q.length()
		var w := maxf(0.0,1.0-d/term.radius)
		total += q/maxf(d,0.000001)*term.strength*w*w
	return total

## In-place semi-implicit Euler step for caller-owned position and velocity buffers.
static func advance_particles(spec: Dictionary, points: PackedVector3Array, velocities: PackedVector3Array, dt: float) -> bool:
	if points.size()!=velocities.size() or not is_finite(dt) or dt<=0 or not spec.has("terms"): return false
	for i in points.size():
		velocities[i] += acceleration(spec,points[i])*dt
		points[i] += velocities[i]*dt
	return true

class _CachePlayer extends MultiMeshInstance3D:
	var cache: Dictionary
	var elapsed := 0.0
	var speed := 1.0
	var paused := false
	var repeat := true
	var period := 0.0
	var _last := -1
	var _buffer := PackedFloat32Array()
	func seek(seconds: float) -> void:
		elapsed = seconds
		var times = cache.times.values
		var t := fposmod(seconds,period) if repeat else maxf(0.0,seconds)
		var index := maxi(0,times.bsearch(t,false)-1)
		if index==_last: return
		_last=index
		var offsets = cache.offsets.values
		var start: int = offsets[index]
		var count: int = offsets[index+1]-start
		var pos: PackedFloat32Array = cache.position.values
		for i in count:
			var base := 3*(start+i)
			_buffer[12*i+3]=pos[base]
			_buffer[12*i+7]=pos[base+1]
			_buffer[12*i+11]=pos[base+2]
		multimesh.buffer=_buffer
		multimesh.visible_instance_count=count
	func _process(delta: float) -> void:
		if not paused: seek(elapsed+delta*speed)

## Return one MultiMesh player for variable populations. Call seek, set speed, paused or repeat.
static func particle_player(cache: Dictionary, mesh: Mesh) -> MultiMeshInstance3D:
	if not cache.has("position") or not cache.has("times") or not cache.has("offsets") or mesh==null: return null
	var times = cache.times.values
	var offsets = cache.offsets.values
	var n: int = times.size()
	if n==0 or offsets.size()!=n+1 or offsets[0]!=0 or offsets[n]*3!=cache.position.values.size(): return null
	var capacity := 0
	for i in n:
		if offsets[i+1]<offsets[i] or (i>0 and times[i]<=times[i-1]): return null
		capacity=maxi(capacity,offsets[i+1]-offsets[i])
	if not capacity: return null
	var player := _CachePlayer.new()
	player.cache=cache
	player.period=times[n-1]+(times[n-1]-times[n-2] if n>1 else 1.0)
	player.multimesh=MultiMesh.new()
	player.multimesh.transform_format=MultiMesh.TRANSFORM_3D
	player.multimesh.mesh=mesh
	player.multimesh.instance_count=capacity
	player._buffer.resize(12*capacity)
	for i in capacity:
		for j in [0,5,10]: player._buffer[12*i+j]=1.0
	player.seek(0.0)
	return player
