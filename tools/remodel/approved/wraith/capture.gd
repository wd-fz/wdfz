extends SceneTree
## Read the live X01–X07 figures after importer quantization and animation mixing.
## Temporary arrays only, used by the offline builds --check --godot.

var actor: OtherworldFigure
var model: Node3D
var rig: Skeleton3D
var skin: Skin
var output: String


func _initialize() -> void:
	call_deferred("_run")


func _mesh(part: MeshInstance3D, offset: int) -> void:
	var names := PackedStringArray()
	for i in part.mesh.get_surface_count():
		var arrays := part.mesh.surface_get_arrays(i)
		names.append(part.mesh.surface_get_material(i).resource_name)
		var fields := [Mesh.ARRAY_VERTEX, Mesh.ARRAY_INDEX, Mesh.ARRAY_NORMAL]
		if part.skin: fields.append_array([Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS])
		for field: int in fields:
			var file := FileAccess.open(output.path_join("%d-%d.bin" % [offset+i, field]), FileAccess.WRITE)
			file.store_buffer(arrays[field].to_byte_array())
			file.close()
	var header := FileAccess.open(output.path_join(str(offset)+".json"), FileAccess.WRITE)
	header.store_string(JSON.stringify(names))
	header.close()


func _write(file: FileAccess, pose: Transform3D) -> void:
	for v: Vector3 in [pose.basis.x, pose.basis.y, pose.basis.z, pose.origin]:
		file.store_float(v.x)
		file.store_float(v.y)
		file.store_float(v.z)


func _frame(file: FileAccess) -> void:
	var shift := Transform3D.IDENTITY
	shift.origin.y = model.position.y / model.scale.y
	_pose(file, shift)


func _pose(file: FileAccess, shift: Transform3D) -> void:
	rig.force_update_all_bone_transforms()
	for i in skin.get_bind_count():
		var index := rig.find_bone(skin.get_bind_name(i))
		_write(file, shift * rig.get_bone_global_pose(index) * skin.get_bind_pose(i))
	_write(file, shift * rig.get_bone_global_pose(rig.find_bone("Head")) * actor.face.transform)


func _crossfades(patrol: bool) -> void:
	var file := FileAccess.open(output.path_join("blends.bin"), FileAccess.WRITE)
	for hz: int in [12, 15, 24, 30, 45, 60, 90, 120]:
		for speed: float in [.24, 1.25, 2.6, 5.2]:
			actor.animation.stop()
			FigureGait.sample_clip(actor.animation, "walk", .153)
			actor.animation.advance(0.)
			for i in hz * 3:
				var dt := 1. / hz
				var t := i * dt
				var moving := (int(t * 8.) % 2) == 1
				if t >= 1.:
					moving = (t >= 1.18 and t < 1.28) or (t >= 1.33 and t < 2.25) or t >= 2.61
				var distance := dt * speed if moving else 0.
				if patrol:
					actor.patrol_pose(dt, distance, ["search", "chase", "patrol"][int(t * 3.) % 3])
				else:
					FigureGait.step(actor, distance, dt)
				_frame(file)
	file.close()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3 or args[2] not in ["patroller", "roam", "corridor", "teacher", "person", "sit", "perimeter", "x07", "x07b"]:
		quit(2)
		return
	output = args[0]
	if not DirAccess.dir_exists_absolute(output):
		quit(2)
		return
	var samples := int(args[1])
	actor = OtherworldFigure.make(args[2])
	root.add_child(actor)
	model = actor.get_child(0)
	rig = model.find_child("Skeleton3D", true, false)
	var uniform := model.find_child("Uniform", true, false) as MeshInstance3D
	if args[2] in ["person", "sit"]:
		var tail := actor.face.get_node_or_null("Ponytail") as MeshInstance3D
		if not tail or not uniform or not tail.transform.basis.is_equal_approx(Basis.IDENTITY):
			quit(1)
			return
		_mesh(tail, 10)
		var drape := FileAccess.open(output.path_join("drape.bin"), FileAccess.WRITE)
		_write(drape, actor.face.transform)
		_write(drape, tail.transform)
		for look in [Vector3(.055, 1.38, .19), Vector3(-.13, -1.42, -.16), Vector3(-.28,0.,0.), Vector3(.55,0.,0.)]:
			actor.set_face_pose(look)
			_write(drape, tail.transform)
		drape.close()
		actor.set_face_pose(Vector3.ZERO)
		if args[2] == "sit":
			_mesh(uniform, 0)
			_mesh(actor.face, 4)
			actor.free()
			quit()
			return
	if not rig or not uniform or not actor.animation or not (actor.face.get_parent() is BoneAttachment3D):
		push_error("Import the approved figure first")
		quit(1)
		return
	skin = uniform.skin
	_mesh(uniform, 0)
	_mesh(actor.face, uniform.mesh.get_surface_count())
	if args[2] == "x07":
		var press := FileAccess.open(output.path_join("press.bin"), FileAccess.WRITE)
		for i in 129:
			actor.raise_palm(i / 128.0)
			_frame(press)
		press.close()
		actor.raise_palm(0.0)
	if args[2] == "roam":
		var enamel := actor.face.get_node("LuminousGrin/Enamel") as MeshInstance3D
		assert(enamel.transform.is_equal_approx(Transform3D.IDENTITY))
		assert(enamel.get_parent().transform.is_equal_approx(Transform3D.IDENTITY))
		_mesh(enamel, uniform.mesh.get_surface_count() + actor.face.mesh.get_surface_count())
		var pursuit := FileAccess.open(output.path_join("chase.bin"), FileAccess.WRITE)
		for lean: float in [0., -5., -10., -15.]:
			actor.set_limb("Spine", Vector3(lean, 0., 0.))
			_frame(pursuit)
		pursuit.close()
		actor.set_limb("Spine", Vector3.ZERO)
	# Sample floor exercise before walk. It only keys the four arm tracks.
	var takes := ["drill", "idle", "walk"] if args[2] in ["person", "x07", "x07b"] else ["idle", "walk"]
	for key: String in takes:
		var file := FileAccess.open(output.path_join(key+".bin"), FileAccess.WRITE)
		var seconds := actor.animation.get_animation(key).length
		for phase in samples:
			FigureGait.sample_clip(actor.animation, key, seconds * phase / (samples-1.))
			actor.animation.advance(0.)
			_frame(file)
		file.close()
	_crossfades(args[2] == "patroller")
	actor.free()
	quit()
