extends SceneTree
## Stage B2 classroom and corridor comparison. Generates native scenes under build/.

const DIR := "res://build/mesh-share-classroom/"
const MATERIALS := &"proof_mesh_materials"
const SHARED_TIERS := [1, 2]
const CORRIDOR_MESH := &"teach1_m4"
const RSCC := preload("res://addons/package_optimizer/rscc.gd")
const ROOM := "teach1"
const VIEWS := [[8, 7, 10, 10, "classroom"], [17, 17, 24, 17, "corridor"]]
# ResourceSaver embeds path-dependent IDs. Keep the generation path fixed and
# isolate the two independent verification processes from one another.
var _scratch := DIR + "signature.res"
var failures := 0
var _space: CampusSpace


func _initialize() -> void:
	call_deferred("_run")


func _expect(ok: bool, reason: String) -> void:
	if not ok:
		failures += 1
		printerr(reason)


func _signature(mesh: Mesh) -> String:
	_expect(ResourceSaver.save(mesh, _scratch) == OK, "Could not serialize mesh")
	return FileAccess.get_sha256(_scratch)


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
	var owners := {}
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if node.mesh == null: continue
		var mesh: Mesh = node.mesh
		var path := String(model.get_path_to(node))
		if not owners.has(mesh): owners[mesh] = path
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
		result[path] = [node.transform, _signature(_geometry(mesh)), materials, owners[mesh], node.cast_shadow,
			node.get_meta("extras", {})]
	return result


func _hydrate(model: Node3D) -> void:
	var restored := {}
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if not node.has_meta(MATERIALS): continue
		# Runtime callers inspect the material on the mesh during campus batching.
		# Restore that API before passing the node to any of those callers.
		var source: Array = node.get_meta(MATERIALS)
		var mesh_id: int = source[0]
		if not restored.has(mesh_id):
			var mesh := node.mesh.duplicate() as Mesh
			var materials: Array = source[1]
			for slot in materials.size(): mesh.surface_set_material(slot, materials[slot])
			restored[mesh_id] = mesh
		node.mesh = restored[mesh_id]
		node.remove_meta(MATERIALS)


func _inspect_campus(model: Node3D, tier: int, render: bool) -> Dictionary:
	var view := SubViewport.new()
	view.size = Vector2i(768, 432)
	view.own_world_3d = true
	root.add_child(view)
	var room := CampusWorld.new()
	room.scene_id = ROOM
	room.space = _space
	room.resident = true
	room.streamed_detail = true
	room.prepare_collision()
	room._install_model(room._prepare_visual(tier, model), tier)
	view.add_child(room)
	await physics_frame
	await physics_frame

	var doors := room._door_leaves.keys()
	doors.sort()
	var samples := []
	var floors := 0
	for row: Array in VIEWS:
		var point := CampusGeometry.to_scene(room.layout, CampusGeometry.tile_center(room.layout, row[0], row[1]))
		var other := CampusGeometry.to_scene(room.layout, CampusGeometry.tile_center(room.layout, row[2], row[3]))
		var eye := Vector3(point.x, 1.55, point.y)
		var target := Vector3(other.x, 1.4, other.y)
		var state := room.get_world_3d().direct_space_state
		var floor := state.intersect_ray(PhysicsRayQueryParameters3D.create(eye, eye - Vector3.UP * 2.0, 1))
		var sight := state.intersect_ray(PhysicsRayQueryParameters3D.create(eye, target, 1))
		floors += int(not floor.is_empty())
		samples.append([floor.get("position"), floor.get("normal"), sight.get("position"), sight.get("normal")])
	_expect(floors == VIEWS.size(), "Missing classroom or corridor floor at Q%d" % tier)
	var result := {"doors": {}, "samples": samples, "frames": []}
	if not render:
		for key: String in doors:
			room.set_door_open(key, true)
		await physics_frame
		for key: String in doors:
			var leaves: Dictionary = room._door_leaves[key]
			var closed: Node3D = leaves.get("closed")
			var opened: Node3D = leaves.get("open")
			var body: CollisionShape3D = room._door_bodies.get(key)
			result.doors[key] = [
				null if closed == null else [closed.transform, closed.visible],
				null if opened == null else [opened.transform, opened.visible],
				null if body == null else [body.transform, body.disabled],
			]
		_expect(not doors.is_empty(), "Campus fixture did not bind any doors")
		view.queue_free()
		return result

	var camera := Camera3D.new()
	camera.environment = Environment.new()
	camera.environment.background_mode = Environment.BG_COLOR
	camera.environment.background_color = Color("353336")
	camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	camera.environment.ambient_light_color = Color("bbb6ad")
	camera.environment.ambient_light_energy = 0.8
	view.add_child(camera)
	camera.make_current()
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for row: Array in VIEWS:
		var a := CampusGeometry.to_scene(room.layout, CampusGeometry.tile_center(room.layout, row[0], row[1]))
		var b := CampusGeometry.to_scene(room.layout, CampusGeometry.tile_center(room.layout, row[2], row[3]))
		camera.position = Vector3(a.x, 1.55, a.y)
		camera.look_at(Vector3(b.x, 1.40, b.y))
		for _i in 10: await process_frame
		await RenderingServer.frame_post_draw
		result.frames.append(view.get_texture().get_image())
	view.queue_free()
	return result


func _compare_collision(before: Node3D, after: Node3D, tier: int) -> void:
	var baseline := await _inspect_campus(before, tier, false)
	var candidate := await _inspect_campus(after, tier, false)
	_expect(baseline.doors == candidate.doors, "Room door bindings differ at Q%d" % tier)
	_expect(baseline.samples == candidate.samples, "Room collision rays differ at Q%d" % tier)


func _compare_frames() -> void:
	for tier in CampusData.MODEL_TIERS:
		for row: Array in VIEWS:
			var suffix := "-q%d-%s.png" % [tier, row[4]]
			var before := Image.load_from_file(DIR + "baseline" + suffix)
			var after := Image.load_from_file(DIR + "candidate" + suffix)
			if before == null or after == null or before.is_empty() or before.get_size() != after.get_size():
				_expect(false, "Frame missing or size differs at Q%d %s" % [tier, row[4]])
				continue
			if before.get_data() == after.get_data() and before.get_format() == after.get_format(): continue
			var changed := 0
			for y in before.get_height():
				for x in before.get_width():
					changed += int(before.get_pixel(x, y) != after.get_pixel(x, y))
			_expect(changed == 0, "Frame differs at Q%d %s (%d pixels)" % [tier, row[4], changed])
	print("CLASSROOM FRAMES: %d compared, %d failures" % [CampusData.MODEL_TIERS.size() * VIEWS.size(), failures])


func _pack(side: String, scenes: Array[String], geometry: Array[String]) -> int:
	var path := ProjectSettings.globalize_path(DIR + side + ".pck")
	var packer := PCKPacker.new()
	if packer.pck_start(path) != OK:
		_expect(false, "Could not create " + side + " PCK")
		return 0
	for tier in scenes.size():
		var output := DIR + "capture-%d.scn" % tier
		_expect(packer.add_file(output, ProjectSettings.globalize_path(scenes[tier])) == OK,
			"Could not pack classroom scene " + scenes[tier])
	for source: String in geometry:
		_expect(packer.add_file(source, ProjectSettings.globalize_path(source)) == OK, "Could not pack " + source)
	if packer.flush() != OK:
		_expect(false, "Could not finish " + side + " PCK")
		return 0
	var file := FileAccess.open(path, FileAccess.READ)
	_expect(file != null, "Could not read " + side + " PCK")
	return file.get_length() if file != null else 0


func _inspect_pack(side: String, render: bool) -> void:
	if side not in ["baseline", "candidate"]:
		_expect(false, "Expected baseline or candidate")
		return
	if render and DisplayServer.get_name() == "headless":
		_expect(false, "Capturing requires a rendered window")
		return
	if not ProjectSettings.load_resource_pack(ProjectSettings.globalize_path(DIR + side + ".pck")):
		_expect(false, "Generate the room packages before capturing them")
		return
	for tier in CampusData.MODEL_TIERS:
		var fixture := DIR + "capture-%d.scn" % tier
		var packed := ResourceLoader.load(fixture, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
		if packed == null:
			_expect(false, "Could not load " + fixture)
			return
		var model := packed.instantiate() as Node3D
		_hydrate(model)
		if not render:
			# Compare a fresh process's mounted package against the original
			# unshared fixture. This does not replace the two rendered captures.
			var path := DIR + "baseline-%d.scn" % tier
			var source := ResourceLoader.load(path, "PackedScene", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
			if source == null:
				model.free()
				_expect(false, "Missing baseline " + path)
				return
			var original := source.instantiate() as Node3D
			_expect(_snapshot(original) == _snapshot(model), "Pack differs from baseline at Q%d" % tier)
			await _compare_collision(original, model, tier)
			continue
		var snapshot := await _inspect_campus(model, tier, true)
		for index in snapshot.frames.size():
			var frame: Image = snapshot.frames[index]
			_expect(frame.save_png(DIR + "%s-q%d-%s.png" % [side, tier, VIEWS[index][4]]) == OK,
				"Could not save the fixture frame")


func _run() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DIR))
	if not FileAccess.file_exists("res://build/.gdignore"):
		FileAccess.open("res://build/.gdignore", FileAccess.WRITE).close()
	_space = CampusSpace.new(CampusData.rooms(), CampusData.layout("out"), CampusData.campus())
	for argument: String in OS.get_cmdline_user_args():
		if argument == "--compare-frames":
			_compare_frames()
			quit(int(failures > 0))
			return
		if argument.begins_with("--capture=") or argument.begins_with("--verify-pack="):
			var side := argument.get_slice("=", 1)
			var render := argument.begins_with("--capture=")
			if side in ["baseline", "candidate"]: _scratch = DIR + "signature-" + side + ".res"
			await _inspect_pack(side, render)
			if FileAccess.file_exists(_scratch): DirAccess.remove_absolute(ProjectSettings.globalize_path(_scratch))
			if not render: print("CLASSROOM PACK: %s, %d failures" % [side, failures])
			quit(int(failures > 0))
			return
	var roots := []
	var groups := {}
	var base_size := 0
	var bank_size := 0
	var floor_size := 0
	var shared := 0
	var baseline_files: Array[String] = []
	var candidate_files: Array[String] = []
	var geometry_files: Array[String] = []
	var baseline_sizes := []
	var original_mesh_ids := {}
	var sources := {}
	for tier in CampusData.MODEL_TIERS:
		var path := CampusData.scene_path(ROOM, tier)
		sources[path] = FileAccess.get_sha256(path)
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
		# Sharing this group changes two corridor pixels in an independent process.
		if group.nodes.any(func(node: MeshInstance3D) -> bool: return node.name == CORRIDOR_MESH): continue
		shared += 1
		var path := DIR + "geometry-" + key + ".res"
		bank_size += _save(group.mesh, path)
		geometry_files.append(path)
		var geometry := ResourceLoader.load(path, "ArrayMesh") as ArrayMesh
		for node: MeshInstance3D in group.nodes:
			var original: Mesh = node.mesh
			if not original_mesh_ids.has(original):
				original_mesh_ids[original] = original_mesh_ids.size()
			var materials: Array[Material] = []
			for slot in original.get_surface_count(): materials.append(original.surface_get_material(slot))
			node.mesh = geometry
			node.set_meta(MATERIALS, [original_mesh_ids[original], materials])
	for tier in CampusData.MODEL_TIERS:
		var candidate: String = baseline_files[tier]
		if tier in SHARED_TIERS:
			candidate = DIR + "candidate-%d.scn" % tier
			floor_size += _save_scene(roots[tier], candidate)
		else:
			floor_size += int(baseline_sizes[tier])
		candidate_files.append(candidate)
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
				var differences := []
				for i in a.size():
					if i >= b.size() or a[i] != b[i]: differences.append(i)
				print("Q%d %s different snapshot fields: %s" % [tier, key, differences])
				break
		_expect(before_state == after_state, "Mesh or transform differs after reloading Q%d" % tier)
		await _compare_collision(before, after, tier)
		roots[tier].free()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(_scratch))
	var baseline_pack := _pack("baseline", baseline_files, [])
	var candidate_pack := _pack("candidate", candidate_files, geometry_files)
	_expect(shared > 0 and candidate_pack > 0 and candidate_pack < baseline_pack, "No measured classroom PCK savings")
	print("CLASSROOM SHARE: " + JSON.stringify({"identical_geometries": shared, "baseline_bytes": base_size,
		"scene_bytes": floor_size, "bank_bytes": bank_size, "total_bytes": floor_size + bank_size,
		"saved_bytes": base_size - floor_size - bank_size, "baseline_pck_bytes": baseline_pack,
		"candidate_pck_bytes": candidate_pack, "saved_pck_bytes": baseline_pack - candidate_pack,
		"baseline_pck_sha256": FileAccess.get_sha256(DIR + "baseline.pck"),
		"candidate_pck_sha256": FileAccess.get_sha256(DIR + "candidate.pck"),
		"source_sha256": sources, "failures": failures}))
	quit(int(failures > 0))
