extends "res://tests/support/test_suite.gd"


func _box(parent: Node3D, position: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = size
	mesh.mesh = shape
	mesh.position = position
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = color
	mesh.material_override = material
	parent.add_child(mesh)
	return mesh


func _collider(parent: Node3D, position: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.position = position
	body.collision_layer = 1
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	parent.add_child(body)
	return body


func _frame(cg: DeathCG) -> Array:
	var result: Array = [cg.cam.transform,cg.cam.fov]
	for node in cg.F.find_children("*","Node3D",true,false): result.append([node.transform,node.visible])
	return result


func _same_frame(a: Array, b: Array) -> bool:
	if a.size()!=b.size() or not a[0].is_equal_approx(b[0]) or not is_equal_approx(a[1],b[1]): return false
	for i in range(2,a.size()):
		if not a[i][0].is_equal_approx(b[i][0]) or a[i][1]!=b[i][1]: return false
	return true


func _check_inserts(cg: DeathCG, id: String) -> void:
	var shot := cg.shots as DeathInPlace
	if shot == null: return
	check(CampusLighting.WORLD_LIGHT_MASK & DeathInPlace.PROP_LAYER == 0,
		"the camera fill cannot bleach a scaled near-field prop")
	match id:
		"neck":
			var rail := shot.p.rail as MeshInstance3D
			var skull := shot.p.head as Node3D
			cg.update(cg.dur*.14)
			check(skull.position.z>rail.position.z and is_zero_approx(rail.get_blend_shape_value(0)),
				"the walker starts beyond the intact ironwork")
			cg.update(cg.dur*.53)
			check(skull.position.z<rail.position.z and skull.basis.y.y<0 and rail.get_blend_shape_value(0)>.7,
				"the upside-down head passes through the spreading bars")
			var collar := skull.find_child("Face",true,false) as MeshInstance3D
			if collar!=null and collar.has_meta(&"reference_finish"):
				check(collar.mesh.get_aabb().position.y>-.13,"the coat flare cannot hang below the animated throat")
			cg.update(cg.dur*.81)
			check(skull.basis.y.y>.92 and skull.position.z<.46,"the face is upright for the hold")
			var skin := (shot.p.neck.mesh as ArrayMesh).surface_get_arrays(0)
			var vertices: PackedVector3Array = skin[Mesh.ARRAY_VERTEX]
			var across := skull.transform*Vector3(0,-.071,.027)
			check(vertices[-1].distance_to(across)<.06,"the moving neck ends inside the head at its actual scale")
			cg.update(cg.dur*.92)
			if shot.p.has("bent"):
				check(shot.p.bent.mesh==rail.mesh and shot.p.bent.get_blend_shape_value(0)>.65,
					"the same post spacing and residual bend survive into the still")
			cg.update(cg.dur*.12)
			check(is_zero_approx(rail.get_blend_shape_value(0)),"seeking backwards unbends the railing")
		"floor":
			var fall = shot.p.fall
			cg.update(cg.dur*.25)
			check(fall.body.visible and not fall.well.visible,"the painted cup enters before the interior")
			cg.update(cg.dur*.72)
			check(not fall.body.visible and not fall.base.visible and fall.well.visible,
				"the classroom is not occluded by the sealed ceramic base")
			var desks := fall.well.get_child(0) as MultiMeshInstance3D
			check(desks.multimesh.instance_count==15 and desks.layers==DeathInPlace.PROP_LAYER,
				"one batch supplies five receding rows of desks")
		"paper_sender":
			cg.update(cg.dur*.74)
			check(shot.p.letter.visible and shot.pieces.all(func(plane: Node3D) -> bool: return not plane.visible),
				"the message is uncovered once the last plane opens")
			for side: Node3D in shot.p.flaps:
				check(is_zero_approx(side.rotation.y),"the side folds open into the plane of the text")
		"swarm":
			var count := int(shot.p.count)
			check(shot.p.bodies.multimesh.instance_count==count and shot.p.wings.multimesh.instance_count==count*2,
				"the flock uses two batches regardless of its size")
			cg.update(cg.dur*.9)
			for wing: Node3D in shot.p.last_wings:
				check(wing.basis.determinant()>.99,"both wings keep a positive scale as they fold")
		"window_gaze":
			var window := shot._glass
			cg.update(cg.dur*.63)
			check(window.cast.get_viewport()==window.viewport and window.viewport.get_camera_3d()==window.lens,
				"the reflected student belongs to the bounded pane, not the physical room")
			check(window.cast.character==cg.character and window.picture.mesh is QuadMesh,
				"the damp pane reflects the selected uniform")
			var palm: Vector2 = window.film.get_shader_parameter("palm_uv")
			check(Rect2(.02,.06,.96,.88).has_point(palm) and window.film.get_shader_parameter("print_amount")>.32,
				"the pressure mark falls inside the pane on contact")
			cg.update(cg.dur*.77)
			check(palm.is_equal_approx(window.film.get_shader_parameter("palm_uv")),
				"the print stays at the point of contact after the wrist withdraws")
			cg.update(cg.dur*.03)
			check(is_zero_approx(window.film.get_shader_parameter("print_amount")),
				"seeking to the first breath clears the impression")
		"mirror":
			var body := shot.p.reflection as DeathDouble
			var head := body.skeleton.find_bone(&"Head")
			var mirror := shot._glass
			check(body.get_viewport()==mirror.viewport and mirror.viewport.own_world_3d and mirror.lens.current,
				"the mirror renders only the actor and the reflected room")
			cg.update(cg.dur*.46)
			var wrist := body.skeleton.get_bone_global_pose(body.skeleton.find_bone(&"HandR"))
			check(wrist.origin.distance_to(Vector3(-.153,1.403,-.31))<.009,
				"the reflected wrist reaches its target without a detached hand")
			check(is_zero_approx(mirror.film.get_shader_parameter("split")),"the mirror is intact before the touch")
			cg.update(cg.dur*.695)
			check(mirror.film.get_shader_parameter("split")>.99,"the fissures complete before crossing the mirror")
			cg.update(cg.dur*.82)
			check(mirror.pane.position.z<.55 and is_zero_approx(mirror.film.get_shader_parameter("split")),
				"the glass passes the eye and the room beyond is unobstructed")
			_check_mirror_crop(cg)
			body.sample("idle",.12)
			var neutral := body.skeleton.get_bone_pose_rotation(head)
			body.sample("idle",.12,0.,-.21)
			var tilt := body.skeleton.get_bone_pose_rotation(head)
			check(tilt.angle_to(neutral)>.20,"the reflection really tilts its head")
			body.sample("idle",.12,0.,-.21)
			check(tilt.is_equal_approx(body.skeleton.get_bone_pose_rotation(head)),
				"repeated archive sampling never accumulates the head turn")



## Map the top of the reflected head through the lens, flipped glass and
## player camera. A successful subviewport capture alone can miss a crop.
func _check_mirror_crop(cg: DeathCG) -> void:
	var shot := cg.shots as DeathInPlace
	var mirror := shot._glass
	cg.update(cg.dur*.817)
	var rig := mirror.cast.skeleton
	var label := mirror.cast.character
	var collar := rig.get_bone_global_pose(rig.find_bone(&"HandR")).origin
	check(collar.distance_to(Vector3(-.129,1.365,-.129))<.015,
		"the hand returns from the mirror to the collar on "+label)
	var head := rig.get_bone_global_pose(rig.find_bone(&"Head")).origin
	var crown := rig.to_global(head+Vector3.UP*.133)
	var uv := mirror.lens.unproject_position(crown)/Vector2(mirror.viewport.size)
	var size := (mirror.picture.mesh as QuadMesh).size
	var glass := mirror.picture.to_global(Vector3((.5-uv.x)*size.x,(.5-uv.y)*size.y,0))
	var frame := root.get_visible_rect()
	var point := cg.cam.unproject_position(glass)
	check(Rect2(0,0,1,1).has_point(uv) and frame.grow(-frame.size.y*.025).has_point(point),
		"the reflected head clears the top of the frame on "+label+" at "+str(frame.size))


func test_modes_and_geometry() -> void:
	var original_size := root.size
	var ui: GameUI = preload("res://game/presentation/ui/game_ui.tscn").instantiate()
	root.add_child(ui)
	ui.set_mode("play")
	var stage_root := Node3D.new()
	root.add_child(stage_root)
	var world := Node3D.new()
	stage_root.add_child(world)
	var floor := _box(world,Vector3(0,-.08,0),Vector3(10,.1,10),Color("647661"))
	_box(world,Vector3(0,1.5,-2.4),Vector3(8,3,.1),Color("7e8d9a"))
	_collider(world,Vector3(0,-.08,0),Vector3(10,.1,10))
	_collider(world,Vector3(0,1.5,-2.4),Vector3(8,3,.1))
	var witness := _box(world,Vector3(.8,.6,-1),Vector3(.4,1.2,.4),Color("b28858"))
	var player: PlayerController = preload("res://game/presentation/actors/player.tscn").instantiate()
	stage_root.add_child(player)
	player.enabled = false
	player.set_physics_process(false)
	await _frames(3)
	for seated: bool in [false,true]:
		root.size = Vector2i(1920,800) if not seated else Vector2i(844,390)
		world.position.y = 8 if seated else 0
		player.position = Vector3(0,world.position.y,0)
		player.set_pitch(-.9 if seated else .2)
		player.camera.position.y = 1.02 if seated else 1.65
		await _frames(3)
		var initial := player.camera.transform
		var optics := Vector2(player.camera.fov,player.camera.near)
		var pose := player.capture_pose()
		var original_count := world.get_child_count()
		for id: String in DeathCG.CAUSES:
			var cg := DeathCG.new()
			stage_root.add_child(cg)
			cg.character = "xu"
			var sounds: Array[String] = []
			cg.sound_output = func(sound: String,_options: Dictionary) -> void: sounds.append(sound)
			cg.begin_live(id,player,world,ui,DeathCG.duration(id,0),seated)
			var onsite := id not in ["crowd","void","abyss","drive_return_school"]
			check(DeathSceneCatalog.uses_live_world(id)==onsite and cg.live_scene and ((cg.shots is DeathInPlace)==onsite), "live entry selects the explicit site/space policy: "+id)
			if onsite:
				var key := cg.shots._key as SpotLight3D
				check(key.light_cull_mask==DeathInPlace.PROP_LAYER and not key.shadow_enabled and key.get_parent()==cg.F,
					"the temporary key illuminates only cut props and remains available to the coda: "+id)
				check(cg.F.find_children("*","CollisionObject3D",true,false).is_empty(),
					"the shot adds no gameplay collision: "+id)
			if not seated and id == "patrol":
				var visitor := cg.shots.p.get("visitor") as OtherworldFigure
				check(visitor != null and visitor.animation != null, "an off-camera patroller uses the current rig in the death effect")
			if not seated and id == "garage":
				var shadow := cg.shots.p.get("shadow") as OtherworldFigure
				check(shadow != null and shadow.face.has_node("LuminousGrin"), "the off-camera garage attacker keeps its glowing grin in the death effect")
			if not seated and id in ["twin", "mirror"]:
				var likeness := cg.shots.p.get("two" if id == "twin" else "reflection") as StudentAvatar
				check(likeness != null and likeness.character == "xu" and likeness.skeleton != null,
					"the live double or reflection uses this run's selected rig: " + id)
			_check_inserts(cg,id)
			for fraction: float in [0.0,.22,.58,.8]:
				cg.update(cg.dur*fraction)
				if onsite:
					check(world.visible and cg._sky==null, "ordinary death preserves its real world throughout the contact beat: "+id)
					check(world.get_child_count()==original_count and witness.visible and floor.visible, "ordinary death does not replace world geometry: "+id)
			cg.update(cg.dur*.58)
			var first := _frame(cg)
			cg.update(cg.dur*.3)
			cg.update(cg.dur*.58)
			check(_same_frame(first,_frame(cg)) and same_json(pose,player.capture_pose()), "onsite seeking leaves deterministic visuals and unchanged player state: "+id)
			if onsite:
				check(cg.shots.clearance>0 and cg.shots.clearance<=2.4, "nearby geometry bounds the effect's physical size: "+id)
				check(cg._cued.size()==sounds.size(), "onsite sound cues fire once when scrubbing: "+id)
				var focus: Vector3 = cg.shots.focus.global_position
				check(not player.camera.is_position_behind(focus) and root.get_visible_rect().has_point(player.camera.unproject_position(focus)), "onsite cue stays visible for sitting, pitch and upper floors: "+id)
				if seated: check(is_equal_approx(player.camera.fov,optics.x) and player.camera.transform.basis.is_equal_approx(initial.basis), "reduced camera effects preserve the captured look: "+id)
			else:
				check(not world.visible and cg._sky!=null, "only an explicit impossible-space death replaces the world: "+id)
			cg.finish()
			check(world.visible and cg.F==null and player.camera.transform.is_equal_approx(initial) and is_equal_approx(player.camera.near,optics.y), "live death restores camera and temporary nodes: "+id)
			cg.queue_free()
			await _frames(1)
	for actor: String in StudentCast.IDS:
		if actor=="xu": continue # Both motion settings already sampled above.
		var mirror := DeathCG.new()
		stage_root.add_child(mirror)
		mirror.character = actor
		mirror.begin_live("mirror",player,world,ui,DeathCG.duration("mirror",0))
		_check_mirror_crop(mirror)
		mirror.finish()
		mirror.queue_free()
		await _frames(1)
	# Tight head space must shrink just the effects, not the scene or the player.
	world.position.y = 0
	player.position = Vector3.ZERO
	player.set_pitch(0)
	player.camera.position.y = 1.65
	var wall := _collider(world,Vector3(0,1.65,-.38),Vector3(3,3,.04))
	await _frames(3)
	var close := DeathCG.new()
	stage_root.add_child(close)
	close.begin_live("patrol",player,world,ui,4.8)
	check(close.shots.clearance<.3 and world.visible, "a nearby wall constrains props without hiding the wall")
	close.finish()
	close.queue_free()
	wall.queue_free()
	stage_root.queue_free()
	ui.queue_free()
	await _frames(3)
	root.size = original_size


func test_borrowed_visuals() -> void:
	var original_size := root.size
	root.size = Vector2i(960,540)
	var app := APP.instantiate() as GameApp
	app.saves = SaveStore.new(_test_path.get_base_dir()+"/onsite/slot.json")
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	app.settings.set_value("quality",0)
	app.settings.save_file()
	root.add_child(app)
	await _frames(3)
	app.wuda_roll = func() -> float: return 1
	app.start_new_game("hard","none")
	if app._opening_cut!=null and app._opening_cut.on: app._opening_cut.end(true)
	else: app.ui._end_opening(true)
	app.set_process(false)
	app.set_physics_process(false)
	app.player.set_physics_process(false)
	await _frames(3)
	var world := app._campus_world()
	var player := app.player
	var pose := player.capture_pose()
	var transform := player.camera.transform
	var feet := player.position
	world.show_patrol(true,Vector2(feet.x-.7,feet.z),feet.y,player.global_position)
	world.show_garage_shadow(true,Vector2(feet.x+.7,feet.z),feet.y)
	for id: String in ["patrol","garage"]:
		var actor := world._patrol_figure if id=="patrol" else world._garage_shadow
		var initial := actor.transform
		var layers := {}
		for mesh: GeometryInstance3D in actor.find_children("*","GeometryInstance3D",true,false):
			layers[mesh] = mesh.layers
		var cg := DeathCG.new()
		app.add_child(cg)
		cg.begin_live(id,player,world,app.ui,4.8)
		cg.update(3)
		check(world.visible and cg.shots._attacker==actor and not cg.shots.p.has("visitor") and not cg.shots.p.has("shadow"), "live attack reuses the actual scene actor without spawning a duplicate: "+id)
		var contact := actor.transform
		var contact_camera := player.camera.transform
		cg.update(1)
		cg.update(3)
		check(actor.transform.is_equal_approx(contact) and player.camera.transform.is_equal_approx(contact_camera), "borrowed actor and camera seeking are deterministic, including blocked approaches: "+id)
		cg.finish()
		for mesh: GeometryInstance3D in layers:
			check(mesh.layers==layers[mesh], "the borrowed actor's original light layers are restored: "+id)
		check(actor.transform.is_equal_approx(initial) and actor.visible and same_json(pose,player.capture_pose()) and player.camera.transform.is_equal_approx(transform), "borrowed actor, camera and gameplay pose are restored: "+id)
		cg.begin_live(id,player,world,app.ui,4.8,true)
		cg.update(3)
		check(player.camera.transform.is_equal_approx(transform), "reduced effects keep the original camera even beside a real attacker: "+id)
		cg.finish()
		cg.queue_free()
		await _frames(2)
	world.show_patrol(false,Vector2.ZERO,0,Vector3.ZERO)
	world.show_garage_shadow(false,Vector2.ZERO,0)
	var mates := ClassmatesView.new()
	world.add_child(mates)
	var person := Node3D.new()
	person.position = player.position+Vector3(0,0,-1)
	mates.add_child(person)
	mates.figures = [{"node":person}]
	var cg := DeathCG.new()
	app.add_child(cg)
	cg.begin_live("san",player,world,app.ui,5)
	cg.update(4)
	check(not person.visible and world.visible, "SAN erasure affects actual classmates while leaving the classroom visible")
	cg.queue_free()
	await _frames(3)
	check(person.visible, "freeing a live death restores borrowed classmate visibility")
	var gaze := WindowGazeView.new()
	world.add_child(gaze)
	gaze.build(1)
	gaze.position = player.position+Vector3(0,0,-1)
	var gaze_transform := gaze.transform
	var mask := player.camera.cull_mask
	var layers := gaze.pupil.face.layers
	var overrides: Array[Material] = []
	for i in gaze.pupil.face.mesh.get_surface_count():
		overrides.append(gaze.pupil.face.get_surface_override_material(i))
	for action: String in ["natural","skip","delete"]:
		var view := DeathCG.new()
		app.add_child(view)
		view.begin_live("window_gaze",player,world,app.ui,6.2)
		view.update(3.2)
		var glass := (view.shots as DeathInPlace)._glass
		check(glass.visitor==gaze.pupil and glass.lens.cull_mask & gaze.pupil.face.layers!=0
			and player.camera.cull_mask & gaze.pupil.face.layers==0,
			"only the pane sees the original observer during the shot: "+action)
		var seen: WeakRef = weakref(glass.viewport)
		if action=="natural": view.tick(view.dur)
		elif action=="skip": view.finish()
		view.queue_free()
		await _frames(3)
		var intact := true
		for i in overrides.size():
			intact = intact and gaze.pupil.face.get_surface_override_material(i)==overrides[i]
		check(seen.get_ref()==null and intact and gaze.pupil.face.layers==layers and player.camera.cull_mask==mask
			and gaze.transform.is_equal_approx(gaze_transform),"release the pane, lights, cornea and camera layers on "+action)
	cg = DeathCG.new()
	app.add_child(cg)
	cg.begin_live("window_gaze",player,world,app.ui,5.2)
	cg.update(3)
	check(cg.shots._gaze==gaze and not cg.shots.p.has("head") and gaze.transform==gaze_transform, "the real window figure remains on its original side of the glass")
	cg.finish()
	cg.begin("patrol",player,world,app.ui,4.8)
	check(not cg.live_scene and not world.visible and not cg.shots is DeathInPlace, "reusing a live instance for a replay restores isolated presentation mode")
	check(cg.shots.p.get("man") is OtherworldFigure, "the archive uses the same patroller as the live campus")
	cg.finish()
	cg.character = "qiao"
	for id: String in ["twin", "mirror"]:
		cg.begin(id,player,world,app.ui,4.8)
		cg.update(3.5)
		var likeness := cg.shots.p.get("two" if id == "twin" else "refl") as StudentAvatar
		check(likeness != null and likeness.character == "qiao" and likeness.animation.current_animation == "walk",
			"the archive also animates the selected student's double: " + id)
		cg.finish()
	cg.queue_free()
	app.return_to_menu()
	app.queue_free()
	await _frames(3)
	root.size = original_size
	CampusData.clear_caches()
