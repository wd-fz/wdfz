extends SceneTree
## The three single-surface resources share this fixed rig and framing.
## One more angle per actor shows the actual mount on a walking student.
var lens := Camera3D.new()
var out: String


func _initialize() -> void:
	call_deferred("_run")


func _save(key: String, eye: Vector3, at: Vector3, size: float) -> void:
	lens.look_at_from_position(eye,at)
	lens.fov = rad_to_deg(2.*atan(.5*size/eye.distance_to(at)))
	await process_frame
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var path := out.path_join(key + ".png")
	if root.get_texture().get_image().save_png(path) != OK:
		push_error(path)
		quit(1)
	print(key)


func _run() -> void:
	out = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(out)
	CampusData.selected_model_detail = 0
	CampusData.tier = 0
	root.content_scale_size = Vector2i.ZERO
	root.size = Vector2i(512,512)
	root.msaa_3d = Viewport.MSAA_2X
	var sky := Environment.new()
	sky.background_mode = Environment.BG_COLOR
	sky.background_color = Color("#3c4147")
	sky.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.ambient_light_color = Color("#dce6f0")
	sky.ambient_light_energy = .65
	root.add_child(lens)
	lens.environment = sky
	lens.projection = Camera3D.PROJECTION_PERSPECTIVE
	lens.near = .003
	lens.far = 4.
	lens.current = true
	for spec: Array in [[Vector3(-35,-25,0),.91],[Vector3(-15,145,0),.49]]:
		var light := DirectionalLight3D.new()
		root.add_child(light)
		light.rotation_degrees = spec[0]
		light.light_energy = spec[1]
	for bit: int in [1,2,4]:
		var mesh := MeshInstance3D.new()
		mesh.mesh = StudentAvatar.LIGHT[bit]
		root.add_child(mesh)
		var key: String = {1:"torch",2:"umbrella",4:"phone"}[bit]
		var target := Vector3(0.,.27,0.) if bit == 2 else Vector3.ZERO
		var span: float = {1:.268,2:1.05,4:.184}[bit]
		for i in 3:
			var toward: Vector3 = [Vector3(.31,.38,1),Vector3(1.,-.19,.24),Vector3(-.43,-.76,-1.)][i]
			await _save(key+str(i),target+toward,target,span)
		mesh.free()
	var actor := StudentAvatar.new()
	root.add_child(actor)
	for who: String in ["lin","shen","qiao","xu"]:
		actor.dress(who)
		for bit: int in [1,2,4]:
			var key: String = {1:"torch",2:"umbrella",4:"phone"}[bit]
			for frame in 18:
				actor.advance("walk",1./24.,1.,bit)
			var joint := "HandR" if bit == 1 else "HandL"
			var hand := actor.skeleton.global_transform * actor.skeleton.get_bone_global_pose(actor._bones[joint]).origin
			var aim := hand + Vector3(0,.27 if bit == 2 else 0,-.100 if bit == 1 else 0)
			var eye := aim+Vector3(-.54 if bit==1 else .81,.15,-.71)
			await _save(key+"-"+who,eye,aim,1.07 if bit==2 else .366 if bit==1 else .321)
	actor.free()
	quit()
