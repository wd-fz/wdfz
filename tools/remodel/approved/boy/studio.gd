extends SceneTree
## Renders a rebuilt character GLB at the camera positions of its approved reference sheet.
## Usage: godot --path <any folder> --script <this file> -- <capture.json>
## The JSON lists the GLB, the output folder, orthographic views (yaw in degrees, centre x/y and
## height in metres, pixel size) and perspective views (from, at, fov). Everything is built in code,
## so the script does not depend on imported project resources.

var cfg: Dictionary
var model: Node3D
var camera: Camera3D


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	cfg = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	DirAccess.make_dir_recursive_absolute(cfg["out"])
	var world := Node3D.new()
	root.add_child(world)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("363c41")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1, 1, 1)
	env.ambient_light_energy = 0.62
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)
	for spec: Array in [[Vector3(-35, -25, 0), 0.62, true], [Vector3(-20, 140, 0), 0.22, false], [Vector3(-30, 35, 0), 0.30, false]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = spec[0]
		light.light_energy = spec[1]
		light.shadow_enabled = spec[2]
		world.add_child(light)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(cfg["glb"], state) != OK:
		push_error("cannot read " + str(cfg["glb"]))
		quit(1)
		return
	model = doc.generate_scene(state)
	world.add_child(model)
	# as RenderMaterials.apply_character_palette does in the game: R03's watch takes its colour from the vertices
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(i) as BaseMaterial3D
			if m != null and m.resource_name == "CampusCloth":
				m.vertex_color_use_as_albedo = true
	camera = Camera3D.new()
	world.add_child(camera)
	camera.current = true
	root.msaa_3d = Viewport.MSAA_4X
	for v: Dictionary in cfg["views"]:
		root.size = Vector2i(int(v["px"][0]), int(v["px"][1]))
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = float(v["size"])
		var yaw := deg_to_rad(float(v["yaw"]))
		var fwd := Vector3(-sin(yaw), 0, -cos(yaw))
		var right := Vector3(cos(yaw), 0, -sin(yaw))
		var c: Array = v["centre"]
		# centre[0] is measured along the image's right axis in the sheet's own convention
		var horiz := 0.0
		match String(v["name"]):
			"front", "close": horiz = -float(c[0])
			"back": horiz = float(c[0])
			"side": horiz = float(c[0])
			"right": horiz = -float(c[0])
		var pos := right * horiz + Vector3(0, float(c[1]), 0) - fwd * 4.0
		if String(v["name"]) == "side" or String(v["name"]) == "right":
			pos = Vector3(0, float(c[1]), 0) + Vector3(0, 0, 1) * float(c[0]) - fwd * 4.0
		camera.transform = Transform3D(Basis(Vector3.UP, yaw), pos)
		if v.has("roll"):
			camera.rotate_object_local(Vector3.FORWARD, deg_to_rad(float(v["roll"])))
		camera.near = 0.05
		camera.far = 20.0
		await _shot(String(v["name"]))
	for p: Dictionary in cfg["persp"]:
		root.size = Vector2i(int(p["px"][0]), int(p["px"][1]))
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = float(p["fov"])
		var f: Array = p["from"]
		var a: Array = p["at"]
		camera.look_at_from_position(Vector3(f[0], f[1], f[2]), Vector3(a[0], a[1], a[2]))
		await _shot(String(p["name"]))
	quit()


func _shot(name: String) -> void:
	for _i in 2:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(str(cfg["out"]) + "/" + name + ".png")
