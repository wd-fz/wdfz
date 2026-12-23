class_name StudentAvatar
extends Node3D
## The lobby and both game views use the same skinned asset and in-place clips.
const LOCOMOTION := ["idle", "walk", "run", "back", "left", "right", "turn_left", "turn_right", "limp"]
const PROP_BITS := [1, 2, 4]
# Angles relative to the seated rest, in degrees. Each arm uses
# elevation, sweep, elbow flex and palm roll, then both fingertip tilts.
const WRAP := {
	"lin": [Vector4(19.73, 13.65, -16.06, .40), Vector4(10.45, 18.65, 12.05, 40.5), -6.73, 34.96],
	"shen": [Vector4(7.4, 21.54, 2.56, -15.36), Vector4(14.83, 20.01, 8.03, 1.7), 5.26, 15.77],
	"qiao": [Vector4(20.41, 8.97, -18., 1.99), Vector4(12.12, 23.9, 9.62, 45.), -9.69, 35.],
}
static var _torch_aim := Basis(Vector3.RIGHT, 1.52) * Basis(Vector3.UP, .36556)

# R04 has a separate wrist and a single curl axis. Keep the grip relative to
# the palm and mirror it if the phone changes hands. Angles are in degrees.
const HANDLES := {
	1: [Vector3(41.872, -106.283, -18.475), Vector3(-15.271, 12.054, -1.090), Vector3(20.093, -19.763, 13.694)],
	2: [Vector3(36.036, -85.919, -4.244), Vector3(-93.960, -4.243, 0.310), Vector3(-6.668, 1.547, -64.186)],
	4: [Vector3(34.59, -102.54, -8.92), Vector3(-78.407, -76.51, -109.92), 24.32],
}
const SLIM_PHONE := [Vector3(30.63, -97.51, -4.21), Vector3(19.663, -80.32, 150.89), 25.0]

const COAT_GRIPS := {
	1: [Vector3(56.205, -91.466, -22.295), Vector3(53.269, -11.677, 2.944), Vector3(11.465, 23.354, 57.414), Vector3(-8.829, -8.854, 0.391)],
	2: [Vector3(51.733, -88.255, -12.774), Vector3(-117.189, -15.034, 9.164), Vector3(6.070, -13.065, -56.951)],
	4: [Vector3(54.11, -104.17, -6.88), Vector3(152.54, -78.76, 4.59), 4.00],
	5: [Vector3(42.18, -105.88, -12.11), Vector3(-144.64, -69.59, -50.67), 4.00],
}

const SPORT_GRIPS := {
	1: [Vector3(34.211, -89.088, -38.322), Vector3(51.354, 2.390, -11.792), Vector3(24.163, 15.763, 51.575), Vector3(-8.751, -8.863, 8.882)],
	2: [Vector3(30.729, -75.877, -31.318), Vector3(-113.092, -5.433, -7.558), Vector3(20.638, -20.135, -63.145)],
	4: [Vector3(44.62, -106.71, -35.79), Vector3(-179.02, -73.90, -5.54), 30.99],
	5: [Vector3(39.68, -115.19, -29.17), Vector3(-169.94, -71.82, -10.82), 24.27],
	6: [Vector3(38.81, -104.90, -21.05), Vector3(154.18, -64.47, 16.36), 18.11],
	7: [Vector3(35.90, -96.44, -27.41), Vector3(156.58, -64.42, 15.55), 21.16],
}

# Shared meshes stay inside the old primitive budgets.
const LIGHT := {
	1: preload("res://assets/campus/hands/compact/torch.tres"),
	2: preload("res://assets/campus/hands/compact/umbrella.tres"),
	4: preload("res://assets/campus/hands/compact/phone.tres"),
}


var character := ""
var _model_key := ""
var animation: AnimationPlayer
var skeleton: Skeleton3D
var clip := ""
var _goal := ""
# Keep the packed rig alive only while the avatar uses it. Another pupil
# can then share the import without sharing animations or skin poses.
var _source: PackedScene
var _model: Node3D
var _reading_book: Node3D
var _props := {}
var _prop_detail := -1
var _bones := {}
var _upper_tracks := {}
var _is_player := false
var _upper_action := ""
var _upper_time := 0.0
var _desk_release := 0.0
var _desk_phase := 0.0
var _desk_last := ""
var _slump := -1.0


func dress(id: String) -> void:
	id = StudentCast.resolve(id)
	_load_actor(id, float(StudentCast.PEOPLE[id]["height"]))


func dress_classmate(seat: int) -> void:
	_load_actor("class_boy" if seat % 2 == 0 else "class_girl", .96 + .016 * float(seat * 7 % 6))


func dress_teacher() -> void:
	_load_actor("teacher", 1.04)


func _load_actor(id: String, height: float) -> void:
	var base := "cast/%s" % id
	var key := CampusData.actor_key(base)
	if id == character and key == _model_key and _model != null: return
	_model_key = key
	if _model != null:
		remove_child(_model)
		_model.queue_free()
	_props.clear()
	_bones.clear()
	_upper_tracks.clear()
	_upper_action = ""
	_desk_last = ""
	_slump = -1.0
	character = id
	_is_player = id in ["lin", "shen", "qiao", "xu"]
	_reading_book = null
	animation = null
	skeleton = null
	_source = CampusData.actor_scene(base)
	_model = _source.instantiate() as Node3D if _source != null else null
	if _model == null: return
	for part: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		RenderMaterials.apply_character_palette(part.mesh)
	if id == "teacher":
		_reading_book = _model.find_child("ReadingBook", true, false) as Node3D
		if _reading_book != null: _reading_book.hide()
	add_child(_model)
	_model.scale = Vector3.ONE * height
	animation = _model.get_node_or_null("AnimationPlayer")
	var rigs := _model.find_children("*", "Skeleton3D", true, false)
	if animation == null or rigs.is_empty():
		CampusEntryLog.resource_issue("人物缺少动画或骨架 · " + id)
		animation = null
		return
	animation.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	if _reading_book != null: _bind_reader()
	# glTF omits tracks that stay at rest. Fade those joints back too so
	# a previous raised knee cannot outlive the matching skirt motion.
	if _is_player: animation.deterministic = true
	skeleton = rigs[0]
	for i in skeleton.get_bone_count(): _bones[skeleton.get_bone_name(i)] = i
	_goal = ""
	clip = ""


## The opening seeks the clip directly. Set the gaze and the book on the same
## signal so classrooms and cinematics can also share the unmodified mesh.
func _bind_reader() -> void:
	var eyes: BaseMaterial3D
	var glance := Vector3.ZERO
	for instance: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		if instance.mesh == null: continue
		for index in instance.mesh.get_surface_count():
			var source := instance.mesh.surface_get_material(index) as BaseMaterial3D
			if source == null: continue
			var extras: Variant = source.get_meta(&"extras", {})
			if not extras is Dictionary: continue
			var shift: Variant = extras.get("wdfz_read_gaze")
			if not shift is Array or shift.size() != 2: continue
			eyes = source.duplicate() as BaseMaterial3D
			glance = Vector3(float(shift[0]), float(shift[1]), 0)
			RenderMaterials.set_surface_override(instance, index, eyes)
			break
		if eyes != null: break
	var book := _reading_book
	animation.animation_started.connect(func(action: StringName) -> void:
		clip = action
		_goal = action
		book.visible = action == &"read"
		if eyes != null: eyes.uv1_offset = glance if book.visible else Vector3.ZERO
	)


static func locomotion(local_motion: Vector3, moving: bool, running: bool, turning: float = 0.0) -> String:
	if not moving:
		if absf(turning) > 0.55: return "turn_left" if turning > 0.0 else "turn_right"
		return "idle"
	if absf(local_motion.x) > absf(local_motion.z) * 1.25: return "right" if local_motion.x > 0 else "left"
	if local_motion.z > 0.015: return "back"
	return "run" if running else "walk"


func advance(action: String, dt: float, pace: float = 1.0, gear: int = 0, pitch: float = 0.0, upper_action: String = "", head_yaw: float = 0.0, down_in_seat: bool = false) -> void:
	if animation == null: return
	if character == "teacher" and action == "idle": action = "speak"
	if action == "idle" and gear & 1: action = "torch"
	if action != _goal:
		var next := action
		var typing := _is_player and _goal == "type"
		_slump = -1.0
		if _is_player and action == "down" and (down_in_seat or _goal == "sit" or typing):
			next = "sit"
			_slump = 0.0
		elif action == "sit" and not _goal.is_empty() and _goal != "ride" and not typing:
			next = "sit_down"
		elif (_goal == "sit" or typing) and (action in LOCOMOTION or action == "torch" or (_is_player and action in ["crouch", "vault"])):
			next = "stand_up"
		elif action == "down" and not _goal.is_empty(): next = "collapse"
		_goal = action
		_play(next)
	animation.speed_scale = clampf(pace, 0.52, 1.8) if clip in LOCOMOTION and clip != "idle" else 1.0
	animation.advance(dt)
	# A snapshot may still carry the last item and look direction after a
	# fall. Leave the baked arm and head contact poses in control on the ground.
	if _is_player and action == "down":
		gear = 0
		pitch = 0.0
		head_yaw = 0.0
		upper_action = ""
	if _slump >= 0.0:
		_slump += dt
		pitch = -smoothstep(0.0, .42, _slump)
		head_yaw = -.24 * smoothstep(.12, .52, _slump)
	elif clip != _goal and not animation.is_playing():
		_play(_goal)
	if upper_action != _upper_action:
		_upper_time = 0
		_upper_action = upper_action
	if upper_action != "":
		_upper_body(upper_action, dt)
	elif _desk_last != "":
		_desk_release = maxf(0.0, _desk_release - dt / .16)
		_desk_action(_desk_last, _desk_phase, _desk_release)
		if _desk_release == 0: _desk_last = ""
	# The runtime look offsets the baked head pose. The animation samples it
	# anew on every advance, including a zero-delta initial placement.
	var head := skeleton.find_bone(&"Head")
	if head < 0: return
	var aim := Quaternion(Vector3.UP, clampf(head_yaw, -1.0, 1.0)) * Quaternion(Vector3.RIGHT, clampf(pitch * .64, -.65, .65))
	var turn := skeleton.get_bone_pose_rotation(head) * aim
	skeleton.set_bone_pose_rotation(head, turn)
	if character == "xu":
		# Float the skull along the neck arc. Always start at the bind pose,
		# including a zero-delta update. Leave the camera and aim untouched.
		var axis := turn * Vector3.UP
		var support := Vector3(.034 * axis.x, .038 * (1.0 - axis.y), .034 * axis.z)
		skeleton.set_bone_pose_position(head, skeleton.get_bone_rest(head).origin + support)
	if gear != 0 or not _props.is_empty(): _equipment(gear)


func _play(action: String) -> void:
	var blend := 0.13 if not clip.is_empty() else 0.0
	# The bound book must enter on its supported two-hand pose.
	if _reading_book != null and action == "read": blend = 0.0
	# The seat anchor switches immediately. Both transition endpoints
	# match the seated loop. Crossfading from a stride or the reset pose
	# would put the previous knee inside the chair.
	if _is_player:
		if action in ["sit_down", "stand_up"] or (action == "sit" and clip == "sit_down"):
			blend = 0.0
		# Both seated clips key the hips. Normalize a partial blend between
		# them so the rest pose cannot pull the feet through the floor.
		animation.deterministic = not (action in ["type", "sit"] and clip in ["type", "sit"])
	_desk_last = ""
	clip = action
	animation.play(action, blend)
	animation.advance(0.0)


## Preserve the feet's walk or seat pose while a hand operates a door, book or terminal.
func _upper_body(action: String, dt: float) -> void:
	if _is_player and clip == "sit_down": return
	var take := animation.get_animation(action)
	if take == null: return
	if not _upper_tracks.has(action):
		var tracks := {}
		for i in take.get_track_count():
			if take.track_get_type(i) != Animation.TYPE_ROTATION_3D: continue
			var path := take.track_get_path(i)
			if path.get_subname_count() != 1: continue
			var bone := path.get_subname(0)
			if bone in [&"Chest",&"Head",&"ArmL",&"ArmR",&"ElbowL",&"ElbowR",&"HandL",&"HandR"]:
				tracks[i] = _bones[bone]
			elif _is_player and action == "bandage" and character != "xu" and bone in [&"FingersL", &"FingersR"]:
				tracks[i] = _bones[bone]
		_upper_tracks[action] = tracks
	_upper_time += dt
	var at := minf(_upper_time,take.length) if take.loop_mode == Animation.LOOP_NONE else fmod(_upper_time,take.length)
	var weight := minf(_upper_time/.1,1.0)
	# Keep a resting hand on the desk. A reach blends out of the seated
	# track, peaks over the tabletop and returns to the same wrist pose.
	var seated := _is_player and clip == "sit"
	var reaching := seated and action in ["interact", "speak"]
	var reach := 0.0
	if reaching and action == "interact":
		var phase := at / take.length
		reach = smoothstep(0.24, 0.42, minf(phase, 1.0 - phase))
		weight *= reach
	var desk := seated and character != "xu"
	if desk:
		_desk_release = minf(1.0, _upper_time / .16)
		_desk_phase = at / take.length
		_desk_last = action
		_desk_action(action, _desk_phase, _desk_release)
	for t: int in _upper_tracks[action]:
		var b: int = _upper_tracks[action][t]
		if desk and b != _bones[&"Head"]: continue
		if reaching and (b == _bones[&"Chest"] or b == _bones[&"ArmL"]
				or b == _bones[&"ElbowL"] or b == _bones[&"HandL"]):
			continue
		var target := take.rotation_track_interpolate(t,at)
		if seated and (b == _bones[&"ElbowL"] or b == _bones[&"ElbowR"]):
			if action == "interact":
				target *= Quaternion(Vector3.RIGHT, deg_to_rad(lerpf(49.0, 17.0, reach)))
			elif action in ["bandage", "search"]:
				var lift := maxf(0.0, deg_to_rad(42.0) - target.get_euler(EULER_ORDER_ZYX).x)
				target *= Quaternion(Vector3.RIGHT, lift)
		var influence := weight
		if character == "shen" and clip == "run" and b == _bones[&"Chest"]:
			influence *= .16
		var initial := skeleton.get_bone_pose_rotation(b)
		var adjusted := initial.slerp(target, influence)
		if action == "bandage" and _is_player and character != "xu" and not desk:
			var ready := target
			if b == _bones[&"ArmL"]:
				ready = Quaternion(Vector3.BACK, .34) * Quaternion(Vector3.RIGHT, .61)
			elif b == _bones[&"ArmR"]:
				ready = Quaternion(Vector3.BACK, -.31) * Quaternion(Vector3.RIGHT, .94)
			elif b == _bones[&"ElbowR"]:
				ready = Quaternion(Vector3.RIGHT, 1.58)
			var raise := smoothstep(0.0, .135, _upper_time)
			var press := smoothstep(.135, .31, _upper_time)
			adjusted = initial.slerp(ready, raise).slerp(target, press)
			if b == _bones[&"ArmR"]:
				adjusted = Quaternion(Vector3.RIGHT, .16 * sin(PI * press)) * adjusted
		skeleton.set_bone_pose_rotation(b, adjusted)


# The tabletop stays fixed in the seat's coordinate frame. Work from the
# actor's resting elbows, already tailored to their height and sleeve length.
func _desk_action(action: String, phase: float, amount: float) -> void:
	for side: String in ["L", "R"]:
		var left := side == "L"
		var s := 1.0 if left else -1.0
		var rise := 0.0
		var sweep := 0.0
		var fold := 0.0
		var roll := 0.0
		var tip := 0.0
		var arc := 0.0
		var cycle := sin(TAU * phase)
		match action:
			"search":
				rise = 14.0 + s * cycle * 9.0
				fold = -rise * .79
				sweep = 2.0 + s * cos(TAU * phase) * 4.0
			"interact":
				if left: continue
				rise = 23.0 * smoothstep(.02, .40, minf(phase, 1.0 - phase))
				fold = -rise * .91
				sweep = rise * .22
			"read":
				rise = 1.8
				fold = 26.0 + cycle * .7
				sweep = .65
				roll = -29.0
			"bandage":
				var wrap: Array = WRAP[character]
				var arm_pose: Vector4 = wrap[0 if left else 1]
				rise = arm_pose.x
				sweep = arm_pose.y
				fold = arm_pose.z
				roll = arm_pose.w
				tip = wrap[2 if left else 3]
				if not left:
					rise += .55 * (1.0 - cos(TAU * phase))
					sweep += 2.45 * cycle
					roll += 4.3 * cycle
					arc = deg_to_rad(9.0) * sin(PI * amount)
			"speak":
				if left: continue
				rise = 6.0 + cycle * 3.0
				sweep = -8.0
				fold = 14.0 - cycle * 4.0
				roll = -25.0
			_:
				return
		var arm: int = _bones["Arm" + side]
		var elbow: int = _bones["Elbow" + side]
		var hand: int = _bones["Hand" + side]
		var angle := amount * PI / 180.0
		var swing := Quaternion(Vector3.UP, s * sweep * angle) * Quaternion(Vector3.RIGHT, rise * angle)
		skeleton.set_bone_pose_rotation(arm, Quaternion(Vector3.RIGHT, arc) * swing * skeleton.get_bone_pose_rotation(arm))
		skeleton.set_bone_pose_rotation(elbow, skeleton.get_bone_pose_rotation(elbow) * Quaternion(Vector3.RIGHT, fold * angle))
		skeleton.set_bone_pose_rotation(hand, skeleton.get_bone_pose_rotation(hand) * Quaternion(Vector3.UP, s * roll * angle) * Quaternion(Vector3.RIGHT, tip * angle))


func _equipment(mask: int) -> void:
	if _is_player and character != "xu" and not mask & 1 and _props.has(1) and _props[1].visible:
		var digit: int = _bones["FingersR"]
		skeleton.set_bone_pose_position(digit, skeleton.get_bone_rest(digit).origin)
	if _prop_detail != CampusData.selected_model_detail:
		for old: BoneAttachment3D in _props.values():
			old.free()
		_props.clear()
		_prop_detail = CampusData.selected_model_detail
	for bit: int in PROP_BITS:
		var on := (mask & bit) != 0
		var side := "L" if bit == 2 or (bit == 4 and not mask & 2) else "R"
		var fresh := on and not _props.has(bit)
		if fresh:
			var mount := BoneAttachment3D.new()
			mount.bone_name = "Hand" + side
			skeleton.add_child(mount)
			mount.add_child(_prop(bit))
			_props[bit] = mount
		if not _props.has(bit): continue
		var attachment: BoneAttachment3D = _props[bit]
		attachment.visible = on
		if not on: continue
		if attachment.bone_name != "Hand" + side:
			attachment.bone_name = "Hand" + side
			fresh = true
		if _is_player:
			_grip(bit, side, attachment.get_child(0), fresh)
			continue
		if _goal in LOCOMOTION or _goal == "sit" or (_goal == "torch" and bit != 1):
			var bend := 1.5 if bit == 4 else 1.25 if bit == 2 else 0.50
			skeleton.set_bone_pose_rotation(_bones["Arm"+side], Quaternion(Vector3.RIGHT, 0.55))
			skeleton.set_bone_pose_rotation(_bones["Elbow"+side], Quaternion(Vector3.RIGHT, bend))
		if bit == 2:
			var umbrella: Node3D = attachment.get_child(0)
			umbrella.basis = skeleton.get_bone_global_pose(_bones[attachment.bone_name]).basis.inverse()


func _grip(bit: int, side: String, prop: Node3D, fresh: bool) -> void:
	var s := 1.0 if side == "R" else -1.0
	var slim := bit == 4 and (prop.get_child(0) as MeshInstance3D).mesh == LIGHT[4]
	# 4/5 are regular and compact phones. The sports rig has separate
	# right-hand targets (6/7) when the left hand holds an umbrella.
	var key := bit + int(slim)
	var sport := character == "qiao"
	var fit: Array
	if sport:
		fit = SPORT_GRIPS[key + (2 if bit == 4 and side == "R" else 0)]
	elif character == "xu":
		fit = SLIM_PHONE if slim else HANDLES[bit]
	else:
		fit = COAT_GRIPS[key]
	if fresh:
		var angles: Vector3 = fit[1] * Vector3(1, s, s)
		prop.basis = Basis.from_euler(angles * (PI / 180.0), EULER_ORDER_ZYX)
		prop.position = fit[0] * Vector3(s, 1, 1) * .001
	var elbow: int = _bones["Elbow" + side]
	var hand: int = _bones["Hand" + side]
	var arm: int = _bones["Arm" + side]
	var shoulder := .55
	var bend := 1.31
	if bit == 2:
		shoulder = .685 if character == "xu" else .865
		bend = 1.54 if character == "xu" else 1.72
	elif bit == 4:
		shoulder = .63 if character == "xu" else (.835 if character == "shen" else .692)
		bend = 1.465 if character == "shen" else 1.55
	var upper := Quaternion(Vector3.RIGHT, shoulder)
	var forearm := Quaternion(Vector3.RIGHT, bend)
	if bit == 1 and character != "xu":
		var a := Vector3(32.49, -13.39, -63.48) if sport else Vector3(32.84, -20.26, -59.58)
		var e := Vector3(69.78, 1.11, 52.95) if sport else Vector3(71.01, 17.05, 62.28)
		upper = Quaternion(Vector3.RIGHT,.303) * _local_angles(a)
		forearm = _local_angles(e)
	if character != "xu":
		var clavicle := skeleton.get_bone_global_pose(_bones["Clavicle" + side]).basis
		var tilt := clampf(-clavicle.get_euler(EULER_ORDER_ZYX).x - (.077 if bit == 2 else .061), -.1, .55)
		upper = Quaternion(Vector3.RIGHT, tilt) * upper
	skeleton.set_bone_pose_rotation(arm, upper)
	skeleton.set_bone_pose_rotation(elbow, forearm)
	var wrist := Quaternion.IDENTITY
	if bit == 4:
		# Keep the earpiece up and the screen facing the eyes.
		var lift := .053 if character == "xu" else (-.01 if sport else -.12)
		var yaw := (.93 if side == "L" else .66) if sport else 1.085
		wrist = Quaternion(Vector3.RIGHT, lift) * Quaternion(Vector3.UP, yaw * s) * Quaternion(Vector3.BACK, .100 * s)
	else:
		var level := _torch_aim if bit == 1 else Basis.IDENTITY
		if bit == 1 and character != "xu":
			level = Basis(Vector3.RIGHT, 1.52) * Basis(Vector3.UP, deg_to_rad(-10.0 if not sport else -11.0))
		wrist = (skeleton.get_bone_global_pose(elbow).basis.inverse() * level * prop.basis.transposed()).get_rotation_quaternion()
	skeleton.set_bone_pose_rotation(hand, wrist)
	# Tool grasps use the complete local digit rotation. Only the two
	# longer rigs also need a base offset, reset in _equipment on release.
	if bit != 4:
		var digit: int = _bones["Fingers" + side]
		skeleton.set_bone_pose_rotation(digit, _local_angles(fit[2]))
		if fit.size() == 4:
			var offset: Vector3 = fit[3]
			skeleton.set_bone_pose_position(digit, skeleton.get_bone_rest(digit).origin + offset * .001)
		return
	var curl := Vector3.BACK
	if sport:
		curl = Vector3.BACK.rotated(Vector3.UP, deg_to_rad(30.7 if side == "R" else -19.9))
	skeleton.set_bone_pose_rotation(_bones["Fingers" + side], Quaternion(curl, deg_to_rad(fit[2]) * s))


# Same local XYZ convention as the offline wrist fits.
static func _local_angles(degrees: Vector3) -> Quaternion:
	return Basis.from_euler(degrees * (PI / 180.0), EULER_ORDER_ZYX).get_rotation_quaternion()


static func _prop(bit: int) -> Node3D:
	var root := Node3D.new()
	root.position = Vector3(0, -.045, -.018)
	# The world avatar holds the same accessory as the first-person hands.
	# Its grip is centred at the hand bone, with the torch pointing along -Y.
	const PROPS := "res://assets/campus/hands/gesture_objects.glb"
	if not CampusData.extended_model_path(PROPS, CampusData.selected_model_detail).is_empty():
		var id := "torch" if bit == 1 else "phone" if bit == 4 else "open_umbrella"
		var item := SchoolObjectModels.make(id, PROPS)
		if item.mesh != null:
			if bit == 1:
				item.rotation.x = -PI/2
				item.position.z = .04
			elif bit == 4:
				item.rotation.x = PI/2 + .35
				item.position = -item.basis.y * .006
			else:
				item.position.y = .012
			root.add_child(item)
			return root
		item.free()
	var mesh := MeshInstance3D.new()
	mesh.mesh = LIGHT[bit]
	if bit == 4: mesh.rotation.x = .35
	root.add_child(mesh)
	return root
