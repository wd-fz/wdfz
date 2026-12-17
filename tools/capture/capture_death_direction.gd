extends SceneTree
## Runtime archive route, with actual maps, scene assets, settings and physical camera.
## -- --out=/path --from=1 --to=N (defaults to the entire catalogue) --mobile --reduced --verify-flash
## --size=960x540 overrides the normal image size. --steady disables shake, camera motion and distortion.
## Use --only=16,18 --samples=.25,.51,.73 --quality=2 --character=lin to inspect a transition.
const UI := preload("res://game/presentation/ui/game_ui.tscn")
const CHECKPOINTS := [.25,.45,.72,.90,1.0]
func _initialize() -> void: call_deferred("_run")

func _run() -> void:
	var output := "res://build/previews/death-direction"
	var extras := ""
	var entries: Array = CampusData.archive().deaths.duplicate()
	entries.append(ArchiveFlow.KNOCK)
	var only: Array[int] = []
	var samples: Array[float] = []
	var quality := 1
	var character := ""
	var first := 1
	var last := entries.size()
	var reduced := false
	var mobile := false
	var steady := false
	var size := Vector2i.ZERO
	var verify_flash := false
	var failures := 0
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--extras="): extras = arg.trim_prefix("--extras=")
		if arg.begins_with("--only="):
			for item in arg.trim_prefix("--only=").split(","):
				if not item.is_valid_int() or item.to_int()<1 or item.to_int()>entries.size():
					push_error("Unknown capture number "+item)
					quit(1)
					return
				only.append(item.to_int())
		if arg.begins_with("--samples="):
			for item in arg.trim_prefix("--samples=").split(","):
				if not item.is_valid_float() or item.to_float()<0. or item.to_float()>1.:
					push_error("Invalid sample position "+item)
					quit(1)
					return
				samples.append(item.to_float())
		if arg.begins_with("--character="):
			character = arg.trim_prefix("--character=")
			if not StudentCast.valid(character):
				push_error("Unknown student "+character)
				quit(1)
				return
		if arg.begins_with("--quality="):
			var level := arg.trim_prefix("--quality=")
			if not level.is_valid_int() or level.to_int()<0 or level.to_int()>4:
				push_error("Invalid quality tier "+level)
				quit(1)
				return
			quality = level.to_int()
		if arg.begins_with("--out="): output = arg.trim_prefix("--out=")
		if arg.begins_with("--from="): first = arg.trim_prefix("--from=").to_int()
		if arg.begins_with("--to="): last = arg.trim_prefix("--to=").to_int()
		if arg == "--reduced": reduced = true
		if arg == "--mobile": mobile = true
		if arg == "--steady": steady = true
		if arg.begins_with("--size="):
			var dims := arg.trim_prefix("--size=").to_lower().split("x")
			if dims.size()!=2 or not dims[0].is_valid_int() or not dims[1].is_valid_int() or dims[0].to_int()<=0 or dims[1].to_int()<=0:
				push_error("Invalid dimensions "+arg)
				quit(1)
				return
			size = Vector2i(dims[0].to_int(),dims[1].to_int())
		if arg == "--verify-flash": verify_flash = true
	if first<1 or last<first or last>entries.size() or only.any(func(i: int) -> bool: return i<first or i>last):
		push_error("Invalid capture range %d..%d (%d entries)" % [first,last,entries.size()])
		quit(1)
		return
	var custom := not samples.is_empty()
	if not custom: samples.assign(CHECKPOINTS)
	if size==Vector2i.ZERO: size = Vector2i(844,390) if mobile else Vector2i(1280,720)
	root.size = Vector2i(320,180) if verify_flash else size
	root.content_scale_size = root.size
	DirAccess.make_dir_recursive_absolute(output)
	if extras != "": DirAccess.make_dir_recursive_absolute(extras)
	var settings := GameSettings.new("user://capture-death-direction/settings.json")
	settings.set_value("quality",quality)
	settings.set_value("reduce_flash",int(verify_flash or reduced))
	settings.set_value("glass",3)
	if steady:
		settings.set_value("camera_motion",0)
		settings.set_value("shake",0)
		settings.set_value("distortion",0)
	var ui: GameUI = UI.instantiate()
	root.add_child(ui)
	ui.apply_glass_settings(settings.values)
	await process_frame
	for i in range(first-1,last):
		if not only.is_empty() and not only.has(i+1): continue
		var entry: Dictionary = entries[i]
		var stage := ArchiveStage.new()
		root.add_child(stage)
		var worlds: Array[WorldDefinition] = [load("res://content/worlds/campus/%s.tres" % String(entry.stage))]
		var actor := String(StudentCast.IDS[i%StudentCast.IDS.size()]) if character.is_empty() else character
		var error := stage.begin(entry,worlds,ui,settings,true,actor)
		if not error.is_empty(): push_error(error); quit(1); return
		stage.set_process(false)
		stage._skip.hide()
		await physics_frame
		await physics_frame
		var death := stage.death
		if verify_flash:
			var maximum := await _luminance_step(death)
			print("D%02d max screen luminance step %.4f / 0.1s" % [i+1,maximum])
			if maximum>.25: failures += 1
			stage.cancel()
			stage.queue_free()
			await process_frame
			continue
		for number in samples.size():
			if not custom and (reduced or mobile) and number != 2: continue
			death.update(samples[number]*death.dur)
			await process_frame
			await RenderingServer.frame_post_draw
			var path := "%s/D%02d-%02d.jpg" % [output,i+1,number+1]
			var image := root.get_texture().get_image()
			if image.is_empty() or image.save_jpg(path,.85) != OK: push_error(path); quit(1); return
		if extras != "":
			var midpoint := float(CHECKPOINTS[2])*death.dur
			death.reduced_flash = true
			death.update(midpoint)
			await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_jpg("%s/D%02d-reduced.jpg" % [extras,i+1],.86)
			if i+1 in [2,8,15,21,26]:
				root.size = Vector2i(844,390)
				root.content_scale_size = root.size
				death.update(midpoint)
				await process_frame
				await RenderingServer.frame_post_draw
				root.get_texture().get_image().save_jpg("%s/D%02d-phone.jpg" % [extras,i+1],.86)
				root.size = Vector2i(1280,720)
				root.content_scale_size = root.size
		stage.cancel()
		stage.queue_free()
		await process_frame
		print("CAPTURED D%02d" % (i+1))
	ui.queue_free()
	await process_frame
	CampusData.clear_caches()
	quit(1 if failures>0 else 0)

func _luminance_step(death: DeathCG) -> float:
	var previous := PackedFloat32Array()
	var maximum := 0.0
	for i in ceili(death.dur*10)+1:
		death.update(minf(i*.1,death.dur))
		await process_frame
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		image.resize(32,18,Image.INTERPOLATE_LANCZOS)
		var sample := PackedFloat32Array()
		sample.resize(32*18)
		var delta := 0.0
		for y in 18:
			for x in 32:
				var at := y*32+x
				sample[at] = image.get_pixel(x,y).srgb_to_linear().get_luminance()
				if not previous.is_empty(): delta += absf(previous[at]-sample[at])
		maximum = maxf(maximum,delta/sample.size())
		previous = sample
	return maximum
