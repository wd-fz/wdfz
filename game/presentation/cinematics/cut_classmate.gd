extends RefCounted
## A single rig sits, leans forward and stands. All poses and the moving chair
## are evaluated from the cut clock, including when the archive seeks backwards.
var actor: OtherworldFigure
var seat: Vector3
var rig: Skeleton3D
var chair: Array[Dictionary] = []
var _joints: Dictionary[StringName, int] = {}
var _last := -1.0


func _init(person: OtherworldFigure) -> void:
	actor = person
	seat = actor.position
	rig = actor.find_child("Skeleton3D",true,false) as Skeleton3D
	if rig != null:
		for i in rig.get_bone_count():
			_joints[rig.get_bone_name(i)] = i


## The model carries several materials per chair in separate private batches.
## Match their origins to the same seating grid as the cast, never to mesh names.
static func bind_chairs(model: Node3D, pupils: Array) -> void:
	var by_seat := {}
	for pupil in pupils:
		by_seat[pupil.seat.snappedf(.01)] = pupil
	for batch: MultiMeshInstance3D in model.find_children("*","MultiMeshInstance3D",true,false):
		for i in batch.multimesh.instance_count:
			var home := CampusPreview.instance_transform(batch,i)
			var pupil: Variant = by_seat.get(home.origin.snappedf(.01))
			if pupil != null:
				pupil.chair.append({"mesh":batch.multimesh,"index":i,"home":home})


func sample(u: float) -> void:
	if is_equal_approx(u,_last): return
	_last = u
	# There is only 12 cm between the backrest and the next desk.
	var slide := smoothstep(.02,.48,u)*.105
	for part: Dictionary in chair:
		var home: Transform3D = part.home
		(part.mesh as MultiMesh).set_instance_transform(part.index,home.translated(Vector3.RIGHT*slide))
	if rig == null or not _joints.has(&"Hips"): return
	var rise := smoothstep(.18,.93,u)
	var reach := sin(PI*smoothstep(.02,.79,u))
	var bent := 1.-rise
	var hip := rig.get_bone_rest(_joints[&"Hips"]).origin
	hip.y = lerpf(.505,hip.y,rise)
	hip.z += slide*bent - .081*reach
	rig.set_bone_pose_position(_joints[&"Hips"],hip)
	var lean := .084*bent + .32*reach
	_pose(&"Spine",-lean)
	_pose(&"Neck",lean*.73)
	# Solve in the sagittal plane. The ankle stays on the floor as the
	# pupil draws both feet under the seat and straightens the knees.
	for side: String in ["L","R"]:
		var shin := _rest("Foot"+side)
		var thigh := _rest("Knee"+side)
		var a := Vector2(thigh.z,thigh.y).length()
		var b := Vector2(shin.z,shin.y).length()
		if a*b < .001: continue
		var h := .264*(1.-smoothstep(.02,.61,u)) + hip.z - thigh.z - shin.z
		var d := hip.y + _rest("Thigh"+side).y - .080
		var span := clampf(Vector2(h,d).length(),absf(a-b)+.00001,a+b)
		var axis := atan2(h,d)
		var upper := axis+acos(clampf((span*span+a*a-b*b)/(2.*span*a),-1.,1.))-atan2(-thigh.z,-thigh.y)
		var lower := axis-acos(clampf((span*span+b*b-a*a)/(2.*span*b),-1.,1.))-atan2(-shin.z,-shin.y)
		_pose("Thigh"+side,upper)
		_pose("Knee"+side,lower-upper)
		_pose("Foot"+side,-lower)
		# Withdraw the forearms from beneath the shelf before the body rises.
		var pull := smoothstep(.03,.42,u)
		var swing := .07 - .43*pull + .36*smoothstep(.55,.9,u)
		var forearm := 1.21 - 1.13*smoothstep(.07,.49,u)
		_pose("Arm"+side,lean+swing,.058 if side=="L" else -.058)
		_pose("Elbow"+side,forearm-swing)


func _rest(joint: StringName) -> Vector3:
	return rig.get_bone_rest(_joints[joint]).origin if _joints.has(joint) else Vector3.ZERO


func _pose(joint: StringName, x: float, z := 0.) -> void:
	if _joints.has(joint):
		rig.set_bone_pose_rotation(_joints[joint],Quaternion.from_euler(Vector3(x,0,z)))
