extends "res://tests/support/test_suite.gd"

const Weather := preload("res://tests/suites/death_weather.gd")

func test_sheets() -> void:
	var identities := {}
	var budget := {"strong":0,"soft":0,"quiet":0}
	var sounds: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(AudioFx.INDEX)).sfx
	var entries: Array = CampusData.archive().deaths.duplicate()
	entries.append(ArchiveFlow.KNOCK)
	for entry: Dictionary in entries:
		var id := DeathCG.resolve(String(entry.id),String(entry.fx))
		check(DeathSceneCatalog.DIRECTION.has(id) and not identities.has(id),"unique live direction "+id)
		identities[id] = true
		check(not String(DeathSceneCatalog.PRECUE.get(entry.id, "")).strip_edges().is_empty(),"earned source has its signal "+id)
		var beats: Dictionary = DeathSceneCatalog.BEATS[id]
		budget[beats.budget] += 1
		check((beats.jolt < 0) == (beats.budget == "quiet"),"one budgeted impact "+id)
		for prior in 4:
			var expected := "short" if id != "patrol" and prior >= 3 else "full"
			check(DeathSceneCatalog.variant_for(id, prior) == expected, "live death variant %s at count %d" % [id, prior])
			check(DeathSceneCatalog.variant_for(id,prior,true)=="full","archives always run full "+id)
		for at: float in [.15,.8,1.55]:
			var here := DeathSceneCatalog.sample_time(id,at,"short")
			var phase := String(DeathSceneCatalog.beat(id,here).name)
			check(phase==("omen" if at<.6 else ("loss" if at<1.2 else "coda")),"short selects exact authored segment "+id)
	check(identities.size() == 37 and budget == {"strong": 10, "soft": 13, "quiet": 14},
		"37 causes including snowman, weather and driving share the authored impact budget")
	check(DeathSceneCatalog.SHORT_SECONDS<=2.4 and DeathSceneCatalog.PREVIEW_FAMILIES.size()==20,"short timing and legacy catalogue")
	for id: String in DeathCG.CAUSES:
		var end := 0.
		var beats: Dictionary = DeathSceneCatalog.BEATS[id]
		for name: String in DeathSceneCatalog.PHASES:
			var span: Array = beats[name]
			check(is_equal_approx(span[0],end) and span[1]>end and DeathSceneCatalog.beat(id,lerpf(span[0],span[1],.5)).name==name,"ordered complete beat "+id)
			end = span[1]
		check(is_equal_approx(end,1),"final beat ends at one "+id)
		var sound_at := -1.
		for row: Array in DeathCueSheet.script_for(id):
			check(sounds.has(row[1]) and row[0]>=sound_at,"valid ordered sound cue "+id)
			sound_at = row[0]

func test_camera_and_restoration() -> void:
	var site := Node3D.new()
	root.add_child(site)
	var world := Node3D.new()
	site.add_child(world)
	var player: PlayerController = preload("res://game/presentation/actors/player.tscn").instantiate()
	site.add_child(player)
	player.enabled = false
	player.set_physics_process(false)
	var options := GameSettings.new()
	options.set_value("shake",0)
	options.set_value("amb",1)
	options.set_value("distortion",0)
	options.set_value("reduce_flash",1)
	var before := player.camera.transform
	var fov := player.camera.fov
	var pose := player.capture_pose()
	var seen := []
	var cg := DeathCG.new()
	site.add_child(cg)
	cg.options = options
	cg.character = "qiao"
	cg.sound_output = func(id: String,_opts: Dictionary) -> void: seen.append(id)
	for cause: String in ["patrol","mirror","trash","garage","campus_fall"]:
		for stop: float in [0,.5,1]:
			seen.clear()
			var duration := DeathCG.duration(cause,1)
			cg.begin_live(cause,player,world,null,duration,true,"full")
			if cause=="garage":
				# A seek deliberately skips old sounds. Walk the initial segment.
				for frame in 33: cg.update(float(frame)*.1)
			cg.update(duration*.57)
			var camera := player.camera.transform
			var heard := seen.size()
			cg.update(duration*.3)
			cg.update(duration*.57)
			check(player.camera.transform.is_equal_approx(camera) and heard==seen.size(),"scrubbing is silent and repeatable "+cause)
			check(is_zero_approx(player.camera.rotation.z) and is_equal_approx(player.camera.fov,fov),"accessible camera "+cause)
			if cause=="garage":
				check(seen.count("step.garage")==3 and seen.count("death.shadow")==1,
					"exactly three footsteps and a single bow survive scrubbing")
			if cause=="mirror":
				var body := cg.shots.p.get("reflection") as DeathDouble
				check(body!=null and body.character=="qiao" and body.find_children("*","CollisionObject3D",true,false).is_empty(),"local collision-free selected double")
			cg.update(duration*stop)
			cg.finish()
			check(cg.F==null and before.is_equal_approx(player.camera.transform) and same_json(pose,player.capture_pose()) and world.visible,"complete cancellation "+cause)
	_check_matching_hands(player,world,cg)
	await _check_drive_camera(site,player,cg)
	var space := player.get_world_3d().direct_space_state
	var exclude: Array[RID] = [player.get_rid()]
	for feet: Vector3 in [Vector3.ZERO,Vector3(0,4,0),Vector3(7,-2,0),Vector3(-3,7,4),Vector3(4,0,9)]:
		var site_eye := Transform3D(Basis(),feet+Vector3.UP*1.65)
		var target := feet+Vector3.UP*.72
		var result := DeathAftermath.place(site_eye,target,space,exclude)
		check(not result.is_empty() and result.camera.origin.distance_to(target)>=1.6 and space.intersect_ray(PhysicsRayQueryParameters3D.create(result.camera.origin,target,1,exclude)).is_empty(),"verified coda line of sight")
	var wall := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3.ONE*10
	collision.shape = box
	wall.add_child(collision)
	site.add_child(wall)
	await physics_frame
	await physics_frame
	check(DeathAftermath.place(Transform3D.IDENTITY,Vector3.UP,space,exclude).is_empty(),"unusable physical site falls back to black")
	site.queue_free()
	await _frames(2)

func _check_drive_camera(site: Node3D, player: PlayerController, cg: DeathCG) -> void:
	var walk := player.camera.transform
	var before := player.capture_pose()
	var road := CarChaseView.new()
	road.position = CarChaseView.STAGE_ORIGIN
	site.add_child(road)
	var d := CarChaseRules.new_state()
	d.merge({"distance":189.99,"speed":20.,"lateralSpeed":2.1},true)
	road.update(d)
	road._process(.1)
	var eye := road.camera
	var dash := eye.get_node("Dash") as Node3D
	eye.make_current()
	var start := eye.transform
	var lens := Vector2(eye.near,eye.fov)
	var env := eye.environment
	var saved := dash.global_transform
	var model := dash.get_node("CabinShell/DashboardShell") as MeshInstance3D
	var leather := model.material_override
	var asphalt := road._highway.transform
	var dials := Vector2(road._speed_needle.rotation.z,road._tach_needle.rotation.z)
	var effects := cg.options
	cg.options = null
	for id: String in ["car_chase","drive_crash","drive_caught","drive_return_school"]:
		for variant: String in ["full","short"]:
			var running := variant=="full"
			road.set_process(running)
			road._focus.visible = running
			cg.begin_live(id,player,road,null,DeathCG.duration(id,0),false,variant,eye)
			check(cg.cam==eye and eye.current and not road.is_processing() and not road._focus.visible,
				"only the driver lens controls the cut "+id)
			check(cg.F.global_position.distance_to(eye.global_position)<1.4
				and cg.shots.root.global_position.distance_to(eye.global_position)<.2,
				"the frame stays on the road four hundred metres above the body "+id)
			if id in ["car_chase","drive_crash"] and running:
				_check_laminate(cg,road)
			if id=="drive_return_school" and running:
				_check_return(cg,road)
			cg.update(cg.dur*.57)
			var contact := eye.transform
			if cg.shots is DeathInPlace:
				check(dash.visible and dash.global_transform.origin.distance_to(saved.origin)<.001
					and dash.global_basis.is_equal_approx(saved.basis),"the dashboard stays on the vehicle "+id)
				check((cg.shots._key.light_cull_mask & eye.cull_mask)!=0,
					"the driver lens sees the lit insert "+id)
			cg.update(cg.dur*.93)
			if id=="drive_caught" and running:
				check(not dash.visible and eye.global_position.distance_to(cg.F.global_position)<4.5,
					"an external view leaves the dash behind without dropping to the campus")
			cg.update(cg.dur*.57)
			check(eye.transform.is_equal_approx(contact) and same_json(road._state,d),
				"seeking across the exterior pose leaves the road snapshot intact "+id)
			cg.finish()
			check(eye.current and eye.transform.is_equal_approx(start) and eye.environment==env
				and Vector2(eye.near,eye.fov).is_equal_approx(lens) and road.visible
				and road.is_processing()==running and road._focus.visible==running and road._highway.visible
				and dash.visible and dash.transform.is_equal_approx(Transform3D.IDENTITY),
				"skip and short playback restore the actual road "+id)
			check(model.material_override==leather and road._highway.transform.is_equal_approx(asphalt)
				and Vector2(road._speed_needle.rotation.z,road._tach_needle.rotation.z).is_equal_approx(dials)
				and road._wheel.visible and is_zero_approx(road._wheel.transparency),
				"the dash material, wheel, needles and highway are returned unchanged "+id)
			check(walk.is_equal_approx(player.camera.transform) and same_json(before,player.capture_pose()),
				"the detached walking camera and player are never moved "+id)
	# With the lens fixed the wiper and amber telltales must carry the
	# impact. Reduced flashes hold one dim rise right through the fade.
	cg.options = GameSettings.new(_test_path.get_base_dir()+"/drive-quiet.json")
	cg.options.set_value("shake",0)
	cg.options.set_value("camera_motion",0)
	cg.options.set_value("distortion",0)
	cg.options.set_value("reduce_flash",1)
	cg.begin_live("drive_crash",player,road,null,DeathCG.duration("drive_crash",0),false,"full",eye)
	var previous := 0.
	var steady := true
	var pulse := true
	for frame in 61:
		cg.update(cg.dur*frame/60.)
		var energy := cg.shots.windshield.beacon.light_energy
		steady = steady and eye.transform.is_equal_approx(start) and is_equal_approx(eye.fov,lens.y)
		pulse = pulse and energy>=previous and energy<.14
		previous = energy
	check(steady,"a fixed dashboard does not lunge, pitch or zoom even during the strike")
	check(pulse and previous>.12,"reduced flashes use one subdued rise without a second pulse")
	cg.finish()
	cg.options = effects
	player.camera.make_current()
	road.queue_free()
	await _frames(1)


func _check_return(cg: DeathCG, road: CarChaseView) -> void:
	var run := cg.shots.wrong_turn
	cg.update(.45*cg.dur)
	var start := run.gate.global_transform
	check(run.gate.visible and not run.reflected.visible and run.distance>2.
		and run.front_bar.rotation.z>1.4 and absf(run.leaves[0].rotation.y)>1.4,
		"the barrier is lifted and both leaves open before entering the school")
	cg.update(.9*cg.dur)
	check(not run.gate.visible and run.reflected.visible and run.reflected.position.z>3.
		and is_zero_approx(run.back_bar.rotation.z) and is_zero_approx(run.leaves[2].rotation.y)
		and run.mirror.rear.current and road.visible and not road._highway.visible
		and run.school.is_visible_in_tree() and run.school.position==run.gate.position,
		"only the mirror sees the closed gate behind the vehicle")
	cg.update(.45*cg.dur)
	check(run.gate.global_transform.is_equal_approx(start) and not run.reflected.visible,
		"seeking across the gate returns to the same spot on the highway")


func _check_laminate(cg: DeathCG, road: CarChaseView) -> void:
	var shot := cg.shots.windshield
	var glass := shot.pane
	check(DeathSceneCatalog.BEATS[cg.fx].veil==0,"the windscreen fades without a grid over the hands")
	var panel := shot.cab.glass
	var data := panel.mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
	var coords: PackedVector2Array = data[Mesh.ARRAY_TEX_UV]
	check(glass.drops.mesh==panel.mesh and panel.get_parent()==road.camera.get_node("Dash/CabinShell"),
		"the live windscreen supplies the exact laminated surface")
	for i in coords.size():
		check(glass.at(coords[i]).distance_to(vertices[i])<.00001,
			"the contact grid follows every node of the curved A-pillars and cowl")
	cg.update(.1*cg.dur)
	var start := road._highway.position
	var rest := glass.blade.back() as MeshInstance3D
	var at_rest := rest.transform
	cg.update(cg.dur*(shot.contact-.01))
	check(not glass.paths.visible and start.distance_to(road._highway.position)>2.5,
		"the road advances before the intact glass cracks")
	cg.update(cg.dur*(shot.contact+.17))
	var swept := rest.transform
	check(glass.paths.visible and glass.split.get_shader_parameter("spread")>.99
		and at_rest.origin.distance_to(swept.origin)>.45,
		"the wiper follows the crack, sweeping outward from under the cowl")
	var column := road._highway.position
	cg.update(cg.dur*.828)
	check(road._highway.position.is_equal_approx(column) and rest.transform.is_equal_approx(at_rest)
		and glass.film.get_shader_parameter("rewet")>0.,
		"the blade parks and rain returns after the car has stopped")
	if shot.chase:
		check(shot.palm.visible and shot.cab.clock.visible and not road._wheel.visible and shot.cab.hands.visible,
			"the wheel leaves the character's hands while the clock and outside palm remain")
	else:
		var warm := shot.beacon.light_energy
		cg.update(cg.dur*.74)
		check(warm>.13 and shot.beacon.light_energy<.01 and road._wheel.visible and shot.palm==null,
			"the guardrail has two distinct amber beats and no hand beyond the pane")
	cg.update(cg.dur*(shot.contact+.17))
	check(swept.is_equal_approx(rest.transform),"the wiper returns to exactly the sampled point on rewind")
	cg.update(0.)
	check(not glass.paths.visible and is_zero_approx(glass.split.get_shader_parameter("spread"))
		and is_zero_approx(glass.film.get_shader_parameter("rewet")) and road._wheel.visible
		and rest.transform.is_equal_approx(at_rest),"rewinding clears the split, droplets and wheel fade")


func test_archive_omen() -> void:
	var app: GameApp = APP.instantiate()
	app.saves = SaveStore.new(_test_path.get_base_dir()+"/death-omen/slot.json")
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	root.add_child(app)
	await _frames(2)
	# Opening the menu normally restarts its ambient mix. Keep the live clock
	# stationary to measure the replay's own effects on the gameplay RNG.
	app.set_physics_process(false)
	var flow := app.archive_flow
	var snapshots := preload("res://tests/suites/archive.gd").new(_runner)
	var entries: Array = CampusData.archive().deaths.duplicate()
	entries.append(ArchiveFlow.KNOCK)
	for entry: Dictionary in entries:
		check(not flow.play(entry.id,true),"an unopened record cannot expose its omen: "+String(entry.id))
	flow.rules.grant(["patrol",ArchiveFlow.KNOCK.id])
	check(not flow.play("patrol",true) and not flow.play(ArchiveFlow.KNOCK.id,true),"a direct grant has no witnessed omen")
	for entry: Dictionary in CampusData.archive().deaths:
		flow.rules.record(entry.id,entry.fx,false,false,null,1780000000000)
	app._write_side("rules_records.json",{"rules.h.reply":{"at":1780000000000,"ver":"1.0.0"}})
	flow.store.write(flow.rules)
	var bytes := snapshots.files(app.saves.path.get_base_dir())
	var original_pose := app.player.capture_pose().duplicate(true)
	var original_audio := app.audio._rng.state
	for entry: Dictionary in entries:
		var id := String(entry.id)
		app.ui.archive_omen_requested.emit(id)
		var stage := flow.stage
		check(is_instance_valid(stage) and flow.active(),"the actual archive button opens "+id)
		if not is_instance_valid(stage): continue
		# Only the test advances the omen clock, including on its first frame.
		stage.set_process(false)
		await snapshots.ready_for_replay(flow)
		if not is_instance_valid(stage) or not stage.on: continue
		var first_circle := Transform3D.IDENTITY
		var first_actor := Transform3D.IDENTITY
		if id=="an:twin": first_actor = (stage.death.shots as DeathInPlace).twin.cast.global_transform
		if id=="an:rite":
			first_circle = (stage.death.shots as DeathInPlace).ritual.field.global_transform
		await _frames(2)
		stage.death.update(0)
		var cause := DeathCG.resolve(id,entry.fx)
		var onsite := DeathSceneCatalog.uses_live_world(cause)
		if cause=="car_chase" or cause in CarChaseRules.DEATHS:
			check(stage._road!=null and stage.death.cam==stage._road.camera and stage.death.cam.current
				and not stage._road.is_processing() and stage.death.cam.global_position.y>390.,
				"the archived drive uses a stationary highway with its driver lens "+cause)
		var world := stage.router.world_instance() as CampusWorld
		var pond: ShaderMaterial
		if id=="an:rain": pond = _check_pool(stage)
		if id=="an:twin": _check_roof(stage,first_actor)
		if id=="an:rite":
			var ring := (stage.death.shots as DeathInPlace).ritual
			check(first_circle.is_equal_approx(ring.field.global_transform),
				"the first visible drawing does not jump when the laboratory gains physics")
			_check_circle(stage)
		if id=="an:exercise":
			var shot := stage.death.shots as DeathInPlace
			var squad := shot.drill
			var first := squad.field.global_transform
			var eye := stage.death.cam.global_position
			stage.death.update(4.71)
			check(squad.push.length()<=1.076 and (stage.death.cam.global_position-eye).is_equal_approx(squad.push)
				and squad.wrists.global_position.distance_to(stage.death.cam.global_position)<.001
				and squad.field.global_transform.is_equal_approx(first),
				"the limited camera push keeps the wrists at the eye and the marks fixed to the ground")
			stage.death.update(5.89)
			check(squad._world_floor and not shot._placement.is_empty() and squad.seventh.body.is_visible_in_tree()
				and squad.field.global_transform.is_equal_approx(first),
				"the outdoor coda adds the seventh student on the same track mark")
			stage.death.update(0.)
			check(not squad.seventh.body.visible and squad.field.is_visible_in_tree()
				and stage.death.F.find_children("DrillSquad","Node3D",true,false).size()==1,
				"the cut reuses one squad in both directions")
		if id=="trash":
			var sight := stage.death.shots as DeathInPlace
			stage.death.update(4.99)
			check(is_instance_valid(sight._coda) and sight._coda.visible
				and sight._coda.has_node("SeamAndNumber") and not sight._coda.has_node("ServiceCart")
				and world.to_local(sight._coda.global_position).distance_to(Vector3(-.5,0,-.5))<.001,
				"the service room returns to its own numbered bin with no duplicate")
			stage.death.update(0.)
		if id=="car_entry": _check_parked_car(stage,world)
		if id in Weather.CAUSES: Weather.new(_runner).check_archive(stage,world)
		if id in ["window_gaze","paper_sender"]:
			var shot := stage.death.shots as DeathInPlace
			check(shot.clearance>1.45,"archive looks at an unobstructed exterior window: "+id)
			if id=="window_gaze":
				check(shot._gaze is WindowGazeView and not shot.p.has("head"),
					"the archive uses one real window figure, with the same glass and costume as gameplay")
		var seconds := ArchiveStage.seconds_for(entry)*float(DeathSceneCatalog.BEATS[cause].omen[1])
		check(world.scene_id==entry.stage and world.has_node("Model")==onsite and world.has_node("Collision")==onsite,"source uses its own map geometry during the omen: "+id)
		if onsite and not String(DeathSceneCatalog.BEATS[cause].aftermath).is_empty():
			check(_clear_archive_coda(stage),"the settled room has a clear physical coda or a black fallback: "+id)
		check(stage.player!=app.player and app.session==null and is_equal_approx(stage.duration,seconds) and stage.death.variant=="full","only the first beat is scheduled in the separate archive world: "+id)
		stage._process(seconds-.01)
		check(flow.active(),"the full omen remains visible before the beat boundary: "+id)
		stage._process(.011)
		check(not flow.active() and app.ui.ach_panel.visible and app.player.camera.current,"the first beat returns directly to the archive: "+id)
		await _frames(1)
		if pond!=null:
			check(pond.get_shader_parameter("overhead")==null,"the pool releases the site texture on archive exit")
		check(same_json(app.player.capture_pose(),original_pose),"replay preserves the live pose: "+id)
		check(app.audio._rng.state==original_audio,"replay preserves the gameplay audio RNG: "+id)
		check(snapshots.files(app.saves.path.get_base_dir())==bytes,"replay preserves every profile file: "+id)
	app.queue_free()
	await _frames(2)

func _check_circle(stage: ArchiveStage) -> void:
	var shot := stage.death.shots as DeathInPlace
	var ring := shot.ritual
	var eye := stage.death.cam
	var start := eye.global_transform
	var drawing := ring.field.global_transform
	check(ring.physical and not shot._placement.is_empty() and _clear_archive_coda(stage),
		"the laboratory aisle has a clear floor and an unobstructed overhead view")
	stage.death.update(5.)
	var middle := (eye.global_position-drawing.origin).slide(Vector3.UP)
	var pupil := ring.sixth
	var shoe := pupil.rig.get_bone_global_pose(pupil.left[2])
	var at := pupil.rig.to_global(shoe.origin)
	var local := ring.field.to_local(at)
	var toe: Vector2 = ring.mark.get_shader_parameter("toe")
	var scale: float = ring.mark.get_shader_parameter("stature")
	check(ring._show_feet and not ring._outside and pupil.body.is_visible_in_tree() and middle.length()<.006
		and absf(absf(local.x)-toe.x*scale)<.003 and absf(local.z-toe.y)<.061,
		"the camera reaches the centre and the selected shoe is inside its own chalk contour")
	stage.death.update(5.717)
	check(ring._outside and pupil.body.is_visible_in_tree() and ring.field.global_transform.is_equal_approx(drawing)
		and pupil.rig.to_global(pupil.rig.get_bone_global_pose(pupil.left[2]).origin).distance_to(at)<.001,
		"the same six students occupy the same drawing on the overhead cut")
	var visible := true
	for reader in ring.pupils:
		var head := reader.rig.to_global(reader.rig.get_bone_global_pose(reader.joints.Head).origin)
		visible = visible and reader.body.is_visible_in_tree() and eye.is_position_in_frustum(head)
	for candle in ring.candles:
		visible = visible and eye.is_position_in_frustum(candle.flame.global_position)
	check(visible,"five bowed heads and all four flames remain in frame above the participant")
	var motion := stage.death.shk
	var lens := stage.death.distortion
	stage.death.shk = 0.
	stage.death.distortion = 0
	stage.death.update(5.717)
	var whole := eye.global_basis.y.dot(drawing.basis.z)>.965
	for i in 16:
		var point := Vector3(sin(i*TAU/16.),.012,cos(i*TAU/16.))*2.1
		whole = whole and eye.is_position_in_frustum(drawing*point)
	check(whole and is_equal_approx(eye.fov,stage.death._camera_fov),
		"the fixed lens keeps the whole circle upright without changing its field of view")
	stage.death.shk = motion
	stage.death.distortion = lens
	stage.death.update(0.)
	check(not ring._outside and not pupil.body.visible and eye.global_position.is_equal_approx(start.origin)
		and stage.death.F.find_children("ChalkCircle","Node3D",true,false).size()==1,
		"returning to the first beat leaves one incomplete chalk circle")


func _check_pool(stage: ArchiveStage) -> ShaderMaterial:
	var shot := stage.death.shots as DeathInPlace
	var water := shot.flood
	var eye := stage.death.cam
	var layers := eye.cull_mask
	stage.death.update(5.28)
	var view := water.view
	check(is_instance_valid(view) and is_instance_valid(shot._coda) and shot._coda.visible,
		"the outdoor camera looks across the garden pool at the last drop")
	if not is_instance_valid(view): return null
	var camera := view.get_camera_3d()
	check(camera!=null and camera.get_world_3d()==eye.get_world_3d()
		and (camera.cull_mask & water.pool.layers)==0 and camera.global_basis.z.y<0.
		and eye.cull_mask==layers and eye.current,"reflection uses the same sky without the pool or the hand layer")
	stage.death.update(1.3)
	stage.death.update(5.37)
	check(water.view==view and water.puddle.get_shader_parameter("overhead")==view.get_texture(),
		"seeking across impact reuses the one-shot image instead of stacking cameras")
	stage.death.update(0.)
	return water.puddle


func _check_parked_car(stage: ArchiveStage, world: CampusWorld) -> void:
	var shot := stage.death.shots as DeathInPlace
	var bay := DeathShots.CutSedan.nearby(world,shot._eye)
	check(not bay.is_empty() and shot._sedan!=null,"the garage still finds an occupied bay")
	if bay.is_empty() or shot._sedan==null: return
	var batch: MultiMeshInstance3D = bay.batch
	var stock := batch.multimesh
	var sedan := shot._sedan
	stage.death.update(stage.death.dur*.93)
	var rest := sedan._vacant
	check(sedan.car.global_transform.is_equal_approx(bay.frame) and not batch.visible
		and rest.is_visible_in_tree() and rest.multimesh.instance_count==stock.instance_count-1,
		"one parked car changes finish in its existing bay")
	var aligned := true
	for i in rest.multimesh.instance_count:
		var original := i if i<bay.slot else i+1
		var expected := batch.global_transform*CampusPreview.instance_transform(batch,original)
		aligned = aligned and expected.is_equal_approx(rest.global_transform*CampusPreview.instance_transform(rest,i))
	check(aligned,"each neighbouring car keeps its complete transform")
	stage.death.update(0.)
	check(batch.is_visible_in_tree() and batch.multimesh==stock and not rest.is_visible_in_tree(),
		"rewind returns the untouched parked vehicle batch")


func _clear_archive_coda(stage: ArchiveStage) -> bool:
	var shot := stage.death.shots as DeathInPlace
	if shot._placement.is_empty(): return not is_instance_valid(shot._coda) or not shot._coda.visible
	var eye: Vector3 = shot._placement.camera.origin
	var target: Vector3 = shot._placement.focus
	var exclude: Array[RID] = [stage.player.get_rid()]
	var ray := PhysicsRayQueryParameters3D.create(eye,target,1,exclude)
	ray.hit_from_inside = true
	var lens := SphereShape3D.new()
	lens.radius = .15
	var occupancy := PhysicsShapeQueryParameters3D.new()
	occupancy.shape = lens
	occupancy.transform = Transform3D(Basis.IDENTITY,eye)
	occupancy.collision_mask = 1
	occupancy.exclude = exclude
	var space := stage.player.get_world_3d().direct_space_state
	return eye.distance_to(target)>=1.6 and space.intersect_shape(occupancy,1).is_empty() and space.intersect_ray(ray).is_empty()


func _check_blink(actor: DeathDouble) -> void:
	var id := actor.character
	check(not actor._eyelids.is_empty(),"the selected close-up can blink "+id)
	if actor._eyelids.is_empty(): return
	var part := actor._eyelids.keys()[0] as MeshInstance3D
	var slot := int(actor._eyelids[part][0])
	var model := part.mesh as ArrayMesh
	var source := CampusData.actor_scene("cast/"+id).instantiate()
	var other := source.get_node(actor._model.get_path_to(part)) as MeshInstance3D
	var original := other.mesh as ArrayMesh
	if original.get_blend_shape_count()==0:
		check(model!=original and model.get_surface_count()==original.get_surface_count(),
			"only the close-up gets a new eyelid pose "+id)
		var fitted: Array = model.get("_surfaces")
		var raw: Array = original.get("_surfaces")
		var modified := 0
		var preserved := true
		for i in model.get_surface_count():
			var rest := model.surface_get_arrays(i)
			var old := original.surface_get_arrays(i)
			var mat := model.surface_get_material(i)
			var points: PackedVector3Array = rest[Mesh.ARRAY_VERTEX]
			var closed: PackedVector3Array = model.surface_get_blend_shape_arrays(i)[slot][Mesh.ARRAY_VERTEX]
			preserved = (preserved and mat==original.surface_get_material(i) and points==old[Mesh.ARRAY_VERTEX]
				and rest[Mesh.ARRAY_BONES]==old[Mesh.ARRAY_BONES] and rest[Mesh.ARRAY_WEIGHTS]==old[Mesh.ARRAY_WEIGHTS]
				and rest[Mesh.ARRAY_TEX_UV]==old[Mesh.ARRAY_TEX_UV] and fitted[i].get("lods",[])==raw[i].get("lods",[]))
			if closed!=points:
				modified += 1
				preserved = preserved and mat.resource_name.to_lower() in ["skin","high-poly","r04_locks"]
		check(modified==(3 if id=="xu" else 2) and preserved,"blink keeps the open mesh, weights, clothing, glasses and every LOD "+id)
	source.free()
	var second := DeathDouble.make(id)
	actor.get_parent().add_child(second)
	var peer := second.get_node(actor.get_path_to(part)) as MeshInstance3D
	check(peer.mesh==model,"concurrent doubles reuse a single fitted mesh "+id)
	var independent := true
	for at: Vector2 in [Vector2(2.9,0),Vector2(3.16,.5),Vector2(3.25,1),Vector2(3.44,0),Vector2(3.16,.5)]:
		actor.sample("idle",at.x)
		independent = (independent and absf(part.get_blend_shape_value(slot)-at.y)<.0001
			and is_zero_approx(peer.get_blend_shape_value(slot)))
	check(independent,"reverse playback samples each blink independently on a shared mesh "+id)
	second.free()


func _check_matching_hands(player: PlayerController, world: Node3D, cg: DeathCG) -> void:
	var eye := player.camera.global_transform
	var previous := cg.character
	for id: String in StudentCast.IDS:
		cg.character = id
		cg.begin_live("twin",player,world,null,DeathCG.duration("twin",0),true)
		var scene := (cg.shots as DeathInPlace).twin
		_check_blink(scene.cast)
		cg.update(3.533)
		var hands := scene.hands
		check(scene.cast.character==id and hands.palms.size()==2 and scene.glow.light_energy>0.,
			"both hands share the selected costume and the warm light "+id)
		var forward := player.camera.global_transform
		var joints: Array[Transform3D] = []
		for i in 2:
			var palm := hands.palms[i]
			var model := palm.model
			var edge := hands.joining.basis.z*hands.depth*(1. if i==1 else -1.)
			check(model.model_id==id and model.visible and model.position.distance_to(hands.joining.origin+edge)<.0004
				and palm.joints.size()==15 and palm.cloth>=0,"all five chains and the cuff meet at the measured wrist "+id+model.side)
			joints.append(model.transform)
			check(_all_pads(model,hands.joining),"five fingertips touch the plane without crossing it "+id+model.side)
		cg.update(3.98)
		check(scene.blink()>.99 and not scene.reverse,"the eyelids cover the outgoing shot "+id)
		cg.update(4.013)
		var across := player.camera.global_transform
		check(scene.reverse and scene.blink()>.99 and forward.basis.z.dot(across.basis.z)<-.97
			and (across.origin-forward.origin).dot(-forward.basis.z)>.05 and is_zero_approx(player.camera.rotation.z),
			"the locked lens changes ends under the blink without rolling "+id)
		for i in 2:
			var hand := hands.palms[i].model
			var detached := hands.palms[i].sleeve.get_surface_override_material(hands.palms[i].cloth)==null
			check(detached==(i==1) and hand.basis.is_equal_approx(joints[i].basis),
				"the other cuff inherits the body sleeve without reversing the fingers "+id+hand.side)
		cg.update(4.835)
		check(not hands.palms[0].model.visible and not hands.palms[1].model.visible,
			"the walking animation takes over after release "+id)
		cg.update(3.533)
		check(hands.palms[0].model.transform.is_equal_approx(joints[0])
			and hands.palms[1].model.transform.is_equal_approx(joints[1])
			and player.camera.global_transform.is_equal_approx(forward),"reversing the cut restores both hands "+id)
		cg.finish()
		check(player.camera.global_transform.is_equal_approx(eye),"leaving the matched shot restores the eye "+id)
	cg.character = previous


# Sample the weighted skin, including the taper near each nail.
# Wrist origins and joint centres do not tell us where the pads end.
func _all_pads(hand: DeathShots.CutTwin.Palms.Rig, plane: Transform3D) -> bool:
	var rig: Skeleton3D = hand.skeleton
	var surface: MeshInstance3D = hand._skin_mesh
	if surface==null or surface.skin==null or hand._skin_surface<0: return false
	var bind := surface.skin
	var part := surface.mesh.surface_get_arrays(hand._skin_surface)
	var positions: PackedVector3Array = part[Mesh.ARRAY_VERTEX]
	var weights: PackedFloat32Array = part[Mesh.ARRAY_WEIGHTS]
	var bones: PackedInt32Array = part[Mesh.ARRAY_BONES]
	var maps: Array[Transform3D] = []
	var digit := PackedInt32Array()
	var root_pose := plane.affine_inverse()*hand.transform*hand.global_transform.affine_inverse()*rig.global_transform
	var best := PackedFloat32Array([1.,1.,1.,1.,1.])
	var side := 1. if hand.side=="L" else -1.
	for slot in bind.get_bind_count():
		var name := String(bind.get_bind_name(slot))
		var index := rig.find_bone(name)
		if index<0: return false
		maps.append(root_pose*rig.get_bone_global_pose(index)*bind.get_bind_pose(slot))
		digit.append(int(name[1])-1 if name.begins_with("F") and name.ends_with("_3") else -1)
	if weights.size()!=positions.size()*4: return false
	for i in positions.size():
		if positions[i].y<.018: continue
		var depth := 0.
		var finger := -1
		for k in range(4*i,4*i+4):
			var bone := bones[k]
			depth += (maps[bone]*positions[i]).z*weights[k]*side
			if weights[k]>.5: finger = digit[bone]
		if depth<-.00025: return false
		if finger>=0: best[finger] = minf(best[finger],depth)
	for v in best:
		if v>.00041: return false
	return true


func _check_roof(stage: ArchiveStage, first: Transform3D) -> void:
	var shot := stage.death.shots as DeathInPlace
	var scene := shot.twin
	var door := scene.door
	var eye := stage.death.cam
	check(scene.physical and first.is_equal_approx(scene.cast.global_transform)
		and not shot._placement.is_empty() and _clear_archive_coda(stage),
		"the rooftop actor holds its opening mark as the floor enters physics")
	var hinge := door.swing.global_position
	var original := eye.global_transform
	var floor := scene.field.global_transform
	var rig := scene.actor.rig
	var right := scene.actor.right[2]
	stage.death.update(.093)
	var shoe := rig.to_global(rig.get_bone_global_pose(right).origin)
	stage.death.update(.304)
	check(shoe.distance_to(rig.to_global(rig.get_bone_global_pose(right).origin))<.003,
		"the right shoe holds its place while the left foot advances")
	stage.death.update(2.61)
	var near := (scene.cast.global_position-eye.global_position).slide(Vector3.UP)
	check(absf(near.length()-.6)<.002 and absf((eye.global_position-original.origin).length()-.343)<.002,
		"one step of the eye leaves the other pair of shoes sixty centimetres away")
	stage.death.update(3.678)
	check(door.latch.rotation.z<0. and is_zero_approx(door.opening),"the handle moves before the leaf")
	stage.death.update(4.677)
	var reverse := eye.global_transform
	check(door.opening>1.41 and scene.reverse and scene.field.visible and scene.cast.animation.current_animation=="walk"
		and eye.is_position_in_frustum(door.latch.global_position),"one moving student passes the open stair door")
	var distance := 0.
	var taps := 0
	for cue: Array in DeathCueSheet.script_for("twin"):
		var time := float(cue[0])*stage.death.dur
		if cue[1]!="step.roof" or time<4.: continue
		stage.death.update(time)
		var leg := scene.actor.left if taps%2==0 else scene.actor.right
		var sole := rig.to_global(rig.get_bone_global_pose(leg[2]).origin)
		var at := shot.sound_position(cue[1])
		check(at.distance_to(sole)<.001 and at.distance_to(eye.global_position)>distance,
			"the sound recedes from the planted shoe as the student leaves")
		distance = at.distance_to(eye.global_position)
		taps += 1
	check(taps==3,"three outgoing steps before the door closes")
	stage.death.update(5.023)
	var approach := door.sill.to_local(scene.cast.global_position)
	check(absf(approach.x-DeathShots.CutTwin.Door.LANE)<.15 and approach.z>-.124,
		"the turning student takes the free side of the doorway")
	stage.death.update(5.235)
	var outside := eye.global_transform
	check(scene._outside and not scene.field.visible and door.sill.is_visible_in_tree()
		and door.opening>1.41 and scene.field.global_transform.is_equal_approx(floor),
		"only the existing landing and its moving leaf remain")
	stage.death.update(5.87)
	check(door.opening<.002 and door.swing.global_position.is_equal_approx(hinge)
		and eye.global_transform.is_equal_approx(outside),"the hinge stays still and the door meets its stop on the sound")
	stage.death.update(4.677)
	check(eye.global_transform.is_equal_approx(reverse) and scene.field.visible and not scene._outside,
		"rewind from the landing restores the reverse viewpoint")
	stage.death.update(0.)
	check(original.is_equal_approx(eye.global_transform) and first.is_equal_approx(scene.cast.global_transform)
		and is_zero_approx(door.opening),"return to the original student, eye and closed door")
