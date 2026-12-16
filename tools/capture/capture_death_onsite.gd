extends SceneTree
## Real gameplay worlds, live death effects. No standalone death sets.
## godot --path . --script res://tools/capture/capture_death_onsite.gd
## Output: build/previews/death-onsite/<world>-<cause>-<phase>.png
## Add -- --drive=drive_crash, --drive=drive_caught or --drive=drive_return_school
## to enter through one simulated chase step on the dedicated capture profile.


func _initialize() -> void:
	call_deferred("_run")


func _frames(n: int = 4) -> void:
	for _i in n: await process_frame


func _shot(name: String) -> bool:
	await _frames()
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image==null or image.is_empty() or image.save_png("res://build/previews/death-onsite/"+name+".png")!=OK:
		push_error("Could not capture "+name)
		return false
	return true


func _run() -> void:
	var drive := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--drive="):
			drive = arg.trim_prefix("--drive=")
			if drive not in CarChaseRules.DEATHS:
				push_error("Unknown road death "+drive)
				quit(1)
				return
	root.size = Vector2i(1280,720) if drive.is_empty() else Vector2i(960,540)
	if not drive.is_empty(): root.content_scale_size = root.size
	DirAccess.make_dir_recursive_absolute("res://build/previews/death-onsite")
	var app: GameApp = preload("res://game/app/app.tscn").instantiate()
	app.saves = SaveStore.new("user://death-onsite-capture/unused.json")
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	app.settings.set_value("quality",0 if drive.is_empty() else 1)
	if not drive.is_empty(): app.settings.set_value("reduce_flash",0)
	app.settings.save_file()
	root.add_child(app)
	await _frames()
	app.wuda_roll = func() -> float: return 1
	app.start_new_game("hard","none")
	if app._opening_cut!=null and app._opening_cut.on: app._opening_cut.end(true)
	else: app.ui._end_opening(true)
	await _frames(8)
	app._stand_up()
	app.set_process(false)
	app.set_physics_process(false)
	app.player.set_physics_process(false)
	var ok := true
	if drive.is_empty(): ok = await _sites(app)
	else: ok = await _drive(app,drive)
	app.return_to_menu()
	app.queue_free()
	await _frames()
	CampusData.clear_caches()
	quit(0 if ok else 1)


func _sites(app: GameApp) -> bool:
	app.ui.cut_mode(true)
	for sample: Array in [["teach1","patrol"],["teach1","drown"],["teach1","san"],["garage1","garage"],["out","swarm"],["out","neck"]]:
		var world_id := String(sample[0])
		var cause := String(sample[1])
		if app.session.world_id != world_id:
			var pose: Dictionary
			if world_id=="out":
				var at := CampusGeometry.to_scene(null,Vector2(1077.5,2060))
				pose = {"position":[at.x,.05,at.y],"yaw":CampusGeometry.yaw_from_ang(-PI*.5),"pitch":0.0}
			else: pose = app.campus().default_spawn(world_id)
			var why := app.travel(world_id,pose,false)
			if not why.is_empty():
				push_error(why)
				return false
		app.player.enabled = false
		app.player.set_physics_process(false)
		app.player.set_pitch(0)
		app.ui.cut_mode(true)
		await _frames(6)
		var world := app._campus_world()
		# The simulation is frozen. Initialise each new world's real lighting as
		# the HUD tick normally does, instead of capturing its uninitialised fog.
		world.update_lighting(.2,app.school().tsec,app.player.camera)
		var position := app.player.global_position
		var ahead := position-app.player.camera.global_basis.z*1.4
		if cause=="patrol": world.show_patrol(true,Vector2(ahead.x,ahead.z),position.y,position)
		if cause=="garage": world.show_garage_shadow(true,Vector2(ahead.x,ahead.z),position.y)
		if not await _shot(world_id+"-"+cause+"-before"): return false
		app._start_death_cg(cause)
		for phase: float in [.25,.58,.78]:
			app._death_cg.update(app._death_cg.dur*phase)
			if not await _shot(world_id+"-"+cause+"-"+str(roundi(phase*100))): return false
		app._stop_death_cg()
		world.show_patrol(false,Vector2.ZERO,0,Vector3.ZERO)
		world.show_garage_shadow(false,Vector2.ZERO,0)
		await _frames()
		print("ONSITE CAPTURED: "+world_id+" / "+cause)
	return true


## Seed only the approach. The game determines the actual failure, starts
## the scene on the current lens and releases the car at the death card.
func _drive(app: GameApp, cause: String) -> bool:
	app.school().day = 2
	var state := CarChaseRules.new_state()
	var fork: Array = CarChaseRules.FORKS[0]
	match cause:
		"drive_crash":
			state.merge({"distance":float(fork[0])-.01,"speed":20.},true)
		"drive_caught":
			state.pursuit = CarChaseRules.PURSUIT_LIMIT-2.
		"drive_return_school":
			state.merge({"distance":float(fork[0])+CarChaseRules.FORK_CLEAR-.3,
				"branch":-int(fork[1]),"speed":20.,"nextObstacle":2},true)
	app.garage().chase = state
	app._enter_drive()
	app._present_drive(state)
	if not await _shot("road-"+cause+"-before"): return false
	var driver := app._drive_view.camera
	Input.action_press("move_forward")
	app._drive_step(.05)
	Input.action_release("move_forward")
	var cut := app._death_cg
	if not app.story().dead or app.story().death_source!=cause or not is_instance_valid(cut):
		push_error("The road did not produce "+cause)
		return false
	for percent in [5,19,33,44,57,68,78,87,95]:
		cut.update(cut.dur*percent/100.)
		if cut.cam!=driver or not driver.current or app._drive_view.is_processing():
			push_error("The highway camera was lost at %d%% of %s"%[percent,cause])
			return false
		if not await _shot("road-%s-%02d"%[cause,percent]): return false
	app._finish_death()
	if not app.player.camera.current or is_instance_valid(app._drive_view):
		push_error("The road was not released after "+cause)
		return false
	print("ONSITE CAPTURED: road / "+cause)
	return true
