extends SceneTree
## Capture the actual shared classroom meshes and animated actors at their game-scale anchors.
var world: Node3D
var camera: Camera3D
var folder := "res://build/previews/approved/"
var layout: Dictionary


func _initialize() -> void:
	call_deferred("_run")


func _point(x: float, y: float) -> Vector3:
	var p := CampusGeometry.to_scene(layout, Vector2(layout.ox + x * layout.tw, layout.oy + y * layout.th))
	return Vector3(p.x, 0, p.y)


func _lights(o: Vector3) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("1c292f")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("c7d5dd")
	env.ambient_light_energy = .136
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.fog_enabled = true
	env.fog_light_color = Color("434e52")
	env.fog_density = .009
	env.fog_sky_affect = .4
	camera.environment = env
	for spec: Array in [[Vector3(-1.6,2.4,1.62),2.3,"bed7de",4.45,true],
			[Vector3(.93,2,-2.4),4.3,"abc6c7",4.6,true], [Vector3(-1,1.38,-.25),.44,"ffecdb",2.9,false]]:
		var light := OmniLight3D.new()
		light.position = o + spec[0]
		light.light_color = Color(spec[2])
		light.omni_range = spec[3]
		light.light_energy = spec[1]
		light.shadow_enabled = spec[4]
		light.light_size = .19
		world.add_child(light)


func _shot(tag: String, eye: Vector3, target: Vector3, fov: float) -> void:
	camera.look_at_from_position(eye, target)
	camera.fov = fov
	for _i in 2: await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	if img.save_jpg(folder + tag + ".jpg", .968) != OK:
		push_error("Could not save " + tag)
		quit(1)
	print("CAPTURED ", tag)


func _run() -> void:
	CampusData.selected_model_detail = 2
	CampusData.tier = 2
	DirAccess.make_dir_recursive_absolute(folder)
	root.content_scale_size = Vector2i.ZERO
	root.size = Vector2i(1280, 800)
	root.msaa_3d = Viewport.MSAA_2X
	world = Node3D.new()
	root.add_child(world)
	world.add_child(CampusWorld.build_visual("teach1", 2))
	layout = CampusData.layout("teach1")
	var o := _point(49.82, 10.61)
	camera = Camera3D.new()
	camera.near = .024
	camera.far = 65
	world.add_child(camera)
	camera.current = true
	_lights(o)
	if not OS.get_cmdline_user_args().has("--extras-only"):
		await _pupils(o)
	if not OS.get_cmdline_user_args().has("--seats-only"):
		await _cast(o)
		await _door()
	world.free()
	await process_frame
	quit()


func _pupils(o: Vector3) -> void:
	var row := Node3D.new()
	world.add_child(row)
	for c in [49, 50, 51]:
		for r in [10, 11]:
			var skew := .11 if ClassmatesModule.DESK_ROWS.find(r) % 2 == 0 else -.11
			var pupil := ClassmatesView.seated_pupil(2 * (c - 49) + r - 10)
			row.add_child(pupil)
			pupil.position = _point(c + .82, r + .5 + skew)
			pupil.rotation.y = PI/2
	await _shot("R05-row", o+Vector3(-1.45,1.39,.19), o+Vector3(.2,.98,.37), 41.)
	await _shot("R05-desk", o+Vector3(-.78,1.12,-.69), o+Vector3(.02,.72,.28), 60.)
	for i in 2:
		var subject := row.get_child(i) as MeshInstance3D
		var pos := subject.position
		var at := pos + Vector3(-.15,1.085*subject.scale.y,0)
		await _shot("R05-sit%d" % i, pos + Vector3(-1.02,1.23,.14 if i == 1 else -.14), at, 35.)
	row.free()


func _cast(o: Vector3) -> void:
	for id: String in ["lin","shen","qiao","xu","teacher"]:
		if OS.get_cmdline_user_args().has("--extras-only") and id != "teacher": continue
		var actor := StudentAvatar.new()
		world.add_child(actor)
		if id == "teacher": actor.dress_teacher()
		else: actor.dress(id)
		var reading := id == "teacher"
		actor.position = o if not reading else _point(48.27, 9.48)
		actor.rotation.y = PI/2
		actor.advance("read" if reading else "sit", .3)
		var p := actor.position
		if reading:
			await _shot("R06-book", p+Vector3(-1.38,1.62,.93), p+Vector3(-.09,1.36,0), 42.)
			await _shot("R06-profile", p+Vector3(-.65,1.49,-1.45), p+Vector3(-.22,1.31,0), 46.)
		else:
			await _shot(id+"-seat", p+Vector3(-1.25,1.35,.71), p+Vector3(-.06,.80,0), 53.)
			if id == "xu":
				await _shot("xu-lap", p+Vector3(-.45,.83,-1.18), p+Vector3(-.12,.65,0), 55.)
				for _i in 5: actor.advance("idle", .065)
				await _shot("xu-rise", p+Vector3(-.51,1.01,-1.31), p+Vector3(-.09,.88,0), 56.)
		actor.free()


func _door() -> void:
	var door: Vector3
	for record: Dictionary in layout.doors:
		if record.key == "teach1:46:15":
			var q: Array = record.leaf.closed
			door = Vector3((q[0]+q[2])*.5, 0, (q[1]+q[3])*.5)
			break
	assert(door != Vector3.ZERO)
	_lights(door + Vector3(.3,0,-1.5))
	for id: String in ["xu", "class_boy", "class_girl", "teacher"]:
		var actor := StudentAvatar.new()
		world.add_child(actor)
		if id == "teacher":
			actor.dress_teacher()
		elif id.begins_with("class_"):
			actor.dress_classmate(int(id == "class_girl"))
		else:
			actor.dress(id)
		actor.position = door + Vector3(0,0,-.24)
		for _i in 12:
			if id == "teacher":
				actor.advance("speak", .05)
			else:
				actor.advance("walk", .05, 1., 1)
		await _shot(id+"-door", door+Vector3(-.62,1.31,-2.77), door+Vector3(0,.94,-.22), 45.)
		actor.free()
