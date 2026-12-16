class_name StudentAvatar
extends Node3D
## The lobby and both game views use the same skinned asset and in-place clips.
const LOCOMOTION := ["idle", "walk", "run", "back", "left", "right", "turn_left", "turn_right", "limp"]
const PROP_BITS := [1, 2, 4]
static var _torch_aim := Basis(Vector3.RIGHT, 1.52) * Basis(Vector3.UP, .51)

# R04 has a separate wrist and a single curl axis. Keep the grip relative to
# the palm and mirror it if the phone changes hands. Angles are in degrees.
const HANDLES := {
	1: [[Vector3(41.87, -116.64, -4.52), Vector3(-13.69, -3.90, -3.25), 8.0],
		[Vector3(33.77, -115.72, -6.53), Vector3(-15.99, -1.70, -1.16), 8.0]],
	2: [[Vector3(11.04, -80.39, -4.06), Vector3(-104.72, -2.29, 1.87), 64.0],
		[Vector3(12.10, -80.60, -6.40), Vector3(-105.23, 4.4, -1.33), 56.11]],
	4: [[Vector3(30.63, -97.51, -4.21), Vector3(19.663, -80.32, 150.89), 25.0],
		[Vector3(34.59, -102.54, -8.92), Vector3(-78.407, -76.51, -109.92), 24.32]]
}


var character := ""
var _model_key := ""
var animation: AnimationPlayer
var skeleton: Skeleton3D
var clip := ""
var _goal := ""
var _model: Node3D
var _reading_book: Node3D
var _props := {}
var _prop_detail := -1
var _bones := {}
var _upper_tracks := {}
var _upper_action := ""
var _upper_time := 0.0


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
	character = id
	_reading_book = null
	animation = null
	skeleton = null
	var scene := CampusData.actor_scene(base)
	_model = scene.instantiate() as Node3D if scene != null else null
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
	# glTF omits tracks that stay at rest. Fade those joints back too so
	# a previous raised knee cannot outlive the matching skirt motion.
	if character == "xu": animation.deterministic = true
	skeleton = rigs[0]
	for i in skeleton.get_bone_count(): _bones[skeleton.get_bone_name(i)] = i
	_goal = ""
	clip = ""


static func locomotion(local_motion: Vector3, moving: bool, running: bool, turning: float = 0.0) -> String:
	if not moving:
		if absf(turning) > 0.55: return "turn_left" if turning > 0.0 else "turn_right"
		return "idle"
	if absf(local_motion.x) > absf(local_motion.z) * 1.25: return "right" if local_motion.x > 0 else "left"
	if local_motion.z > 0.015: return "back"
	return "run" if running else "walk"


func advance(action: String, dt: float, pace: float = 1.0, gear: int = 0, pitch: float = 0.0, upper_action: String = "", head_yaw: float = 0.0) -> void:
	if animation == null: return
	if _reading_book != null: _reading_book.visible = action == "read"
	if action == "idle" and gear & 1: action = "torch"
	if action != _goal:
		var next := action
		var typing := character == "xu" and _goal == "type"
		if action == "sit" and not _goal.is_empty() and _goal != "ride" and not typing:
			next = "sit_down"
		elif (_goal == "sit" or typing) and (action in LOCOMOTION or action == "torch"):
			next = "stand_up"
		elif action == "down" and not _goal.is_empty(): next = "collapse"
		_goal = action
		_play(next)
	animation.speed_scale = clampf(pace, 0.52, 1.8) if clip in LOCOMOTION and clip != "idle" else 1.0
	animation.advance(dt)
	if clip != _goal and not animation.is_playing(): _play(_goal)
	if upper_action != _upper_action:
		_upper_time = 0
		_upper_action = upper_action
	if upper_action != "": _upper_body(upper_action, dt)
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
	# The seat anchor switches immediately. Both transition endpoints
	# match the seated loop. Crossfading from a stride or the reset pose
	# would put the previous knee inside the chair.
	if character == "xu":
		if action in ["sit_down", "stand_up"] or (action == "sit" and clip == "sit_down"):
			blend = 0.0
		# Both seated clips key the hips. Normalize a partial blend between
		# them so the rest pose cannot pull the feet through the floor.
		animation.deterministic = not (action in ["type", "sit"] and clip in ["type", "sit"])
	clip = action
	animation.play(action, blend)
	animation.advance(0.0)


## Preserve the feet's walk or seat pose while a hand operates a door, book or terminal.
func _upper_body(action: String, dt: float) -> void:
	if character == "xu" and clip == "sit_down": return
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
		_upper_tracks[action] = tracks
	_upper_time += dt
	var at := minf(_upper_time,take.length) if take.loop_mode == Animation.LOOP_NONE else fmod(_upper_time,take.length)
	var weight := minf(_upper_time/.1,1.0)
	# Keep a resting hand on the desk. A reach blends out of the seated
	# track, peaks over the tabletop and returns to the same wrist pose.
	var seated := character == "xu" and clip == "sit"
	var reaching := seated and action in ["interact", "speak"]
	var reach := 0.0
	if reaching and action == "interact":
		var phase := at / take.length
		reach = smoothstep(0.24, 0.42, minf(phase, 1.0 - phase))
		weight *= reach
	for t: int in _upper_tracks[action]:
		var b: int = _upper_tracks[action][t]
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
		skeleton.set_bone_pose_rotation(b,skeleton.get_bone_pose_rotation(b).slerp(target,weight))


func _equipment(mask: int) -> void:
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
		if character == "xu":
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
	var detailed := (prop.get_child(0) as MeshInstance3D).mesh is ArrayMesh
	var fit: Array = HANDLES[bit][int(detailed)]
	if fresh:
		var angles: Vector3 = fit[1] * Vector3(1, s, s)
		prop.basis = Basis.from_euler(angles * (PI / 180.0), EULER_ORDER_ZYX)
		prop.position = fit[0] * Vector3(s, 1, 1) * .001
	var elbow: int = _bones["Elbow" + side]
	var hand: int = _bones["Hand" + side]
	var shoulder := .55
	var bend := 1.31
	if bit == 2:
		shoulder = .685
		bend = 1.54
	elif bit == 4:
		shoulder = .63
		bend = 1.55
	skeleton.set_bone_pose_rotation(_bones["Arm" + side], Quaternion(Vector3.RIGHT, shoulder))
	skeleton.set_bone_pose_rotation(elbow, Quaternion(Vector3.RIGHT, bend))
	var wrist := Quaternion.IDENTITY
	if _goal != "down" and bit == 4:
		# Keep the earpiece up and the screen facing the eyes.
		wrist = Quaternion(Vector3.RIGHT, .053) * Quaternion(Vector3.UP, 1.085 * s) * Quaternion(Vector3.BACK, .100 * s)
	elif _goal != "down":
		var level := _torch_aim if bit == 1 else Basis.IDENTITY
		wrist = (skeleton.get_bone_global_pose(elbow).basis.inverse() * level * prop.basis.transposed()).get_rotation_quaternion()
	skeleton.set_bone_pose_rotation(hand, wrist)
	skeleton.set_bone_pose_rotation(_bones["Fingers" + side], Quaternion(Vector3.BACK, deg_to_rad(fit[2]) * s))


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
	var mat := StandardMaterial3D.new()
	mat.roughness = 0.76
	if bit == 4:
		var phone := BoxMesh.new()
		phone.size = Vector3(.067, .132, .009)
		mesh.mesh = phone
		mat.albedo_color = Color("426077")
		mesh.rotation.x = .35
	elif bit == 1:
		var torch := CylinderMesh.new()
		torch.top_radius = .032
		torch.bottom_radius = .021
		torch.height = .165
		torch.radial_segments = 12
		mesh.mesh = torch
		mat.albedo_color = Color("687680")
	else:
		var shaft := CylinderMesh.new()
		shaft.top_radius = .006
		shaft.bottom_radius = .006
		shaft.height = .57
		shaft.radial_segments = 8
		mesh.mesh = shaft
		mesh.position.y = .22
		mat.albedo_color = Color("9caba8")
		var canopy := MeshInstance3D.new()
		var dome := SphereMesh.new()
		dome.radius = .44
		dome.height = .32
		dome.is_hemisphere = true
		dome.radial_segments = 12
		dome.rings = 5
		canopy.mesh = dome
		var cloth := StandardMaterial3D.new()
		cloth.albedo_color = Color("42677b")
		cloth.cull_mode = BaseMaterial3D.CULL_DISABLED
		canopy.material_override = cloth
		canopy.position.y = .50
		root.add_child(canopy)
	mesh.material_override = mat
	root.add_child(mesh)
	return root
