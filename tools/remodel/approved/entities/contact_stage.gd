extends SceneTree
## Inspect the shipped X05 desk and X06 brace in their local geometry.
## Pass an absolute output directory as the first user argument.

var camera := Camera3D.new()
var output: String


func _initialize() -> void:
	call_deferred("_run")


func _shot(id: String, target: Vector3, direction: Vector3, size: float) -> void:
	camera.size = size
	camera.look_at_from_position(target + direction.normalized() * 2.0, target)
	await process_frame
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(output.path_join(id + ".png"))


func _run() -> void:
	output = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(output)
	CampusData.selected_model_detail = 2
	CampusData.tier = 2
	root.content_scale_size = Vector2i.ZERO
	root.size = Vector2i(760, 840)
	root.add_child(camera)
	camera.current = true
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.far = 3.0
	camera.environment = Environment.new()
	camera.environment.background_mode = Environment.BG_COLOR
	camera.environment.background_color = Color("282b30")
	camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	camera.environment.ambient_light_color = Color.WHITE
	camera.environment.ambient_light_energy = .68
	for e: Array in [[Vector3(-32,142,0),.65], [Vector3(-20,-110,0),.21], [Vector3(-30,25,0),.45]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = e[0]
		light.light_energy = e[1]
		root.add_child(light)
	var classroom := Node3D.new()
	root.add_child(classroom)
	var source := preload("res://assets/campus/architecture/furnishings.glb").instantiate()
	for part: String in ["Desk", "BlueChair"]:
		var item := MeshInstance3D.new()
		item.mesh = source.find_child(part,true,false).mesh
		item.position.z = -.56 if part == "Desk" else -.02
		for i in item.mesh.get_surface_count():
			var slot := item.mesh.surface_get_material(i).resource_name.trim_prefix("WDFZ_SLOT_")
			var finish := ReferenceFinishes.material(slot, CampusData.tier)
			if finish: item.set_surface_override_material(i, finish)
		classroom.add_child(item)
	source.free()
	classroom.add_child(OtherworldFigure.make("sit"))
	await _shot("desk", Vector3(0,.70,-.24), Vector3.RIGHT, 1.61)
	await _shot("sit", Vector3(0,.81,-.27), Vector3(.51,.32,-1), 1.38)
	classroom.free()
	var outside := CampusData.instantiate_model("out")
	root.add_child(outside)
	var props := AnomalyProps.new()
	root.add_child(props)
	var eye := Vector3(206.,0.,20.)
	props.build("necker", {}, null, eye, Vector2.RIGHT, 2)
	props.advance(0., {}, null, eye, 0., Vector2.ZERO, .0)
	var base: Vector3 = props.items[0].position
	await _shot("wall", base + Vector3(.275,1.075,0), Vector3(.205,.075,-1), 1.99)
	await _shot("hands", base + Vector3(.045,1.636,0), Vector3(-1,.28,.49), .75)
	props.free()
	outside.free()
	await _glass()
	await _garage_and_gear()
	quit()


func _glass() -> void:
	var pane := WindowGazeView.new()
	root.add_child(pane)
	pane.build(1.0)
	pane.track(Vector3(.12, 1.56, 1.5))
	await _shot("window", Vector3(0, 1.25, 0), Vector3.BACK, 1.30)
	pane.free()

	var mirror := MirrorView.new()
	root.add_child(mirror)
	mirror.build({"cx": 0, "cy": 0}, [{"w": Vector2.ZERO, "glass": Vector2.ZERO, "n": Vector2.DOWN}])
	mirror.update(.2, Vector2.DOWN, PI, 0., 0., true)
	await RenderingServer.frame_post_draw
	await _shot("mirror", Vector3(0, TalesModule.MIRROR.height, 0), Vector3.BACK, 1.02)
	mirror.free()


func _garage_and_gear() -> void:
	for tier in 4:
		CampusData.selected_model_detail = tier
		CampusData.tier = tier
		var actor := OtherworldFigure.garage_shadow()
		root.add_child(actor)
		var eye := actor.face.global_position + Vector3.UP * .048
		actor.advance_garage_face(.01, true, 15., false)
		await _shot("garage-dark-%d" % tier, eye, Vector3.FORWARD, .52)
		# Longer than any initial dark hold. The actual cycle clamps at white.
		actor.advance_garage_face(3., true, 15., false)
		await _shot("garage-light-%d" % tier, eye, Vector3.FORWARD, .52)
		actor.free()
	for bit: int in [1, 2, 4]:
		var item := MeshInstance3D.new()
		item.mesh = StudentAvatar.LIGHT[bit]
		root.add_child(item)
		var bounds := item.get_aabb()
		for yaw: int in [0, 30, 60, 75]:
			var ray := Vector3(.06, .25 if bit == 2 else -.26, 1.).rotated(Vector3.UP, deg_to_rad(yaw))
			await _shot("compact-%d-%d" % [bit, yaw], bounds.get_center(), ray, bounds.size.length())
		item.free()
