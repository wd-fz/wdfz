extends "res://tests/support/test_suite.gd"

const Primer := preload("res://game/presentation/cinematics/wake_book.gd")
const Desk := preload("res://game/presentation/cinematics/wake_desk.gd")
const Speaker := preload("res://game/presentation/cinematics/wake_speaker.gd")
const Palms := preload("res://game/presentation/cinematics/cut_palms.gd")


func test_inserts() -> void:
	_callers()
	for direct in [false,true]:
		_filters(direct)
	for student in StudentCast.IDS:
		var name := OpeningStory.student_name(student)
		var book := Primer.new(name,true)
		root.add_child(book)
		book.position = Desk.OPEN
		var strokes := 0
		for letter in name: strokes += Primer.Ink.GLYPHS[letter].size()
		check(book.sign.strokes.size()==strokes and book.sign.distance>0.,
			"the exercise page bears every stroke of "+student)
		check(book.position.x+Primer.WIDTH<.079 and book.position.z-Primer.EDGE>-.505,
			"the book leaves room for the real pen and vertical books")
		for ending in ["cyber","car_tail"]:
			var desk := Desk.new(ending,student,book)
			root.add_child(desk)
			desk.sample(1.21,1.)
			var before := desk.hand.model.transform
			desk.sample(2.19,1.)
			var wrist := desk.hand.model.position
			var offset := float(Palms.FIT[student][0])*float(HandsView.SIZE[student])
			if desk.on_paper:
				check(absf(wrist.y-Desk.OPEN.y-Primer.TOP-offset)<.0002 and
					desk.focus.z<Desk.OPEN.z+Primer.EDGE and absf(desk.focus.x-Desk.OPEN.x)<Primer.WIDTH,
					"the index pad is over the right exercise page for "+student)
			else:
				check(wrist.z>-.14 and desk.focus.z<-.14 and wrist.y<before.origin.y-.008 and
					absf(wrist.y-Desk.SURFACE-offset)<.0002,
					"the hand spans the desk edge and settles on the wood for "+student)
			desk.sample(1.21,1.)
			check(desk.hand.model.transform.is_equal_approx(before),
				"a backward seek restores the local wrist of "+student)
			desk.free()
		book.free()


func _callers() -> void:
	for id: String in ["lin","qiao","shen","xu","teacher"]:
		var actor := Speaker.new()
		if id=="teacher": actor.dress_teacher()
		else: actor.dress(id)
		root.add_child(actor)
		var face := actor._face
		check(face!=null and face.get_blend_shape_count()==2,"separate blink and jaw poses for "+id)
		if face!=null:
			_channels(actor)
			_lips(actor)
			if id!="teacher":
				var quiet := DeathDouble.make(id)
				root.add_child(quiet)
				var peer := quiet.get_node(actor.get_path_to(face)) as MeshInstance3D
				check(peer.mesh!=face.mesh and peer.get_blend_shape_count()==1,
					"the ordinary double cannot inherit a speaking pose "+id)
				quiet.free()
		actor.free()


func _channels(actor: Speaker) -> void:
	for target in StudentCast.IDS:
		actor.addressed = target
		actor.pronounce(Speaker.CALL+.119)
		var first := actor._face.get_blend_shape_value(1)
		var wide := actor._face.lod_bias
		actor.pronounce(Speaker.CALL+.377)
		var second := actor._face.get_blend_shape_value(1)
		var detail := actor._face.lod_bias
		check(Vector2(first,second).is_equal_approx(Speaker.VOWELS[target]) and actor._recess.visible,
			"both syllables follow the addressee "+target)
		actor.pronounce(2.087)
		actor.set_blink(1.)
		check(is_zero_approx(actor._face.get_blend_shape_value(1)) and not actor._recess.visible and
			is_equal_approx(actor._face.get_blend_shape_value(0),1.),"the mouth closes before the reply and blink")
		actor.set_blink(0.)
		actor.pronounce(Speaker.CALL+.119)
		check(is_equal_approx(first,actor._face.get_blend_shape_value(1)),"the first syllable can be sought directly")
		check(detail>wide and is_equal_approx(actor._face.lod_bias,wide) and is_equal_approx(wide,1.),
			"the caller keeps the close-up detail only while facing the lens")


func _lips(actor: Speaker) -> void:
	var face := actor._face
	var model := face.mesh as ArrayMesh
	var rig := actor.skeleton
	var head := rig.global_transform*rig.get_bone_global_rest(rig.find_bone("Head"))
	var to_head := head.affine_inverse()*face.global_transform
	var mark: Vector4 = Speaker.MOUTH[actor.character]
	var raised := 0
	var lowered := 0
	var intact := true
	for i in model.get_surface_count():
		var points: PackedVector3Array = model.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
		var posed: PackedVector3Array = model.surface_get_blend_shape_arrays(i)[1][Mesh.ARRAY_VERTEX]
		if model.surface_get_material(i).resource_name.to_lower()!="skin":
			intact = intact and points==posed
			continue
		for index in points.size():
			if posed[index]==points[index]: continue
			var rest := (to_head*points[index])*1000.
			var delta := to_head.basis*(posed[index]-points[index])*1000.
			if rest.y>mark.y+17.1 or delta.length()>14.: intact = false
			if absf(rest.x-mark.x)<11. and absf(rest.y-mark.y)<5. and rest.z< -52.:
				if delta.y>1.: raised += 1
				if delta.y< -4.: lowered += 1
	check(intact and raised>8 and lowered>8,"both lip rims part without changing eyes, glasses or clothing on "+actor.character)


func _filters(direct: bool) -> void:
	var post := ScenePost.new(direct)
	root.add_child(post)
	post.parameter("hurt",.36)
	post.parameter("night_vision",.8)
	post.parameter("exposure",.79)
	post.weather(.56,.13)
	post.signal_disturbance(.5,.1,false,true)
	post.daylight_insert(true)
	post.parameter("hurt",.07)
	post.parameter("blur",.58)
	post.parameter("exposure",.87)
	post.weather(.7,.11)
	post.signal_disturbance(.22,-.8,false,true)
	var grade := post.material as ShaderMaterial
	check(not post._weather_overlay.visible and not post._signal_overlay.visible and
		is_zero_approx(grade.get_shader_parameter("hurt")) and is_zero_approx(grade.get_shader_parameter("night_vision")),
		"an injury, night vision, signal noise and weather cannot leak into daylight")
	if not direct: check(is_equal_approx(grade.get_shader_parameter("exposure"),1.),"exposure stays neutral across a shader change")
	post.daylight_insert(false)
	check(post._weather_overlay.visible and post._signal_overlay.visible and
		is_equal_approx(grade.get_shader_parameter("hurt"),.07) and is_equal_approx(grade.get_shader_parameter("night_vision"),.8),
		"releasing daylight displays live values, including changes made during the shot")
	if not direct: check(is_equal_approx(grade.get_shader_parameter("exposure"),.87),"exposure follows a change during the shot")
	post.daylight_insert(true)
	post.signal_disturbance(0.,0.,false,false)
	post.weather(0.,0.)
	post.daylight_insert(false)
	check(not post._weather_overlay.visible and not post._signal_overlay.visible,"clearing effects during a shot also persists")
	post.free()


## Exercise the same six classrooms used by the ending lifecycle test.
func inspect(cut: EndingCut, ui: GameUI) -> void:
	var room := cut._wake
	var cam := cut.cam
	var base := cam.fov
	var original := room._sound
	var cues: Array[String] = []
	var positions: Dictionary = {}
	room._sound = func(id: String, opts: Dictionary) -> void:
		cues.append(id)
		if opts.get("world_pos",false): positions[id] = opts.pos
	var detail := cut.kind
	var mode := ui.subtitle_mode
	ui.subtitle_mode = 2
	room.apply(.289,cam,ui)
	check(ui._cut_fade.modulate.a>.999 and cues.is_empty(),"a quiet black lead holds through the first .29 seconds")
	room.apply(.336,cam,ui)
	room.apply(.674,cam,ui)
	var curl: float = room.book.paper.get_shader_parameter("breeze")
	room.apply(1.129,cam,ui)
	check(cues==["campus.bird","scene.page"] and positions.get("scene.page")==room.book.global_position,
		"the page turns at the player's own desk")
	check(room.book.paper.get_shader_parameter("underline")==(detail=="face") and curl>.68,
		"the name is marked only in its ending, on a page that moves")
	check(room.students.size()>=4 and room.students[0].character.begins_with("class_"),
		"the front row is occupied by classmates")
	var start := room.clock.rotation.z
	room.apply(1.458,cam,ui)
	var first := room.clock.rotation.z
	room.apply(1.671,cam,ui)
	var early := ui._cut_caption.text
	var speaker := room.group.speaker
	if speaker:
		check(speaker.addressed==cut._character and speaker._face.get_blend_shape_value(1)>.5,
			"the second syllable coincides with the selected name")
	room.apply(2.044,cam,ui)
	var late := ui._cut_caption.text
	var held := room.clock.rotation.z
	var view := cam.global_transform
	var focus: Vector3
	match detail:
		"car_tail","cyber":
			focus = room.desk.to_global(room.desk.focus)
			check(room.desk.on_paper==(detail=="cyber"),"the right hand reaches its own surface")
		"face": focus = room.book.to_global(Primer.LABEL)
		"dismissal": focus = room.clock.global_position
		"international","portal":
			var reader := room.reader
			focus = reader.global_position+Vector3.UP*1.52
			var forward := (room.to_global(room.seat)-reader.global_position).normalized()
			check(forward.dot(-reader.global_basis.z)>.997 and early.contains(room._name),
				"the actor looks at the seat from the same translated frame and calls this pupil")
			if detail=="international":
				var book := room.group.roster
				check(reader.character=="teacher" and book.lids.size()==2 and not reader._reading_book.visible,
					"a single class roll moves between both hands")
				for i in 2:
					var wrist := reader.skeleton.find_bone("HandR" if i==0 else "HandL")
					var grip := reader.skeleton.get_bone_global_pose(wrist).origin
					var at := book.lids[i].to_local(reader.skeleton.to_global(grip))
					check(absf(absf(at.x)-book.WING-.02868)<.0003 and absf(at.y+.02628)<.0003,
						"both wrists follow the turning cover")
			else:
				var rig := reader.skeleton
				var hand := rig.get_bone_global_pose(rig.find_bone("HandR"))
				check(late=="到。" and hand.origin.y>1.29,"the classmate lifts a hand before the reply")
	ui.subtitle_mode = 0
	room.apply(2.086,cam,ui)
	check(not ui._cut_caption.visible,"subtitles can be turned off during the classroom shot")
	ui.subtitle_mode = mode
	room.apply(2.51,cam,ui)
	var second := room.clock.rotation.z
	check(not ui._cut_caption.visible and not ui._cut_fade.visible,
		"the card has a clean frame after the captions and before the fade")
	check(is_equal_approx(base,cam.fov) and absf(cam.global_basis.x.y)<.0001 and
		(-cam.global_basis.z).dot((focus-cam.global_position).normalized())>.912,
		"the ending detail stays in front of a level, fixed-FOV camera")
	var peel: float = room.book.paper.get_shader_parameter("breeze")
	check(is_zero_approx(peel),"the page settles before the card")
	var step := TAU/60.
	check(absf(start-first-step)<.0086 and absf(first-held)<.0086 and absf(held-second-step)<.0086,
		"the sweep hand moves by two divisions, holding still between beats")
	var effects := cues.size()
	room.apply(.336,cam,ui)
	room.apply(2.044,cam,ui)
	check(cam.global_transform.is_equal_approx(view) and cues.size()==effects,"a backward seek restores the view without replaying sounds")
	if detail=="face":
		check(cues.count("scene.page")==2 and positions["scene.page"].distance_to(room.students[1].global_position)<1.,
			"the next quiet page in the whitelist classroom is at a neighbouring desk")
	elif detail=="cyber":
		check(cues.count("dread.chair")==1 and early.contains("拖椅") and room.to_local(positions["dread.chair"]).distance_to(room.seat)>4.,
			"one drag comes from beyond the classroom")
	elif detail=="dismissal":
		check(cues.count("scene.tick")==2 and late.contains("秒针") and positions["scene.tick"]==room.clock.global_position,
			"one tick sounds at the dial for each step")
	elif detail in ["international","portal"]:
		check(cues.count("dread.call")==1,"the name is called once")
	var at := RealityWake.CLOCK_CUT if detail=="dismissal" else RealityWake.CALLER_CUT
	var reduced := room.reduced
	room.reduced = true
	room.apply(at,cam,ui)
	var shade := ui._cut_fade.modulate.a
	room.reduced = false
	room.apply(at,cam,ui)
	check(not ui._cut_fade.visible and (shade>.08 if detail in ["portal","international","dismissal"] else is_zero_approx(shade)),
		"only reduced-flash match cuts receive a soft transition")
	room.reduced = reduced
	room._sound = original
	if detail in ["portal","cyber"]: _crossing(cut,ui)


func _crossing(cut: EndingCut, ui: GameUI) -> void:
	var mode := ui.subtitle_mode
	var reduced := cut._reduced
	ui.subtitle_mode = 1
	var lead := cut._dur-RealityWake.SECONDS
	for quiet in [false,true]:
		cut._reduced = quiet
		cut._apply((lead+1.66)/cut._dur)
		check(ui._cut_caption.visible and ui.scene_post()._daylight,"the insert owns its caption and post effects")
		cut._apply((lead-.88)/cut._dur)
		check(not ui._cut_caption.visible and not ui.scene_post()._daylight and not cut._wake.visible,
			"seeking back to the lab or terminal releases the caption and daylight")
		if cut.kind=="portal":
			check(not ui._cut_flash.visible and not ui._cut_fade.visible and cut._transit.stage.visible,
				"both flash settings leave the flight visible all the way through the portal")
			check(is_equal_approx(cut.cam.fov,65.) if quiet else cut.cam.fov>=65.,"reduced flash limits the expansion of the field of view")
			cut._apply((lead-.007)/cut._dur)
			check(not ui._cut_flash.visible and ui._cut_fade.modulate.a>.999,
				"the last lab frame joins the black lead without a white-to-black jump")
	cut._reduced = reduced
	ui.subtitle_mode = mode
	cut._apply((lead+.02)/cut._dur)


func test_card() -> void:
	if DisplayServer.get_name()=="headless": return
	var stage := Node3D.new()
	root.add_child(stage)
	var world := CampusWorld.new()
	world.archive_backdrop = true
	stage.add_child(world)
	var ui: GameUI = preload("res://game/presentation/ui/game_ui.tscn").instantiate()
	stage.add_child(ui)
	ui.set_mode("replay")
	var player: PlayerController = preload("res://game/presentation/actors/player.tscn").instantiate()
	stage.add_child(player)
	player.enabled = false
	player.set_physics_process(false)
	await _frames(1)
	var expected: Image
	var replacement := Camera3D.new()
	stage.add_child(replacement)
	var was_paused := paused
	paused = true
	# The ending can finish under another canvas (pause, transition, etc.).
	# Only the classroom should be photographed, never that canvas.
	var cover := CanvasLayer.new()
	cover.layer = 120
	stage.add_child(cover)
	var panel := ColorRect.new()
	panel.color = Color.MAGENTA
	cover.add_child(panel)
	panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for run in ["play","skip","covered","cancel","replaced","draw_handoff"]:
		cover.visible = run=="covered"
		var cut := EndingCut.new()
		stage.add_child(cut)
		var completed: Array[bool] = []
		cut.finished.connect(func(skipped: bool) -> void: completed.append(skipped))
		cut.begin("cyber",world,CampusData.campus(),player,ui,Callable(),{"character":"lin","card_backdrop":true})
		cut.set_process(false)
		var previous := ui._card_texture
		if run=="play":
			cut.tick(cut._dur-.50)
			await _frames(2)
			cut.tick(.037)
			check(cut._saved_frame,"the ordinary ending keeps the fully drawn classroom before the fade")
			cut.end(false)
		else:
			cut.end(true)
			cut.end(true)
			if run=="cancel": cut.cancel()
			if run=="replaced": replacement.make_current()
			if run=="draw_handoff":
				RenderingServer.frame_post_draw.connect(replacement.make_current,CONNECT_ONE_SHOT)
		await _frames(2)
		if run in ["cancel","replaced","draw_handoff"]:
			check(completed.is_empty() and ui._card_texture==previous,"a cancelled capture cannot open or replace the next card")
		else:
			check(completed.size()==1 and completed[0]==(run!="play") and ui._card_memory=="cyber"
				and ui._card_texture!=null and ui._card_texture!=previous,"the card is produced exactly once, including on early skip")
			if ui._card_texture!=null:
				var photo := ui._card_texture.get_image()
				if run=="covered":
					check(expected!=null and photo.compute_image_metrics(expected,false)["mean"]<1.1,"a transition over the window cannot cover the captured classroom")
				elif run=="play": expected = photo
				elif expected!=null:
					var metric := photo.compute_image_metrics(expected,false)
					print("Classroom card mean %.6f" % metric["mean"])
					if metric["mean"]>=1.1:
						var folder := "res://build/reports/ending-card"
						if DirAccess.make_dir_recursive_absolute(folder)==OK:
							expected.save_png(folder+"/play.png")
							photo.save_png(folder+"/skip.png")
					check(metric["mean"]<1.1,"a skipped card still shows the same posed hand and printed page as a played card (mean %.6f)" % metric["mean"])
		if run in ["replaced","draw_handoff"]:
			check(replacement.current,"a pending skip leaves the next camera in control")
			player.camera.make_current()
		check(not cut.on and player.camera.current and world.visible and not ui.scene_post()._daylight,
			"the still releases the lens, daylight mask and world")
		cut.queue_free()
		await _frames(1)
	paused = was_paused
	stage.queue_free()
	await _frames(2)
