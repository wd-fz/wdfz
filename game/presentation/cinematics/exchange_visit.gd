extends RefCounted
## Keep the same pavement behind the queue, the register, and both faces
## of the badge. The two thumbs change ownership before the card moves.
const Props := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Props.Parts
const Avenue := preload("res://game/presentation/cinematics/north_avenue.gd")
const GateFrame := preload("res://game/presentation/cinematics/north_slider.gd")
const Hand := preload("res://game/presentation/actors/articulated_hand.gd")
const SLEEVE := Color("698683")
const DESK := Vector3(0.,.987,0.)
const SCALE := .44
var slider := GateFrame.new()
var street := Avenue.new()
var guard: StudentAvatar
var badge: Node3D
var reverse: Node3D
var roster: Node3D
var giver: Hand
var hand: Hand
var last: Hand
var pen: Node3D
var env := Environment.new()
var key: DirectionalLight3D
var visitor_id: String
var shade: MultiMesh
var actor_id: String


func begin(parent: Node3D, world: Node3D, gate: Vector3, actor: String, guest: String) -> void:
	actor_id = actor
	visitor_id = guest
	parent.add_child(street)
	street.position = gate+Vector3.RIGHT*GateFrame.OFFSET
	street.build(CampusData.tier<=1,true)
	slider.open(world,gate)
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("cadae2")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("d4e4eb")
	env.ambient_light_energy = .86
	env.fog_enabled = true
	env.fog_light_color = Color("c7d8dc")
	env.fog_density = .013
	key = DirectionalLight3D.new()
	key.light_color = Color("ffe1aa")
	key.light_energy = 1.42
	key.rotation_degrees = Vector3(-44,36,-4)
	parent.add_child(key)


func active(on: bool) -> void:
	street.visible = on
	key.visible = on


func desk(parent: Node3D, record: Node3D, teacher: StudentAvatar) -> void:
	guard = teacher
	roster = record
	var kit := Parts.new()
	kit.part(DESK,Vector3(1.56,.064,.64),Color("825c3b"))
	kit.part(DESK+Vector3.DOWN*.4,Vector3(1.47,.79,.56),Props.JADE)
	for side: float in [-1.,1.]:
		kit.part(Vector3(side*.70,.48,.29),Vector3(.033,.951,.036),Props.STEEL)
	for i in 11:
		kit.part(Vector3(0,.36+.034*i,.285),Vector3(1.27,.018,.01),Color("36554e"))
	kit.part(Vector3(.435,1.071,.0),Vector3(.245,.104,.31),Color("304545"))
	kit.part(Vector3(.435,1.128,.0),Vector3(.221,.021,.28),Props.IVORY)
	for i in 8:
		kit.part(Vector3(.435,1.041+i*.009,.157),Vector3(.212,.003,.002),Color("937b57"))
	kit.spindle(Vector3(-.38,1.02,0),Vector3(-.38,1.17,0),.05,.056,Props.STEEL)
	for i in 4:
		kit.spindle(Vector3(-.38,1.05,.0),Vector3(-.43+i*.029,1.225+(i%2)*.032,.022),.006,.006,Props.INK)
	Props.mount(parent,kit,"GateCounter")
	Props.label(parent,"访 客 登 记",Vector3(0,.82,.288),.104,Props.IVORY)
	# A hinged clipboard rests on the counter. No independent floating list.
	record.rotation.x = -.87
	record.position = Vector3(-.034,1.105,.076)
	var frame := Parts.new()
	frame.part(Vector3(0,0,-.011),Vector3(.378,.239,.016),Color("603a28"))
	frame.part(Vector3(0,0,-.004),Vector3(.35,.216,.007),Props.IVORY)
	frame.part(Vector3(0,.104,.004),Vector3(.098,.023,.009),Props.STEEL)
	frame.part(Vector3(0,.11,.009),Vector3(.066,.018,.003),Props.INK)
	for i in 3:
		frame.part(Vector3(.119-i*.021,.088,.003),Vector3(.014,.012,.002),Props.BRASS)
	Props.mount(record,frame,"Clipboard")
	var check := Parts.new()
	check.spindle(Vector3.ZERO,Vector3(.012,.021,.003),.001,.004,Props.STEEL)
	check.spindle(Vector3(.012,.021,.003),Vector3(.098,.125,.005),.005,.005,Props.INK)
	check.spindle(Vector3(.081,.104,.004),Vector3(.084,.108,.004),.006,.006,Props.BRASS)
	pen = Props.mount(record,check,"Ballpoint")
	Props.point(parent,Vector3(-.35,1.8,.27),Color("ffe1c2"),2.7,.93)


func sleeve(card: Node3D) -> void:
	card.scale = Vector3.ONE*SCALE
	var kit := Parts.new()
	kit.part(Vector3(0,0,-.004),Vector3(.352,.221,.006),SLEEVE)
	kit.part(Vector3(0,.117,-.003),Vector3(.062,.017,.007),Props.STEEL)
	kit.part(Vector3(0,.111,.001),Vector3(.032,.022,.006),Props.INK)
	kit.part(Vector3(0,.113,.005),Vector3(.024,.004,.004),Props.BRASS)
	for s: float in [-1.,1.]:
		kit.part(Vector3(s*.173,0,.0),Vector3(.003,.219,.002),Color("bec9ba"))
		kit.part(Vector3(0,s*.108,0),Vector3(.349,.003,.002),Color("bec9ba"))
	Props.mount(card,kit,"BadgeRim")


func exchange(front: Node3D, back: Node3D) -> void:
	badge = front
	reverse = back
	sleeve(front)
	sleeve(back)
	giver = HandsView.make_world_hand(visitor_id,"R","pinch") as Hand
	hand = HandsView.make_world_hand(actor_id,"R","pinch") as Hand
	last = HandsView.make_world_hand(actor_id,"R","pinch") as Hand
	front.get_parent().add_child(giver)
	front.get_parent().add_child(hand)
	back.get_parent().add_child(last)


func _hold(model: Hand, card: Node3D, reach: float, other := false) -> void:
	var side := -1. if other else 1.
	var touch := card.position+card.basis*Vector3(side*.15,-.086,-.008 if other else .0)
	var pose := Basis(Vector3.UP,PI if other else 0.)*Basis(Vector3.BACK,.79 if other else .48)
	var pinch := Vector3(-.029,.113,-.056)*float(HandsView.SIZE[model.model_id])
	var wrist := touch-pose*pinch+Vector3(.249*side,-.255,.085*side)*(1.-reach)
	model.transform = Transform3D(pose,wrist)
	model.fingers("reach","pinch",reach)
	var shoulder := Vector3(-.72,1.045,-.41) if other else Vector3(.21,1.22,.04)
	var pole := Vector3(-.424,1.01,-.403) if other else Vector3(.27,.96,-.24)
	model.bend_arm(pose.inverse()*(shoulder-wrist),pose.inverse()*(pole-wrist))
	model.visible = reach>.001


func sample(t: float) -> void:
	street.sample(t,Vector2(160,160))
	if t>=5. and t<10.:
		FigureGait.sample_clip(guard.animation,"read",.3)
		var nod := smoothstep(6.37,6.91,t)-smoothstep(7.0,7.6,t)
		if guard.skeleton!=null:
			var head := guard.skeleton.find_bone(&"Head")
			if head>=0:
				var rest := guard.skeleton.get_bone_pose_rotation(head)
				guard.skeleton.set_bone_pose_rotation(head,rest*Quaternion(Vector3.RIGHT,-.233*nod))
		pen.position = Vector3(.052,.009-.055*smoothstep(5.61,6.26,t),.004)
		pen.rotation.z = -.25+.08*nod
	elif t>=10. and t<15.:
		var take := smoothstep(10.5,11.63,t)
		var give := 1.-smoothstep(11.91,12.64,t)
		var lift := smoothstep(12.42,14.62,t)
		badge.position = Vector3(.02,1.28+.084*lift,-.434+.157*lift)
		badge.rotation = Vector3(-.36+.113*lift,.078,-.088+.16*take)
		_hold(giver,badge,give,true)
		_hold(hand,badge,take)
	elif t>=15.:
		var study := smoothstep(15.,17.27,t)
		reverse.position = Vector3(.015,1.349+.04*study,-.289+.061*study)
		reverse.rotation = Vector3(-.35+.104*study,.103-.14*study,.105-.156*study)
		_hold(last,reverse,1.)
