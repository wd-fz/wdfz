extends "res://tests/support/test_suite.gd"

const West := preload("res://game/presentation/cinematics/west_exit.gd")
const Cycle := preload("res://game/presentation/cinematics/west_cycle.gd")
const Walk := preload("res://game/presentation/cinematics/west_walk.gd")
const Street := preload("res://game/presentation/cinematics/west_street.gd")
const Reader := preload("res://game/presentation/cinematics/west_reader.gd")
const Windows := preload("res://game/presentation/cinematics/west_windows.gd")
const Watch := preload("res://game/presentation/cinematics/west_watch.gd")


func test_walk() -> void:
	var radius := CampusGeometry.U2M*3.
	var stone := -RollcallCard.EXIT_OFFSET*CampusGeometry.U2M
	var passage := true
	var ramp := true
	var still := true
	for movement: float in [.0,.37,1.]:
		var tail := Walk.eye(.0,movement)
		for i in range(1,1321):
			var t := i/120.
			var eye := Walk.eye(t,movement)
			if absf(eye.x-stone)<radius+.168:
				passage = passage and absf(eye.z)+radius<.548
			var yaw := smoothstep(Reader.LATCH,Reader.OPEN,t)*PI*.5
			var at := Vector2(eye.x,eye.z)
			for side: float in [-1.,1.]:
				var hinge := Vector2(Reader.PIVOT,side*Reader.AXIS)
				var end := hinge-Vector2(sin(yaw),side*cos(yaw))*Reader.WIDTH
				var closest := Geometry2D.get_closest_point_to_segment(at,hinge,end)
				passage = passage and at.distance_to(closest)>radius+.051
			ramp = ramp and eye.distance_to(tail)<.018 and absf(Walk.direction(t).length()-1.)<.00001
			if t>=Walk.STOPS: still = still and eye.is_equal_approx(Walk.eye(Walk.STOPS,movement))
			tail = eye
	check(passage,"the real player radius clears the open wings and the narrowest stone gateway")
	check(ramp and still,"the three steps stay continuous and the viewer stops while the fog passes")
	check(Walk.eye(Walk.TURN,0.).x<stone-radius and Walk.direction(Walk.TURN).x<-.99 and
		Walk.direction(Walk.STILL).x>.97,"the viewer turns back only once outside the wall")
	var cycle := Cycle.new(false)
	root.add_child(cycle)
	var rig := cycle.rider.skeleton
	var fitted := true
	var clearance := true
	for frame in 65:
		var t := 3.31+float(frame)/64.*TAU*Cycle.RADIUS/Cycle.SPEED*32./18.
		cycle.sample(t)
		# Scene entry and a completed draw must keep the saddle pose.
		if frame==0 or frame==32: await _frames(2)
		for i in 2:
			var s := 1. if i==0 else -1.
			var suffix := "L" if i==0 else "R"
			var mount := rig.global_transform
			var hand := mount*rig.get_bone_global_pose(rig.find_bone("Hand"+suffix)).origin
			var grip := cycle.to_global(Cycle.GRIP+Vector3(s*.218,.047,.051))
			var foot := mount*rig.get_bone_global_pose(rig.find_bone("Foot"+suffix)).origin
			var sole := cycle.pedals[i].to_global(Vector3(.0,.078,.089))
			fitted = fitted and hand.distance_to(grip)<.001 and foot.distance_to(sole)<.001
			clearance = clearance and cycle.pedals[i].position.y>.132
		clearance = clearance and cycle.pedals[0].position.lerp(cycle.pedals[1].position,.5).is_equal_approx(Cycle.CRANK)
	check(fitted and clearance,"both shoes follow the opposite pedals for a full crank revolution and both hands hold the bar")
	cycle.free()


func test_gate() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var world := CampusWorld.new()
	world.archive_backdrop = true
	stage.add_child(world)
	world.position = Vector3(1.75,.234,-3.819)
	var props := Node3D.new()
	props.name = "FixedProps"
	world.add_child(props)
	var fixed := Node3D.new()
	fixed.name = "WestGateReader"
	fixed.position = EndingCut.gate_scene(CampusData.campus(),"w")+Vector3(24.,.063,-13.)*CampusGeometry.U2M
	props.add_child(fixed)
	var ui: GameUI = preload("res://game/presentation/ui/game_ui.tscn").instantiate()
	stage.add_child(ui)
	ui.set_mode("replay")
	var player: PlayerController = preload("res://game/presentation/actors/player.tscn").instantiate()
	stage.add_child(player)
	player.enabled = false
	player.set_physics_process(false)
	player.view_motion.shake_enabled = false
	player.camera.fov = 75.
	var audio := AudioFx.new()
	stage.add_child(audio)
	audio.ambience = false
	var baseline := ui.scene_post().world_normal
	var beeps: Array[bool] = []
	var ended: Array[bool] = []
	for run: String in ["play","paper","mute","quit"]:
		var cut := EndingCut.new()
		stage.add_child(cut)
		cut.finished.connect(func(skipped: bool) -> void: ended.append(skipped))
		cut.audio = audio
		audio.played.clear()
		audio.muted = run=="mute"
		var paper := run=="paper"
		fixed.visible = not paper
		cut.begin("face",world,CampusData.campus(),player,ui,func() -> void: beeps.append(true),
			{"character":"xu","paper_exit":paper,"reduce_flash":true,"ambience":run!="paper"})
		cut.set_process(false)
		var west := cut._west
		var assets := cut._class_models
		check(not fixed.visible and west.global_position.is_equal_approx(fixed.global_position) and
			west.find_children("*","CollisionObject3D",true,false).is_empty(),
			"temporary geometry replaces the fixed reader with no collision changes "+run)
		check(west.reduced and west.motion==0. and cut.cam.fov==75. and
			cut.cam.global_position.is_equal_approx(fixed.to_global(Walk.READER_VIEW)),
			"the translated campus keeps the same sightline with shake disabled "+run)
		if run=="play":
			_sequence(cut,audio,beeps)
			cut.end(false)
		elif paper:
			check(west.air==null and west.reader.status.text=="已核验","a verified paper needs neither a second red signal nor an ambient bed")
			cut.tick(1.403)
			check(audio.played.is_empty() and beeps.size()==1,"paper verification does not fire another electronic beep")
			cut.cancel()
		elif run=="mute":
			check(west.air==null,"muting avoids allocating the continuous street voices")
			cut.tick(3.813)
			cut.end(true)
		else:
			cut.tick(6.287)
			if not OS.has_feature("web") and not CampusStream.uses_dummy_renderer():
				check(not assets._reading.is_empty(),"a late cancellation can interrupt classroom preloading")
			var holder := cut._root
			stage.remove_child(cut)
			check(not cut.on and holder.is_queued_for_deletion(),"a director leaving the tree unwinds its independent live stage")
		check(cut._class_models==null and assets._held.is_empty() and assets._queue.is_empty() and assets._reading.is_empty(),
			"no classroom load or retained source survives the ending "+run)
		check(not cut.on and player.camera.current and fixed.visible==(not paper) and
			is_equal_approx(ui.scene_post().world_normal,baseline),"exit restores the previous lens, visibility and grade "+run)
		cut.free()
		await _frames(1)
		check(world.get_node_or_null("EndingProps")==null and is_instance_valid(fixed),"no staging props outlive the cut "+run)
	check(ended==[false,true],"only completion and an explicit skip can advance the story")
	audio.muted = false
	stage.queue_free()
	await _frames(2)



func _seek(cut: EndingCut, t: float) -> void:
	cut.k = t/cut._dur
	cut._apply(cut.k)


func _sequence(cut: EndingCut, audio: AudioFx, beeps: Array[bool]) -> void:
	var west: West = cut._west
	var reader := west.reader
	var air := west.air
	check(air!=null and air.hum.playing,"the cut can play environmental audio with gameplay ambience suspended in replay")
	check(reader.status.text=="核验中" and reader.signal_lamp.emission==Color("d23a2e"),
		"the initial reader, LED and text are red and awaiting validation")
	_seek(cut,Reader.LATCH-.001)
	check(beeps.is_empty() and reader.pivots[0].rotation.y==0.,"the gate stays locked until the cue")
	_seek(cut,Reader.LATCH+.001)
	check(beeps.size()==1 and reader.status.text=="请通行" and reader.signal_lamp.emission==Color("61d693"),
		"the beep and status agree with green")
	_seek(cut,1.651)
	var left := reader.pivots[0].transform
	_seek(cut,Reader.OPEN+.003)
	check(reader.pivots[0].rotation.y< -1.57 and reader.pivots[1].rotation.y>1.57,
		"both wings lie parallel to the route before crossing")
	_seek(cut,1.651)
	check(reader.pivots[0].transform.is_equal_approx(left),"scrubbing back returns to the same wing angle")
	_seek(cut,1.01)
	_seek(cut,1.611)
	check(beeps.size()==1 and audio.played.count("scene.gateBeep")==1,"rewind never duplicates an audible cue")
	for t: float in Walk.FEET: _seek(cut,t+.007)
	check(audio.played.count("step.road")==3 and not air.hum.playing,
		"three sole contacts follow the latch and the campus hum is cut")
	var car := west.street.near_car()
	_seek(cut,Street.NEAR_AT)
	check(absf(car.position.z)<.001 and absf(west.street.far_car().position.z)>7.,
		"the second pass is clear of the first car")
	_seek(cut,5.631)
	var count := 0
	for actor in west.figures: count += int(actor.visible)
	check(count>0 and count<west.figures.size() and not air.bell.playing and
		not air.near_car.playing and not air.far_car.playing and air.wind.playing,
		"the street gives way to individual figures with wind alone")
	_seek(cut,7.99)
	var parked := west.street.bike.crank.transform
	var shades := west.windows.shades
	check(west.windows.visible and shades!=null and shades.multimesh.instance_count==Windows.BAYS*Windows.FLOORS and
		cut.cam.fov==75.,"one instanced shadow per teaching window and no optical zoom")
	_seek(cut,9.48)
	check(west.street.bike.crank.transform.is_equal_approx(parked),"hidden traffic stops solving for the rider")
	_seek(cut,Street.NEAR_AT)
	check(west.street.visible and not west.street.bike.crank.transform.is_equal_approx(parked) and absf(car.position.z)<.001,
		"rewinding restores moving traffic at the original position")
	_seek(cut,9.48)
	var before := cut.cam.global_transform
	var quiet := not west.windows.visible and not west.street.visible
	for i in west.figures.size():
		var mark: Vector3 = Watch.MARKS[i]
		var p := west.figures[i]
		quiet = quiet and p.visible and p.position.is_equal_approx(Vector3(mark.x,0.,mark.y))
		for j in i:
			var other: Vector3 = Watch.MARKS[j]
			quiet = quiet and Vector2(mark.x,mark.y).distance_to(Vector2(other.x,other.y))>.26*(mark.z+other.z)
	check(quiet,"all pupils keep separate positions on the campus side of the gate")
	_seek(cut,10.311)
	var back := cut.cam.global_transform
	check(not air.wind.playing and west.bank.visible and west.figures[0].visible and
		not west.figures[-1].visible,"the furthest pupil goes first as the wind dies")
	_seek(cut,10.934)
	check(cut.cam.global_transform.is_equal_approx(back) and not west.figures[0].visible,
		"the fog covers the last person without a camera lurch")
	_seek(cut,11.068)
	check(not west.visible and west.fixed.visible and cut._wake.visible and cut._class_models==null,"handoff returns the borrowed reader")
	_seek(cut,9.48)
	check(west.visible and not west.fixed.visible and not cut._wake.visible and cut.cam.global_transform.is_equal_approx(before),
		"a backward seek from reality retakes the fixed prop exactly once")
