extends SceneTree
## Exercise recovery with either a small local fixture or an actual Android PCK.

const ROOMS := ["teach1", "link2_3", "garage1", "out"]


func _initialize() -> void:
	call_deferred("_run")


func _bounds(scene: Node3D) -> AABB:
	root.add_child(scene)
	var box := AABB()
	var present := false
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		if node.mesh == null: continue
		var part := node.global_transform * node.mesh.get_aabb()
		box = box.merge(part) if present else part
		present = true
	scene.free()
	return box


func _check_room(id: String) -> bool:
	var native := CampusData.load_scene(id, 0)
	if native == null: return false
	var start := Time.get_ticks_usec()
	var fallback := CampusData.instantiate_loaded_model(null, id, 0)
	if fallback == null: return false
	var duration := (Time.get_ticks_usec() - start) / 1000.0
	var expected := _bounds(native.instantiate())
	var actual := _bounds(fallback)
	var equal := not expected.size.is_zero_approx() and expected.is_equal_approx(actual)
	print("FALLBACK ", id, " extent=", equal, " ms=", duration)
	return equal


func _check_package() -> bool:
	# Derive expected rooms from the layout catalog. A missing .source or
	# missing mobile import must not silently shrink the recovery test.
	var rooms := {"out": true}
	for id in CampusData.room_ids():
		rooms[CampusData.model_id(id)] = true
	var finishes := 0
	var passed := true
	for id: String in rooms:
		if not ResourceLoader.exists(CampusData.MOBILE_SCENE_DIR + id + ".glb") or not _check_room(id):
			printerr("Android recovery mismatch: ", id)
			passed = false
	for file in DirAccess.get_files_at(ReferenceFinishes.DIRECTORY):
		var resource := file.trim_suffix(".remap")
		if not resource.ends_with(".tres"): continue
		finishes += 1
		for tier: int in CampusData.MODEL_TIERS:
			var material := ReferenceFinishes.material(resource.trim_suffix(".tres"), tier)
			if material == null or material.albedo_texture == null:
				printerr("Missing Android finish: ", resource, " tier=", tier)
				passed = false
	print("Android package: ", rooms.size(), " rooms, ", finishes, " finishes")
	return passed and rooms.size() >= ROOMS.size() and finishes > 0


func _check_fixture() -> bool:
	CampusEntryLog._measure_on_desktop = true
	var packer := PCKPacker.new()
	var path := "user://forced-model-fallback-%d.pck" % Time.get_ticks_usec()
	if packer.pck_start(path) != OK: return false
	for id: String in ROOMS:
		var original := CampusData.MOBILE_SCENE_DIR + CampusData.model_id(id) + ".glb"
		if packer.add_file(original + ".source", original) != OK: return false
	if packer.flush() != OK or not ProjectSettings.load_resource_pack(path, false): return false
	var failed := false
	for id: String in ROOMS:
		if not _check_room(id): failed = true
	var absent := CampusData.instantiate_loaded_model(null, "lab2", 0)
	if absent != null:
		absent.free()
		failed = true
	var diagnostic := CampusEntryLog.report()
	print(diagnostic)
	failed = failed or not diagnostic.contains("房间模型导入  成功 4/4") or not diagnostic.contains("房间 glTF 回退  成功 4/5")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	return not failed


func _run() -> void:
	var passed := _check_package() if "--packaged" in OS.get_cmdline_user_args() else _check_fixture()
	print("ANDROID MODEL FALLBACK: ", "passed" if passed else "failed")
	quit(int(not passed))
