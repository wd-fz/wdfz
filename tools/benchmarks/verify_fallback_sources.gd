extends SceneTree
## Run via verify_fallback_sources.py. No project assets or saves are replaced.
const GLB := preload("res://game/infrastructure/content/fallback_glb.gd")
const CHECK := "res://fallback_check/"
var totals := {"decoded": 0, "shared": 0, "restored_bytes": 0, "rejected": 0,
	"meshes": 0, "surfaces": 0, "albedos": 0, "normals": 0, "animations": 0,
	"read_us": 0, "decode_us": 0}


func _initialize() -> void:
	call_deferred("_run")


func _inspect(node: Node) -> Dictionary:
	var counts := {"meshes": 0, "surfaces": 0, "albedos": 0, "normals": 0, "animations": 0}
	for player: AnimationPlayer in node.find_children("*", "AnimationPlayer", true, false):
		counts.animations += player.get_animation_list().size()
	for part: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if part.mesh == null or part.mesh.get_surface_count() == 0 or not part.get_aabb().is_finite():
			return {}
		counts.meshes += 1
		for index in part.mesh.get_surface_count():
			counts.surfaces += 1
			var mat := part.get_active_material(index) as BaseMaterial3D
			if mat != null:
				counts.albedos += int(mat.albedo_texture != null)
				counts.normals += int(mat.normal_enabled and mat.normal_texture != null)
	return counts


func _verify(source: String, expected: Dictionary) -> bool:
	var backup := source + ".source"
	var shared := FileAccess.file_exists(backup)
	# Only encoded replacements are mounted. The other GLBs are identical to
	# the raw recovery sources, so read them in place through the same API.
	var start := Time.get_ticks_usec()
	var data := GLB.read(backup if shared else source)
	totals.read_us += Time.get_ticks_usec() - start
	if data.is_empty() or data != FileAccess.get_file_as_bytes(source):
		printerr("Recovery bytes differ: ", source)
		return false
	start = Time.get_ticks_usec()
	var node: Node
	if source.begins_with(CampusData.MOBILE_SCENE_DIR):
		node = CampusData.decode_model(data, backup)
	else:
		var scene := CampusData.decode_actor(data, backup)
		if scene != null and scene.can_instantiate(): node = scene.instantiate()
	totals.decode_us += Time.get_ticks_usec() - start
	if node == null:
		printerr("Cannot instantiate: ", source)
		return false
	var counts := _inspect(node)
	node.free()
	if counts.is_empty() or counts.meshes == 0:
		printerr("Missing or invalid geometry: ", source)
		return false
	for key: String in counts:
		if counts[key] != int(expected[key]):
			printerr(source, " ", key, " expected ", expected[key], " got ", counts[key])
			return false
		totals[key] += counts[key]
	totals.decoded += 1
	totals.shared += int(shared)
	totals.restored_bytes += data.size()
	return true


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not ProjectSettings.load_resource_pack(args[0], false):
		printerr("Run tools/benchmarks/verify_fallback_sources.py after importing the project")
		quit(1)
		return
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CHECK + "index.json"))
	var passed := true
	for path: String in manifest.models:
		if not _verify("res://" + path, manifest.models[path]): passed = false
		if totals.decoded % 10 == 0: await process_frame
	for fault: String in manifest.faults:
		var path := CHECK + fault + ".source"
		var fixture := FileAccess.get_file_as_bytes(path)
		if fixture.size() < 4 or fixture.decode_u32(0) != GLB.MARKER or not GLB.read(path).is_empty():
			printerr("Fault fixture absent or accepted: ", fault)
			passed = false
		else:
			totals.rejected += 1
	totals.engine_peak_static_bytes = OS.get_static_memory_peak_usage()
	print("FALLBACK RESULT ", JSON.stringify(totals))
	quit(0 if passed else 1)
