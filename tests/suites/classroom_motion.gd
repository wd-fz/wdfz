extends "res://tests/support/test_suite.gd"


func test_material_lifecycle() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position = Vector3(0, 2, 5)
	camera.current = true
	for cycle in 12:
		var view := ClassmatesView.new()
		root.add_child(view)
		view.build(CampusData.layout("teach1"), [Vector2i(8, 8), Vector2i(9, 8)])
		var shared := (view.figures[0].actor as OtherworldFigure).face.get_active_material(0) as BaseMaterial3D
		var other := (view.figures[1].actor as OtherworldFigure).face.get_active_material(0)
		check(shared != null and shared.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED and shared == other,
			"the two desks share the opaque surface of their faces")
		view.set_normal(true)
		for data: Dictionary in view.figures: view._pose(data,"person")
		await _frames(1)
		check(view.figures.all(func(d: Dictionary) -> bool: return d.civilian.visible and not d.actor.visible),"new poses respect the ordinary opening classroom")
		view.set_normal(false)
		for data: Dictionary in view.figures: view._pose(data,"sit")
		await _frames(1)
		check(view.figures.all(func(d: Dictionary) -> bool:
			return d.actor.visible and d.civilian == null and d.actor.face.get_active_material(0) == shared and d.actor.animation == null),
			"reseated witnesses reuse the material and need no skeleton")
		view.queue_free()
		await _frames(2)
	camera.queue_free()
	await _frames(2)

func test_otherworld() -> void:
	var view:=ClassmatesView.new()
	root.add_child(view)
	var room:=CampusData.layout("teach1")
	view.build(room,[Vector2i(48,8),Vector2i(49,8),Vector2i(12,8)])
	var observer: OtherworldFigure=view.figures[0].actor
	var far: OtherworldFigure=view.figures[2].actor
	var listener: Node3D=view.figures[0].node
	var me:=CampusGeometry.tile_center(room,49,9)
	var player:=CampusGeometry.to_scene(room,me)
	var base:=listener.transform
	var sounds:=[]
	view.room_sound.connect(func(cue: String,_pos: Vector3) -> void: sounds.append(cue))
	for i in 210: view._faces(.1,me,player,0,false,false)
	check(sounds.size()>=1 and sounds.size()<=2,"near classroom movements share a sound cooldown")
	for i in 12: view._faces(.1,me,player,65,true,false)
	check(absf(observer.face.rotation.y)>.4 and far.face.rotation.is_zero_approx() and listener.transform==base,"heads can track nearby players while the body and other classrooms stay put")
	check(view.figures[0].actor.face.mesh!=view.figures[1].actor.face.mesh and observer.animation==null,"seated students have two shared face variants and no per-seat animation mixer")
	for i in 40: view.advance(.1,me,55,null,false,false,null)
	var staff: OtherworldFigure = view.figures.back().actor
	var target := Vector3(player.x,0,player.y)-staff.global_position
	check((-staff.global_basis.z).dot(target.normalized())>.95,"the teacher turns towards the student after leaving the lectern stance")
	view.set_normal(true)
	var heard:=sounds.size()
	for i in 200: view._faces(.1,me,player,80,true,false)
	check(sounds.size()==heard and not observer.visible and observer.face.rotation.is_zero_approx(),"the normal classroom does not run otherworld sounds or poses")
	view.free()
	var pat:=OtherworldFigure.make("patroller")
	root.add_child(pat)
	pat.patrol_pose(2,0,"search")
	var searching:=pat.face.rotation
	pat.patrol_pose(1,.09,"chase")
	check(absf(searching.y)>.6 and absf(pat.face.rotation.y)<.03 and pat.face.rotation.x<-.15 and pat.animation.current_animation=="walk","search sweeps, pursuit fixes the gaze and legs still follow distance")
	pat.free()


func fixture() -> Dictionary:
	var bytes := FileAccess.get_file_as_bytes("res://tests/fixtures/classmates-reference.json.gz")
	return JSON.parse_string(bytes.decompress_dynamic(16*1024*1024,FileAccess.COMPRESSION_GZIP).get_string_from_utf8())

func compare(view: ClassmatesView, sample: Array, label: String) -> void:
	check(view.figures.size()==sample.size(),label+" figure count including teacher")
	var mismatch := ""
	for i in mini(view.figures.size(),sample.size()):
		var d: Dictionary = view.figures[i]
		var figure: Node3D = d["node"]
		var ref: Dictionary = sample[i]
		var expected := Vector3(ref["p"][0],ref["p"][1],ref["p"][2])
		if figure.position.distance_to(expected)>.0003 or absf(wrapf(figure.rotation.y-float(ref["yaw"]),-PI,PI))>.0003 or d["kind"]!=ref["kind"] or figure.visible!=ref["visible"] or absf(float(d["standing"])-float(ref["standing"]))>.00001:
			mismatch = "%s figure %d: %s / %s, yaw %f / %f, pose %s / %s" % [label,i,figure.position,expected,figure.rotation.y,ref["yaw"],d["kind"],ref["kind"]]
			break
	check(mismatch.is_empty(),mismatch)

func test_original_motion() -> void:
	var source := fixture()
	var mates := ClassmatesModule.new(CampusData.rooms())
	mates.set_seed(source["seed"])
	var room: Dictionary = CampusData.rules().room("teach1")
	var player := Vector2(source["player"][0],source["player"][1])
	for scenario: Dictionary in source["frames"]:
		var view := ClassmatesView.new()
		root.add_child(view)
		view.build(room,mates.layout("teach1")["seats"])
		compare(view,scenario["initial"],"initial original chairs")
		# Navigation tie-breaking is engine-specific. Feed the original path here to
		# isolate the frame integrator; actual native navigation is exercised below.
		if scenario["context"].get("bell",false):
			for i in view.figures.size():
				view.figures[i]["path"] = scenario["frames"][0]["figures"][i]["path"]
		mates.reset()
		var frame := 0
		for sample: Dictionary in scenario["frames"]:
			while frame<int(sample["frame"]):
				var context: Dictionary = scenario["context"]
				if frame>=90 and context.has("after"): context = context["after"]
				mates.tick("teach1",player,context["viol"],false)
				view.advance(1.0/60,player,context["viol"],mates.state.get("door"),context.get("stare",false),context.get("bell",false),null)
				frame += 1
			compare(view,sample["figures"],"original %s frame %d" % [scenario["context"],frame])
		view.queue_free()
		await _frames(2)

func test_opening_desk() -> void:
	var room: Dictionary = CampusData.rules().room("teach1")
	var ui: GameUI = preload("res://game/presentation/ui/game_ui.tscn").instantiate()
	root.add_child(ui)
	var player: PlayerController = ArchiveStage.PLAYER.instantiate()
	root.add_child(player)
	player.enabled = false
	player.seated = true
	player.set_physics_process(false)
	var world := Node3D.new()
	root.add_child(world)
	world.position = Vector3(-5,0,3)
	var view := ClassmatesView.new()
	world.add_child(view)
	view.build(room,[Vector2i(47,11),Vector2i(48,8),Vector2i(12,8)])
	var school := SchoolModule.new(CampusData.rooms(),{},CampusData.campus())
	player.reparent(world)
	var audio := AudioFx.new()
	root.add_child(audio)
	audio.enabled = false
	for slot in StudentCast.IDS.size():
		var id: String = StudentCast.IDS[slot]
		var key := "teach1:%d:11"%(48+slot)
		check(school.assign_own_seat(key),"the opening can follow any assigned desk")
		player.restore_pose(school.start_seated("teach1"))
		player.view_motion.shake_enabled = slot%2==0
		var seated := player.camera.global_transform
		view.show_name_card(key,id,school.seat_card)
		var card := view._card.position-Vector3(player.position.x,0,player.position.z)
		check(card.x>-.76 and card.x<-.32 and card.y>CampusGeometry.CLASSROOM_DESK_TOP and absf(card.z)<.39 and view._card_text.text==OpeningStory.student_name(id),
			id+" has a readable name card on this desk")
		for brief in [false,true]:
			view.teacher.visible = not brief
			view.set_normal(brief)
			var seat: Node3D = view.figures[0].node
			var face: Node3D = view.figures[0].actor.face
			var other: Node3D = view.figures[2].actor.face
			var before := seat.transform
			var look := face.transform
			var heard: Array = []
			audio.played.clear()
			var cut := OpeningCut.new()
			root.add_child(cut)
			cut.audio = audio
			cut.show_waking = brief
			cut.reduce_flash = slot>=2
			cut.finished.connect(func(skipped: bool) -> void: heard.append(skipped))
			cut.begin(world,room,player,ui,brief,id)
			cut.set_process(false)
			check(not view.teacher.visible and cut._teacher._reading_book.visible and cut._teacher.visible and not cut._other_teacher.visible,
				"only the teacher reading from the book is present before the blink")
			check(cut._seat_pose.is_equal_approx(player.scene_camera_transform()) and cut._me.character==id,
				"the selected student and local camera share the seated anchor")
			if brief:
				check(cut._signature==null and audio.played.is_empty(),"the signed paper and preceding sounds do not replay after the exam")
				cut.end(true)
				check(cut.on and heard.is_empty() and is_equal_approx(OpeningCut.story_time(cut.k,true),.72),"early skip keeps the wake-up")
			else:
				_test_signature(cut,id)
			_test_desk_sleep(cut,id,brief)
			cut._apply(.86)
			check(not cut._me.visible and cut._other_teacher.visible and not cut._teacher.visible and not view.normal,
				"the ordinary teacher and sleeping pupil leave before the first-person view")
			check(seat.transform.is_equal_approx(before) and not face.transform.is_equal_approx(look) and other.rotation.is_zero_approx(),
				"only classmates in the same room turn their faces, without moving their chairs")
			check(audio.played.count("foley.wake")==1 and audio.played.count("ui.blink")==1 and audio.played.count("dread.chair")==1 and audio.played.count("scene.page")==int(not brief)*4 and audio.played.count("campus.whistle")==int(not brief),
				"each sound is played once at its own cue, even after seeking")
			cut._apply(.96)
			check(face.transform.is_equal_approx(look) and cut.cam.global_transform.is_equal_approx(seated) and cut.cam.fov==player.camera.fov and cut.cam.near==player.camera.near,
				"the gaze releases and field of view, clipping, pitch and eye height match gameplay")
			cut.k = .96
			if brief: cut.end(true)
			else: cut.tick(2.)
			check(not cut.on and heard==[brief] and player.camera.current and view.normal==brief and view.teacher.visible!=brief and player.camera.global_transform.is_equal_approx(seated),
				"completion and late skip restore the prior teacher, classroom and camera exactly once")
			cut.queue_free()
			await _frames(1)
	world.queue_free()
	ui.queue_free()
	audio.queue_free()
	await _frames(2)


func _test_nib(cut: OpeningCut) -> void:
	var writing := cut._signature
	var ink := writing.ink
	check(writing.nib==null,"disabled playback does not allocate the paper track")
	writing.prepare_sound(OpeningCut.DUR_FULL)
	var track := writing.nib.stream as AudioStreamWAV
	var duration := (writing.LAST-writing.FIRST)*OpeningCut.DUR_FULL
	check(writing.nib.bus==&"Sfx" and absf(track.get_length()-duration)<.0001,"contact audio follows the writing time and master volume")
	var pcm := track.data
	var samples := pcm.size()/2
	var silence := true
	var audible := true
	var previous := 0
	for stroke in ink.strokes:
		var start := roundi(samples*stroke.x/ink.distance)
		var stop := roundi(samples*stroke.y/ink.distance)
		var peak := 0
		for i in range(previous,start): silence = silence and pcm.decode_s16(i*2)==0
		for i in range(start,stop): peak = maxi(peak,absi(pcm.decode_s16(i*2)))
		audible = audible and peak>80 and peak<32766
		previous = stop
	check(silence and audible and previous==samples,"every stroke has a sound and every lift leaves a gap")


func _test_signature(cut: OpeningCut, id: String) -> void:
	_test_nib(cut)
	for k in [.065,.17,.246,.328]: cut._apply(k)
	var cloud := cut._dust.multimesh
	var moving := cut._flow
	var drift := cloud.get_instance_transform(7)
	cut._apply(.417)
	cut._apply(.456)
	var stopped := cut._flow
	var frozen := cloud.get_instance_transform(7)
	cut._apply(.47)
	var entering := cut._ui._cut_fade.modulate.a
	var writing := cut._signature
	var tip := writing.pen
	var ink := writing.ink
	var sheet := writing.paper
	check(moving<stopped and is_equal_approx(stopped,cut._flow),"airborne chalk slows to rest before the insert")
	if DisplayServer.get_name()!="headless":
		check(not drift.is_equal_approx(frozen) and frozen.is_equal_approx(cloud.get_instance_transform(7)),
			"the renderer receives the same chalk position throughout the insert")
	check(not cut._me.visible and writing.desk.visible and ink.mark.mesh!=null and is_zero_approx(ink.material.get_shader_parameter("written")) and tip.position.y>sheet.position.y,
		id+" begins above a blank line")
	var complete := true
	for letter in OpeningStory.student_name(id):
		complete = complete and ink.GLYPHS.has(letter)
	for i in range(1,ink.times.size()):
		complete = complete and ink.times[i]>ink.times[i-1] and ink.path[i].distance_to(ink.path[i-1])<.011
	check(complete and ink.path.size()>100 and ink.distance>.09,"every stroke has an ordered, continuous path")
	cut.audio.enabled = true
	cut._apply(.519)
	check(writing.nib.playing,"a seek into the signature starts inside the paper track")
	cut._apply(writing.LAST-.0001)
	check(writing.nib.playing,"the last stroke continues to the end of the same path")
	cut._apply(writing.LAST)
	check(not writing.nib.playing,"the ballpoint goes quiet before it leaves the frame")
	cut.audio.enabled = false
	cut._apply(.519)
	var hand := cut._pose._palms[0]
	var wrist := hand.model.transform
	var middle := cut._ui._cut_fade.modulate.a
	var rotations: Array[Quaternion] = []
	for bone in hand.joints: rotations.append(hand.model.skeleton.get_bone_pose_rotation(bone))
	var half := float(ink.material.get_shader_parameter("written"))
	var on_page := sheet.position+ink.write(half/ink.distance)
	check(half>0. and half<ink.distance and tip.position.is_equal_approx(on_page) and (wrist*writing._tip).is_equal_approx(tip.position),
		"the writing hand, ballpoint and ink share one moving endpoint")
	cut._apply(.578)
	check(entering>.4 and cut._ui._cut_fade.modulate.a>.53 and middle<.2 and (middle>.1)==cut.reduce_flash,
		"the paper approaches the surrounding brightness at both cuts and stays dimmer with reduced flashes")
	check(is_equal_approx(ink.material.get_shader_parameter("written"),ink.distance) and tip.position.y>sheet.position.y+.02,
		"the full signature is left behind as the pen lifts")
	cut._pose.brace(.817)
	cut._apply(.519)
	var restored := true
	for i in hand.joints.size():
		restored = restored and rotations[i].is_equal_approx(hand.model.skeleton.get_bone_pose_rotation(hand.joints[i]))
	check(restored and rotations.size()==15 and wrist.is_equal_approx(hand.model.transform) and is_equal_approx(half,ink.material.get_shader_parameter("written")),
		"seeking from a flat palm to the signature restores the whole grip and rewinds the ink")


func _head_height(cut: OpeningCut) -> float:
	var pose := cut._pose
	var head := pose.rig.get_bone_global_pose(pose.puppet.joints.Head)
	var local := cut.cam.to_local(pose.rig.to_global(head.origin))
	return .5+.5*local.y/(local.z*tan(deg_to_rad(cut.cam.fov)*.5))


func _test_desk_sleep(cut: OpeningCut, id: String, brief: bool) -> void:
	var pose := cut._pose
	pose.has_pack = brief
	cut._apply(.58)
	var sitting := pose.head
	var seat_view := cut.cam.global_transform
	var initial_height := _head_height(cut)
	cut._apply(.70)
	var folded := pose.head
	if cut._steady:
		check(seat_view.is_equal_approx(cut.cam.global_transform) and initial_height>.136 and _head_height(cut)<.64,
			id+" fits between the top edge and the captions throughout the fixed shot")
	var wrist := pose.rig.find_bone("HandR")
	var rest := pose.rig.get_bone_global_pose(wrist)
	var y := rest.origin.y*pose._scale
	check(pose.close==1. and folded.y>.86 and folded.y<.96 and folded.y<sitting.y-.14 and folded.z<sitting.z-.15,
		id+" settles on the sleeve and closes both eyes")
	check((y<.7 if brief else y>.76),"the second arm stays clear of the backpack")
	cut._apply(.65)
	cut._apply(.70)
	check(folded.is_equal_approx(pose.head) and rest.is_equal_approx(pose.rig.get_bone_global_pose(wrist)),
		"the neck, spine and both sleeves use the current frame without accumulating rotations")
	cut._apply(.76)
	cut._apply(.775)
	check(not cut._me.visible and cut.audio.ducking() and not cut.audio.played.has("foley.wake"),
		"the pause after the blink lasts at least four tenths of a second")
	cut._apply(.776)
	check(cut.audio.played.has("world.crackle") and cut.audio.played.has("foley.wake"),
		"the wake sound and room tone return together in both edits")
	cut._apply(.8)
	var first := pose._palms[0].model
	var second := pose._palms[1].model
	check(pose.hands.visible and first.visible and second.visible!=brief and first.position.x>.29 and first.position.y>CampusGeometry.CLASSROOM_DESK_TOP,
		"the waking hand uncovers the name card, and the other hand avoids the desk bag")
	cut._apply(.853)
	check(not pose.hands.visible,"desk hands are clear before control returns")


func test_departure_navigation() -> void:
	var nav := CampusData.patrol_nav()
	var mates := ClassmatesModule.new(CampusData.rooms())
	mates.set_seed("classroom-reference")
	for floor_i in range(1,6):
		var id := "teach%d" % floor_i
		var room: Dictionary = CampusData.rules().room(id)
		var view := ClassmatesView.new()
		root.add_child(view)
		view.build(room,mates.layout(id)["seats"])
		var snapshot := mates.capture().duplicate(true)
		for _i in 3600: view.advance(1.0/60,Vector2.ZERO,0,null,false,true,nav)
		var arrived := true
		for d: Dictionary in view.figures:
			if d["teacher"]: continue
			arrived = arrived and not (d["node"] as Node3D).visible and d["path"] != null and not (d["path"] as Array).is_empty()
		check(arrived,"all students follow native paths to the stairs on "+id)
		view.advance(0,Vector2.ZERO,0,null,false,false,nav)
		var restored := true
		for d: Dictionary in view.figures:
			var f: Node3D = d["node"]
			restored = restored and f.visible and Vector2(f.position.x,f.position.z).is_equal_approx(d["home"]) and d["kind"]==("teacher" if d["teacher"] else "sit")
		check(restored and same_json(snapshot,mates.capture()),"bell cancellation restores chairs without changing saved occupancy")
		view.queue_free()
		await _frames(2)

func test_app() -> void:
	var app: GameApp = APP.instantiate()
	app.saves = SaveStore.new(_test_path.get_base_dir()+"/classroom/slot.json")
	app.settings = GameSettings.new(_test_path.get_base_dir()+"/classroom-settings.json")
	root.add_child(app)
	await _frames(2)
	app.wuda_roll = func() -> float: return 1
	app.start_new_game("hard","none","xu")
	app.set_physics_process(false)
	app.set_process(false)
	app.player.set_physics_process(false)
	if DisplayServer.get_name() != "headless":
		app._play_opening()
		check(is_instance_valid(app._mates_nodes) and app._opening_cut._mates.size()==app.classmates().layout("teach1")["seats"].size(),"real new-game opening builds its classmates before taking camera ownership")
		check(app._opening_cut._me.character=="xu" and app._opening_cut._teacher.character=="teacher","opening uses the selected student and a separate faculty model")
		app._opening_cut.end(true)
		await _frames(2)
		app.player.set_physics_process(false)
	app._classmates_step(0)
	check(is_instance_valid(app._mates_nodes.teacher),"own classroom keeps the original teacher")
	var view := app._mates_nodes
	var own_class := "teach1:3"
	var pupils := view.figures.filter(func(d: Dictionary) -> bool: return (d.node as Node3D).get_meta("cls") == own_class)
	var absences := app.atmos().seats
	var class_key := "%d:%s" % [app.school().day, own_class]
	absences[class_key] = 2
	app._classmates_step(0)
	check(not pupils[2].node.visible and pupils[1].node.visible, "the missing pupil follows the original seating order")
	absences[class_key] = 1
	app._classmates_step(0)
	check(pupils[2].node.visible and not pupils[1].node.visible, "moving the empty seat restores its previous occupant")
	var old_phase: String = app.broadcast().b.phase
	app.broadcast().b.phase = "bell"
	app._classmates_step(0)
	app.broadcast().b.phase = old_phase
	app._classmates_step(0)
	check(not pupils[1].node.visible and pupils[2].node.visible, "the bell returns classmates to the same occupied and missing seats")
	absences.erase(class_key)
	app._classmates_step(0)
	check(pupils[1].node.visible, "clearing an absence shows the pupil again")
	app.school().viol = 75
	for _i in 90: app._classmates_step(1.0/60)
	check(view.figures[0]["kind"]=="person","real rule state drives standing figures")
	var before := app.session.capture(app.player.capture_pose()).duplicate(true)
	var seat := app.school().name_card_seat()
	view.show_seat_witness(seat, "xu", CampusGeometry.tile_center(view.room, 48, 11), 5.0)
	var double: Node3D = view._echoes[seat].node
	var card_pose := view._card.transform
	var double_pose := double.transform
	var cut := OpeningCut.new()
	app.add_child(cut)
	cut.begin(app._campus_world(),CampusData.rules().room("teach1"),app.player,app.ui,false,app.session.character_id)
	cut.set_process(false)
	var witness: Dictionary = view.figures[0]
	check(witness.civilian.visible and not witness.actor.visible,"the ordinary opening keeps otherworld faces out of sight")
	check(view.normal and not view.teacher.visible,"full opening uses normal classmates and only one teacher")
	check(cut._me.character=="xu" and cut._me.clip=="sit" and cut._teacher.animation.has_animation("read"),"opening actors are dressed and posed for this run")
	cut._apply(.75)
	var seated := view.figures.filter(func(figure: Dictionary) -> bool: return not figure.teacher)
	check(cut._mates.map(func(mate: Dictionary) -> Node3D: return mate.node) == seated.map(func(figure: Dictionary) -> Node3D: return figure.node), "only occupied student seats receive classroom choreography")
	check(view._card.transform.is_equal_approx(card_pose) and double.transform.is_equal_approx(double_pose), "the desk card and summoned witness keep their own poses throughout the opening")
	check(not cut._me.visible,"the cinematic body is gone before first-person handover")
	check(witness.actor.visible and not witness.civilian.visible and cut._other_teacher.visible and not cut._teacher.visible,"the flip reveals the articulated students and lectern teacher together")
	check(not view.normal,"opening hands the classroom to its otherworld cast")
	cut.cancel()
	check(view.teacher.visible and not view.normal and same_json(before,app.session.capture(app.player.capture_pose())),"opening cancellation restores figures without changing the run")
	cut.queue_free()
	app.return_to_menu()
	check(not is_instance_valid(app._mates_nodes),"menu releases classroom presentation")
	# Compare the original formation at the same moments on today's path to the north gate.
	app.start_new_game("hard","none")
	var bell := app.broadcast()
	bell._start_bell()
	var gathering := bell.crowd()
	app.travel("out",_campus_pose(null,Vector2(gathering.x, gathering.y),gathering.angle),false)
	await _frames(3)
	var crowd := DepartingCrowd.new()
	app._campus_world().add_child(crowd)
	for sample: Dictionary in fixture()["crowd"]:
		var original: Dictionary = sample.p
		bell.b.bell = original.left
		var current := bell.crowd()
		crowd.update(current, Callable(), bell.crowd)
		var heading := Vector2.from_angle(float(current.angle))
		var turn := float(current.angle) - float(original.angle)
		var from := CampusGeometry.to_scene(null,Vector2(original.x, original.y))
		var to := CampusGeometry.to_scene(null,Vector2(current.x, current.y))
		var equal := true
		for i in crowd.people.size():
			var ref: Dictionary = sample["figures"][i]
			var place := to + (Vector2(ref.p[0], ref.p[2]) - from).rotated(turn)
			var p := Vector3(place.x, ref.p[1], place.y)
			var actual := crowd.people[i].position
			if original.left == BroadcastModule.BELL_SECONDS:
				equal = equal and actual.distance_to(p) < .0001
			if crowd.blocked(CampusGeometry.to_world(null, p.x, p.z)):
				# Keep the same place in the procession when a present-day campus prop blocks an old lane.
				var shift := Vector2(actual.x - p.x, actual.z - p.z)
				equal = equal and shift.length() < 1.4 and absf(shift.dot(heading)) < .0001
			else:
				equal = equal and actual.distance_to(p) < .0001
			equal = equal and crowd.people[i].visible and not crowd.blocked(CampusGeometry.to_world(null, actual.x, actual.z))
			equal = equal and absf(actual.y - p.y)<.0001 and absf(wrapf(crowd.people[i].rotation.y - (float(ref.yaw) - turn),-PI,PI))<.0001
		check(equal,"original sixteen students, spacing, collision fallback, bob and facing at "+str(sample["p"]["left"]))
	# The last pair rounds the new guard post on its own part of the route.
	for left: float in [15.5, 15.4]:
		bell.b.bell = left
		app._show_crowd(bell)
		var actual := app._crowd_nodes
		var last := bell.crowd(7 * 5.5)
		var cross_lane := Vector2(-sin(last.angle),cos(last.angle)) * 3.1
		for last_student in [14,15]:
			var actor := actual.people[last_student]
			var place := CampusGeometry.to_world(null, actor.position.x, actor.position.z)
			var spot := Vector2(last.x,last.y) + cross_lane * (-1 if last_student==14 else 1)
			check(actor.visible and not actual.blocked(place) and place.distance_to(spot) < .001,
				"the last pair stays visible in its own lanes around the north gate guard post")
	app.queue_free()
	await _frames(3)
