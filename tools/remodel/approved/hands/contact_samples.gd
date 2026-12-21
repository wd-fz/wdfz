extends SceneTree
## Audit real first-person attachments with the rig parented to a gameplay camera.
## Supply an output path after --. Optional prefixes restrict local iteration.

const Sample := preload("bind_sample.gd")
var hands := HandsView.new()
var camera := Camera3D.new()
var output: FileAccess
var filters := PackedStringArray()
var samples := 0


func _initialize() -> void:
	call_deferred("_sample")


func _record(id: String, role: String, phase: float) -> void:
	if filters.size() and not filters.has(id): return
	var data := Sample.state(hands,camera,Vector2i(1280,720),role)
	data["id"] = id
	data["phase"] = phase
	data["detail"] = CampusData.selected_model_detail
	data["tier"] = CampusData.tier
	output.store_line(JSON.stringify(data,"",true,true))
	samples += 1


func _sample() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() == 0:
		quit(1)
		return
	output = FileAccess.open(args[0],FileAccess.WRITE)
	if output == null:
		quit(1)
		return
	if args.size() > 1: filters = args.slice(1)
	root.add_child(camera)
	camera.fov = 72.
	camera.add_child(hands)
	for detail: int in [0,2,1,3,4]:
		CampusData.selected_model_detail = detail
		CampusData.tier = mini(detail,3)
		for role: String in ["lin","shen","qiao","xu"]:
			hands.set_character(role)
			hands.cancel_action()
			hands.set_crouched(false)
			hands.set_driving(false)
			for tool: String in ["lamp","rain","both","phone_left","phone_right","walk","run","crouch"]:
				var carrying := tool in ["lamp","both","phone_left","walk","run","crouch"]
				var umbrella := tool in ["rain","both","phone_right"]
				var talking := tool in ["phone_left","phone_right"]
				if tool == "crouch": hands.set_crouched(true,Vector3(-.14,-.16,-.37))
				hands._phase = 0.
				hands._walk_grip = float(tool in ["walk","run"])
				hands._sprint_grip = float(tool == "run")
				hands.update(0.,carrying,umbrella,talking,true,tool in ["walk","run"],tool=="run")
				_record(tool,role,0.)
				hands.set_crouched(false)
			hands.update(0.,false,false,false,true,false,false)
			for action: String in ["map","watch"]:
				for frame in 11:
					var t := .1*frame
					hands.pose_at(action,t)
					_record(action,role,t)
				hands.cancel_action()
			if detail in [0,2]:
				for action: String in ["wheel","radio"]:
					if filters.size() and not filters.has(action): continue
					for frame in (9 if action == "wheel" else 41):
						var t := frame*.25-1. if action=="wheel" else frame*.025
						hands.set_driving(true,t if action=="wheel" else .25)
						hands.update(0.,false,false,false,true,false,false)
						if action=="radio": hands.pose_at(action,t)
						_record(action,role,t)
					hands.set_driving(false)
					hands.cancel_action()
				for action: String in ["pill","snack","medkit","supported","chalk","usb","receipt","cover"]:
					if filters.size() and not filters.has(action): continue
					var motion := "card" if action == "receipt" else "medkit" if action == "supported" else action
					var arg := action if action in ["usb","receipt","chalk"] else ""
					for frame in 21:
						var t := .05*frame
						var target := Vector3(-.006,-.16,-.406) if action=="supported" else Vector3.INF
						hands.pose_at(motion,t,arg,target)
						_record(action,role,t)
					hands.cancel_action()
			if detail == 2:
				for action: String in ["door","drawer","keyboard"]:
					if filters.size() and not filters.has(action): continue
					for frame in 51:
						var t := .02*frame
						hands.pose_at(action,t)
						_record(action,role,t)
					hands.cancel_action()
				var origin := Vector3(.006,-.123,-.413)
				var pad := hands.Rig.pickup_point("chalk_box")
				for action: String in ["pickup","drop"]:
					if filters.size() and not filters.has(action): continue
					for frame in 51:
						var t := .02*frame
						if action == "pickup":
							hands.play_action(action,"chalk_box")
							hands.set_pickup_origin(Transform3D(Basis.IDENTITY,origin))
							hands.update(t*float(hands.Gestures.LENGTH.pickup),false,false,false,true,false,false)
						else:
							hands.pose_at(action,t,"chalk_box",origin+pad+Vector3.UP*.040)
						_record(action,role,t)
					hands.cancel_action()
			hands.update(0.,false,true,true,true,false,false)
			_record("restored",role,0.)
			if not hands.hand_node("L").skeleton.get_bone_pose_position(hands.hand_node("L")._forearm).is_zero_approx():
				push_error("Wrist translation remained after watch")
				quit(1)
				return
	output.close()
	print(samples," wrist samples")
	hands.free()
	camera.free()
	quit()
