extends SceneTree
## Live classroom, on a new isolated capture profile for each take.
## godot --path . --script res://tools/capture/capture_opening.gd
## -- --exam --character=shen   Sign, answer, submit, dismiss, wake and start the clock.
## -- --compact                 Low detail, landscape, no camera motion, reduced flashes.
const APP := preload("res://game/app/app.tscn")
const OUTPUT := "res://build/previews/opening/"
const INTRO := [["1-back-row",.12],["2-teacher",.34],["3-dust-stops",.457],
	["3-pen-down",.481],["3-first-name",.514],["3-last-stroke",.556],["3-turn-to-you",.569]]
const DESK := [["4-seat",.601],["4-arms",.643],["4-slump",.66],["4-eyes",.682],["4-sleeve",.701],
	["5-blink",.727],["5-desk",.8],["5-brace",.815],["5-wake",.85],["5-stare",.876],["6-handover",.98]]

var _folder := OUTPUT
var _exam := false
var _compact := false
var _id := StudentCast.DEFAULT


func _initialize() -> void:
	call_deferred("_run")


func _shot(title: String) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image==null or image.is_empty() or image.save_png(_folder.path_join(title+".png"))!=OK:
		push_error("Could not capture "+title)
		return false
	return true


func _submit(app: GameApp) -> bool:
	app._start_at_desk("hard","none",_id,true)
	var until := Time.get_ticks_msec()+300000
	while app.starting() and Time.get_ticks_msec()<until: await process_frame
	if app.starting() or not app.exam_flow.panel_visible(): return false
	var exam := app.exam_flow.paper()
	var panel := app.exam_flow.panel
	if not app.school().seated or exam.phase!="waiting": return false
	panel._submit.pressed.emit()
	if exam.phase!="writing": return false
	for i in exam.question_count():
		panel._go(i)
		panel._pick(0)
	panel._submit.pressed.emit()
	panel._submit.pressed.emit()
	if exam.phase!="graded": return false
	panel._submit.pressed.emit()
	return true


func _frames(app: GameApp) -> bool:
	if _exam:
		if not await _submit(app): return false
	else:
		if not app.start_new_game("easy","none",_id): return false
		app._play_opening()
	var cut := app._opening_cut
	if not is_instance_valid(cut) or not cut.on or cut.short!=_exam: return false
	cut.set_process(false)
	var bag := app.items().ground.any(func(e: Dictionary) -> bool:
		return e.world=="teach1" and e.id==InventoryModule.STANDARD_PACK)
	print("SEAT ",cut._me.position," bag ",bag," visible beside arm ",cut._pose.has_pack)
	if _exam and bag and not cut._pose.has_pack: return false
	var seat := app.player.camera.global_transform
	var clock := app.school().tsec
	var marks := [] if _exam else INTRO.duplicate()
	marks.append_array(DESK)
	for spec: Array in marks:
		var t := float(spec[1])
		cut.k = inverse_lerp(OpeningCut.SHORT_FROM,1.,t) if cut.short else t
		cut._apply(OpeningCut.story_time(cut.k,cut.short))
		if not await _shot(spec[0]): return false
		if app.player.enabled or app.school().tsec!=clock: return false
		if _exam and app.speedrun.run.get("status")!="ready": return false
	if not cut.cam.global_transform.is_equal_approx(seat): return false
	cut.tick(.6)
	if cut.on or not app.player.camera.current or not app.player.enabled or paused: return false
	if _exam:
		if app.exam_flow.paper().phase!="done" or app.speedrun.run.get("status")!="running": return false
		print("EXAM: seated, signed, submitted, woke, timer running")
	# One real gameplay frame after the final shot and the UI handoff.
	return await _shot("7-control")


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg=="--exam": _exam = true
		elif arg=="--compact": _compact = true
		elif arg.begins_with("--character="): _id = arg.trim_prefix("--character=")
		else:
			push_error("Unknown option "+arg)
			quit(1)
			return
	if not StudentCast.valid(_id) or DisplayServer.get_name()=="headless":
		push_error("Choose a playable student and a display")
		quit(1)
		return
	root.size = Vector2i(844,390) if _compact else Vector2i(1280,720)
	root.content_scale_size = root.size
	if _exam or _compact or _id!=StudentCast.DEFAULT:
		_folder = OUTPUT.path_join(("exam-" if _exam else "full-")+_id+("-compact" if _compact else ""))
	DirAccess.make_dir_recursive_absolute(_folder)
	var app: GameApp = APP.instantiate()
	var base := "user://opening-preview/take-%d-%d"%[OS.get_process_id(),Time.get_ticks_usec()]
	app.saves = SaveStore.new(base.path_join("slot.json"))
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	app.settings.set_value("quality",0 if _compact else 2)
	app.settings.set_value("reduce_flash",int(_compact))
	if _compact:
		app.settings.set_value("camera_motion",0)
		app.settings.set_value("shake",0)
		app.settings.set_value("distortion",0)
	app.settings.save_file()
	root.add_child(app)
	await process_frame
	await process_frame
	app.wuda_roll = func() -> float: return 1.
	var ok := await _frames(app)
	if not ok: push_error("Opening did not complete at the student's desk")
	app.return_to_menu()
	app.queue_free()
	for i in 4: await process_frame
	CampusData.clear_caches()
	if ok: print("OPENING CAPTURED: ",_folder)
	quit(0 if ok else 1)
