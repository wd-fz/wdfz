extends RefCounted
## Window muntins, an unfinished book and the matching wear marks on
## two desktops stay at physical scale as the camera goes past them.
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Detail.Parts
const Hand := preload("res://game/presentation/actors/articulated_hand.gd")
const LINEN := Color("e2ddc4")
const WALNUT := Color("69452e")
var arm: Hand
var pose: Basis
var wrist: Vector3


static func shaft(ring: Node3D, floor_index: int) -> void:
	var kit := Parts.new()
	for side: float in [-1.,1.]:
		for j in 8:
			kit.part(Vector3(2.61*side,.45,-2.411+j*.692),Vector3(.038,.94,.038),Detail.STEEL)
		kit.part(Vector3(2.61*side,.926,0),Vector3(.063,.066,5.1),Detail.IVORY)
		kit.part(Vector3(2.61*side,.332,0),Vector3(.032,.033,5.1),Detail.STEEL)
		kit.part(Vector3(0,-.071,2.435*side),Vector3(5.45,.24,.076),Detail.JADE)
	var door := Vector3(1.4 if floor_index%2 else -1.4,0,-2.392)
	kit.part(door+Vector3.UP*1.52,Vector3(.48,.42,.063),Color("93a69e"))
	kit.part(door+Vector3(.31,1.,.02),Vector3(.088,.086,.082),Detail.BRASS)
	kit.part(door+Vector3(0,2.03,0),Vector3(1.045,.068,.085),WALNUT)
	Detail.mount(ring,kit,"Balcony",true)


static func window(room: Node3D, at: Vector3, warm: bool) -> void:
	var kit := Parts.new()
	var color := LINEN if warm else Detail.STEEL
	var size := .397 if warm else .546
	for i in 5:
		kit.part(at+Vector3((i-2)*size,0,0),Vector3(.037,1.34,.069),color)
	for y in [.655,.31,-.643]:
		kit.part(at+Vector3(0,y,0),Vector3(4.*size+.087,.037,.083),color)
	kit.part(at+Vector3(0,-.697,.035),Vector3(size*4.+.184,.082,.198),WALNUT)
	if warm:
		for side: float in [-1.,1.]:
			for i in 6:
				var p := at+Vector3(side*(.697+.082*i),-.3,.12+.039*cos(i*PI))
				kit.part(p,Vector3(.105,2.48,.033),Color("a49975").lerp(LINEN,.46+.36*cos(i*PI)),Vector3(0,.53*cos(i*PI),0))
		var p := Vector3(-.295,.543,-2.405)
		kit.part(p,Vector3(.229,.007,.285),LINEN,Vector3(0,.3,0))
		kit.part(p+Vector3(.024,.006,0),Vector3(.188,.005,.286),Detail.JADE,Vector3(0,.3,0))
		kit.spindle(Vector3(-.332,.526,-2.211),Vector3(-.101,.526,-2.223),.008,.008,Detail.INK)
		var sill := at+Vector3(.304,-.651,.09)
		kit.spindle(sill,sill+Vector3.UP*.132,.047,.079,Color("9f5939"))
		for i in 8:
			var stem := sill+Vector3(0,.193+.038*sin(i),0)
			kit.part(stem,Vector3(.04,.157,.061),Color("78844f"),Vector3(.42*sin(i*5),.6*i,.97*cos(i)),true)
	else:
		kit.part(at-Vector3.UP*1.51,Vector3(5.9,1.47,.01),Detail.INK)
	Detail.mount(room,kit,"Mullions",true)


static func desk(room: Node3D, large: bool) -> void:
	var kit := Parts.new()
	var r := .151 if large else .11
	for band in 3:
		for i in 42:
			var theta := TAU*i/42.
			var radius := r+band*.023
			if sin(i*.697+band*4.)<-.46: continue
			kit.part(Vector3(cos(theta)*radius,.7855,sin(theta)*radius),Vector3(.00091,.0006,.14*radius),WALNUT,Vector3(0,-theta,0))
	for j in 7:
		var at := Vector3(-.402,.794+.015*j,-.113)
		kit.part(at,Vector3(.232,.013,.321),LINEN,Vector3(0,.16*sin(j),0))
		kit.part(at+Vector3.UP*.0071,Vector3(.236,.002,.324),Detail.JADE,Vector3(0,.16*sin(j),0))
	kit.part(Vector3(-.374,.894,-.132),Vector3(.097,.002,.145),LINEN)
	kit.part(Vector3(-.221,.792,-.117),Vector3(.012,.012,.212),Detail.INK,Vector3(0,.053,0))
	if large:
		for j in 9:
			kit.part(Vector3(.0,.7852,-.519+j*.135),Vector3(1.97,.0003,.0011),WALNUT)
	Detail.mount(room,kit,"TurnMarks",true)


func reach(room: Node3D, character: String) -> void:
	arm = HandsView.make_world_hand(character,"R","reach") as Hand
	room.add_child(arm)
	Detail.point(room,Vector3(.24,1.21,.24),Color("f3d5ab"),1.81,.62)
	pose = Basis(Vector3.UP,.73)*Basis(Vector3.RIGHT,-PI*.5)*Basis(Vector3.UP,-.74)
	wrist = pose*Vector3(-.033,.211,-.035)*float(HandsView.SIZE[arm.model_id])


func sample(at: Vector3) -> void:
	var origin := at-wrist
	arm.transform = Transform3D(pose,origin)
	arm.bend_arm(pose.inverse()*(Vector3(.476,1.124,.785)-origin),pose.inverse()*(Vector3(.577,.846,.698)-origin))
