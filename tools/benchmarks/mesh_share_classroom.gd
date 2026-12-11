extends SceneTree
## Stage B2 classroom and corridor comparison. Generates native scenes under build/.

const DIR := "res://build/mesh-share-classroom/"
const SCRATCH := DIR + "signature.res"
const MATERIALS := &"proof_mesh_materials"
const SHARED_TIERS := [1, 2]
const RSCC := preload("res://addons/package_optimizer/rscc.gd")
var failures := 0


func _initialize() -> void:
	call_deferred("_run")


func _expect(ok: bool, reason: String) -> void:
	if not ok:
		failures += 1
		printerr(reason)


func _signature(mesh: Mesh) -> String:
	_expect(ResourceSaver.save(mesh, SCRATCH) == OK, "Could not serialize mesh")
	return FileAccess.get_sha256(SCRATCH)


func _geometry(mesh: Mesh) -> Mesh:
	var shape := mesh.duplicate() as Mesh
	for surface in shape.get_surface_count(): shape.surface_set_material(surface, null)
	return shape


func _save(resource: Resource, path: String) -> int:
	if ResourceSaver.save(resource, path, ResourceSaver.FLAG_COMPRESS) != OK:
		_expect(false, "Could not save " + path)
		return 0
	var result := RSCC.compact(FileAccess.get_file_as_bytes(path))
	if result.has("error"):
		_expect(false, "Could not verify " + path + ": " + String(result.error))
		return 0
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_buffer(result.data)
	file.close()
	return result.data.size()


func _save_scene(model: Node3D, path: String) -> int:
	var scene := PackedScene.new()
	_expect(scene.pack(model) == OK, "Could not repack floor scene")
	return _save(scene, path)


func _snapshot(model: Node3D) -> Dictionary:
	var result := {}
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if node.mesh == null: continue
		var mesh: Mesh = node.mesh
		var materials := []
		for slot in mesh.get_surface_count():
			var material := mesh.surface_get_material(slot)
			if material == null:
				materials.append(null)
				continue
			var props := {}
			for item: Dictionary in material.get_property_list():
				if int(item.usage) & PROPERTY_USAGE_STORAGE == 0 or String(item.name).begins_with("resource_"): continue
				var value: Variant = material.get(item.name)
				props[item.name] = value.resource_path if value is Resource else value
			materials.append([material.get_class(), props])
		result[String(model.get_path_to(node))] = [node.transform, _signature(_geometry(mesh)), materials]
	return result


func _hydrate(model: Node3D) -> void:
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if not node.has_meta(MATERIALS): continue
		# Runtime callers inspect the material on the mesh during campus batching.
		# Restore that API before passing the node to any of those callers.
		var materials: Array = node.get_meta(MATERIALS)
		var mesh := node.mesh.duplicate() as Mesh
		for slot in materials.size(): mesh.surface_set_material(slot, materials[slot])
		node.mesh = mesh
		node.remove_meta(MATERIALS)


func _frame(model: Node3D, eye: Vector3, target: Vector3) -> Image:
	var view := SubViewport.new()
	view.size = Vector2i(768, 432)
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	view.add_child(model)
	var camera := Camera3D.new()
	camera.environment = Environment.new()
	camera.environment.background_mode = Environment.BG_COLOR
	camera.environment.background_color = Color("353336")
	camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	camera.environment.ambient_light_color = Color("bbb6ad")
	camera.environment.ambient_light_energy = 0.8
	view.add_child(camera)
	camera.position = eye
	camera.look_at(target)
	camera.make_current()
	for _i in 10: await process_frame
	await RenderingServer.frame_post_draw
	var frame := view.get_texture().get_image()
	view.remove_child(model)
	view.queue_free()
	return frame


func _compare_views(before: Node3D, after: Node3D, tier: int) -> void:
	var room := CampusData.layout("teach1")
	for row: Array in [[8, 7, 10, 10, "classroom"], [17, 17, 24, 17, "corridor"]]:
		var start := CampusGeometry.tile_center(room, row[0], row[1])
		var aim := CampusGeometry.tile_center(room, row[2], row[3])
		var a := CampusGeometry.to_scene(room, start)
		var b := CampusGeometry.to_scene(room, aim)
		var eye := Vector3(a.x, 1.55, a.y)
		var target := Vector3(b.x, 1.40, b.y)
		var left := await _frame(before, eye, target)
		var right := await _frame(after, eye, target)
		_expect(left != null and right != null and not left.is_empty() and left.get_data() == right.get_data(),
			"Frame differs at Q%d %s" % [tier, row[4]])
		if left != null and not left.is_empty() and right != null:
			var prefix := DIR + "q%d-%s" % [tier, row[4]]
			left.save_png(prefix + ".png")
			right.save_png(prefix + "-candidate.png")


func _run() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DIR))
	if not FileAccess.file_exists("res://build/.gdignore"):
		FileAccess.open("res://build/.gdignore", FileAccess.WRITE).close()
	var roots := []
	var groups := {}
	var base_size := 0
	var bank_size := 0
	var floor_size := 0
	var shared := 0
	var baseline_files := []
	var baseline_sizes := []
	for tier in CampusData.MODEL_TIERS:
		var path := CampusData.scene_path("teach1", tier)
		var model := (ResourceLoader.load(path, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate() as Node3D
		roots.append(model)
		var base := DIR + "baseline-%d.scn" % tier
		baseline_files.append(base)
		baseline_sizes.append(_save_scene(model, base))
		base_size += int(baseline_sizes.back())
		if tier not in SHARED_TIERS: continue
		for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			if not node.mesh is ArrayMesh or node.mesh.resource_local_to_scene: continue
			var mesh := _geometry(node.mesh)
			var key := _signature(mesh)
			if not groups.has(key): groups[key] = {"mesh": mesh, "tiers": {}, "nodes": []}
			groups[key].tiers[tier] = true
			groups[key].nodes.append(node)
	for key: String in groups:
		var group: Dictionary = groups[key]
		if group.tiers.size() < 2: continue
		shared += 1
		var path := DIR + "geometry-" + key + ".res"
		bank_size += _save(group.mesh, path)
		var geometry := ResourceLoader.load(path, "ArrayMesh") as ArrayMesh
		for node: MeshInstance3D in group.nodes:
			var materials: Array[Material] = []
			for slot in node.mesh.get_surface_count(): materials.append(node.mesh.surface_get_material(slot))
			node.mesh = geometry
			node.set_meta(MATERIALS, materials)
	var use_renderer := DisplayServer.get_name() != "headless"
	for tier in CampusData.MODEL_TIERS:
		var candidate: String = baseline_files[tier]
		if tier in SHARED_TIERS:
			candidate = DIR + "candidate-%d.scn" % tier
			floor_size += _save_scene(roots[tier], candidate)
		else:
			floor_size += int(baseline_sizes[tier])
		var before := (ResourceLoader.load(baseline_files[tier], "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate() as Node3D
		var after := (ResourceLoader.load(candidate, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate() as Node3D
		_hydrate(after)
		var before_state := _snapshot(before)
		var after_state := _snapshot(after)
		if before_state != after_state:
			for key: String in before_state:
				if before_state[key] == after_state.get(key, []): continue
				var a: Array = before_state[key]
				var b: Array = after_state.get(key, [])
				print("Q%d %s original/candidate: %s" % [tier, key, [a.size(), b.size(), a[0] == b[0], a[1] == b[1], a[2] == b[2]] if not b.is_empty() else []])
				break
		_expect(before_state == after_state, "Mesh or transform differs after reloading Q%d" % tier)
		if use_renderer: await _compare_views(before, after, tier)
		before.free()
		after.free()
		roots[tier].free()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SCRATCH))
	print("CLASSROOM SHARE: " + JSON.stringify({"identical_geometries": shared, "baseline_bytes": base_size,
		"scene_bytes": floor_size, "bank_bytes": bank_size, "total_bytes": floor_size + bank_size,
		"saved_bytes": base_size - floor_size - bank_size, "rendered": use_renderer,
		"renderer": RenderingServer.get_current_rendering_method(), "failures": failures}))
	quit(int(failures > 0))
