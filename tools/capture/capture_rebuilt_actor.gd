extends SceneTree
## In-game views of one rebuilt character (docs/plan/审定原图逐项重建模.md). Needs a display:
## godot --path . --script res://tools/capture/capture_rebuilt_actor.gd -- <lin|shen|qiao|xu|teacher|class_boy|class_girl>
## Output: build/previews/rebuilt/<id>/ — the picker stage (full body, three-quarter, back, close-up),
## the opening classroom (the seat from the front three-quarter and from both sides), and the character
## just inside the classroom door with the torch out, standing and walking, while the opening classroom is lit.
## Injected poses for a visual check; not a record of natural play.
const APP := preload("res://game/app/app.tscn")
var id := "lin"
var out := ""


func _initialize() -> void:
	call_deferred("_run")


func _frames(n: int = 6) -> void:
	for _i in n: await process_frame
	await RenderingServer.frame_post_draw


func _save(img: Image, label: String) -> void:
	img.save_png(out.path_join(label + ".png"))
	print("CAPTURED: " + label)


func _run() -> void:
	CampusData.selected_model_detail = CampusData.EXTENDED_MIN_DETAIL
	for arg: String in OS.get_cmdline_user_args():
		if not arg.begins_with("--"): id = arg
	out = "res://build/previews/rebuilt/" + id
	DirAccess.make_dir_recursive_absolute(out)
	if id in StudentCast.IDS: await _picker()
	await _campus()
	quit()


func _dress(actor: StudentAvatar) -> void:
	if id in StudentCast.IDS: actor.dress(id)
	elif id == "teacher": actor.dress_teacher()
	else: actor.dress_classmate(0 if id == "class_boy" else 1)


func _picker() -> void:
	root.content_scale_size = Vector2i.ZERO
	root.size = Vector2i(560, 1000)
	var stage := StudentStudio.new()
	root.add_child(stage)
	stage.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stage.select_character(id)
	for spec: Array in [["选人全身", false, -.12], ["选人四分之三", false, .75], ["选人背面", false, PI - .12], ["选人近景", true, -.12]]:
		stage.set_close_up(bool(spec[1]))
		stage._angle = float(spec[2])
		stage.actor.rotation.y = stage._angle
		await _frames(8)
		_save(stage.viewport_3d.get_texture().get_image(), String(spec[0]))
	stage.queue_free()
	await process_frame


func _look(cam: Camera3D, from: Vector3, at: Vector3) -> void:
	cam.global_position = from
	cam.look_at(at, Vector3.UP)


func _campus() -> void:
	root.size = Vector2i(1280, 720)
	var app: GameApp = APP.instantiate()
	app.saves = SaveStore.new("user://capture-rebuilt-%d/slot.json" % Time.get_ticks_usec())
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	root.add_child(app)
	await process_frame
	DirAccess.remove_absolute(app.saves.side_path("opening_seen"))
	app.start_new_game("easy", "none", id if id in StudentCast.IDS else StudentCast.DEFAULT)
	for _i in 20: await process_frame
	app._play_opening()
	var cut: OpeningCut = app._opening_cut
	cut.set_process(false)
	cut.k = .56
	cut._apply(cut.k)
	var subject: StudentAvatar = cut._me
	if not id in StudentCast.IDS:
		# The opening's teacher or a pupil takes the seat so the same desk checks the rebuilt model.
		subject = cut._teacher if id == "teacher" else StudentAvatar.new()
		if id != "teacher":
			cut._root.add_child(subject)
			_dress(subject)
			subject.transform = cut._me.transform
			subject.advance("sit", 0.0)
			cut._me.hide()
	var seat := subject.global_position
	var facing := -subject.global_basis.z
	var side := facing.cross(Vector3.UP).normalized()
	if id == "teacher":
		_look(cut.cam, seat + facing * 1.9 + side * .9 + Vector3.UP * 1.5, seat + Vector3.UP * 1.1)
		await _save_frames(["讲台前"])
		for _i in 20: subject.advance("read", .05)
		await _save_frames(["讲台前读书"])
	else:
		_look(cut.cam, seat + facing * .85 + side * .75 + Vector3.UP * 1.15, seat + Vector3.UP * .8)
		await _save_frames(["座位斜前方"])
		_look(cut.cam, seat + side * 1.35 + Vector3.UP * .95, seat + Vector3.UP * .62)
		await _save_frames(["座位侧面"])
		# the other side, a little behind: R02's bag hangs on that hip, next to the chair
		_look(cut.cam, seat - side * 1.1 - facing * .45 + Vector3.UP * 1.0, seat + Vector3.UP * .55)
		await _save_frames(["座位另一侧"])
	# the classroom door nearest the seat: a thin wall along x; the leaf gives its exact place
	var room: Dictionary = CampusData.rules().room("teach1")
	var best: Dictionary = {}
	var best_d := INF
	var local_seat := cut._root.to_local(seat) if cut._root != null else seat
	for door: Dictionary in room.get("doors", []):
		if not door.has("leaf"): continue
		var q: Array = door.leaf.closed
		var mid := Vector2((float(q[0]) + float(q[2])) / 2, (float(q[1]) + float(q[3])) / 2)
		var d := mid.distance_to(Vector2(local_seat.x, local_seat.z))
		if d < best_d:
			best_d = d
			best = door
	var q2: Array = best.leaf.closed
	var door_at := Vector3((float(q2[0]) + float(q2[2])) / 2, 0, (float(q2[1]) + float(q2[3])) / 2)
	var inward := Vector3(0, 0, signf(local_seat.z - door_at.z))      # from the door into the classroom
	print("door ", best.get("key", ""), " at ", door_at, " inward ", inward)
	var actor := StudentAvatar.new()
	cut._root.add_child(actor)
	_dress(actor)
	actor.position = door_at + inward * .35
	actor.look_at(cut._root.to_global(door_at + inward * 2.0), Vector3.UP)   # the rig faces -Z: into the room
	for _i in 12: actor.advance("idle", .05, 1.0, 1)
	var g := cut._root.global_transform
	_look(cut.cam, g * (door_at + inward * 3.0 + Vector3(.8, 1.55, 0)), g * (door_at + inward * .35 + Vector3.UP * 1.0))
	await _save_frames(["门内持手电"])
	_look(cut.cam, g * (door_at + inward * 1.9 + Vector3(-1.1, 1.25, 0)), g * (door_at + inward * .35 + Vector3.UP * .9))
	await _save_frames(["门框旁侧看"])
	for _i in 10: actor.advance("walk", .05, 1.0, 1)
	_look(cut.cam, g * (door_at + inward * 2.6 + Vector3(-.6, 1.6, 0)), g * (door_at + inward * .35 + Vector3.UP * 1.0))
	await _save_frames(["门口走动持手电"])
	cut.end(true)
	app.return_to_menu()
	app.queue_free()
	await process_frame


func _save_frames(labels: Array) -> void:
	await _frames(6)
	for label: String in labels:
		_save(root.get_texture().get_image(), label)
