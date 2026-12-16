extends RefCounted
## Two opposite first-person hands in the same coordinate system. One
## wrist is driven by the uniform, the other by the unseen shoulder.
const Rig := preload("res://game/presentation/actors/articulated_hand.gd")
const Limb := preload("res://game/presentation/cinematics/cut_limb.gd")
const Drill := preload("res://game/presentation/cinematics/cut_drill.gd")

# Distance from the wrist origin to the tangent plane of the thenar pad,
# then the five flexion adjustments at the finger pads for each hand mesh.
const FIT := {
	"lin":[.0304,-.0253,.1248,.1051,.0542,.0482],
	"qiao":[.03096,-.0211,.127,.1025,.048,.0379],
	"shen":[.0304,-.0265,.1231,.1032,.0522,.0466],
	"xu":[.03106,-.0182,.1257,.1019,.0455,.0373],
}


class Palm:
	var model: Rig
	var joints := PackedInt32Array()
	var relaxed: Array[Quaternion] = []
	var pressed: Array[Quaternion] = []
	var sleeve: MeshInstance3D
	var cloth := -1
	var covered := StandardMaterial3D.new()


	func _init(parent: Node3D, id: String, side: String) -> void:
		model = HandsView.make_world_hand(id,side) as Rig
		parent.add_child(model)
		if model.skeleton==null: return
		var s := 1. if side=="R" else -1.
		var k: Array = FIT[id]
		var pose: Array[Vector3] = [
			Vector3(.108,.483*s,-.023*s),Vector3(k[1],0,0),Vector3(.013,0,0),
			Vector3(k[2],0,.018*s),Vector3(.044,0,0),Vector3(.032,0,0),
			Vector3(k[3],0,.012*s),Vector3(.035,0,0),Vector3(.022,0,0),
			Vector3(k[4],0,-.013*s),Vector3(.02,0,0),Vector3(.026,0,0),
			Vector3(k[5],0,-.024*s),Vector3(.052,0,0),Vector3(.031,0,0)]
		for i in pose.size():
			var bone := model.skeleton.find_bone("F%d_%d"%[floori(i/3.)+1,i%3+1])
			if bone<0: continue
			joints.append(bone)
			pressed.append(Quaternion.from_euler(pose[i]))
			relaxed.append(model.skeleton.get_bone_pose_rotation(bone))
		# Keep the authored nails, cuffs and watch. The far upper arm
		# already belongs to the walking mesh. Only hide the extra cloth.
		covered.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		covered.albedo_color = Color.TRANSPARENT
		for part: MeshInstance3D in model.find_children("*","MeshInstance3D",true,false):
			part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			for i in part.mesh.get_surface_count():
				var mat := part.mesh.surface_get_material(i)
				if mat!=null and mat.resource_name.replace("_"," ").to_lower()=="school sleeve":
					sleeve = part
					cloth = i


	func pose(worn: bool, amount: float) -> void:
		if sleeve!=null: RenderMaterials.set_surface_override(sleeve,cloth,covered if worn else null)
		for i in joints.size():
			model.skeleton.set_bone_pose_rotation(joints[i],relaxed[i].slerp(pressed[i],amount))


var palms: Array[Palm] = []
var joining := Transform3D.IDENTITY
var depth := 0.
var size := 1.
var actor: Drill.Pupil
var _wrists := PackedInt32Array()


func _init(parent: Node3D, body: Drill.Pupil, id: String) -> void:
	actor = body
	size = HandsView.SIZE[id]
	depth = float(FIT[id][0])*size+.000057
	for side: String in ["R","L"]:
		palms.append(Palm.new(parent,id,side))
		if actor.rig!=null: _wrists.append(actor.rig.find_bone("Hand"+side))


func reset() -> void:
	for bone in _wrists:
		if bone>=0: actor.rig.set_bone_pose_scale(bone,Vector3.ONE)


func sample(seconds: float, middle: Vector3, reverse: bool, beat: float) -> void:
	var rise := smoothstep(2.557,3.442,seconds)
	var lower := smoothstep(4.079,4.472,seconds)
	var lift := rise-lower
	var lock := smoothstep(.46,1.,lift)
	joining = Transform3D(Basis(Vector3.UP,.604*lock),middle)
	# A last small lift on the pulse. Both pads move together.
	joining.origin += Vector3(-.152+.082*beat,.003*beat,.0)
	for i in 2:
		var palm := palms[i]
		var hand := palm.model
		hand.visible = lift>.012
		if not hand.visible: continue
		var worn := (i==0)==reverse
		var side := -1. if i==0 else 1.
		var base := Basis(Vector3.UP,PI if i==0 else 0.)
		var rest := Vector3(-.194,-.541*size,side*.273)
		var arc := Vector3(-.043,-.023,-side*.018)*sin(lift*PI)
		var target := middle+rest.lerp(Vector3(-.207,-.083*size,side*.14),lift)+arc
		var goal := joining.origin+joining.basis.z*(depth*side)
		target = target.lerp(goal,lock)
		var angle := -PI*(1.-smoothstep(0.,.69,lift))
		var axes := joining.basis*base*Basis(Vector3.RIGHT,angle)
		hand.transform = Transform3D(axes,target)
		palm.pose(worn,smoothstep(.039,.624,lift))
		if worn:
			_sleeve(hand,"L" if reverse else "R",smoothstep(0.,.46,lift))
		else:
			var shoulder := middle+Vector3(-.164,-.13,side*.353)
			var pole := middle+Vector3(-.37,-.46,side*.274)
			hand.bend_arm(axes.inverse()*(shoulder-target),axes.inverse()*(pole-target))


func _sleeve(hand: Rig, side: String, weight: float) -> void:
	var rig := actor.rig
	if rig==null or hand.skeleton==null: return
	var shoulder: int = actor.joints.get("Arm"+side,-1)
	var elbow: int = actor.joints.get("Elbow"+side,-1)
	var wrist: int = actor.joints.get("Hand"+side,-1)
	if mini(shoulder,mini(elbow,wrist))<0: return
	var reach := rig.get_bone_global_pose(wrist)
	var target := reach.origin.lerp(rig.to_local(hand.global_position),weight)
	var pole := Vector3(.51 if side=="L" else -.51,-1.,.062)
	Limb.reach(rig,shoulder,elbow,wrist,target,pole,reach.basis)
	# Preserve the sleeve seam on withdrawal as the body begins turning.
	hand.global_position = rig.to_global(rig.get_bone_global_pose(wrist).origin)
	var joint := hand.to_local(rig.to_global(rig.get_bone_global_pose(elbow).origin))
	var forearm := hand.skeleton.find_bone("Forearm")
	if forearm>=0 and not joint.is_zero_approx():
		hand.skeleton.set_bone_pose_rotation(forearm,Quaternion(Vector3.DOWN,joint.normalized()))
	rig.set_bone_pose_scale(wrist,Vector3.ONE*.002)
