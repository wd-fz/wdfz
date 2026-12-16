extends RefCounted
## Walk and idle plant the shoe on their own. During a crossfade the knee
## straightens in an arc while the hips translate linearly, sinking the foot.
## Adjust only the imported model. The world transform stays on its AI route.

var _mesh: Node3D
var _rig: Skeleton3D
var _left := -1
var _right := -1
var _contacts := PackedVector3Array()
var _clip := ""
var _settled := true


func _init(model: Node3D, rig: Skeleton3D) -> void:
	_mesh = model
	_rig = rig
	var figure := model.get_node_or_null("Figure")
	if not figure: return
	var extras: Dictionary = figure.get_meta("extras", {})
	_left = rig.find_bone("FootL")
	_right = rig.find_bone("FootR")
	if _left < 0 or _right < 0: return
	for p: Array in extras.get("sole_contacts", []):
		_contacts.append(Vector3(p[0], p[1], p[2]))


func reset() -> void:
	if _clip.is_empty(): return
	_mesh.position.y = 0.0
	_clip = ""
	_settled = true


func place(player: AnimationPlayer) -> void:
	if not player or _contacts.is_empty(): return
	var clip := player.current_animation
	if clip != _clip:
		_clip = clip
		_settled = false
	if _settled: return
	if clip.is_empty():
		_mesh.position.y = 0.0
		_settled = true
		return
	var left := _rig.get_bone_global_pose(_left)
	var right := _rig.get_bone_global_pose(_right)
	# The right outsole mirrors the left in the foot's local space.
	var ly := left.basis.transposed().y
	var ry := right.basis.transposed().y
	ry.x = -ry.x
	var lowest := INF
	for p in _contacts:
		lowest = minf(lowest, left.origin.y + ly.dot(p))
		lowest = minf(lowest, right.origin.y + ry.dot(p))
	# A single long frame can span a whole blend. Wait for a planted foot
	# before retiring the correction, even if the clip clock ran past it.
	if player.current_animation_position >= .16 and lowest >= 0.0 and lowest <= .0014:
		_mesh.position.y = 0.0
		_settled = true
	else:
		_mesh.position.y = (.0001 - lowest) * _mesh.scale.y
