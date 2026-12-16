extends SceneTree
## Offline, imported StudentAvatar poses. Called from check_blends.py.
## Capture local mesh transforms after the actual transition and head look.
var target := StudentAvatar.new()
var stream: FileAccess
var labels: FileAccess
var base: Array[Transform3D] = []


func _initialize() -> void:
	call_deferred("_run")


func _fresh(before: String, fraction: float) -> void:
	var player := target.animation
	player.stop()
	target.clip = ""
	target._goal = ""
	target._upper_action = ""
	target.advance(before, 0)
	player.seek(player.current_animation_length * fraction, true)


func _sample(key: String, seconds: float) -> void:
	var data := PackedFloat32Array()
	for k in base.size():
		var x := target.skeleton.get_bone_global_pose(k) * base[k]
		for v: Vector3 in [x.basis.x, x.basis.y, x.basis.z, x.origin]:
			data.append(v.x)
			data.append(v.y)
			data.append(v.z)
	stream.store_buffer(data.to_byte_array())
	labels.store_line(key + " " + str(seconds))


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3 or args[2] not in ["transitions", "fine", "starts"]:
		quit(2)
		return
	root.add_child(target)
	target.dress(args[0])
	var skel := target.skeleton
	if not skel or not target._model.scene_file_path.ends_with("/approved/%s.glb" % args[0]):
		push_error("Import the approved actor first")
		quit(1)
		return
	var names := PackedStringArray()
	for i in skel.get_bone_count():
		names.append(skel.get_bone_name(i))
		base.append(skel.get_bone_global_rest(i).affine_inverse())
	stream = FileAccess.open(args[1].path_join("runtime.bin"), FileAccess.WRITE)
	labels = FileAccess.open(args[1].path_join("runtime.txt"), FileAccess.WRITE)
	if not stream or not labels:
		quit(1)
		return
	labels.store_line(" ".join(names))
	_fresh("idle", .5)
	_sample("idle", .5)
	if args[2] == "transitions":
		_transitions()
	elif args[2] == "starts":
		_starts()
	else:
		_fine()
	stream.close()
	labels.close()
	quit()


func _transitions() -> void:
	# Observe all 130 ms of the crossfade, from three phases of each clip.
	var walk := StudentAvatar.LOCOMOTION.duplicate()
	for a: String in walk + ["sit", "torch", "crouch"]:
		for b: String in walk + ["sit", "torch", "crouch", "down", "vault"]:
			if a == b: continue
			for f: float in [0.0, .33333, .66667]:
				_fresh(a, f)
				var tag := a + "->" + b + "_" + str(f)
				for k in 8:
					target.advance(b, .017)
					_sample(tag, (k + 1) * .017)
	for a: String in ["walk", "run", "left", "back", "right", "sit"]:
		for b: String in ["search", "read", "bandage", "interact", "speak", "type"]:
			if b == "type" and a == "sit": continue
			for f: float in [0.0, .5]:
				_fresh(a, f)
				var tag := a + "+" + b + "_" + str(f)
				for k in 36:
					target.advance(a, 1.0/23.0, 1, 0, 0, b)
					_sample(tag, (k + 1) / 23.0)
	for a: String in ["walk", "run", "idle", "crouch", "sit", "read", "torch"]:
		var turns := [-1.0, -.5, 0.0, .5, 1.0] if a in ["sit", "read"] else [0.0]
		for yaw: float in turns:
			for pitch: float in [-1.1, -.8, -.5, -.25, .25, .5, .8, 1.1]:
				_fresh(a, 0)
				for k in 9:
					target.advance(a, .09, 1, 0, pitch, "", yaw)
					_sample(a + "^" + str(yaw) + "^" + str(pitch), .09 * (k + 1))


func _fine() -> void:
	for b: String in ["interact", "speak", "read", "search", "bandage"]:
		_fresh("sit", 0)
		for k in 160:
			target.advance("sit", .004, 1, 0, 0, b)
			_sample("sit+" + b, (k + 1) * .004)
	for a: String in ["idle", "left", "run", "walk", "back", "right"]:
		for b: String in ["sit", "crouch"]:
			_fresh(a, .353)
			for k in 95:
				target.advance(b, .008)
				_sample(a + "->" + b, (k + 1) * .008)
			for k in 95:
				target.advance(a, .008)
				_sample(b + "->" + a, (k + 1) * .008)
	for f: float in [.15, .38, .39, .5, .83]:
		for a: String in ["left", "right", "walk", "back", "run"]:
			_fresh(a, f)
			for k in 65:
				target.advance(a, .008, 1.35, 0, 0, "interact")
				_sample(a + "+interact_" + str(f), (k + 1) * .008)


func _starts() -> void:
	# The left hand and the lead knee can meet between the usual samples.
	for pace: float in [.52, .76, 1.0, 1.20, 1.45, 1.80]:
		for i in 30:
			var phase := float(i) / 30.0
			for before: String in ["run", "crouch"]:
				var after := "run" if before == "crouch" else "crouch"
				_fresh(before, phase)
				if before == "run": target.animation.speed_scale = pace
				var tag := "%s->%s@%.2f#%d" % [before, after, pace, i]
				for k in 15:
					target.advance(after, .009, pace)
					_sample(tag, (k + 1) * .009)
