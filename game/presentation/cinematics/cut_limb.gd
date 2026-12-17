extends RefCounted
## Pose two connected bones in skeleton space. Both segment lengths and
## the end bone's basis come from this costume, including the small rig.
static func reach(rig: Skeleton3D, first: int, joint: int, end: int, goal: Vector3, pole: Vector3, tip: Basis) -> void:
	var start := rig.get_bone_global_pose(first)
	var hinge := rig.get_bone_global_pose(joint)
	var finish := rig.get_bone_global_pose(end)
	var a := hinge.origin-start.origin
	var b := finish.origin-hinge.origin
	var upper := a.length()
	var lower := b.length()
	var delta := goal-start.origin
	if minf(upper,lower)<.0005 or delta.is_zero_approx(): return
	var axis := delta.normalized()
	var reach_len := clampf(delta.length(),absf(upper-lower)+.0001,upper+lower-.0001)
	var along := (upper*upper-lower*lower+reach_len*reach_len)/(2.*reach_len)
	var out := pole.slide(axis).normalized()
	if out.is_zero_approx(): out = a.slide(axis).normalized()
	if out.is_zero_approx(): return
	var new_a := axis*along+out*sqrt(maxf(0.,upper*upper-along*along))
	var new_b := axis*reach_len-new_a
	orient(rig,first,Basis(Quaternion(a.normalized(),new_a.normalized()))*start.basis)
	hinge = rig.get_bone_global_pose(joint)
	b = rig.get_bone_global_pose(end).origin-hinge.origin
	orient(rig,joint,Basis(Quaternion(b.normalized(),new_b.normalized()))*hinge.basis)
	orient(rig,end,tip)


static func orient(rig: Skeleton3D, index: int, basis: Basis) -> void:
	var parent := rig.get_bone_parent(index)
	if parent>=0: basis = rig.get_bone_global_pose(parent).basis.inverse()*basis
	rig.set_bone_pose_rotation(index,basis.orthonormalized().get_rotation_quaternion())


static func reset(rig: Skeleton3D, joints: PackedInt32Array) -> void:
	for j in joints:
		if j>=0: rig.reset_bone_pose(j)


static func leg(rig: Skeleton3D, side: String) -> PackedInt32Array:
	return PackedInt32Array([rig.find_bone("Thigh"+side),rig.find_bone("Knee"+side),
		rig.find_bone("Foot"+side),rig.find_bone("Toe"+side)])


static func tread(rig: Skeleton3D, chain: PackedInt32Array, lift: float) -> void:
	reset(rig,chain)
	if lift<.0001 or chain.has(-1): return
	var ankle := rig.get_bone_global_pose(chain[2])
	var stride := (rig.get_bone_global_pose(chain[0]).origin-ankle.origin).length()
	var offset := Vector3(0.,.194,-.117)*lift*stride
	# Toe tips down slightly at the top. Return the sole to level
	# before contact, while the other shoe stays on its rest mark.
	var tip := Basis(Vector3.RIGHT,-.21*lift*lift)*ankle.basis
	reach(rig,chain[0],chain[1],chain[2],ankle.origin+offset,Vector3.FORWARD,tip)
