extends SceneTree
## CPU-only mobile adoption probe. Simulate a completed PackedScene read, even
## under the dummy renderer. Excludes I/O for that read, frame waits and GPU.
## May also run from an external path against the original, unsliced loader.

func _initialize() -> void:
	call_deferred("_run")


func _mesh_data(mesh: Mesh) -> Array:
	var data := []
	if mesh == null: return data
	for i in mesh.get_surface_count():
		var mat := mesh.surface_get_material(i) as BaseMaterial3D
		var visual := []
		if mat != null:
			visual = [mat.resource_name, mat.uv1_scale, mat.albedo_color, mat.vertex_color_use_as_albedo,
				mat.roughness, mat.normal_enabled, mat.ao_enabled, mat.metallic, mat.emission_enabled]
			for texture in [mat.albedo_texture, mat.normal_texture, mat.roughness_texture, mat.ao_texture]:
				visual.append(texture.resource_path if texture != null else "")
		data.append([mesh.surface_get_arrays(i), visual])
	return data


func _digest(model: Node3D) -> String:
	var sha := HashingContext.new()
	sha.start(HashingContext.HASH_SHA256)
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		sha.update(var_to_bytes([node.transform, _mesh_data(node.mesh)]))
	for node: MultiMeshInstance3D in model.find_children("*", "MultiMeshInstance3D", true, false):
		sha.update(var_to_bytes([node.transform, _mesh_data(node.multimesh.mesh), node.multimesh.instance_count,
			node.get_meta("campus_transforms", PackedFloat32Array()), node.get_meta("campus_colors", PackedFloat32Array())]))
	return sha.finish().hex_encode()


func _run() -> void:
	# --digest compares geometry, instance data and selected material properties,
	# with a single sample so hashing does not affect later timing runs.
	var digest := "--digest" in OS.get_cmdline_user_args()
	var tier := 2
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--tier="): tier = arg.trim_prefix("--tier=").to_int()
	if tier not in CampusData.MODEL_TIERS:
		quit(1)
		return
	CampusData.tier = tier
	CampusLighting.quality = tier
	var space := CampusSpace.new(CampusData.rooms(), CampusData.layout("out"), CampusData.campus())
	for id: String in ["teach1", "lab4", "admin4", "link2_3", "garage1", "lift_admin", "stair_admin_e", "stair_lab_e"]:
		var scene := CampusData.load_scene(id, tier)
		if scene == null:
			quit(1)
			return
		for sample in range(1 if digest else 5):
			var school := CampusResident.new()
			school.space = space
			school.mobile_streaming = true
			root.add_child(school)
			var world := school.prepare(id, false)
			var body := world.get_node("Collision")
			school._wanted = PackedStringArray([id])
			school._staging = school._make(id)
			school._staging.layout = world.layout
			school._staging_tier = tier
			var sliced := school.has_method("_advance_visual")
			var budget: int = school.get_script().get_script_constant_map().get("VISUAL_SLICE_USEC", 0)
			var times: Array[int] = []
			var start := Time.get_ticks_usec()
			if sliced:
				school.call("_prepare_loaded_scene", scene, start + budget)
			else:
				school._accept_model(school.call("_prepare_loaded_scene", scene))
			times.append(Time.get_ticks_usec() - start)
			while school._staging != null and times.size() < 1000:
				start = Time.get_ticks_usec()
				school._process(0)
				times.append(Time.get_ticks_usec() - start)
			if not world.geometry_ready or world.visual_tier != tier or world.get_node("Collision") != body:
				printerr("Failed to install ", id)
				quit(1)
				return
			var model := world.get_node("Model") as Node3D
			var surfaces := CampusWorld.BakedExterior.static_surface_count(model)
			var count := 0
			for batch: MultiMeshInstance3D in model.find_children("*", "MultiMeshInstance3D", true, false):
				count += batch.multimesh.instance_count
			var result := {"region": id, "tier": tier, "sample": sample, "sliced": sliced,
				"slices_us": times, "surfaces": surfaces, "instances": count}
			if digest: result["sha"] = _digest(model)
			print("ADOPTION ", JSON.stringify(result))
			school.free()
			await process_frame
	CampusData.clear_caches()
	quit()
