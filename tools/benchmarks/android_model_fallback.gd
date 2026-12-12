extends SceneTree
## Verify the packaged original-resource path by forcing the native scene to be absent.

const ROOMS := ["teach1", "link2_3", "garage1", "out", "lift_admin", "stair_admin_e", "stair_lab_e"]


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


func _run() -> void:
	var packaged := "--packaged" in OS.get_cmdline_user_args()
	var path := "user://forced-model-fallback-%d.pck" % Time.get_ticks_usec()
	if not packaged:
		var packer := PCKPacker.new()
		if packer.pck_start(path) != OK:
			quit(1)
			return
		for id: String in ROOMS:
			var original := "res://assets/campus_q0/scenes/" + CampusData.model_id(id) + ".glb"
			if packer.add_file(original + ".source", original) != OK:
				quit(1)
				return
		if packer.flush() != OK or not ProjectSettings.load_resource_pack(path, false):
			quit(1)
			return
	var failed := false
	for id: String in ROOMS:
		var native := CampusData.instantiate_model(id, 0)
		var start := Time.get_ticks_usec()
		var fallback := CampusData.instantiate_loaded_model(null, id, 0)
		var duration := (Time.get_ticks_usec() - start) / 1000.0
		if native == null or fallback == null:
			failed = true
			continue
		var expected := _bounds(native)
		var actual := _bounds(fallback)
		var equal := not expected.size.is_zero_approx() and expected.is_equal_approx(actual)
		print("FALLBACK ", id, " extent=", equal, " ms=", duration)
		failed = failed or not equal
	# Only the synthetic pack deliberately omits one additional backup.
	if not packaged:
		var absent := CampusData.instantiate_loaded_model(null, "lab2", 0)
		if absent != null:
			absent.free()
			failed = true
	var diagnostic := CampusEntryLog.report()
	print(diagnostic)
	var total := ROOMS.size()
	var expected_native := "房间模型导入  成功 %d/%d" % [total, total]
	var expected_fallback := "房间 glTF 回退  成功 %d/%d" % [total, total if packaged else total + 1]
	failed = failed or not diagnostic.contains(expected_native) or not diagnostic.contains(expected_fallback)
	if not packaged: DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	print("ANDROID MODEL FALLBACK: ", "failed" if failed else "passed")
	quit(int(failed))
