extends "res://tests/support/test_suite.gd"

const CAUSES := DeathCueSheet.WEATHER


func check_insert(cg: DeathCG, shot: DeathInPlace) -> void:
	match cg.fx:
		"whiteout":
			cg.update(1.4)
			var start := shot.whiteout.canopy.transform
			check(shot.whiteout.storm.flurry.visible and shot.whiteout.fold == 0, "U-1 begins in the live scene")
			cg.update(4.9)
			check(shot.whiteout.fold == 1 and not shot.whiteout.storm.flurry.visible and shot.whiteout.canopy.position.z < .25, "U-1 reaches its last beat")
			cg.update(1.4)
			check(shot.whiteout.canopy.transform.is_equal_approx(start), "U-1 rewind is deterministic")
		"snow_weather": _check_cuff(cg,shot)
		"frost_weather": _check_exhale(cg,shot)
		"fog_weather": _check_walker(cg,shot)


func _check_cuff(cg: DeathCG, shot: DeathInPlace) -> void:
	var sleeve := shot.powder
	var snow := sleeve.grains.multimesh
	check(sleeve.wrist.skeleton!=null and sleeve._arm>=0 and sleeve.sites.size()>=96
		and sleeve.sites.size()==snow.instance_count and sleeve.storm.flurry.is_visible_in_tree(),
		"snow lands on the exported cuff and adjacent sleeve of "+cg.character)
	cg.update(.21)
	check(sleeve.fixed==0 and snow.visible_instance_count>0,
		"flakes are airborne before the forearm comes up")
	cg.update(1.936)
	var before := sleeve.fixed
	var wrist := sleeve.wrist.transform
	var effort := sleeve.fold
	var visible := snow.visible_instance_count
	var index := before-1
	var local := sleeve.sites[index]
	var cloth := sleeve.wrist.transform*sleeve.wrist.skeleton.get_bone_global_pose(sleeve._arm)
	cg.update(2.21)
	check(sleeve.fixed>before and sleeve.fold<effort and not wrist.is_equal_approx(sleeve.wrist.transform),
		"the first grip slips while snow continues to accumulate")
	cg.update(2.97)
	check(sleeve.fold>effort and sleeve.fixed>before,"the fingers try once more with a tighter grip")
	cg.update(4.46)
	check(sleeve.fixed==snow.instance_count and sleeve.fold<.001 and sleeve.wrist.position.y<wrist.origin.y-.1,
		"the hand falls without dropping the flakes")
	if DisplayServer.get_name()!="headless":
		var arm := sleeve.wrist.transform*sleeve.wrist.skeleton.get_bone_global_pose(sleeve._arm)
		check(snow.get_instance_transform(index).is_equal_approx(arm*local),"snow adheres to the cloth through the wrist roll")
	cg.update(1.936)
	check(sleeve.fixed==before and snow.visible_instance_count==visible and wrist.is_equal_approx(sleeve.wrist.transform),
		"seeking restores the snow line, wrist and falling flakes")
	if DisplayServer.get_name()!="headless":
		check(snow.get_instance_transform(index).is_equal_approx(cloth*local),"the same flake returns on a rewind")


func _check_exhale(cg: DeathCG, shot: DeathInPlace) -> void:
	var breath := shot.cold_air
	var cloud := breath.cloud.multimesh
	cg.update(.086)
	check(cloud.visible_instance_count==0 and breath.frost.flurry==null,"dry cold starts clear, without snow")
	var last := -1.
	var pulses := 0
	for row: Array in DeathCueSheet.script_for("frost_weather"):
		if row[1]!="threat.breath": continue
		var time := float(row[0])*float(DeathSceneCatalog.SCENES["frost_weather"][2])
		var gain := float(row[2].k)
		cg.update(time+DeathCueSheet.BREATH_PEAK)
		check(breath.force>.998 and cloud.visible_instance_count>0 and (pulses==0 or gain<last),
			"each softer breath peaks with its own visible exhale")
		last = gain
		pulses += 1
	var right := breath.hands[0].position
	var left := breath.hands[1].position
	check(pulses==3 and right.x<-.036 and left.x>.036 and left.x-right.x<.123
		and right.y-left.y>.016 and right.z-left.z>.026,
		"one hand supports the other just below the third exhale")
	var wrist := breath.hands[0].transform
	var visible := cloud.visible_instance_count
	cg.update(3.98)
	check(breath.still==1. and cloud.visible_instance_count>0 and breath.hands[0].position.y<wrist.origin.y-.146,
		"the last puff stays suspended after the hands sink")
	cg.update(2.46)
	check(wrist.is_equal_approx(breath.hands[0].transform) and cloud.visible_instance_count==visible,
		"a rewind recovers the hand and the remaining puffs")


func _check_walker(cg: DeathCG, shot: DeathInPlace) -> void:
	var fog := shot.mist
	cg.update(.0)
	var start := cg.cam.global_transform
	var first := fog.student.position
	var cues := 0
	for row: Array in DeathCueSheet.script_for("fog_weather"):
		if row[1]!="step.road": continue
		cues += 1
		var time := float(row[0])*float(DeathSceneCatalog.SCENES["fog_weather"][2])
		cg.update(time)
		var height: Vector2 = fog.actor.shade.get_shader_parameter("step_height")
		check(height.length()<.001 and is_equal_approx(float(DeathCueSheet.FOG_STEPS[cues]),time)
			and shot.sound_position("step.road").is_equal_approx(fog.student.global_position),
			"the road under a planted shoe supplies each new step")
	cg.update(3.35)
	check(cues==5 and fog.student.character==cg.character and fog.stopped
		and absf(first.z-fog.student.position.z-fog.TRACK)<.001,
		"the same student stops after five contacts")
	check(not fog.physical and (cg.shk>0. or start.is_equal_approx(cg.cam.global_transform))
		and start.origin.is_equal_approx(cg.cam.global_position),"a locked view or unmeasured surface cannot pull the eye through a wall")
	var neck := fog.actor.rig.get_bone_global_pose(fog.actor.joints.Neck)
	cg.update(.69)
	cg.update(3.35)
	check(neck.is_equal_approx(fog.actor.rig.get_bone_global_pose(fog.actor.joints.Neck)),
		"the last glance rewinds without an accumulated neck twist")


func check_archive(stage: ArchiveStage, world: CampusWorld) -> void:
	var cut := stage.death
	var here := cut.shots as DeathInPlace
	var eye := cut.cam
	var start := eye.global_transform
	var pose := stage.player.global_transform
	check(world.scene_id=="out" and here.clearance>1.43,"an unobstructed outdoor sightline for "+cut.fx)
	match cut.fx:
		"snow_weather":
			cut.update(2.81)
			check(world._snow!=null and world._snow.ground.is_visible_in_tree() and not world._snow.air.visible
				and here.powder.storm.flurry.is_visible_in_tree() and here.powder.fixed>60,
				"the teaching building has settled snow, one flurry and a sleeve collecting it")
		"frost_weather":
			cut.update(3.63)
			check((world._snow==null or not world._snow.visible) and here.cold_air.cloud.multimesh.visible_instance_count>0,
				"the last exhale hangs above a road without snow")
		"fog_weather":
			var fog := here.mist
			var rig := fog.actor.rig
			var floor := fog.field.global_transform
			var foot := fog.actor.right[2]
			check(fog.physical and fog.prints.is_visible_in_tree(),"the terrace has room for the approach and the retreat")
			cut.update(.081)
			var stance := rig.to_global(rig.get_bone_global_pose(foot).origin)
			cut.update(.318)
			check(stance.distance_to(rig.to_global(rig.get_bone_global_pose(foot).origin))<.004,
				"the shoe in contact does not slide while the other shoe swings")
			cut.update(3.62)
			var offset := (fog.student.global_position-start.origin).slide(Vector3.UP)
			check(fog.stopped and offset.length()<.003 and fog.field.global_transform.is_equal_approx(floor)
				and absf(eye.global_position.distance_to(start.origin)-fog.BACK)<.002,
				"the student stops at the former position of the viewer on the same paving")
			var pupil := rig.to_global(rig.get_bone_global_pose(fog.actor.joints.Head).origin)
			check(eye.is_position_in_frustum(pupil) and fog.student.character==cut.character,
				"the face is still in view after the final footfall")
	cut.update(0.)
	check(stage.player.global_transform.is_equal_approx(pose) and eye.global_transform.is_equal_approx(start),
		"rewinding preserves the player and initial view "+cut.fx)


## Repeat on a resident outdoor collision map, with and without a clear
## space behind the viewer. Neither a skip nor a second viewing may leave
## the eye, the air or either pupil in the borrowed position.
func test_yard() -> void:
	var stage := ArchiveStage.new()
	var view: GameUI = preload("res://game/presentation/ui/game_ui.tscn").instantiate()
	var settings := GameSettings.new(_test_path.get_base_dir().path_join("weather.json"))
	settings.set_value("quality",0)
	var routes: Array[WorldDefinition] = [preload("res://content/worlds/campus/out.tres")]
	root.add_child(view)
	root.add_child(stage)
	var error := stage.begin({"id":"fog_weather","fx":"fog_weather","stage":"out"},routes,view,settings,true)
	check(error.is_empty(),"the fog replay opens in the school yard")
	stage.set_process(false)
	if error.is_empty():
		await _frames(2)
		var cut := stage.death
		var yard := cut._world as CampusWorld
		cut.finish()
		cut.audio = null
		var camera := stage.player.camera
		var place := stage.player.global_transform
		var eye := camera.global_transform
		var fov := camera.fov
		var near := camera.near
		for i in StudentCast.IDS.size():
			cut.character = StudentCast.IDS[i]
			settings.set_value("quality",0 if i%2==0 else 2)
			settings.set_value("camera_motion",[100,0,40,70][i])
			settings.set_value("reduce_flash",i%2)
			for cause: String in CAUSES:
				_check_playback(stage,yard,cause)
				check(place.is_equal_approx(stage.player.global_transform) and eye.is_equal_approx(camera.global_transform)
					and is_equal_approx(near,camera.near) and is_equal_approx(fov,camera.fov),
					"the last frame returns the original player and optical settings "+cause)
			await _frames(1)
		settings.set_value("camera_motion",100)
		_check_previews(stage,yard)
		_check_storm(stage,yard)
		await _check_walls(stage,yard)
		stage.cancel()
	stage.queue_free()
	view.queue_free()
	await _frames(2)


func _check_playback(stage: ArchiveStage, yard: CampusWorld, cause: String) -> void:
	var cut := stage.death
	var eye := stage.player.camera.global_transform
	var length := DeathCG.duration(cause,0.)
	var heard: Array[String] = []
	var at: Array[Vector3] = []
	cut.sound_output = func(id: String, opts: Dictionary) -> void:
		heard.append(id)
		if id=="step.road" and opts.get("world_pos",false): at.append(opts.pos)
	cut.begin_live(cause,stage.player,yard,null,length)
	var layout := cut.shots as DeathInPlace
	if cause=="fog_weather": _check_stride(cut,layout,eye,at)
	else: check_insert(cut,layout)
	cut.finish()
	heard.clear()
	at.clear()
	cut.begin_live(cause,stage.player,yard,null,length,false,"short")
	var single := true
	var locked := true
	for frame in 54:
		var from := heard.size()
		cut.update(frame/30.)
		cut.update(frame/30.)
		single = single and heard.size()-from<=1
		if cut.shk==0.: locked = locked and eye.is_equal_approx(cut.cam.global_transform)
	var played := heard.size()
	cut.update(.05)
	cut.update(1.75)
	check(single and played>0 and played==heard.size() and cut._quiet,
		"the short cut fires only the newest cue per interval and stays quiet on rewind "+cause)
	check(locked and is_equal_approx(cut.dur,1.8),"short playback honors duration and camera setting "+cause)
	cut.finish()
	cut.sound_output = Callable()


func _check_stride(cut: DeathCG, layout: DeathInPlace, eye: Transform3D, at: Array[Vector3]) -> void:
	var fog := layout.mist
	var sync := true
	for n in range(1,DeathCueSheet.FOG_STEPS.size()):
		var time: float = DeathCueSheet.FOG_STEPS[n]
		cut.update(time)
		cut.update(time)
		sync = sync and at.size()==n and at[-1].is_equal_approx(fog.student.global_position)
	cut.update(3.46)
	var head := fog.actor.rig.to_global(fog.actor.rig.get_bone_global_pose(fog.actor.joints.Head).origin)
	check(sync and fog.physical and fog.stopped and cut.cam.is_position_in_frustum(head),
		"all five contacts sound once at the moving actor before the face is framed "+cut.character)
	var push := cut.cam.global_position.distance_to(eye.origin)
	var remaining := (fog.student.global_position-eye.origin).slide(Vector3.UP).length()
	check(absf(push-fog.BACK*cut.shk)<.002 and absf(push+remaining-fog.BACK)<.002,
		"the approach leaves the selected camera movement and the same final distance "+cut.character)


func _check_previews(stage: ArchiveStage, yard: CampusWorld) -> void:
	var cut := stage.death
	var heard: Array[String] = []
	cut.sound_output = func(id: String, opts: Dictionary) -> void:
		if opts.get("world_pos",false) and Vector3(opts.pos).is_finite(): heard.append(id)
	for cause: String in CAUSES:
		var length := DeathCG.duration(cause,0.)
		var score := DeathCueSheet.script_for(cause)
		var ids: Array[String] = []
		heard.clear()
		cut.begin(cause,stage.player,yard,null,length)
		for row: Array in score:
			ids.append(row[1])
			cut.update(row[0]*length)
			cut.update(row[0]*length)
		check(ids==heard,"standalone footsteps and breath match the outdoor cue sheet "+cause)
		if cause=="fog_weather":
			var ground := cut.shots.root.get_node("WinterPaving") as MeshInstance3D
			var foot := cut.shots.mist.student.global_position
			check(absf(ground.to_local(foot).y-ground.get_aabb().end.y)<.001,
				"the stand-in stops directly on the paved surface in an isolated set")
		cut.finish()
		heard.clear()
		cut.begin(cause,stage.player,yard,null,length)
		cut.update(length*.73)
		cut.update(length*.17)
		cut.update(length*.73)
		check(heard.size()==2,"a jump across several sounds only adds the most recent one "+cause)
		cut.finish()
	cut.sound_output = Callable()


func _check_storm(stage: ArchiveStage, yard: CampusWorld) -> void:
	var cut := stage.death
	var player := stage.player
	for wind: float in [.752,0.]:
		yard.display_snow(player.camera.global_position,Vector2(wind,.782),0)
		var air := yard._snow.air
		var before := air.transform
		var shown := air.visible
		for cause: String in ["snow_weather","snowman","whiteout"]:
			cut.begin_live(cause,player,yard,null,DeathCG.duration(cause,0.))
			cut.update(1.374)
			check(not air.visible and yard._snow.ground.is_visible_in_tree(),"a single storm over undisturbed snow "+cause)
			cut.finish()
			check(air.visible==shown and air.transform.is_equal_approx(before),
				"skipping restores exactly the previous snowfall "+cause)
	yard.display_snow(player.camera.global_position,Vector2.ZERO,0)


func _check_walls(stage: ArchiveStage, yard: CampusWorld) -> void:
	var player := stage.player
	var eye := player.camera.global_transform
	var body := StaticBody3D.new()
	var face := CollisionShape3D.new()
	var slab := BoxShape3D.new()
	slab.size = Vector3(2.4,2.7,.14)
	face.shape = slab
	body.add_child(face)
	yard.add_child(body)
	for distance: float in [.81,-.81]:
		body.global_transform = eye.translated_local(Vector3(0,-.45,distance))
		await _frames(2)
		_check_fallback(stage,yard)
	body.queue_free()
	await _frames(2)
	player.camera.rotate_object_local(Vector3.RIGHT,-.93)
	_check_fallback(stage,yard)
	player.camera.global_transform = eye


func _check_fallback(stage: ArchiveStage, yard: CampusWorld) -> void:
	var cut := stage.death
	var eye := stage.player.camera.global_transform
	cut.begin_live("fog_weather",stage.player,yard,null,DeathCG.duration("fog_weather",0.))
	var fog := (cut.shots as DeathInPlace).mist
	cut.update(3.43)
	check(not fog.physical and not fog.prints.visible and fog.stopped and cut.cam.global_position.distance_to(eye.origin)<.002,
		"a blocked or steep view keeps the fog close without hovering shoe prints or a backward push")
	cut.finish()
	check(eye.is_equal_approx(stage.player.camera.global_transform),"a confined view returns to its original pitch")
