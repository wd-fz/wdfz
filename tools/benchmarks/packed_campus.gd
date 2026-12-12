extends SceneTree
## Read native remaps from --main-pack without the editor's import cache.
## Use the same Godot build on both sides. Subresource IDs may change on rebake.
var _hasher: HashingContext
var _count := 0
var _meshes := {}
var _models := 0
var _failed := false


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	if "--tiers" in OS.get_cmdline_user_args():
		# Exercise low-tier selection before a complete scan can warm extended models.
		_check_tiers()
		CampusData.clear_caches()
		quit(int(_failed))
		return
	_scan("res://assets")
	print("NATIVE MODELS ", _models)
	for tier: int in CampusData.MODEL_TIERS:
		var node := CampusWorld.BakedExterior.instantiate(tier)
		if node == null or not node.has_meta(CampusWorld.BakedExterior.FACADES):
			printerr("Missing baked exterior for tier ", tier)
			_failed = true
		else:
			_hasher = HashingContext.new()
			_hasher.start(HashingContext.HASH_SHA256)
			_count = 0
			_meshes.clear()
			_walk(node)
			print("EXTERIOR ", tier, " ", _count, " ", _meshes.size(), " ", _hasher.finish().hex_encode())
		if node != null: node.free()
	CampusData.clear_caches()
	quit(int(_failed or _models == 0))


func _scan(folder: String) -> void:
	for name in DirAccess.get_files_at(folder):
		if not name.ends_with(".glb.remap"): continue
		var path := folder.path_join(name.trim_suffix(".remap"))
		var scene := ResourceLoader.load(path, "PackedScene") as PackedScene
		var node := scene.instantiate() if scene != null else null
		if node == null or node.find_children("*", "MeshInstance3D", true, false).is_empty():
			printerr("Missing model geometry: ", path)
			_failed = true
		if node != null: node.free()
		_models += 1
	for name in DirAccess.get_directories_at(folder):
		_scan(folder.path_join(name))


func _walk(node: Node) -> void:
	_count += 1
	var transform: Transform3D = node.transform if node is Node3D else Transform3D()
	_hasher.update(var_to_bytes([node.name, node.get_class(), transform]))
	var mesh: Mesh
	if node is MeshInstance3D: mesh = node.mesh
	if node is MultiMeshInstance3D:
		var mm: MultiMesh = node.multimesh
		if mm != null:
			mesh = mm.mesh
			_hasher.update(var_to_bytes([mm.instance_count, mm.get_aabb(), node.get_meta("campus_colors", [])]))
			for index in mm.instance_count:
				_hasher.update(var_to_bytes(CampusPreview.instance_transform(node, index)))
	if mesh != null:
		var id := mesh.get_instance_id()
		if not _meshes.has(id):
			_meshes[id] = _meshes.size()
			for i in mesh.get_surface_count():
				var material := mesh.surface_get_material(i)
				var format: Variant = mesh.surface_get_format(i) if mesh is ArrayMesh else mesh.get_class()
				_hasher.update(var_to_bytes([format, mesh.surface_get_arrays(i), material.resource_name if material else ""]))
		_hasher.update(var_to_bytes(_meshes[id]))
	for child in node.get_children(): _walk(child)


func _expect(ok: bool, message: String) -> void:
	if not ok:
		_failed = true
		printerr("Pack check failed: ", message)


func _check_tiers() -> void:
	var space := CampusSpace.new(CampusData.rooms(), CampusData.layout("out"), CampusData.campus())
	_expect(space.frames.size() == 52, "resident region count")
	for tier: int in CampusData.MODEL_TIERS:
		CampusData.tier = tier
		CampusData.selected_model_detail = tier
		var details := tier >= CampusData.EXTENDED_MIN_DETAIL
		var props := 0
		for letter in "ABCDEFGHIJKLMNOPQ":
			for index in range(1, 10):
				var key := "%s%02d" % [letter, index]
				var mat := ReferenceFinishes.material(key, tier)
				var world := ReferenceFinishes.world_material(key, tier)
				if mat == null or mat.albedo_texture == null or world == null:
					_expect(false, "missing finish " + key)
					continue
				_expect(world != mat and world.uv1_triplanar and world.uv1_world_triplanar and
					not mat.uv1_triplanar and world.albedo_texture == mat.albedo_texture, "projection " + key)
				var close := details and mat.has_meta(&"reference_near_color")
				var normal := details and float(mat.get_meta(&"reference_relief_mm", 0)) > 0
				var orm := details and mat.has_meta(&"reference_orm")
				_expect(mat.albedo_texture.resource_path.ends_with("_detail.png") == close, "color " + key)
				_expect(mat.normal_enabled == normal and (mat.normal_texture != null) == normal, "normal " + key)
				_expect(mat.ao_enabled == orm and (mat.ao_texture != null) == orm and
					mat.ao_texture == mat.roughness_texture, "ORM " + key)
		for path: String in CampusData.EXTENDED_MODELS:
			var expected := String(CampusData.EXTENDED_MODELS[path] if details else CampusData.ORIGINAL_ACTORS.get(path, path))
			var scene := CampusData.actor_scene(path)
			_expect(scene != null and scene.resource_path == expected, "model tier " + path)
			if not details:
				_expect(not ResourceLoader.has_cached(CampusData.EXTENDED_MODELS[path]), "unneeded high model " + path)
			_check_meshes(scene.instantiate() if scene != null else null, path)
		for path: String in [SchoolObjectModels.OBJECTS, SchoolObjectModels.FIXTURES, SchoolObjectModels.VEHICLE]:
			var active := SchoolObjectModels._catalogue(CampusData.actor_key(path))
			for id: String in SchoolObjectModels._catalogue(path):
				var mesh := SchoolObjectModels.finished_mesh(id, path, tier)
				_expect(active.has(id) and mesh != null and mesh.get_surface_count() > 0, "missing prop " + id)
				props += 1
		for id: String in space.frames:
			var suffix := "" if tier == 2 else "_q%d" % tier
			var path := "res://assets/campus%s/scenes/%s.glb" % [suffix, CampusData.model_id(id)]
			var native := CampusData.load_scene(id, tier)
			_expect(native != null and native.resource_path == path, "native region " + id)
			_check_meshes(native.instantiate() if native != null else null, id)
		for id: String in ["lift_admin", "stair_admin_e", "stair_lab_e"]:
			var model := CampusWorld.build_visual(id, tier)
			var part := "LandingIndicator" if id == "lift_admin" else "StairEntranceLining"
			_expect(model != null and model.has_node(part), "fitted visual " + id)
			if model != null: model.free()
		_check_starting_desks(space, tier)
		print("MODEL TIER ", tier, " regions=", space.frames.size(), " actors=", CampusData.EXTENDED_MODELS.size(),
			" props=", props, " finishes=153 failed=", _failed)


## The opening bags bypass a cold mesh index. Fail when a rebaked model no
## longer matches the authored height, even if the item placement test passes.
func _check_starting_desks(space: CampusSpace, tier: int) -> void:
	var school := CampusResident.new()
	school.space = space
	school.active = "teach1"
	root.add_child(school)
	var room := school.prepare("teach1")
	room.visible = true
	var model := room.get_node_or_null("Model") as Node3D
	_expect(model != null and room.visual_tier == tier, "desk model tier %d" % tier)
	if model != null:
		model.visible = true
		for col in range(48, 52):
			var at := InventoryModule.seat_pack_position(CampusData.layout("teach1"), col, 11)
			var height := room.visual_ground.height(at.x, at.z)
			_expect(absf(height - at.y) < 0.000001, "desk %d tier %d surface %f" % [col, tier, height])
	school.free()


func _check_meshes(node: Node, path: String) -> void:
	_expect(node != null and not node.find_children("*", "MeshInstance3D", true, false).is_empty(), "geometry " + path)
	if node != null: node.free()
