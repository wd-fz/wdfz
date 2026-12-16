extends SceneTree
## Imported R04. Exercise item swaps on one avatar, including a tier switch
## while the phone is visible. All checks use the actual joint transforms.
var actor := StudentAvatar.new()
var failures := 0
var checks := 0
var poses := 0


func _initialize() -> void:
	call_deferred("_run")


func _expect(ok: bool, message: String) -> void:
	checks += 1
	if ok: return
	if failures < 6: push_error(message)
	failures += 1


func _held(mask: int, action: String) -> void:
	var rig := actor.skeleton
	var eyes := rig.get_bone_global_pose(actor._bones["Head"]) * Vector3(.002, .035, -.068)
	for bit: int in [1, 2, 4]:
		var active := (mask & bit) != 0
		var mount: BoneAttachment3D = actor._props.get(bit)
		_expect((mount != null and mount.visible) == active, "visibility %s / %d" % [action, bit])
		if not active or not mount: continue
		var left := bit == 2 or (bit == 4 and not (mask & 2))
		_expect(mount.bone_name == ("HandL" if left else "HandR"), "wrong hand")
		var pose := rig.get_bone_global_pose(actor._bones[mount.bone_name])
		var root_prop: Node3D = mount.get_child(0)
		var prop := pose * root_prop.transform
		var part := root_prop.get_child(0) as MeshInstance3D
		var model := prop * part.transform
		var detailed := part.mesh.get_surface_count() > 1
		_expect(detailed == (CampusData.selected_model_detail >= CampusData.EXTENDED_MIN_DETAIL), "stale mesh")
		if bit == 4:
			var up := -model.basis.z if detailed else model.basis.y
			var normal := model.basis.y if detailed else model.basis.z
			_expect(up.y > .42, "phone upside down " + action)
			_expect(normal.dot(prop.origin.direction_to(eyes)) > .71, "phone facing away " + action)
		elif bit == 1:
			_expect(-prop.basis.y.z < -.9, "torch facing away " + action)
		else:
			_expect(prop.basis.y.y > .99, "umbrella not upright " + action)
		if action == "sit" or action == "type":
			for child: MeshInstance3D in root_prop.get_children():
				var bounds := actor._model.transform * prop * child.transform * child.get_aabb()
				_expect(bounds.position.y > .761, "held prop below desktop " + action)
	poses += 1


func _compact() -> void:
	# Vertex count, triangle count. Each item uses one shared surface and no textures.
	const LIMIT := {1: [106, 144], 2: [165, 240], 4: [24, 12]}
	for bit: int in LIMIT:
		var mesh: ArrayMesh = StudentAvatar.LIGHT[bit]
		_expect(mesh.get_surface_count() == 1, "surface count")
		_expect(mesh.surface_get_array_len(0) <= LIMIT[bit][0], "vertex count")
		_expect(mesh.surface_get_array_index_len(0) <= LIMIT[bit][1] * 3, "triangle count")
		_expect(mesh.surface_get_material(0).albedo_texture == null, "unexpected albedo map")


func _run() -> void:
	_compact()
	root.add_child(actor)
	actor.dress("xu")
	if not actor.skeleton:
		quit(1)
		return
	for tier: int in [2, 0, 3, 1]:
		CampusData.selected_model_detail = tier
		CampusData.tier = tier
		for action: String in ["idle", "walk", "run", "sit", "type", "sit", "idle"]:
			for mask: int in [4, 6, 4, 5, 1, 3, 2, 0, 4]:
				for tick in 6:
					actor.advance(action, 1.0 / 24.0, 1, mask)
					_held(mask, action)
	print("R04 held items, %d poses, %d checks, %d failures" % [poses, checks, failures])
	quit(1 if failures else 0)
