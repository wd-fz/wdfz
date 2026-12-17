extends SceneTree
## Real gameplay worlds, live death effects. No standalone death sets.
## godot --path . --script res://tools/capture/capture_death_onsite.gd
## Output: build/previews/death-onsite/<world>-<cause>-<phase>.png
## Add -- --drive=drive_crash, --drive=drive_caught or --drive=drive_return_school
## to enter through one simulated chase step on the dedicated capture profile.
## -- --site=trash, --site=drown, --site=follow, --site=ring or --site=twin starts at a landmark,
## then takes the route action or crosses the exposure threshold.
## For --site=snow_weather, frost_weather and fog_weather the fixture
## seeds the weather. The school and weather modules handle the final step.
const WEATHER := ["snow_weather","frost_weather","fog_weather"]


func _initialize() -> void:
	call_deferred("_run")


func _frames(n: int = 4) -> void:
	for _i in n: await process_frame


func _shot(name: String) -> bool:
	await _frames()
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image==null or image.is_empty() or image.save_png("res://build/previews/death-onsite/"+name+".png")!=OK:
		push_error("Could not capture "+name)
		return false
	return true


func _run() -> void:
	var drive := ""
	var site := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--site="):
			site = arg.trim_prefix("--site=")
			if site not in ["trash","drown","follow","ring","twin"] and site not in WEATHER:
				push_error("Unknown campus shot "+site)
				quit(1)
				return
		if arg.begins_with("--drive="):
			drive = arg.trim_prefix("--drive=")
			if drive not in CarChaseRules.DEATHS:
				push_error("Unknown road death "+drive)
				quit(1)
				return
	if not drive.is_empty() and not site.is_empty():
		push_error("Choose one of --drive or --site")
		quit(1)
		return
	var directed := not drive.is_empty() or not site.is_empty()
	root.size = Vector2i(960,540) if directed else Vector2i(1280,720)
	if directed: root.content_scale_size = root.size
	DirAccess.make_dir_recursive_absolute("res://build/previews/death-onsite")
	var app: GameApp = preload("res://game/app/app.tscn").instantiate()
	# A third death normally selects a short cut. Every directed capture
	# uses a fresh profile, without deleting a previous run's log.
	var base := "user://death-onsite-capture"
	if directed: base = base.path_join("take-%d-%d"%[OS.get_process_id(),Time.get_ticks_usec()])
	app.saves = SaveStore.new(base.path_join("unused.json"))
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	app.settings.set_value("quality",1 if directed else 0)
	if directed: app.settings.set_value("reduce_flash",0)
	app.settings.save_file()
	root.add_child(app)
	await _frames()
	app.wuda_roll = func() -> float: return 1
	app.start_new_game("hard","none")
	if app._opening_cut!=null and app._opening_cut.on: app._opening_cut.end(true)
	else: app.ui._end_opening(true)
	await _frames(8)
	app._stand_up()
	app.set_process(false)
	app.set_physics_process(false)
	app.player.set_physics_process(false)
	var ok := true
	if not site.is_empty(): ok = await _campus_shot(app,site)
	elif not drive.is_empty(): ok = await _drive(app,drive)
	else: ok = await _sites(app)
	app.return_to_menu()
	app.queue_free()
	await _frames()
	CampusData.clear_caches()
	quit(0 if ok else 1)


func _sites(app: GameApp) -> bool:
	app.ui.cut_mode(true)
	for sample: Array in [["teach1","patrol"],["teach1","drown"],["teach1","san"],["garage1","garage"],["out","swarm"],["out","neck"]]:
		var world_id := String(sample[0])
		var cause := String(sample[1])
		if app.session.world_id != world_id:
			var pose: Dictionary
			if world_id=="out":
				var at := CampusGeometry.to_scene(null,Vector2(1077.5,2060))
				pose = {"position":[at.x,.05,at.y],"yaw":CampusGeometry.yaw_from_ang(-PI*.5),"pitch":0.0}
			else: pose = app.campus().default_spawn(world_id)
			var why := app.travel(world_id,pose,false)
			if not why.is_empty():
				push_error(why)
				return false
		app.player.enabled = false
		app.player.set_physics_process(false)
		app.player.set_pitch(0)
		app.ui.cut_mode(true)
		await _frames(6)
		var world := app._campus_world()
		# The simulation is frozen. Initialise each new world's real lighting as
		# the HUD tick normally does, instead of capturing its uninitialised fog.
		world.update_lighting(.2,app.school().tsec,app.player.camera)
		var position := app.player.global_position
		var ahead := position-app.player.camera.global_basis.z*1.4
		if cause=="patrol": world.show_patrol(true,Vector2(ahead.x,ahead.z),position.y,position)
		if cause=="garage": world.show_garage_shadow(true,Vector2(ahead.x,ahead.z),position.y)
		if not await _shot(world_id+"-"+cause+"-before"): return false
		app._start_death_cg(cause)
		for phase: float in [.25,.58,.78]:
			app._death_cg.update(app._death_cg.dur*phase)
			if not await _shot(world_id+"-"+cause+"-"+str(roundi(phase*100))): return false
		app._stop_death_cg()
		world.show_patrol(false,Vector2.ZERO,0,Vector3.ZERO)
		world.show_garage_shadow(false,Vector2.ZERO,0)
		await _frames()
		print("ONSITE CAPTURED: "+world_id+" / "+cause)
	return true


func _check_circle_approaches(app: GameApp, world: CampusWorld, cast: AnomalyProps, centre: Vector2) -> bool:
	# Preview several approaches to the same active warning before
	# crossing its time threshold. These samples never advance gameplay.
	var eye := app.player.camera
	var root_pose := app.player.capture_pose()
	for at: Vector3 in [Vector3(1.19,1.418,.19),Vector3(-.86,.75,-.29),Vector3(0.,0.,.27),Vector3(.12,2.,PI)]:
		app.player.restore_pose({"position":[centre.x+at.x,0.,centre.y+at.y],"yaw":at.z,"pitch":-.16})
		var view := eye.global_transform
		var demo := DeathCG.new()
		app.add_child(demo)
		demo.begin_live("ring",app.player,world,null,DeathCG.duration("ring",0.))
		var circle := (demo.shots as DeathInPlace).ritual
		demo.update(.22)
		var ok := circle.physical and not cast.visible and eye.is_position_in_frustum(circle.chalk.global_position)
		demo.update(5.)
		ok = ok and circle._show_feet and circle.field.global_position.distance_to(
			world.to_global(Vector3(centre.x,.004,centre.y)))<.04
		for i in 4:
			var offset := circle.candles[i].holder.global_position-cast.items[44+i].global_position
			ok = ok and offset.slide(Vector3.UP).length()<.006
		demo.finish()
		demo.queue_free()
		ok = ok and cast.visible and eye.global_transform.is_equal_approx(view)
		app.player.restore_pose(root_pose)
		if not ok:
			push_error("Chalk, feet or candle position changed for the approach "+str(at))
			return false
	print("CIRCLE: four approaches restored")
	return true


func _check_twin_approaches(app: GameApp, world: CampusWorld, cast: AnomalyProps) -> bool:
	# Look along the roof, across the threshold and back at the stairs.
	# Include the locked view and the open stretch where the walk cannot
	# reach the portal in time. Leave the active event clock untouched.
	var pose := app.player.capture_pose()
	var eye := app.player.camera
	var opening := AABB(Vector3(-.93,.01,-.084),Vector3(1.86,2.24,.146))
	var closest := INF
	var sites := [Vector3(-1.73,6.18,0.),Vector3(-1.73,6.18,PI),Vector3(-1.7,6.73,PI),
		Vector3(-2.4,3.92,.8*PI),Vector3(.8,6.4,.5*PI),Vector3(-1.21,-2.61,PI)]
	for at: Vector3 in sites:
		for locked in [false,true]:
			app.player.restore_pose({"position":[at.x,0.,at.y],"yaw":at.z,"pitch":-.057})
			var first := eye.global_transform
			var demo := DeathCG.new()
			app.add_child(demo)
			demo.begin_live("twin",app.player,world,null,DeathCG.duration("twin",0.),locked)
			var scene := (demo.shots as DeathInPlace).twin
			var door := scene.door.sill
			var ok := not cast.visible
			for t in [.04,.83,1.32,2.56,3.53]:
				demo.update(t)
				var head := scene.cast.global_position+scene.field.global_basis.y*1.46
				if door.visible:
					ok = ok and opening.intersects_segment(door.to_local(eye.global_position),door.to_local(head))==null
				ok = ok and eye.is_position_in_frustum(head)
			for i in 30:
				demo.update(4.+i*.04)
				var gap := (scene.cast.global_position-eye.global_position).slide(Vector3.UP)
				closest = minf(closest,gap.length()/scene.field.global_basis.x.length())
			demo.update(5.65)
			if not scene.placement.is_empty():
				ok = ok and scene._outside and door.visible and not scene.field.visible
			demo.finish()
			demo.queue_free()
			ok = ok and cast.visible and first.is_equal_approx(eye.global_transform)
			app.player.restore_pose(pose)
			if not ok or closest<.408:
				push_error("Roof approach lost the actor, sight line or camera at %s (%.3f m)"%[at,closest])
				return false
	print("ROOF: 12 approaches restored, closest passing distance %.3f m"%closest)
	return true


func _campus_shot(app: GameApp, cause: String) -> bool:
	var weather := cause in WEATHER
	var source: String = {"drown":"an:rain","follow":"an:exercise","ring":"an:rite","twin":"an:twin"}.get(cause,cause)
	var room: String = {"trash":"trash1","ring":"lab1","twin":"teach6"}.get(cause,"out")
	var indoor: Variant = app.campus().room(room) if room!="out" else null
	# Use a class break before the assembly warning. During that
	# warning the normal scheduler deliberately suspends anomalies.
	app.school().tsec = 677.
	var climate := app.session.modules.feature(&"school.weather") as CampusWeather
	var kind := cause.trim_suffix("_weather")
	if weather:
		app.school().tsec = 919.
		climate.schedule.clear()
		climate.schedule[kind] = app.school().day
	var pose: Dictionary
	if room=="out":
		pose = ArchiveStage._outside_pose(source)
		if cause=="follow":
			# The archive looks in from the edge of the track. Enter
			# the marked field, where the event can actually begin.
			var track := CampusLandmarks.on_plot(CampusData.layout("out"),"field",Vector2(.82,.52))
			pose.position = [track.x,0.,track.y]
	else:
		var cell: Vector3 = ArchiveStage.ROOM_SITES[source]
		var layout: Dictionary = indoor
		var at := CampusGeometry.to_scene(layout,Vector2(layout.ox+cell.x*layout.tw,layout.oy+cell.y*layout.th))
		pose = {"position":[at.x,0.,at.y],"yaw":deg_to_rad(cell.z),"pitch":0.}
	# The second student starts across the roof at a position
	# determined by the event. Enter from the opposite end first.
	var entry := {"position":[2.16,0.,-5.72],"yaw":PI,"pitch":0.} if cause=="twin" else pose
	var why := app.travel(room,entry,false)
	if not why.is_empty():
		push_error(why)
		return false
	app.player.enabled = false
	app.player.set_physics_process(false)
	await _frames(6)
	var world := app._campus_world()
	var eye := app.player.camera
	var target := room+"-"+cause
	var event := app.anomaly()
	var planned := source.trim_prefix("an:")
	if cause!="trash" and not weather: event.an.merge({"pre":planned,"locked":true,"next":0.},true)
	# Physics is frozen. Run one normal game step to refresh location,
	# period, prompt, lighting and rain in the new world before capture.
	app._campus_step(.05)
	var original := eye.transform
	var angle := eye.fov
	var cast: AnomalyProps
	if weather:
		if climate.active!=kind or not climate.exposed:
			push_error("The outdoor mark must be exposed to "+kind)
			return false
		if kind=="fog": app.school().san = .01
		else: climate.exposure = CampusWeather.COLD_SECONDS-.05
		app._update_campus_lighting(world,0.)
	if not weather and cause!="trash" and event.active_id()!=planned:
		push_error("Expected "+planned+", got "+event.active_id())
		return false
	if cause=="follow":
		event.an.acc = 3.59
		cast = world.anomaly_fx._extra.get("original") as AnomalyProps
		if cast==null or not cast.is_visible_in_tree() or cast.items.size()!=6:
			push_error("No six-pupil drill at the approach")
			return false
	if cause=="twin":
		cast = world.anomaly_fx._extra.get("original") as AnomalyProps
		if cast==null or not cast.is_visible_in_tree() or cast.items.is_empty():
			push_error("Missing second student at the far end")
			return false
		if not _check_twin_approaches(app,world,cast): return false
		var at := cast.items[0].global_position
		app.player.restore_pose(pose)
		original = eye.transform
		if (at-app.player.global_position).slide(Vector3.UP).length()>1.77:
			push_error("The approach did not meet the student at "+str(at))
			return false
	var ring_centre := Vector3.ZERO
	if cause=="ring":
		cast = world.anomaly_fx._extra.get("original") as AnomalyProps
		if cast==null or not cast.is_visible_in_tree() or cast.items.size()<48:
			push_error("Missing chalk warning")
			return false
		# The event has drawn its own circle ahead of the approach.
		# Step just inside its near side and preserve that source point.
		var centre: Dictionary = event.an.data.c
		var point := CampusGeometry.to_scene(indoor,Vector2(centre.x,centre.y))
		if not _check_circle_approaches(app,world,cast,point): return false
		pose.position = [point.x,0.,point.y+2.057]
		app.player.restore_pose(pose)
		app._anomaly_step(.05,app.school(),indoor,app.player.capture_pose())
		if event.an.acc<=0.:
			push_error("The player did not enter the chalk circle")
			return false
		ring_centre = cast.items[0].global_position-cast.global_basis.x*2.1
		event.an.acc = 1.39
		original = eye.transform
	if cause=="drown":
		if event.under_cover():
			push_error("The garden must be exposed to the downpour")
			return false
		event.an.acc = 8.99
	var flurry: MultiMeshInstance3D
	if cause=="snow_weather":
		if not is_instance_valid(world._snow) or not world._snow.air.is_visible_in_tree(): return false
		flurry = world._snow.air
	if not await _shot(target+"-before"): return false
	if weather: app._campus_step(.1)
	elif cause=="trash": app._route_hint("trash")
	else: app._anomaly_step(.1,app.school(),indoor,app.player.capture_pose())
	var cut := app._death_cg
	if not app.story().dead or app.story().death_source!=source or not is_instance_valid(cut) or cut.variant!="full":
		push_error("The campus did not produce "+source)
		return false
	var samples := [12,25,43,51,59,69,78,85,87,90,94]
	if cause=="follow": samples[5] = 73
	if weather: samples = [3,11,19,28,34,42,51,58,68,77,86,94]
	if cause=="twin": samples = [6,24,41,48,52,56,59,62,68,73,78,83,85,90,94,98]
	if cause=="ring": samples = [5,12,22,26,37,48,57,69,83,88,94]
	for percent: int in samples:
		cut.update(cut.dur*percent/100.)
		if weather:
			var air := cut.shots as DeathInPlace
			if is_instance_valid(flurry) and (flurry.visible or not world._snow.ground.visible): return false
			if kind=="snow" and percent==77 and air.powder.fixed!=air.powder.sites.size(): return false
			if kind=="frost" and percent==77 and air.cold_air.cloud.multimesh.visible_instance_count<=0: return false
			if kind=="fog" and percent==58:
				var fog := air.mist
				if not fog.physical or not fog.stopped or (fog.student.global_position-app.player.global_position).slide(Vector3.UP).length()>.01:
					push_error("The walk must end at the original position")
					return false
		if cause=="follow" and percent==12:
			var squad := (cut.shots as DeathInPlace).drill
			var mark := world.to_local(squad.field.global_position)
			if not squad._world_floor or mark.y<world.visual_ground.height(mark.x,mark.z)-.002:
				push_error("The empty mark is below the visible court")
				return false
		if cause=="ring":
			var circle := (cut.shots as DeathInPlace).ritual
			var drift := (circle.field.global_position-ring_centre).slide(Vector3.UP)
			if not circle.physical or drift.length()>.006:
				push_error("The chalk circle moved by "+str(drift))
				return false
			if percent==94 and not circle._outside:
				push_error("The overhead shot did not clear the desks")
				return false
		if cause=="twin":
			var view := (cut.shots as DeathInPlace).twin
			if not view.physical or view._outside!=(percent>=85) or not view.door.sill.global_transform.is_equal_approx(DeathShots.CutTwin.Door.station(world)):
				push_error("Lost the physical roof, viewpoint or doorway at "+str(percent))
				return false
		if is_instance_valid(cast) and cast.visible:
			push_error("Duplicate event visuals in "+cause)
			return false
		if cut.cam!=eye or not eye.current or world!=app._campus_world():
			push_error("The campus camera was lost in "+cause)
			return false
		if not await _shot("%s-%02d"%[target,percent]): return false
	app._finish_death()
	if is_instance_valid(flurry) and not flurry.visible: return false
	if is_instance_valid(cast) and not cast.visible:
		push_error("The original event visuals were not restored")
		return false
	if not eye.current or not eye.transform.is_equal_approx(original) or not is_equal_approx(eye.fov,angle):
		push_error("The original campus projection was not restored for "+cause)
		return false
	print("ONSITE CAPTURED: "+room+" / "+cause)
	return true


## Seed only the approach. The game determines the actual failure, starts
## the scene on the current lens and releases the car at the death card.
func _drive(app: GameApp, cause: String) -> bool:
	app.school().day = 2
	var state := CarChaseRules.new_state()
	var fork: Array = CarChaseRules.FORKS[0]
	match cause:
		"drive_crash":
			state.merge({"distance":float(fork[0])-.01,"speed":20.},true)
		"drive_caught":
			state.pursuit = CarChaseRules.PURSUIT_LIMIT-2.
		"drive_return_school":
			state.merge({"distance":float(fork[0])+CarChaseRules.FORK_CLEAR-.3,
				"branch":-int(fork[1]),"speed":20.,"nextObstacle":2},true)
	app.garage().chase = state
	app._enter_drive()
	app._present_drive(state)
	if not await _shot("road-"+cause+"-before"): return false
	var driver := app._drive_view.camera
	Input.action_press("move_forward")
	app._drive_step(.05)
	Input.action_release("move_forward")
	var cut := app._death_cg
	if not app.story().dead or app.story().death_source!=cause or not is_instance_valid(cut):
		push_error("The road did not produce "+cause)
		return false
	for percent in [5,19,33,44,57,68,78,87,95]:
		cut.update(cut.dur*percent/100.)
		if cut.cam!=driver or not driver.current or app._drive_view.is_processing():
			push_error("The highway camera was lost at %d%% of %s"%[percent,cause])
			return false
		if not await _shot("road-%s-%02d"%[cause,percent]): return false
	app._finish_death()
	if not app.player.camera.current or is_instance_valid(app._drive_view):
		push_error("The road was not released after "+cause)
		return false
	print("ONSITE CAPTURED: road / "+cause)
	return true
