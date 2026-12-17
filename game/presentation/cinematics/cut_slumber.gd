extends RefCounted
## A sleepy student in the same chair throughout the exam. The seat
## is the origin. The desk begins 32 cm ahead, with books at one end.
const Limb := preload("res://game/presentation/cinematics/cut_limb.gd")
const Drill := preload("res://game/presentation/cinematics/cut_drill.gd")
const Palms := preload("res://game/presentation/cinematics/cut_palms.gd")
const TOP := CampusGeometry.CLASSROOM_DESK_TOP
# Per uniform: forward bend, height of the near and far wrists above
# the desk in millimetres, then the height of the elbow pole.
const FIT := {
	"lin":Vector4(.959,52,49,.045), "qiao":Vector4(1.014,43,49,.067),
	"shen":Vector4(1.009,55,49,.063), "xu":Vector4(.978,53,48,.025),
}

var student: DeathDouble
var puppet: Drill.Pupil
var rig: Skeleton3D
var close := 0.
var lean := 0.
var head := Vector3(0,1.15,-.08)
var _scale := 1.
var _fit: Vector4
var _palms: Array[Palms.Palm] = []
var hands := Node3D.new()
var has_pack := false


func _init(body: DeathDouble) -> void:
	student = body
	_fit = FIT[student.character]
	student.advance("sit",0.)
	student.get_parent().add_child(hands)
	hands.name = "DeskHands"
	hands.transform = student.transform
	hands.hide()
	for side in ["R","L"]:
		_palms.append(Palms.Palm.new(hands,student.character,side))
	puppet = Drill.Pupil.new(student,student.animation)
	rig = puppet.rig
	if rig!=null: _scale = rig.global_basis.get_scale().y


func sample(k: float, seconds: float) -> void:
	if rig==null: return
	# The baked sit does not key every joint, notably the neck.
	# Reset the private rig before each absolute seek, including rewinds.
	rig.reset_bone_poses()
	student.sample("sit",minf(k,.58)*26.)
	close = smoothstep(.644,.686,k)
	var drowsy := smoothstep(.58,.635,k)
	var sleep := smoothstep(.65,.699,k)
	lean = .22+.23*drowsy+.55*sleep
	var settling := .008*sin(seconds*2.2)*(1.-sleep)
	var hip := -.335*lean*_fit.x
	puppet.twist("Hips",Vector3(hip,-.065*lean,0))
	# Tilt the pelvis while keeping the feet and knees in the sit clip.
	for leg: PackedInt32Array in [puppet.left,puppet.right]:
		if leg[0]>=0:
			rig.set_bone_pose_rotation(leg[0],Quaternion.from_euler(Vector3(hip,-.065*lean,0)).inverse()*rig.get_bone_pose_rotation(leg[0]))
	puppet.twist("Spine",Vector3(-.294*lean*_fit.x+settling,-.105*lean,-.034*lean))
	puppet.twist("Chest",Vector3(-.132*lean*_fit.x,-.034*drowsy,-.016*drowsy))
	var tuck := (.31 if student.character=="qiao" else (.174 if student.character=="xu" else 0.))*sleep
	puppet.twist("Neck",Vector3(-.107*lean-tuck,-.246*sleep,-.022*sleep))
	puppet.twist("Head",Vector3(-.312+.113*sleep+tuck*.67,-.438*sleep,-.033*sleep))
	if student.character=="qiao": puppet.twist("ClavicleR",Vector3(0.,0.,-(.159 if has_pack else .139)*sleep))
	if k>=.58:
		student.set_blink(maxf(close,.62*(1.-smoothstep(.0,.011,absf(k-.609)))))
	if puppet.joints.has("Head"):
		head = rig.get_bone_global_pose(puppet.joints.Head).origin*_scale
	_arm("L",1.,k)
	_arm("R",-1.,k)


func _arm(side: String, sign_x: float, k: float) -> void:
	var arm: int = puppet.joints.get("Arm"+side,-1)
	var elbow: int = puppet.joints.get("Elbow"+side,-1)
	var wrist: int = puppet.joints.get("Hand"+side,-1)
	if mini(arm,mini(elbow,wrist))<0: return
	if has_pack and sign_x<0.:
		# With a schoolbag on this corner the other hand stays on the
		# thigh. Bring the elbow back, clear of the shelf and bag.
		puppet.twist("ClavicleR",Vector3(.06,.626,.02)*smoothstep(.226,.89,lean))
		var lap := Vector3(-.134,.625,-.185)
		var axes := Basis(Vector3.UP,-.475)*Basis(Vector3.RIGHT,1.58)
		Limb.reach(rig,arm,elbow,wrist,lap/_scale,Vector3(-.16,-.59,1.27),axes)
		return
	var near_arm := sign_x>0.
	var move := smoothstep(.578,.655,k) if near_arm else smoothstep(.599,.682,k)
	var high := sin(move*PI)
	var thick := student.character in ["lin","shen"]
	var start := Vector3(.183,TOP+.056,-.362) if near_arm else Vector3(-.088,TOP+.064,-.321)
	if not thick: start.y -= .006
	var rest := Vector3(.103,TOP+_fit.y*.001,-.464) if near_arm else Vector3(-.081,TOP+_fit.z*.001,-.333)
	if not near_arm and student.character=="qiao": rest.z += .015
	# The far palm sweeps inside the desk lip as the near one crosses it.
	var arc := Vector3(.018,.081,.012) if near_arm else Vector3(-.018,.058,.129)
	var target := start.lerp(rest,move)+arc*high
	var pole := Vector3(sign_x*.81,-.7,-.21).lerp(Vector3(sign_x,-.033 if near_arm else _fit.w,-.47 if near_arm else -.24),lean)
	# Keep the thick cuff above the lip as the elbow travels forward.
	if thick: pole.y += (.037 if near_arm else .155)*sin(lean*PI)*move
	elif not near_arm: pole.y += .145*sin(lean*PI)*move
	# Stagger the fingertips where the two sleeves cross.
	var curl := .062 if near_arm else (.156 if thick else -.051)
	var axis := Vector3(-sign_x*.29,.041 if thick else -.086,-.86).lerp(Vector3(-sign_x,.066 if thick else -.047,curl),move).normalized()
	var n := Vector3(0,sign_x,-.154 if thick else -.021).slide(axis).normalized()
	Limb.reach(rig,arm,elbow,wrist,target/_scale,pole,Basis(n,-axis,axis.cross(n)))


## The hands are on the actual desk. The fingers leave separately,
## before the classmates turn, without ever following the lens.
func brace(k: float) -> void:
	hands.visible = k>=.76 and k<.852
	if not hands.visible: return
	var depth := float(Palms.FIT[student.character][0])*float(HandsView.SIZE[student.character])
	for i in 2:
		var palm := _palms[i]
		var hand := palm.model
		hand.visible = i==0 or not has_pack
		if not hand.visible: continue
		var s := 1. if i==0 else -1.
		var t := k+.007*i
		var release := smoothstep(.807,.849,t)
		var push := smoothstep(.763,.796,t)
		var open := smoothstep(.804,.843,t)
		var target := Vector3(s*lerpf(.145,.326 if i==0 else .178,push),TOP+depth+.002,-.398 if i==0 else -.354)
		if i==0:
			target.y += .073*sin(PI*push)
			target.z += .017*push
		target += Vector3(s*.029,.041,.017)*sin(PI*release)
		target += Vector3(-.059 if i==0 else -.075,.053,.338)*release
		var yaw := s*lerpf(lerpf(1.25,.18 if i==0 else 1.25,push),.434,open)
		var up := -.5*PI+.402*open
		var axes := Basis(Vector3.UP,yaw)*Basis(Vector3.RIGHT,up)
		hand.transform = Transform3D(axes,target)
		palm.pose(false,1.-.49*open)
		var shoulder := Vector3(s*.152,.894+.063*push,-.128+.096*push)
		var pole := Vector3(s*.379,.793-.093*release,-.119)
		hand.bend_arm(axes.inverse()*(shoulder-target),axes.inverse()*(pole-target))
