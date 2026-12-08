extends SceneTree
## Animation check for a rebuilt character: every clip sampled at a few times, rendered from the
## front three-quarter (and an optional close-up of the neck), so seams, gaps and poke-through that
## only show once the skeleton moves can be seen. Built in code; needs no imported project resources.
## godot --path <folder with project.godot> --script <this file> -- <glb> <out folder> [clip,clip,...] [close|hip|back|wrist]
## close: the head and neck from the front, three-quarter and side; hip: the left hip from behind and from the
## side (where R02's bag hangs and the left arm swings past it); back: the nape from behind, the left and behind
## left (R03's ponytail); wrist: the left wrist from outside and the front (R03's watch).

var model: Node3D
var camera: Camera3D
var player: AnimationPlayer


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var glb := args[0]
	var out := args[1]
	DirAccess.make_dir_recursive_absolute(out)
	var world := Node3D.new()
	root.add_child(world)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.17, 0.17, 0.18)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1, 1, 1)
	env.ambient_light_energy = 0.6
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)
	for spec: Array in [[Vector3(-35, -25, 0), 0.7, true], [Vector3(-20, 140, 0), 0.25, false]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = spec[0]
		light.light_energy = spec[1]
		light.shadow_enabled = spec[2]
		world.add_child(light)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(glb, state) != OK:
		push_error("cannot read " + glb)
		quit(1)
		return
	model = doc.generate_scene(state)
	world.add_child(model)
	# as RenderMaterials.apply_character_palette does in the game: the old models' bag and jacket trims
	# take their colour from the vertices
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(i) as BaseMaterial3D
			if m != null and m.resource_name in ["CampusCloth", "SeatedBoyTwill", "SeatedGirlTwill"]:
				m.vertex_color_use_as_albedo = true
	player = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	camera = Camera3D.new()
	world.add_child(camera)
	camera.current = true
	camera.fov = 30
	var clips: PackedStringArray = player.get_animation_list()
	if args.size() > 2 and args[2] != "all":
		clips = args[2].split(",")
	var close := args.size() > 3 and args[3] == "close"
	var hip := args.size() > 3 and args[3] == "hip"
	var back := args.size() > 3 and args[3] == "back"      # R03: the ponytail
	var wrist := args.size() > 3 and args[3] == "wrist"    # R03: the watch on the left wrist (-X, bone HandR)
	root.size = Vector2i(640, 640) if close or hip or back or wrist else Vector2i(560, 760)
	for clip: String in clips:
		if not player.has_animation(clip) and player.has_animation(clip + "_loop"):
			clip += "_loop"
		var take := player.get_animation(clip)
		if take == null:
			continue
		for frac: float in [0.0, 0.5, 0.95]:
			player.play(clip, 0.0)
			player.seek(take.length * frac, true)
			player.advance(0.0)
			var bounds := _bounds()
			var c := bounds.get_center()
			if close:
				var head := _head_point()
				for view: Array in [["f", Vector3(0, 0.02, -0.75)], ["q", Vector3(-0.5, 0.05, -0.55)], ["s", Vector3(-0.75, 0.02, 0)]]:
					camera.look_at_from_position(head + view[1], head + Vector3(0, -0.06, 0))
					await _shot(out + "/%s_%02d_%s.png" % [clip, int(frac * 100), view[0]])
			elif back:
				var nape := _head_point() + Vector3(0, -0.1, 0)
				for view: Array in [["b", Vector3(0, 0.05, 0.9)], ["s", Vector3(-0.9, 0.0, 0.08)], ["q", Vector3(-0.6, 0.12, 0.62)]]:
					camera.look_at_from_position(nape + view[1], nape)
					await _shot(out + "/%s_%02d_%s.png" % [clip, int(frac * 100), view[0]])
			elif wrist:
				var at := _bone_point("HandR") + Vector3(0, 0.02, 0)
				for view: Array in [["s", Vector3(-0.42, 0.04, -0.08)], ["f", Vector3(-0.1, 0.04, -0.42)]]:
					camera.look_at_from_position(at + view[1], at)
					await _shot(out + "/%s_%02d_%s.png" % [clip, int(frac * 100), view[0]])
			elif hip:
				var at := _bone_point("Hips") + Vector3(-0.12, -0.06, 0.06)
				for view: Array in [["b", Vector3(-0.55, 0.12, 1.25)], ["s", Vector3(-1.3, 0.1, 0.05)]]:
					camera.look_at_from_position(at + view[1], at)
					await _shot(out + "/%s_%02d_%s.png" % [clip, int(frac * 100), view[0]])
			else:
				var dist := maxf(bounds.size.y, bounds.size.x) * 2.1 + 0.6
				camera.look_at_from_position(c + Vector3(-0.55, 0.15, -1.0).normalized() * dist, c)
				await _shot(out + "/%s_%02d.png" % [clip, int(frac * 100)])
	quit()


func _bounds() -> AABB:
	var box := AABB()
	var first := true
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var b := mi.global_transform * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box


func _head_point() -> Vector3:
	return _bone_point("Head") + Vector3(0, -0.05, 0)


func _bone_point(bone: String) -> Vector3:
	var sk := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	return sk.global_transform * sk.get_bone_global_pose(sk.find_bone(bone)).origin


func _shot(path: String) -> void:
	for _i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
