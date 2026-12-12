extends SceneTree
## Export posed joints relative to the held object for the triangle check.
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
	var target := Vector3(.033,.018,-.45)
	var samples := 0
	var delta := 0.
	for role in ["lin","shen","qiao","xu"]:
		hands.set_character(role)
		for mode in 3:
			var usb := mode == 0
			var side := "L" if mode == 1 else "R"
			var action := "usb" if usb else "card"
			hands.cancel_action()
			hands.update(0.,false,mode==2,false,true,false,false)
			for frame in 11:
				var t := frame*.1
				hands.pose_at(action,t,"usb" if usb else "receipt",target)
				var hand := hands.hand_node(side)
				if not hand.projected or hand._attached != action:
					push_error("Missing projected grip %s / %s" % [role,action])
					quit(1)
					return
				var state := hands._gesture(side,t,HandsView.SIZE[role],target,hands.held(side))
				var path := Transform3D(state.basis,state.position) * (state.prop as Transform3D)
				var actual: Transform3D = hand._prop.global_transform
				for at in [Vector3.ZERO,Vector3(.04,0,0),Vector3(0,.01,.03)]:
					delta = maxf(delta,(path*at).distance_to(actual*at))
				var sk: Skeleton3D = hand.skeleton
				var wrist := actual.affine_inverse()*hand.global_transform
				for key in bones:
					var id := sk.find_bone(key)
					var m := wrist*sk.get_bone_global_pose(id)*sk.get_bone_global_rest(id).affine_inverse()
					for v in [m.basis.x,m.basis.y,m.basis.z,m.origin]:
						for axis in 3:
							output.store_float(v[axis])
				samples += 1
	output.close()
	hands.free()
	print("Grip poses ",samples,", max path delta (mm) ",delta*1000.)
	quit(1 if delta > .000001 else 0)
