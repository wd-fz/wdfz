extends "res://tests/support/test_suite.gd"

const Stride := preload("res://game/presentation/cinematics/north_stride.gd")
const Start := preload("res://game/presentation/cinematics/north_ignition.gd")
const Rush := preload("res://game/presentation/cinematics/north_rush.gd")
const Driver := preload("res://game/presentation/cinematics/north_driver.gd")
const Motor := preload("res://game/presentation/cinematics/north_sound.gd")
const Street := preload("res://game/presentation/cinematics/north_avenue.gd")
const CAMERA := preload("res://game/presentation/actors/player.tscn")
const UI := preload("res://game/presentation/ui/game_ui.tscn")


func test_paths() -> void:
	var gentle := .0
	var pulses := 0
	var appearances := 0
	var rising := true
	var lit := true
	var previous := .0
	for frame in 401:
		var t := frame*.005
		var amount := Start.lights(t,false)
		var low := Start.lights(t,true)
		if previous<.84 and amount>=.84: pulses += 1
		if Start.appears(t):
			appearances += 1
			lit = lit and amount>.98 and low>.419
		rising = rising and low>=gentle and low-gentle<.006
		previous = amount
		gentle = low
	check(rising and gentle==1. and previous==1. and pulses==3,
		"two pulses then a steady beam, or one gradual monotone rise")
	check(appearances==50 and lit and Start.appears(1.1) and not Start.appears(1.35),
		"the figure stays in the lit interval for exactly one quarter second")
	var free := true
	var room := CampusData.layout("garage1")
	var bays := 0
	for row in room.grid.size():
		for col in String(room.grid[row]).length():
			if String(room.grid[row]).substr(col,1)!="V": continue
			bays += 1
			var position := CampusGeometry.to_scene(room,CampusGeometry.tile_center(room,col,row+1))
			var at := Start.aisle(Vector3(position.x,.0,position.y))
			var a := at*Vector3(Start.AXIS,0.,-1.016)
			var car := Rect2(a.x-3.12,a.z-.865,6.24,1.73)
			for obstacle: Dictionary in room.walls+room.boxes:
				var shape := Rect2(obstacle.x0,obstacle.z0,obstacle.x1-obstacle.x0,obstacle.z1-obstacle.z0)
				free = free and not shape.intersects(car)
	check(bays==16 and free,"the car can stage beside every bay clear of the actual wheel stops, columns and bodies")
	var fit := true
	var lane := true
	var spacing := true
	var behind := true
	for sample in 641:
		var u := sample*.01
		var eye := Rush.lens(u)
		var marks: Array[Vector3] = []
		for i in Rush.COUNT:
			var foot := Rush.mark(u,i)
			if absf(foot.z)<.82: fit = fit and absf(foot.x)<3.22
			if foot.z<=-1.846: lane = lane and absf(foot.x-Street.CENTRE)<Street.VERGE-.35
			behind = behind and foot.z-eye.z>4.
			for p in marks: spacing = spacing and foot.distance_to(p)>.826
			marks.append(foot)
	check(fit and lane,"all shoulders clear the opening, turnstiles and pavement")
	check(spacing and behind,"both ranks stay separated and behind the retreating lens")
	check(CarTailScene.distance(0.)< -Street.CROSS-7.55 and CarTailScene.distance(2.)> -Street.CROSS+7.55,
		"both crossings pass under the driver before the glance")
	check(not CampusData.archive().cuts.any(func(item: Dictionary) -> bool: return item.get("cut","")=="car_tail"),
		"only the introduction plays from the car archive record")


func _seek(cut: EndingCut, t: float) -> void:
	cut.k = t/cut._dur
	cut._apply(cut.k)


func test_stride() -> void:
	var fixed := .0
	var step := .0
	var slip := .0
	var ground := .0
	var count := 0
	for index in Rush.COUNT:
		var body := OtherworldFigure.make("person",null,index)
		root.add_child(body)
		var stride := Stride.new(body,index)
		var rig := stride.rig
		var before := .0
		var planted: Array[Vector3] = [Vector3.INF,Vector3.INF]
		for sample in 641:
			var t := sample*.01
			stride.sample(t,Rush.lens(t))
			var height := rig.get_bone_global_pose(stride.hips).origin.y
			if sample>0: step = maxf(step,absf(height-before))
			before = height
			for side in 2:
				var ankle := rig.get_bone_global_pose(stride.feet[side][2])
				fixed = maxf(fixed,ankle.origin.distance_to(stride.ankles[side]))
				var shoe := body.transform*ankle
				var toe := shoe*Vector3(0.,-stride._ankle_y,-.18)
				var heel := shoe*Vector3(0.,-stride._ankle_y,.046)
				for p: Vector3 in [toe,heel]:
					ground = minf(ground,p.y-Stride.floor_y(p.z))
				if fposmod(stride.stamp+side*.5,1.)>=Stride.STANCE:
					planted[side] = Vector3.INF
					continue
				count += 1
				if planted[side].is_finite(): slip = maxf(slip,planted[side].distance_to(toe))
				planted[side] = toe
		body.free()
	check(count>4900 and fixed<.00001 and slip<.00005,
		"the shoe stays planted through heel lift, without lengthening either leg")
	check(ground>-.0001 and step<.015,
		"both soles clear the raised threshold without snapping the hip up or down")


func _backdrop(stage: Node3D, id: String) -> CampusWorld:
	var region := CampusWorld.new()
	region.scene_id = id
	region.archive_backdrop = true
	region.position = Vector3(7.92,-.234,-4.891)
	region.rotation.y = .273
	stage.add_child(region)
	return region


func _player(stage: Node3D) -> PlayerController:
	var actor: PlayerController = CAMERA.instantiate()
	stage.add_child(actor)
	actor.enabled = false
	actor.set_physics_process(false)
	actor.view_motion.shake_enabled = false
	actor.camera.fov = 75.
	actor.camera.far = 171.
	return actor


func test_intro() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var garage := _backdrop(stage,"garage1")
	var outside := _backdrop(stage,"out")
	var model := CampusWorld.build_visual("out",CampusData.tier)
	model.name = "Model"
	outside.add_child(model)
	outside.hide()
	var rest: Dictionary[Node3D,Transform3D] = {}
	for part: MultiMeshInstance3D in model.find_children("*","MultiMeshInstance3D",true,false):
		rest[part] = part.transform
	var seat := Vector3(-11.517,.02,2.741)
	var player := _player(stage)
	player.global_position = garage.to_global(seat)
	var ui: GameUI = UI.instantiate()
	stage.add_child(ui)
	ui.set_mode("replay")
	var audio := AudioFx.new()
	stage.add_child(audio)
	var completed: Array[bool] = []
	var journeys: Array[bool] = []
	var travel := func() -> Node3D:
		journeys.append(true)
		garage.hide()
		outside.show()
		return outside
	var cut := EndingCut.new()
	stage.add_child(cut)
	cut.audio = audio
	cut.finished.connect(func(skipped: bool) -> void: completed.append(skipped))
	cut.begin("car",garage,CampusData.campus(),player,ui,Callable(),
		{"switch":travel,"character":"xu","reduce_flash":true})
	cut.set_process(false)
	var first: Start = cut._ignition
	check(first.motion==0. and first.reduced and first.driver.cab.hands._character=="xu" and
		first.global_transform.is_equal_approx(garage.global_transform*Start.aisle(seat)),
		"the garage respects the selected hands, local aisle, comfort and rotated room")
	check(first.driver.mirror.feed.find_world_3d()==garage.get_world_3d() and
		first.reflected.side_view.find_world_3d()==garage.get_world_3d() and
		(first.reflected.flank.cull_mask&CampusLighting.CUT_LAYER)==0,
		"both parked mirrors see the real garage without recursive cabin geometry")
	_lamps(cut)
	_seek(cut,3.599)
	check(journeys.is_empty() and first.visible and not cut._rush.visible,
		"the first camera holds the garage until the picture is black")
	_seek(cut,3.6)
	var rush: Rush = cut._rush
	var panels := 0
	var moved := true
	for batch in rush.slider._parts:
		panels += batch.multimesh.instance_count
		moved = moved and not batch.transform.is_equal_approx(rest[batch])
	check(panels==6 and moved and outside.visible and not first.visible and rush.visible and
		first.driver.mirror.feed.render_target_update_mode==SubViewport.UPDATE_DISABLED,
		"all six gate panels slide clear once the garage and both mirror cameras are parked")
	_running(cut,audio)
	check(journeys.size()==1 and cut.cam.fov==75. and rush.motion==0.,
		"a backward seek restores the garage without repeating travel or changing field of view")
	cut.end(true)
	for batch in rest: moved = moved and batch.transform==rest[batch]
	check(moved and completed==[true] and cut.cam.far==171. and outside.visible and player.camera.current,
		"skipping leaves all batches in place, hands the camera back and advances only once")
	check(not cut._motor.motor.playing and first.reflected.chrome.get_shader_parameter("lane")==null,
		"the cut releases all mirror bindings and stops the starter")
	stage.queue_free()
	await _frames(2)


func _lamps(cut: EndingCut) -> void:
	var rig: Start = cut._ignition
	var contained := true
	var increase := true
	var power := -.001
	for sample in 41:
		var t := sample*.05
		_seek(cut,t)
		var now := rig.spots[0].light_energy
		increase = increase and now>=power
		power = now
		if not rig.shadow.visible: continue
		for lamp in rig.spots:
			for y: float in [.0,.86,1.965]:
				var spot := lamp.to_local(rig.shadow.to_global(Vector3.UP*y))
				var angle := rad_to_deg(spot.angle_to(Vector3.FORWARD))
				contained = contained and lamp.visible and angle<lamp.spot_angle and spot.length()<lamp.spot_range
	check(increase and contained and rig.beam.visible and not rig.shadow.visible,
		"both real light cones enclose the figure from crown to feet during a gradual ignition")
	check(cut.audio.played.count("scene.engine")==1 and cut.audio.played.count("scene.relay")==2,
		"the starter and two relay contacts belong to the ignition")
	_seek(cut,1.25)
	check(cut._thing.visible and cut._beam.visible and not cut._rush.visible,
		"seeking back inside the light interval restores the figure")
	_seek(cut,1.35)
	check(not cut._thing.visible and rig.beam.visible,"the figure goes before the lamps settle")


func _running(cut: EndingCut, audio: AudioFx) -> void:
	var rush: Rush = cut._rush
	for frame in 107: _seek(cut,3.6+frame*.05)
	var first := rush.figures[0].position
	var steps := audio.played.count("step.road")
	var pose := cut.cam.global_transform
	var ankle := rush.strides[0].ankles[0]
	check(steps>27 and audio.played.count("dread.run")==1 and rush.figures.size()==Rush.COUNT and
		first.z< -12. and cut.cam.far<101. and rush.figures[0].animation.current_animation=="walk" and
		rush.figures[0].animation.callback_mode_process==AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL,
		"twelve sampled performances and their staggered footfalls cross the moving frame")
	_seek(cut,1.23)
	check(not cut._world.visible and cut._garage_preview.visible and cut._ignition.visible and
		cut.cam.far==171. and cut._thing.visible,"rewinding restores the first camera and the unloaded room")
	_seek(cut,8.9)
	check(rush.visible and cut.cam.global_transform.is_equal_approx(pose) and rush.figures[0].position.is_equal_approx(first)
		and rush.strides[0].ankles[0].is_equal_approx(ankle) and audio.played.count("step.road")==steps,
		"sampling the same frame twice reproduces lens, root and feet without doubling audio")


func test_tail() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var outside := _backdrop(stage,"out")
	var ui: GameUI = UI.instantiate()
	stage.add_child(ui)
	ui.set_mode("replay")
	var player := _player(stage)
	var audio := AudioFx.new()
	stage.add_child(audio)
	var events: Array[bool] = []
	var before := ui.scene_post().world_normal
	for pass_id: String in ["complete","skip","cancel"]:
		var cut := EndingCut.new()
		stage.add_child(cut)
		cut.audio = audio
		audio.muted = pass_id=="cancel"
		audio.played.clear()
		cut.finished.connect(func(skipped: bool) -> void: events.append(skipped))
		cut.begin("car_tail",outside,CampusData.campus(),player,ui,Callable(),
			{"character":"qiao","reduce_flash":true,"ambience":pass_id=="complete"})
		cut.set_process(false)
		var tail := cut._tail
		var glass := tail.behind
		check(tail.reduced and tail.motion==0. and tail.cabin.cab.hands._character=="qiao" and
			ui.scene_post()._daylight and cut.cam.fov==75. and cut.cam.cull_mask==(CampusLighting.CUT_LAYER|CampusLighting.HAND_LAYER),
			"the tail keeps the chosen hands and lens and isolates daylight "+pass_id)
		check(glass.flank.get_world_3d()==glass.mirror.rear.get_world_3d() and glass.flank.get_world_3d()!=outside.get_world_3d() and
			glass.faces.multimesh.instance_count==glass.WATCHERS and glass.flank.cull_mask==1,
			"both mirrors share a single miniature campus and the driver's window excludes the headrests "+pass_id)
		if pass_id=="complete":
			_crossing(cut,audio)
			_hands(cut)
			_seek(cut,6.0)
			check(not tail.visible and tail._camera==null and cut.cam.far==171. and cut.cam.cull_mask==tail._mask and
				cut._wake.visible and not cut._motor.motor.playing and not cut._motor.windows.playing,
				"the desk takes over after six seconds with the original clipping planes and no road sound")
			_seek(cut,2.61)
			check(tail.visible and not cut._wake.visible and ui.scene_post()._daylight and
				glass.side_view.render_target_update_mode==SubViewport.UPDATE_ALWAYS and not cut._motor.motor.playing,
				"rewinding across the desk restores the moving view without restarting the engine")
			cut.end(false)
		elif pass_id=="skip":
			check(cut._motor.windows==null,"ambience off avoids creating the extra wind bed")
			cut.tick(2.653)
			cut.end(true)
		else:
			check(cut._motor==null,"a muted tail never allocates an engine loop")
			cut.tick(4.755)
			cut.cancel()
		check(not ui.scene_post()._daylight and not ui._cut_active and player.camera.current and
			is_equal_approx(ui.scene_post().world_normal,before) and cut.cam.cull_mask==tail._mask and
			glass.side_view.render_target_update_mode==SubViewport.UPDATE_DISABLED and
			glass.mirror.feed.render_target_update_mode==SubViewport.UPDATE_DISABLED and
			glass.mirror.coating.get_shader_parameter("view_behind")==null,
			"the camera, grade, mirrors and overlay are released on "+pass_id)
		cut.free()
		await _frames(1)
	check(events==[false,true],"only completion and deliberate skipping may trigger the card")
	audio.muted = false
	stage.queue_free()
	await _frames(2)


func _crossing(cut: EndingCut, audio: AudioFx) -> void:
	var tail := cut._tail
	var glass := tail.behind
	var pane := tail.cabin.pane
	var rest := pane.blade[12].transform
	var people := glass.faces.global_transform
	var opening := glass.mirror.rear.global_position
	var mirror_angle := glass.mirror.rear.global_basis
	_seek(cut,.6)
	var close := cut._motor.footsteps.volume_db
	_seek(cut,1.441)
	check(cut._motor.footsteps.volume_db<close-7. and cut._ui.scene_post().world_normal>.88,
		"pursuit fades into the distance as the street warms")
	_seek(cut,2.055)
	_seek(cut,Motor.RETURN+.001)
	var lens := glass.mirror.rear
	check(pane.paths==null and pane.blade[12].position.distance_to(rest.origin)>.54 and
		not cut._motor.footsteps.playing and cut._ui.scene_post().world_normal==1.,
		"the intact curved windshield carries a single outward sweep over the now quiet crossing")
	check(is_equal_approx(lens.fov,glass.WIDTH) and lens.global_basis.is_equal_approx(mirror_angle) and
		is_equal_approx(opening.z-lens.global_position.z,CarTailScene.distance(Motor.RETURN+.001)-CarTailScene.distance(.0)) and
		people==glass.faces.global_transform and people.origin.distance_to(lens.global_position)>people.origin.distance_to(opening)*3.,
		"the reflected figures stay at the gate as the fixed-angle mirror moves away with the car")
	_seek(cut,Motor.BIRD+.007)
	_seek(cut,3.62)
	check(pane.blade[12].transform.is_equal_approx(rest) and audio.played.count("scene.wiper")==2 and
		audio.played.count("campus.bird")==1,"a return stroke and one birdsong complete the glance")


func _hands(cut: EndingCut) -> void:
	var driver: Driver = cut._tail.cabin
	var hands := driver.cab.hands
	var wrists: Dictionary[Node3D,Transform3D] = {}
	for hand: Node3D in hands._hands.values(): wrists[hand] = hand.transform
	_seek(cut,Driver.RELEASE)
	var held := wrists.size()==2 and not driver.trim.is_empty()
	var progress := -.1
	for frame in 31:
		_seek(cut,lerpf(Driver.RELEASE,Driver.GONE,float(frame)/30.))
		for hand in wrists: held = held and hand.is_visible_in_tree() and wrists[hand].is_equal_approx(hand.transform)
		var value := float(driver.trim[0].get_shader_parameter("vanish"))
		held = held and value>progress and driver.cab.wheel.visible==(frame<30)
		progress = value
	check(held and progress>.999,"the rim and spokes dissolve monotonically while both wrists keep their grip")
	_seek(cut,Motor.SILENCE+.01)
	check(not cut._motor.motor.playing and not cut._motor.footsteps.playing and not cut._motor.windows.playing,
		"the cabin is silent before the desk appears")
