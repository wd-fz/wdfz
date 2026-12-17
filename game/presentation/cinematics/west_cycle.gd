extends Node3D
## Across the street, a lone cyclist never turns to look at the school.
## All points are in metres, -Z is the bike's nose, +Y is vertical.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Limb := preload("res://game/presentation/cinematics/cut_limb.gd")
const TEAL := Color("276d6e")
const RUBBER := Color("252426")
const STEEL := Color("a0a79e")
const OCHRE := Color("eea041")
const RADIUS := .326
const SPEED := 3.731
const CRANK := Vector3(.0,.297,.0)
const REAR := Vector3(.0,RADIUS,.464)
const FRONT := Vector3(.0,RADIUS,-.609)
const GRIP := Vector3(.0,1.046,-.429)
const AXLE := .126
const LANE := -5.651
const LEAN := {"Hips":-.32,"Spine":-.163,"Chest":-.079,"Neck":.223,"Head":.294}
var rider := StudentAvatar.new()
var wheels: Array[MeshInstance3D] = []
var pedals: Array[MeshInstance3D] = []
var crank: MeshInstance3D
var hat: MeshInstance3D
var jacket: MeshInstance3D
var _mount := Transform3D.IDENTITY
var _local := Transform3D.IDENTITY
var _legs: Array[PackedInt32Array] = []
var _finish := Parts.material()


func _init(low: bool) -> void:
	name = "PassingBicycle"
	rotation.y = PI
	_frame()
	var rim := _rim(low)
	for hub: Vector3 in [REAR,FRONT]:
		wheels.append(_mesh(rim,hub))
	_transmission()
	add_child(rider)
	rider.dress_classmate(0)
	if rider.skeleton==null:
		hide()
		return
	var part: Node3D = rider.skeleton
	while part!=null and part!=self:
		_mount = part.transform*_mount
		part = part.get_parent_node_3d()
	rider.position = Vector3(.0,.912,.141)-_mount*rider.skeleton.get_bone_global_rest(0).origin
	_mount.origin += rider.position
	_helmet()


func _ready() -> void:
	# The imported AnimationPlayer applies its rest track on tree entry.
	if rider.skeleton!=null: _seat()


func _mesh(geometry: Mesh, at: Vector3) -> MeshInstance3D:
	var model := MeshInstance3D.new()
	model.mesh = geometry
	model.position = at
	RenderMaterials.set_override(model,_finish)
	add_child(model)
	return model


func _frame() -> void:
	var kit := Parts.new()
	var crown := Vector3(0,.78,-.471)
	var post := Vector3(0,.766,.135)
	var fork := Vector3(0,.641,-.516)
	kit.spindle(REAR,post,.012,.016,TEAL,7)
	kit.spindle(REAR,CRANK,.015,.017,TEAL,7)
	# Upper and lower runs of chain on the drive side.
	for edge: float in [-1.,1.]:
		kit.spindle(REAR+Vector3(-.075,edge*.048,0),CRANK+Vector3(-.075,edge*.086,0),.005,.005,RUBBER,5)
	kit.spindle(CRANK,post,.027,.019,TEAL,9)
	kit.spindle(post,crown,.018,.019,TEAL,8)
	kit.spindle(CRANK,fork,.026,.032,TEAL,9)
	kit.spindle(fork,crown,.031,.025,TEAL,9)
	kit.spindle(crown,GRIP,.016,.014,STEEL,8)
	kit.spindle(post,Vector3(0,.819,.151),.016,.017,STEEL,8)
	kit.part(Vector3(0,.82,.132),Vector3(.214,.07,.287),RUBBER,Vector3.ZERO,true)
	kit.spindle(GRIP+Vector3.LEFT*.263,GRIP+Vector3.RIGHT*.263,.014,.014,STEEL,8)
	for side: float in [-1.,1.]:
		var hand := GRIP+Vector3.RIGHT*side*.219
		kit.spindle(hand-Vector3.RIGHT*.056,hand+Vector3.RIGHT*.056,.022,.022,RUBBER,8)
		var end := FRONT+Vector3.RIGHT*.059*side
		kit.spindle(end,fork,.013,.015,TEAL,8)
		var rack := REAR+Vector3(.061*side,.388,-.04)
		kit.spindle(rack,REAR+Vector3.RIGHT*side*.061,.006,.007,STEEL,5)
		kit.spindle(rack,post,.006,.005,STEEL,5)
	kit.part(REAR+Vector3.UP*.386,Vector3(.163,.023,.407),STEEL)
	kit.part(REAR+Vector3(0,.367,.211),Vector3(.081,.047,.023),Color("c34023"))
	kit.part(GRIP+Vector3(.142,.037,0),Vector3(.073,.047,.069),OCHRE,Vector3.ZERO,true)
	kit.part(crown+Vector3(0,.053,-.052),Vector3(.072,.071,.094),RUBBER)
	kit.part(crown+Vector3(0,.053,-.099),Vector3(.062,.06,.008),Color("fff5d0"))
	_mesh(kit.finish(),Vector3.ZERO)


func _rim(low: bool) -> ArrayMesh:
	var kit := Parts.new()
	var count := 16 if low else 28
	for i in count:
		var a := Vector3.UP.rotated(Vector3.RIGHT,i*TAU/count)
		var b := Vector3.UP.rotated(Vector3.RIGHT,(i+1)*TAU/count)
		kit.spindle(a*.308,b*.308,.021,.021,RUBBER,7)
		kit.spindle(a*.29,b*.29,.009,.009,STEEL,5)
		if i%2==0:
			kit.spindle(Vector3(.024 if i%4==0 else -.024,0,0),a*.287,.002,.003,STEEL,4)
	kit.part(Vector3(0,.21,0),Vector3(.016,.032,.091),OCHRE)
	kit.spindle(Vector3.LEFT*.071,Vector3.RIGHT*.071,.029,.031,STEEL,8)
	return kit.finish()


func _transmission() -> void:
	var kit := Parts.new()
	kit.spindle(Vector3.LEFT*.081,Vector3.RIGHT*.081,.032,.03,STEEL,9)
	kit.spindle(Vector3.LEFT*.081,Vector3.LEFT*.069,.086,.086,RUBBER,14)
	for side: float in [1.,-1.]:
		var end := Vector3(.084,.161,0)*side
		kit.spindle(Vector3.RIGHT*.084*side,end,.013,.017,STEEL,6)
		kit.spindle(end,Vector3(AXLE,.161,0)*side,.013,.013,STEEL,6)
	crank = _mesh(kit.finish(),CRANK)
	kit = Parts.new()
	kit.part(Vector3.ZERO,Vector3(.109,.024,.088),RUBBER)
	kit.part(Vector3.ZERO,Vector3(.111,.011,.044),OCHRE)
	var pad := kit.finish()
	for i in 2: pedals.append(_mesh(pad,CRANK))


func _helmet() -> void:
	var kit := Parts.new()
	kit.part(Vector3(0,.106,-.02),Vector3(.287,.175,.323),OCHRE,Vector3(.116,0,0),true)
	kit.part(Vector3(0,.075,-.139),Vector3(.23,.026,.18),RUBBER,Vector3(.119,0,0),true)
	kit.part(Vector3(0,.173,-.032),Vector3(.046,.029,.127),RUBBER,Vector3(.116,0,0),true)
	for s: float in [-1.,1.]:
		var buckle := Vector3(s*.057,-.089,-.057)
		kit.spindle(Vector3(s*.112,.061,0),buckle,.008,.008,RUBBER,5)
		kit.spindle(Vector3(s*.101,.061,.062),buckle,.007,.007,RUBBER,5)
		kit.spindle(buckle,Vector3(0,-.087,-.063),.008,.008,RUBBER,5)
	hat = _mesh(kit.finish(),Vector3.ZERO)
	# The hips fold further than the stock standing animation.
	kit = Parts.new()
	kit.part(Vector3(0,.094,.032),Vector3(.31,.179,.221),Color("17202b"),Vector3(-.18,0,0),true)
	jacket = _mesh(kit.finish(),Vector3.ZERO)


# Torso and grips stay fixed relative to the saddle. Start each pedal
# solve from the same rest angles, even on a seek or a reversed sample.
func _seat() -> void:
	var rig := rider.skeleton
	rig.reset_bone_poses()
	for bone: String in LEAN:
		rig.set_bone_pose_rotation(rig.find_bone(bone),Quaternion(Vector3.RIGHT,LEAN[bone]))
	jacket.transform = _mount*rig.get_bone_global_pose(rig.find_bone("Hips"))
	hat.transform = _mount*rig.get_bone_global_pose(rig.find_bone("Head"))
	_local = _mount.affine_inverse()
	for i in 2:
		var s := 1. if i==0 else -1.
		var side := "L" if i==0 else "R"
		_legs.append(Limb.leg(rig,side))
		var wrist := GRIP+Vector3(s*.218,.047,.051)
		Limb.reach(rig,rig.find_bone("Arm"+side),rig.find_bone("Elbow"+side),rig.find_bone("Hand"+side),
			_local*wrist,Vector3(s*.46,-.93,.44),Basis(Vector3.RIGHT,.832))
		rig.set_bone_pose_rotation(rig.find_bone("Fingers"+side),Quaternion(Vector3.RIGHT,-1.63))


func sample(t: float) -> void:
	var distance := SPEED*(t-3.31)
	position = Vector3(LANE,-.008,1.325+distance)
	var angle := -distance/RADIUS
	for wheel in wheels: wheel.rotation.x = angle
	crank.rotation.x = angle*18./32.
	var rig := rider.skeleton
	for i in _legs.size():
		var s := 1. if i==0 else -1.
		var ankle := crank.transform*(Vector3(AXLE,.161,0)*s)
		pedals[i].position = ankle
		ankle += Vector3(0,.078,.089)
		var leg := _legs[i]
		Limb.reset(rig,leg)
		Limb.reach(rig,leg[0],leg[1],leg[2],_local*ankle,Vector3(s*.064,0,-1),Basis.IDENTITY)
