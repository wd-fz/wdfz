@abstract
extends SceneTree
## Each capture runs a new profile with the chosen student. Only
## the setup, PNG readback and teardown are common to these routes.
const APP := preload("res://game/app/app.tscn")
const OUTPUT := "res://build/previews/endings/"
var _compact := false
var _student := StudentCast.DEFAULT
var _folder := OUTPUT


@abstract func _take(app: GameApp) -> bool
@abstract func _route() -> String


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
	var ok := await _start(app)
	if ok: ok = await _take(app)
	app.return_to_menu()
	app.queue_free()
	for i in 4: await process_frame
	CampusData.clear_caches()
	DeathShots.clear_cache()
	HorrorKit.clear_cache()
	if ok: print(_route()," CAPTURED ",_folder)
	else: push_error(_route()+" capture or state restoration failed")
	quit(0 if ok else 1)


func _start(app: GameApp) -> bool:
	if not app.start_new_game("easy","none",_student): return false
	if app._opening_cut!=null and app._opening_cut.on: app._opening_cut.end(true)
	else: app.ui._end_opening(true)
	var limit := Time.get_ticks_msec()+400000
	while app.starting() and Time.get_ticks_msec()<limit: await process_frame
	if app.starting(): return false
	for i in 7: await process_frame
	if app.school().seated: app._stand_up()
	return app.session!=null and app.session.character_id==_student


func _shot(label: String) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image==null or image.is_empty() or image.get_size()!=root.size: return false
	return image.save_png(_folder.path_join(label+".png"))==OK
