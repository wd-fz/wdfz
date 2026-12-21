extends SceneTree
## Export the support, tin and world-space hand poses used by V04 and V08.
## Run in the imported Godot project, with an absolute output file after --.

func _initialize() -> void:
	call_deferred("_sample")


func _sample() -> void:
	var output := FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	if not output:
		quit(1)
		return
	var hands := HandsView.new()
	root.add_child(hands)
	CampusData.selected_model_detail = 2
	CampusData.tier = 2
	var bones := ["Wrist","Forearm","UpperArm"]
	for i in 5:
		for j in 3:
			bones.append("F%s_%s" % [i+1,j+1])
	for role in ["lin","shen","qiao","xu"]:
		hands.set_character(role)
		hands.cancel_action()
		hands.set_crouched(false)
		hands.set_crouched(true,Vector3(-.14,-.16,-.37))
		hands.update(0.,false,false,false,true,false,false)
		for frame in 8:
			var side := "L" if frame==0 else "R"
			var origin := Vector3(.006,-.123,-.413)
			if frame:
				hands.set_crouched(false)
				var t: float = [.28,.34,.38,.42,.47,.49,.57][frame-1]
				hands.play_action("pickup","chalk_box")
				hands.set_pickup_origin(Transform3D(Basis.IDENTITY,origin))
				hands.update(t*float(hands.Gestures.LENGTH.pickup),false,false,false,true,false,false)
				if (hands.hand_node("R")._attached == "chalk_box") != (t>=float(hands.Gestures.GRIP_PHASE.pickup)):
					quit(1)
					return
			var hand := hands.hand_node(side)
			var sk: Skeleton3D = hand.skeleton
			var wrist := hand.global_transform
			var box: Transform3D = hand._prop.global_transform if hand._attached == "chalk_box" else Transform3D(Basis.IDENTITY, origin)
			for v in [box.basis.x,box.basis.y,box.basis.z,box.origin]:
				for axis in 3: output.store_float(v[axis])
			for key in bones:
				var id := sk.find_bone(key)
				var m := wrist*sk.get_bone_global_pose(id)*sk.get_bone_global_rest(id).affine_inverse()
				for v in [m.basis.x,m.basis.y,m.basis.z,m.origin]:
					for axis in 3:
						output.store_float(v[axis])
	output.close()
	hands.free()
	quit()
