extends SceneTree
## Draw the actual GLB in a separate Godot project. No reference image enters the viewport.

const ActorMaterials = preload("../../../../game/presentation/world/render_materials.gd")

var config: Dictionary
var stage: Node3D
var cam: Camera3D


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	config = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	stage = Node3D.new()
	root.add_child(stage)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("282b30")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = .68
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	for spec: Array in [[Vector3(-32, 142, 0), .65], [Vector3(-20, -110, 0), .21], [Vector3(-30, 25, 0), .45]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = spec[0]
		light.light_energy = spec[1]
		stage.add_child(light)
	cam = Camera3D.new()
	stage.add_child(cam)
	cam.current = true
	cam.near = .01
	cam.far = 20
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	for spec: Dictionary in config["models"]:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(spec["file"], state) != OK:
			push_error("Failed to load %s" % spec["file"])
			quit(1)
			return
		var object := doc.generate_scene(state) as Node3D
		var subject := object
		var rig := object.find_child("Skeleton3D", true, false) as Skeleton3D
		var face := object.find_child("Visage",true,false) as MeshInstance3D
		var animation := object.find_child("AnimationPlayer",true,false) as AnimationPlayer
		if face and animation and rig:
			var wrapper: Node3D = load("res://game/presentation/actors/otherworld_figure.gd").new()
			wrapper.add_child(object)
			wrapper.set("face", face)
			wrapper.set("animation", animation)
			var mount := BoneAttachment3D.new()
			rig.add_child(mount)
			mount.bone_name = "Head"
			face.owner = null
			face.reparent(mount,false)
			face.transform = Transform3D.IDENTITY
			animation.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
			subject = wrapper
		stage.add_child(subject)
		print(spec["role"], " bones ", rig.get_bone_count() if rig else 0, " clips ", animation.get_animation_list() if animation else [])
		for mi: MeshInstance3D in subject.find_children("*","MeshInstance3D",true,false):
			if spec["role"] == "class_boy":
				# Use the same authored cloth and specular response as R05.
				ActorMaterials.apply_character_palette(mi.mesh)
				continue
			for i in mi.mesh.get_surface_count():
				if mi.mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR:
					var mat := mi.mesh.surface_get_material(i) as BaseMaterial3D
					if mat: mat.vertex_color_use_as_albedo = true
		for shot: Dictionary in spec["shots"]:
			root.size = Vector2i(int(shot.w), int(shot.h))
			cam.size = shot.size
			var target := Vector3(float(shot.get("lateral", 0)), shot.y, shot.z)
			var yaw := deg_to_rad(float(shot.yaw))
			var direction := Vector3(sin(yaw), 0, -cos(yaw))
			if shot.has("top"):
				cam.look_at_from_position(target + Vector3.UP * 2., target, Vector3.FORWARD)
			else:
				cam.look_at_from_position(target + direction * 3., target)
			if shot.has("roll"):
				cam.rotate_object_local(Vector3.FORWARD, deg_to_rad(float(shot.roll)))
			if shot.has("pose"):
				match String(shot.pose):
					"at_wall": subject.call("at_wall")
					"palm": subject.call("raise_palm",1.0)
					"jaw": rig.set_bone_pose_rotation(rig.find_bone("jaw"),Quaternion(Vector3.RIGHT, -.4))
					"curl":
						for finger in 5:
							for joint in 3:
								var bone := rig.find_bone("Digit%d_%d"%[finger+1,joint+1])
								rig.set_bone_pose_rotation(bone,Quaternion(Vector3.RIGHT,-[.67,1.06,.57][joint]))
					_:
						var clip := String(shot.pose)
						if not animation.has_animation(clip): clip += "_loop"
						animation.play(clip)
						animation.seek(shot.time,true)
			subject.scale = Vector3.ONE * float(shot.get("scale",1.))
			if shot.has("top"): subject.scale.x = -1.
			for frame in 2: await process_frame
			await RenderingServer.frame_post_draw
			var img := root.get_texture().get_image()
			var output: String = config.out + "/" + spec.role + "-" + shot.name
			img.save_png(output + ".png")
			if OS.get_environment("WDFZ_CAPTURE_DEFORMATION") == "1":
				_record_pose(subject, output + ".json")
		subject.free()
		await process_frame
	quit()

# Offline observations only. Record the rig that produced the saved frame.
# For example a palm against glass cannot be fitted using the arm at rest.
func _record_pose(subject: Node3D, output: String) -> void:
	var meshes := []
	for instance: MeshInstance3D in subject.find_children("*", "MeshInstance3D", true, false):
		if not instance.mesh: continue
		var pose := []
		var rig := instance.get_node_or_null(instance.skeleton) as Skeleton3D
		if rig != null and instance.skin != null:
			for i in instance.skin.get_bind_count():
				var bone := instance.skin.get_bind_bone(i)
				if bone < 0:
					bone = rig.find_bone(instance.skin.get_bind_name(i))
				assert(bone >= 0)
				var joint := rig.get_bone_global_pose(bone) * instance.skin.get_bind_pose(i)
				pose.append(_affine(rig.global_transform * joint))
		meshes.append({"name": str(instance.name), "pose": pose,
			"world": _affine(instance.global_transform), "surfaces": instance.mesh.get_surface_count()})
	var stream := FileAccess.open(output, FileAccess.WRITE)
	assert(stream != null)
	var pose_data := {"meshes": meshes, "camera": _affine(cam.global_transform), "size": cam.size}
	stream.store_string(JSON.stringify(pose_data, "", false, true))
	stream.close()


func _affine(t: Transform3D) -> Array:
	var result := []
	for column in [t.basis.x, t.basis.y, t.basis.z, t.origin]:
		result.append([column.x, column.y, column.z])
	return result
