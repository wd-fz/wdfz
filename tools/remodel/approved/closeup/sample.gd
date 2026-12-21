extends "res://tools/remodel/approved/wraith/capture.gd"
## Exercise X08 through HorrorKit. Dump the engine's imported mesh and bind order
## for the offline intersection test. No animation is installed in the game.


func _palette(file: FileAccess) -> void:
	rig.force_update_all_bone_transforms()
	for i in skin.get_bind_count():
		var bone := rig.find_bone(skin.get_bind_name(i))
		_write(file, rig.get_bone_global_pose(bone) * skin.get_bind_pose(i))


func _face(kind: String, steps: int) -> void:
	var mouth: String = {"mouthless":"none", "wide":"wide", "offset":"closed"}[kind]
	output = OS.get_cmdline_user_args()[0].path_join(kind)
	DirAccess.make_dir_recursive_absolute(output)
	var file := FileAccess.open(output.path_join("motion.bin"), FileAccess.WRITE)
	for skew in [0.0, 0.5, 1.0]:
		var node := HorrorKit.head({"mouth":mouth, "bust":true, "skew":skew, "quality":3})
		root.add_child(node)
		rig = node.find_child("Skull", true, false)
		skin = (node.find_child("Face", true, false) as MeshInstance3D).skin
		var offset := 0
		for tag in ["Face", "Hair", "EyeL", "EyeR", "Mouth", "Bodice"]:
			var mesh := node.find_child(tag, true, false) as MeshInstance3D
			if tag == "Mouth" and kind == "mouthless":
				assert(mesh == null)
				continue
			assert(mesh != null)
			if skew == 0.0: _mesh(mesh, offset)
			offset += mesh.mesh.get_surface_count()
			if tag in ["EyeL", "EyeR"]:
				_write(file, mesh.global_transform)
		_write(file, rig.global_transform)
		for i in steps:
			HorrorKit.pose_head(node, float(i)/(steps-1))
			_palette(file)
		node.free()
	file.close()


func _hand(steps: int) -> void:
	output = OS.get_cmdline_user_args()[0].path_join("hand")
	DirAccess.make_dir_recursive_absolute(output)
	var file := FileAccess.open(output.path_join("motion.bin"), FileAccess.WRITE)
	for tier in 4:
		CampusData.tier = tier
		CampusData.selected_model_detail = tier
		var probe := HorrorKit.hand({"quality":tier})
		var projected: bool = probe.get_meta("horror_hand").has("surface_rig")
		assert(projected == (tier > 0))
		probe.free()
	for extra in [false, true]:
		var node := HorrorKit.hand({"quality":3, "extra":extra})
		root.add_child(node)
		rig = node.get_meta("horror_hand").surface_rig
		var mesh := node.find_child("HandSurface", true, false) as MeshInstance3D
		if not extra: _mesh(mesh, 0)
		skin = mesh.skin
		for i in steps:
			var t := float(i)/(steps-1)
			if extra:
				var hook := [.05, .15, 1.5, 1.2]
				var index := [.05, .15+.5*t, 1.5-.6*t, 1.2]
				HorrorKit.pose_hand(node, .6, .18, [.2, index, hook, hook, hook], Vector2(.05, 0.))
			else:
				HorrorKit.pose_hand(node, lerpf(-.1, 1., t), .15)
				_palette(file)
				HorrorKit.pose_hand(node, lerpf(-.15, .81, t), lerpf(.9, .25, t))
				_palette(file)
				HorrorKit.pose_hand(node, .05+.4*t, .35, [.1], Vector2(.35*t, 0.))
				_palette(file)
				# Walking fingertips. Include the full wrist bend and lateral turn.
				var time := t*12.
				var slow := time*.9
				var fingers := [[.2, .5+.05*sin(slow*.7)+.04*sin(time*2.3), .4]]
				for j in 4:
					var wave := maxf(0., sin(slow-.45*j))
					fingers.append([-.25, (.85 if j==1 else 1.05)-.55*wave, .7])
				var wrist := Vector2(1.2+.06*sin(time*.6), .05*sin(time*.4))
				HorrorKit.pose_hand(node, .25, 1.1, fingers, wrist)
			_palette(file)
		node.free()
	file.close()


func _scales() -> void:
	# X09 uses uniform scaling of both live actors and a classmate for size.
	for tier in 4:
		CampusData.selected_model_detail = tier
		CampusData.tier = tier
		for kind in ["patroller", "roam"]:
			var expected := 1.12 if kind == "patroller" else 1.15
			var base := OtherworldFigure.make(kind, null, 0, false)
			var raised := OtherworldFigure.make(kind, null, 0, true)
			assert(base.face.mesh != null and raised.face.mesh == base.face.mesh)
			var regular := base.get_child(0) as Node3D
			var large := raised.get_child(0) as Node3D
			assert(regular.scale.is_equal_approx(Vector3.ONE))
			assert(large.scale.is_equal_approx(regular.scale * expected))
			base.free()
			raised.free()


func _run() -> void:
	var steps := int(OS.get_cmdline_user_args()[1])
	_scales()
	for kind in ["mouthless", "wide", "offset"]: _face(kind, steps)
	_hand(steps)
	print("X08 close-ups sampled and X09 scales checked")
	quit()
