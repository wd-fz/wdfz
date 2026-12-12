extends SceneTree
## Inspect every shipped GLB, including the original actors and all campus tiers.
## List source files from git (one res-relative name per line). No setting or
## save data is read. These checks concern imports, not reference-image parity.
var faults := 0


func _initialize() -> void:
	call_deferred("_scan")


func _inspect(file: String) -> PackedStringArray:
	var scene := load("res://" + file) as PackedScene
	var models := 0
	var surfaces := 0
	var vertices := 0
	var indices := 0
	var flags := PackedStringArray()
	var clips := 0
	var bones := 0
	if scene == null or not scene.can_instantiate():
		flags.append("load")
	else:
		var instance := scene.instantiate()
		var parts := instance.find_children("*", "MeshInstance3D", true, false)
		if instance is MeshInstance3D: parts.append(instance)
		for part: MeshInstance3D in parts:
			models += 1
			var mesh := part.mesh as ArrayMesh
			if mesh == null or not mesh.get_surface_count():
				flags.append("missing mesh")
				continue
			if not part.transform.is_finite() or not mesh.get_aabb().is_finite():
				flags.append("invalid bounds")
			for i in mesh.get_surface_count():
				surfaces += 1
				var v := mesh.surface_get_array_len(i)
				var n := mesh.surface_get_array_index_len(i)
				vertices += v
				indices += n
				if v < 1: flags.append("empty surface")
				if mesh.surface_get_primitive_type(i) == Mesh.PRIMITIVE_TRIANGLES and (n if n else v) % 3:
					flags.append("incomplete triangle")
		for skeleton: Skeleton3D in instance.find_children("*", "Skeleton3D", true, false):
			bones += skeleton.get_bone_count()
		for player: AnimationPlayer in instance.find_children("*", "AnimationPlayer", true, false):
			clips += player.get_animation_list().size()
		instance.free()
	if not models: flags.append("no mesh nodes")
	if not flags.is_empty():
		faults += 1
		print(file, " ", flags)
	return PackedStringArray([file, FileAccess.get_sha256("res://" + file), str(models), str(surfaces),
			str(vertices), str(indices), str(bones), str(clips), "ok" if flags.is_empty() else ", ".join(flags)])


func _scan() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		quit(2)
		return
	var paths := FileAccess.get_file_as_string(args[0]).strip_edges().split("\n", false)
	var report := FileAccess.open(args[1], FileAccess.WRITE)
	if paths.is_empty() or not report:
		quit(2)
		return
	report.store_line("path,sha256,mesh_nodes,surfaces,vertices,indices,bones,clips,import_check")
	for file in paths:
		if not file.begins_with("assets/") or not file.ends_with(".glb") or ".." in file:
			quit(2)
			return
		report.store_csv_line(_inspect(file))
	report.close()
	print("GLB imports ", paths.size(), " with problems ", faults)
	quit(1 if faults else 0)
