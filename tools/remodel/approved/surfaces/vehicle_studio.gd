extends SceneTree
## Real garage car, same light, placement, focal length and angles on every quality setting.
var camera := Camera3D.new()
var save_to: String


func _initialize() -> void:
	call_deferred("_run")


func _photo(detail: int, key: String, view: Vector3, aim: Vector3, fov: float) -> void:
	camera.fov = fov
	camera.look_at_from_position(view,aim)
	await process_frame
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var id := "car-%d-%s" % [detail,key]
	if root.get_texture().get_image().save_png(save_to.path_join(id+".png")) != OK:
		push_error(id)
		quit(1)
	print(id)


func _light(degrees: Vector3, light_color: Color, energy: float) -> void:
	var light := DirectionalLight3D.new()
	root.add_child(light)
	light.rotation_degrees = degrees
	light.light_color = light_color
	light.light_energy = energy


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	save_to = args[0]
	DirAccess.make_dir_recursive_absolute(save_to)
	root.content_scale_size = Vector2i.ZERO
	root.size = Vector2i(864,486)
	root.msaa_3d = Viewport.MSAA_2X
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#33373b")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#d2deed")
	env.ambient_light_energy = .59
	# A procedural sky provides a continuous reflection over the window and hood.
	env.sky = Sky.new()
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color("#536782")
	sky.sky_horizon_color = Color("#d8e0e6")
	sky.ground_horizon_color = Color("#666d72")
	sky.ground_bottom_color = Color("#20232a")
	sky.sun_angle_max = 0.
	env.sky.sky_material = sky
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	root.add_child(camera)
	camera.environment = env
	camera.current = true
	camera.near = .015
	camera.far = 35.
	_light(Vector3(-41,37,0),Color("#f7edd6"),1.08)
	_light(Vector3(-14,-132,0),Color("#e9f5ff"),.58)
	var slab := MeshInstance3D.new()
	slab.mesh = PlaneMesh.new()
	slab.scale = Vector3(20,1,20)
	var surface := StandardMaterial3D.new()
	surface.albedo_color = Color("#33373c")
	slab.material_override = surface
	root.add_child(slab)
	for detail in [0,1,2,3,4]:
		if args.size()>1 and str(detail) not in args.slice(1): continue
		CampusData.tier = mini(3,detail)
		CampusData.selected_model_detail = detail
		var id := "sedan_low" if CampusData.tier < 2 else "sedan"
		var item := SchoolObjectModels.make(id,SchoolObjectModels.VEHICLE)
		if item.mesh == null or item.mesh.get_surface_count() != 8:
			push_error("Vehicle assembly missing at detail %d" % detail)
			quit(1)
			return
		root.add_child(item)
		print(detail," ",CampusData.actor_key(SchoolObjectModels.VEHICLE)," ",item.get_aabb())
		for angle in [0,15,30,45,60,75,90,135,180,225,270,315]:
			var radial := Vector3.RIGHT.rotated(Vector3.UP,-deg_to_rad(angle))
			await _photo(detail,str(angle),radial*6.38+Vector3.UP*1.47,Vector3.UP*.714,25.6)
		await _photo(detail,"light",Vector3(2.64,.78,1.12),Vector3(1.88,.64,.556),26.)
		await _photo(detail,"wheel",Vector3(1.57,.41,1.99),Vector3(1.24,.33,.876),39.)
		await _photo(detail,"tail",Vector3(-2.85,.96,1.08),Vector3(-1.85,.69,.51),32.)
		item.free()
		if "cut" in args:
			# The cinematic pass replaces the paint and glass on the same mesh.
			var cut := preload("res://game/presentation/cinematics/cut_sedan.gd").parked(detail<2,Color("687b82"))
			root.add_child(cut)
			await _photo(detail,"cut",Vector3(3.9,1.61,5.5),Vector3.UP*.714,25.6)
			await _photo(detail,"cut-side",Vector3(-.2,.98,3.35),Vector3(-.11,.858,.89),24.)
			cut.free()
	quit()
