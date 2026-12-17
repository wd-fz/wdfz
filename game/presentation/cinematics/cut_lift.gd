extends RefCounted
## The same jamb and floor display are used for the opposing views.
## The visitor bends below the lintel before moving through the opening.
const Frame := preload("res://game/presentation/cinematics/cut_lift_frame.gd")
const SLEEVE := .112
var car: Frame
var landing: Frame
var body := OtherworldFigure.make("roam")
var hand: Node3D
var head: Node3D
var rig: Skeleton3D
var rig_to_body := Transform3D.IDENTITY
var anchor := Node3D.new()
var grip := 0.
var lean := 0.
var close := 0.
var near := 0.
var energy := 1.
var pitch := 0.
var yaw := 0.
var roll := 0.
var low := false
var calm := false


func _init(parent: Node3D, stage: DeathStage) -> void:
	var number := 2
	if stage._world is CampusWorld: number = int((stage._world as CampusWorld).layout.get("floor",2))
	low = stage.low_detail
	calm = stage.reduced_flash
	car = Frame.new(parent,number,false,low)
	parent.add_child(anchor)
	anchor.name = "Latch"
	car.sill.add_child(body)
	body.name = "Visitor"
	body.face.hide()
	body.scale = Vector3.ONE*1.166
	rig = body.find_child("Skeleton3D",true,false) as Skeleton3D
	# Keep the two attachments in armature space. Converting via world
	# coordinates loses precision and includes the previous frame's stride.
	var joint: Node3D = rig
	while joint!=null and joint!=body:
		rig_to_body = joint.transform*rig_to_body
		joint = joint.get_parent_node_3d()
	head = HorrorKit.head({"mouth":"none","eyes":"hollow","tone":"wax","hair":true})
	head.scale = Vector3.ONE*1.369
	body.add_child(head)
	hand = HorrorKit.hand({"arm":SLEEVE,"side":1.,"jointed_wrist":true,"extra":true,
		"thin":.17,"long":1.55,"tone":Color("988e80"),"glow":.039,"quality":0 if low else 2})
	hand.rotation.z = PI*.5
	hand.scale = Vector3.ONE*1.47
	var dark := HorrorKit.skin(Color("201f1d"),.0)
	for nail in hand.find_children("Nail","MeshInstance3D",true,false):
		(nail as MeshInstance3D).material_override = dark
	car.sill.add_child(hand)
	sample(0.,stage.shk)


func outside(parent: Node3D) -> void:
	landing = Frame.new(parent,car.floor_number,true,low)


func _fingers(seconds: float, opening: float) -> void:
	var extend := smoothstep(.952,1.358,seconds)*(1.-smoothstep(3.481,3.777,seconds))
	var turn := smoothstep(1.29,1.812,seconds)*(1.-smoothstep(3.27,3.53,seconds))
	grip = turn
	var joints := [[.984,1.164,.917]]
	for i in 4:
		var hook := smoothstep(1.29+i*.058,1.712+i*.058,seconds)*(1.-smoothstep(3.261+i*.019,3.466+i*.019,seconds))
		var root := [.359,.366,.354,.279]
		var pad := [.364,.392,.412,.396]
		joints.append([float(root[i])*hook,[1.146,1.217,1.165,1.022][i]*hook,.41*hook,float(pad[i])*hook])
	HorrorKit.pose_hand(hand,0.,.059,joints)
	var height := 1.473+.038*smoothstep(2.426,3.354,seconds)
	var tuck := smoothstep(1.239,1.554,seconds)*(1.-smoothstep(3.459,3.622,seconds))
	hand.position = Vector3(.5*opening-.043,height,.382-.222*extend-.015*tuck)
	hand.visible = seconds>1.003 and seconds<3.769
	car.slide(opening,1.-.27*lean,turn,height)


func _visitor(seconds: float) -> void:
	var begin := smoothstep(3.414,3.904,seconds)
	var bend := smoothstep(3.72,4.268,seconds)
	var stoop := .14*begin+.86*bend
	var creep := smoothstep(4.056,4.818,seconds)
	var nod := smoothstep(4.229,4.829,seconds)
	var lift := smoothstep(.764,1.005,seconds)*(1.-smoothstep(3.773,4.042,seconds))
	if body.animation!=null: FigureGait.sample_clip(body.animation,"idle",.13)
	body.set_limb("Spine",Vector3(-34,4,-3)*stoop)
	body.set_limb("Chest",Vector3(-18.,-1.,5.)*stoop)
	body.set_limb("ThighR",Vector3(29,0.,3.)*stoop)
	body.set_limb("KneeR",Vector3(-42,0.,0.)*stoop)
	body.set_limb("ThighL",Vector3(11,0.,-3.)*stoop)
	body.set_limb("KneeL",Vector3(-31,0.,0.)*stoop)
	body.set_limb("ArmR",Vector3(11.,-4.,-12.)*stoop)
	body.set_limb("ArmL",Vector3(16.,7.,14.)*stoop)
	body.set_limb("ElbowL",Vector3(21.,0.,0.)*stoop)
	body.set_limb("ElbowR",Vector3(11.,0.,0.)*stoop)
	var joint := Vector3(0,1.874,-.065)
	if rig!=null and rig.find_bone("Head")>=0:
		joint = rig_to_body*rig.get_bone_global_pose(rig.find_bone("Head")).origin
	head.position = joint
	head.rotation = Vector3(-.348+.385*stoop,.146-.297*nod,.11+.358*nod)
	var aim := Vector3(.064*(1.-creep),1.56-.062*nod,.228-car.sill.position.z)
	var outside_pose := Vector3(.044,-.143*stoop,.595+.302*begin)
	body.position = outside_pose.lerp(aim-body.basis*joint,creep)
	if rig!=null and rig.find_bone("HandL")>=0:
		var wrist := rig.find_bone("HandL")
		rig.set_bone_pose_scale(wrist,Vector3.ONE)
		if lift>0.:
			var mount := hand.transform*Vector3(0.,0.,SLEEVE*.76)
			var reach := (body.transform*rig_to_body).affine_inverse()*mount
			var rest := rig.get_bone_global_pose(wrist).origin
			body._reach("L",rest.lerp(reach,lift),Vector3(.365,1.18,.11),Basis(Vector3.RIGHT,1.41))
			# Exchange the small hand for the articulated close-up inside
			# the sleeve. Only this transient figure's pose is affected.
			rig.set_bone_pose_scale(wrist,Vector3.ONE*maxf(.002,1.-smoothstep(.03,.71,lift)))


func sample(t: float, motion: float) -> void:
	var seconds := 6.*t
	var shut := smoothstep(.0,1.,seconds)
	var resist := smoothstep(2.394,2.71,seconds)
	var open := .204*resist+.796*smoothstep(2.737,3.795,seconds)
	var strain := 0. if calm else sin(seconds*47.)*.0038*(smoothstep(2.315,2.458,seconds)-smoothstep(2.47,2.765,seconds))
	var opening := lerpf(.68,.098,shut)+.872*open+strain
	near = smoothstep(.707,1.615,seconds)*(1.-smoothstep(2.43,3.524,seconds))
	lean = smoothstep(3.421,4.022,seconds)
	close = smoothstep(4.168,4.82,seconds)
	var depth := 1.131-near*(.198+.421*minf(motion,1.))+.182*open
	car.sill.position = Vector3(0.,-1.569,depth)
	_fingers(seconds,opening)
	_visitor(seconds)
	var palm := car.sill.position+Vector3(opening*.5+.046,hand.position.y,-.047)
	var face := car.sill.position+body.transform*head.position
	var latch := Vector3(0.,-.063,depth)
	var follow := smoothstep(.733,1.29,seconds)*(1.-smoothstep(2.632,3.431,seconds))
	anchor.position = latch.lerp(palm,follow).lerp(face,smoothstep(3.719,4.332,seconds))
	yaw = .152*near
	pitch = .042-.195*near+.029*open-.189*close
	roll = strain*2.2
	energy = 1.34-.65*near-.797*open+1.729*lean-.438*close
