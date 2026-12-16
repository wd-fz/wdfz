extends SceneTree
## The live west gate and the return to class. Uses an isolated slot,
## takes the real outdoor route and checks restoration on return.
## godot --path . --script res://tools/capture/capture_endings.gd
## -- --character=xu --compact    Landscape, steady, with flash reduction.
const APP := preload("res://game/app/app.tscn")
const OUTPUT := "res://build/previews/endings/"
const MARKS := [
	["face-1-red-lamp",.583],["face-1-last-red",1.247],
	["face-2-green-lamp",1.319],["face-2-wings",1.841],
	["face-2-step",2.658],["face-2-traffic",3.812],["face-2-cycle",4.052],
	["face-3-turning",4.801],["face-3-watching",5.683],
	["face-3-gathering",6.655],["face-3-glance",7.035],
	["face-3-windows",7.889],["face-4-crowd",9.395],
	["face-4-mist",10.052],["face-4-gone",10.513],
	["face-5-desk",11.563],["face-5-classroom",13.21],["face-5-still",13.525],
]
var _compact := false
var _student := StudentCast.DEFAULT
var _folder := OUTPUT


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg=="--compact": _compact = true
		elif arg.begins_with("--character="): _student = arg.trim_prefix("--character=")
		else:
			push_error("Unknown option "+arg)
			quit(1)
			return
	if DisplayServer.get_name()=="headless" or not StudentCast.valid(_student):
		push_error("Choose a display and a playable student")
		quit(1)
		return
	if _compact or _student!=StudentCast.DEFAULT:
		_folder = OUTPUT.path_join(_student+("-compact" if _compact else ""))
	if DirAccess.make_dir_recursive_absolute(_folder)!=OK:
		push_error("Cannot create "+_folder)
		quit(1)
		return
	root.size = Vector2i(844,390) if _compact else Vector2i(1280,720)
	root.content_scale_size = root.size
	var app: GameApp = APP.instantiate()
	var path := "user://endings-preview/run-%d-%d"%[OS.get_process_id(),Time.get_ticks_usec()]
	app.saves = SaveStore.new(path.path_join("slot.json"))
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	app.settings.set_value("quality",0 if _compact else 2)
	app.settings.set_value("reduce_flash",int(_compact))
	app.settings.set_value("shake",int(not _compact))
	app.settings.set_value("camera_motion",0 if _compact else 100)
	app.settings.set_value("distortion",0 if _compact else 2)
	app.settings.save_file()
	root.add_child(app)
	for i in 3: await process_frame
	app.wuda_roll = func() -> float: return 1.
	var ok := await _outdoor(app)
	if ok: ok = await _take(app)
	app.return_to_menu()
	app.queue_free()
	for i in 4: await process_frame
	CampusData.clear_caches()
	DeathShots.clear_cache()
	HorrorKit.clear_cache()
	if ok: print("WEST CAPTURED ",_folder)
	else: push_error("West gate capture or state restoration failed")
	quit(0 if ok else 1)


func _outdoor(app: GameApp) -> bool:
	if not app.start_new_game("easy","none",_student): return false
	if app._opening_cut!=null and app._opening_cut.on: app._opening_cut.end(true)
	else: app.ui._end_opening(true)
	var limit := Time.get_ticks_msec()+400000
	while app.starting() and Time.get_ticks_msec()<limit: await process_frame
	if app.starting(): return false
	for i in 7: await process_frame
	if app.school().seated: app._stand_up()
	var gate := EndingCut.gate_scene(CampusData.campus(),"w")
	var at := gate+Vector3(RollcallCard.EXIT_OFFSET+20.,.225,-RollcallCard.EXIT_NORTH)*CampusGeometry.U2M
	var issue := app.travel("out",{"position":[at.x,at.y,at.z],"yaw":PI*.5,"pitch":-.12},false)
	if issue!="":
		push_error(issue)
		return false
	for i in 12: await process_frame
	return app.session.world_id=="out" and app.session.character_id==_student


func _take(app: GameApp) -> bool:
	var world: CampusWorld = app.router.world_instance()
	var reader := world.get_node_or_null("FixedProps/WestGateReader") as Node3D
	if reader==null: return false
	if not await _shot("face-0-before"): return false
	var previous := reader.visible
	var pose := app.player.camera.global_transform
	app._reach_ending("face")
	var cut := app._ending_cut
	if cut==null or not cut.on or cut.kind!="face": return false
	cut.set_process(false)
	for spec: Array in MARKS:
		var label: String = spec[0]
		var t: float = spec[1]
		cut.k = t/cut._dur
		cut._apply(cut.k)
		var lamp := cut._west.reader.signal_lamp.emission
		if label.begins_with("face-1-") and lamp!=Color("d23a2e"): return false
		if label.begins_with("face-2-") and lamp!=Color("61d693"): return false
		if reader.visible!=(previous and t>=cut._dur-RealityWake.SECONDS): return false
		if label=="face-3-windows" and not cut._west.windows.is_visible_in_tree(): return false
		if not await _shot(label): return false
		print("WEST ",label," t ",t," camera ",cut.cam.global_position," FOV ",cut.cam.fov)
	cut.end(false)
	for i in 4: await process_frame
	var restored := not cut.on and not paused and app.player.camera.current and reader.visible==previous
	if not restored or not app.player.camera.global_transform.is_equal_approx(pose): return false
	if not app.ui.ending_panel.visible or app.ui._card_memory!="face": return false
	return await _shot("face-6-card")


func _shot(label: String) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image==null or image.is_empty() or image.get_size()!=root.size: return false
	return image.save_png(_folder.path_join(label+".png"))==OK
