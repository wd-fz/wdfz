extends SceneTree
## Isolated classroom inserts and both paths to the ending card.
## godot --path . --script res://tools/capture/capture_wake.gd
## -- --compact --character=xu    Reduced motion and flashes, landscape.
## -- --only=portal               Capture one route.
const UI := preload("res://game/presentation/ui/game_ui.tscn")
const PLAYER := preload("res://game/presentation/actors/player.tscn")
const OUTPUT := "res://build/previews/wake/"
const MARKS := [49,65,85,103,129,158,169,192,220,246,250,254,273]
const COMPACT := [62,112,162,202,244,250,254,273]
var _compact := false
var _student := StudentCast.DEFAULT
var _folder := ""
var _ui: GameUI
var _world: CampusWorld
var _player: PlayerController
var _fx: AudioFx


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var only := ""
	for arg in OS.get_cmdline_user_args():
		if arg=="--compact": _compact = true
		elif arg.begins_with("--character="): _student = arg.trim_prefix("--character=")
		elif arg.begins_with("--only="): only = arg.trim_prefix("--only=")
		else:
			push_error("Unknown option "+arg)
			quit(1)
			return
	if DisplayServer.get_name()=="headless" or not StudentCast.valid(_student) or (only!="" and only not in RealityWake.ROUTES):
		push_error("Choose a display, a playable student and an existing classroom shot")
		quit(1)
		return
	_folder = OUTPUT.path_join(_student+("-compact" if _compact else ""))
	if DirAccess.make_dir_recursive_absolute(_folder)!=OK:
		push_error("Cannot create "+_folder)
		quit(1)
		return
	_stage()
	await process_frame
	var ok := true
	for route: String in RealityWake.ROUTES:
		if only!="" and route!=only: continue
		var finish := await _card(route,false)
		var skip := await _card(route,true)
		if finish==null or skip==null or finish.get_size()!=skip.get_size():
			push_error("Missing or mismatched card frames for "+route)
			ok = false
			break
		print("CARDS ",route," ",finish.compute_image_metrics(skip,false))
	for node in [_fx,_world,_player,_ui]: node.queue_free()
	await process_frame
	CampusData.clear_caches()
	HorrorKit.clear_cache()
	DeathShots.clear_cache()
	if ok: print("WAKE CAPTURED ",_folder)
	quit(0 if ok else 1)


func _stage() -> void:
	root.size = Vector2i(844,390) if _compact else Vector2i(960,540)
	root.content_scale_size = root.size
	CampusData.tier = 0 if _compact else 2
	CampusData.selected_model_detail = CampusData.tier
	var settings := GameSettings.new("user://wake-preview/options.json")
	settings.set_value("quality",CampusData.tier)
	settings.set_value("reduce_flash",int(_compact))
	settings.set_value("camera_motion",0 if _compact else 100)
	settings.set_value("shake",int(not _compact))
	settings.set_value("distortion",0 if _compact else 2)
	_ui = UI.instantiate()
	root.add_child(_ui)
	_ui.apply_glass_settings(settings.values)
	_ui.set_mode("replay")
	_ui.subtitle_mode = 2 if _compact else 1
	_world = CampusWorld.new()
	_world.archive_backdrop = true
	root.add_child(_world)
	_player = PLAYER.instantiate()
	root.add_child(_player)
	_player.enabled = false
	_player.view_motion.shake_enabled = not _compact
	_player.view_motion.shake_strength = 0. if _compact else 1.
	_player.set_physics_process(false)
	_fx = AudioFx.new()
	root.add_child(_fx)
	_fx.enabled = true
	_fx.muted = false


func _card(route: String, skip: bool) -> Image:
	_ui.hide_ending()
	var post := _ui.scene_post()
	post.parameter("hurt",.52)
	post.parameter("night_vision",.8)
	post.weather(.25,.45)
	post.signal_disturbance(.55,.3,false,true)
	var cut := EndingCut.new()
	root.add_child(cut)
	var options := {"character":_student,"reduce_flash":_compact,"card_backdrop":true}
	cut.begin(route,_world,CampusData.campus(),_player,_ui,Callable(),options)
	cut.set_process(false)
	cut.audio = _fx
	_fx.played.clear()
	var ok := skip or await _frames(cut,route)
	cut.end(skip)
	# Skip may finish in a deferred draw in this frame.
	for i in 2:
		if cut.on: await process_frame
	var key := "car" if route=="car_tail" else route
	ok = ok and not cut.on and _ui._card_memory==key and _ui._card_texture!=null
	ok = ok and _player.camera.current and not post._daylight and post._weather_overlay.visible
	ok = ok and (not skip or _fx.played.is_empty())
	var card: Image
	if ok:
		card = _ui._card_texture.get_image()
		var title := route+("-skip.png" if skip else "-finish.png")
		if card.is_empty() or card.save_png(_folder.path_join(title))!=OK: card = null
	cut.queue_free()
	post.reset()
	await process_frame
	return card


func _frames(cut: EndingCut, route: String) -> bool:
	var lead := cut._dur-RealityWake.SECONDS
	for mark: int in (COMPACT if _compact else MARKS):
		cut.k = (lead+mark*.01)/cut._dur
		cut._apply(cut.k)
		await process_frame
		await RenderingServer.frame_post_draw
		if cut._wake==null: return false
		var frame := root.get_texture().get_image()
		var name := "%s-%03d.jpg"%[route,mark]
		if frame.is_empty() or frame.save_jpg(_folder.path_join(name),.945)!=OK: return false
	return cut._saved_frame
