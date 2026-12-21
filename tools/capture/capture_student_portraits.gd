extends SceneTree
## Use the loaded lobby model and its real lighting. --approved is still
## accepted for old build commands. All five tiers use the same actors.
func _initialize() -> void:
	call_deferred("capture")


func capture() -> void:
	var args := OS.get_cmdline_user_args()
	var folder := "res://assets/characters/approved/"
	var angles := args.has("--angles")
	var output_index := args.find("--out")
	if output_index != -1:
		if output_index + 1 >= args.size() or not args[output_index + 1].is_absolute_path():
			push_error("--out requires an absolute folder")
			quit(1)
			return
		folder = args[output_index + 1]
		if DirAccess.make_dir_recursive_absolute(folder) != OK:
			push_error("Could not create " + folder)
			quit(1)
			return
	elif angles:
		push_error("Supply --out for angle sheets")
		quit(1)
		return
	CampusData.selected_model_detail = CampusData.EXTENDED_MIN_DETAIL if args.has("--approved") else 0
	root.content_scale_size = Vector2i.ZERO
	root.size = Vector2i(560, 600)
	var stage := StudentStudio.new()
	root.add_child(stage)
	stage.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stage.set_process(false)
	for id: String in StudentCast.IDS:
		if args.has("--xu-only") and id != "xu": continue
		stage.select_character(id)
		stage.set_close_up(true)
		var expected := CampusData.extended_model_path("cast/" + id, CampusData.selected_model_detail)
		if expected.is_empty() or stage.actor.skeleton == null or stage.actor._model.scene_file_path != expected:
			push_error("Missing approved actor " + id)
			quit(1)
			return
		for yaw in ([-60, -30, 0, 30, 60] if angles else [0]):
			stage.actor.rotation.y = deg_to_rad(float(yaw))
			for i in 2:
				stage.viewport_3d.render_target_update_mode = SubViewport.UPDATE_ONCE
				await RenderingServer.frame_post_draw
			var img := stage.viewport_3d.get_texture().get_image()
			if img == null or img.is_invisible():
				push_error("Empty portrait for " + id)
				quit(1)
				return
			var result: Error
			if angles:
				result = img.save_png(folder.path_join("%s-%d.png" % [id, yaw]))
			else:
				img.resize(280, 300, Image.INTERPOLATE_LANCZOS)
				result = img.save_webp(folder.path_join(id + ".webp"), false, .93)
			if result != OK:
				push_error("Could not render portrait " + id)
				quit(1)
				return
	stage.queue_free()
	await process_frame
	quit()
