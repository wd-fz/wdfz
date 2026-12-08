extends SceneTree
## Prop check for a rebuilt character: the torch, umbrella and phone the game hangs on the hand bones
## (the meshes come from StudentAvatar._prop, and the arm bend follows StudentAvatar._equipment), each
## rendered close to the hand from the front and from outside, so the grip can be compared between the
## old and the rebuilt model. Run inside the game project so StudentAvatar is known; the GLB is read
## from any path, so the old model can be checked without swapping it into assets/.
## godot --path <repo> --script res://tools/remodel/approved/prop_check.gd -- <glb> <out folder>

var model: Node3D
var camera: Camera3D
var player: AnimationPlayer
var skeleton: Skeleton3D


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
	RenderMaterials.apply_character_palette((model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh)
	player = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	skeleton = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	camera = Camera3D.new()
	world.add_child(camera)
	camera.current = true
	camera.fov = 30
	root.size = Vector2i(520, 520)
	# [label, clip, gear bit, hand, elbow bend or -1 when the clip keeps the arm]: the game's torch clip
	# when standing, and the bent arm StudentAvatar._equipment sets while walking.
	for spec: Array in [["torch", "torch", 1, "R", -1.0], ["walk_torch", "walk", 1, "R", 0.50],
			["walk_umbrella", "walk", 2, "L", 1.25], ["walk_phone", "walk", 4, "L", 1.5]]:
		var clip: String = spec[1]
		if not player.has_animation(clip) and player.has_animation(clip + "_loop"):
			clip += "_loop"
		var take := player.get_animation(clip)
		if take == null:
			push_error("no clip " + clip)
			continue
		player.play(clip, 0.0)
		player.seek(take.length * 0.5, true)
		player.advance(0.0)
		var side: String = spec[3]
		if float(spec[4]) >= 0.0:
			skeleton.set_bone_pose_rotation(skeleton.find_bone("Arm" + side), Quaternion(Vector3.RIGHT, 0.55))
			skeleton.set_bone_pose_rotation(skeleton.find_bone("Elbow" + side), Quaternion(Vector3.RIGHT, float(spec[4])))
		var mount := BoneAttachment3D.new()
		mount.bone_name = "Hand" + side
		skeleton.add_child(mount)
		var prop := StudentAvatar._prop(int(spec[2]))
		mount.add_child(prop)
		if int(spec[2]) == 2:
			prop.basis = skeleton.get_bone_global_pose(skeleton.find_bone("Hand" + side)).basis.inverse()
		await process_frame
		var hand := skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("Hand" + side)).origin
		var out_x := 1.0 if side == "L" else -1.0      # the rig faces -Z with joint L at +X
		var span := 1.1 if int(spec[2]) == 2 else 0.55
		var aim := hand + Vector3(0, 0.25 if int(spec[2]) == 2 else 0.0, 0)
		for view: Array in [["f", Vector3(0.35 * out_x, 0.12, -1.0)], ["o", Vector3(1.0 * out_x, 0.15, -0.25)]]:
			camera.look_at_from_position(aim + (view[1] as Vector3).normalized() * span, aim)
			await _shot(out + "/%s_%s.png" % [spec[0], view[0]])
		mount.queue_free()
	quit()


func _shot(path: String) -> void:
	for _i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
