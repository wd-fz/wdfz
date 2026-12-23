extends RefCounted
## The ruled sheet sits on its clip, then follows the incline of the
## writing desk. The print survives when the handle lifts away.
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Detail.Parts
const WOOD := Color("916b45")
const SEAL := Color("b03e2a")
var imprint: MeshInstance3D
var rim: OmniLight3D


func _init(stages: Array, sheet: Node3D, handle: Node3D) -> void:
	for i in 2:
		var wall := Parts.new()
		wall.part(Vector3(0,.51,-2.424),Vector3(6.,1.03,.06),Detail.JADE)
		wall.part(Vector3(0,1.066,-2.379),Vector3(6.,.052,.067),Detail.STEEL)
		wall.part(Vector3(-.81,1.65,-2.417),Vector3(1.12,1.03,.041),Color("425862"))
		for j in 6:
			wall.part(Vector3(-1.357+.222*j,1.65,-2.356),Vector3(.031,1.09,.059),Detail.INK)
		wall.part(Vector3(-.81,1.512,-2.349),Vector3(1.12,.052,.076),Detail.INK)
		Detail.mount(stages[i],wall,"Tiles",true)
		Detail.point(stages[i],Vector3(-.67,1.51,-.764),Color("94bfd2"),2.18,.51)
	rim = Detail.point(stages[0],Vector3(.2,1.3,-.321),Color("f9d59b"),1.36,.24)
	var bag := Parts.new()
	bag.part(Vector3(-.25,1.39,-.573),Vector3(.222,.027,.013),Detail.JADE)
	bag.part(Vector3(-.25,1.38,-.565),Vector3(.219,.004,.002),Detail.IVORY)
	for s: float in [-1.,1.]:
		bag.part(Vector3(-.25+s*.104,1.248,-.579),Vector3(.004,.291,.009),Detail.STEEL)
	Detail.mount(stages[1],bag,"BagSeam",true)
	var office := Parts.new()
	office.part(Vector3(0,.953,-.784),Vector3(2.73,.072,.85),WOOD)
	office.part(Vector3(0,.486,-.774),Vector3(2.592,.941,.75),Color("684b38"))
	for j in 4:
		var at := Vector3(1,.254+j*.435,-1.81)
		office.part(at,Vector3(.737,.393,.056),Detail.JADE)
		office.part(at+Vector3(0,.041,.036),Vector3(.143,.046,.025),Detail.IVORY)
		office.part(at+Vector3(0,-.052,.043),Vector3(.213,.029,.057),Detail.STEEL)
	for side: float in [-1.,1.]:
		office.part(Vector3(-1.2+side*.476,1.05,-2.4),Vector3(.043,2.1,.09),WOOD)
	for j in 6:
		office.part(Vector3(-.625,1.+j*.017,-.79),Vector3(.421,.016,.291),[Detail.IVORY,Detail.JADE][j%2],Vector3(0,.09*sin(j),0))
	office.part(Vector3(.422,1.024,-.731),Vector3(.168,.067,.143),Detail.INK)
	office.part(Vector3(.422,1.061,-.731),Vector3(.149,.007,.128),SEAL)
	Detail.mount(stages[2],office,"Records",true)
	var stamp := Parts.new()
	stamp.spindle(Vector3.UP*.014,Vector3.UP*.123,.031,.019,WOOD)
	stamp.part(Vector3.UP*.12,Vector3(.089,.056,.089),WOOD,Vector3.ZERO,true)
	stamp.part(Vector3.UP*.045,Vector3(.09,.014,.09),Detail.BRASS)
	Detail.mount(handle,stamp,"Knob",true)
	var mark := Parts.new()
	for radius: float in [.042,.036]:
		for j in 20:
			var a := TAU*j/20.
			mark.part(Vector3(cos(a),sin(a),0)*radius,Vector3(.003,.015,.001),SEAL,Vector3(0,0,a))
	for j in 5:
		var a := TAU*j/5.
		mark.part(Vector3(sin(a),cos(a),0)*.009,Vector3(.006,.026,.001),SEAL,Vector3(0,0,-a))
	imprint = Detail.mount(sheet,mark,"Impression",true)
	imprint.position = Vector3(.019,-.013,.004)
	var room := Parts.new()
	for s: float in [-1.,1.]:
		room.part(Vector3(s*.486,.34,0),Vector3(.041,.68,.421),Detail.INK)
		room.part(Vector3(.1,.819,.194*s+.02),Vector3(.297,.004,.007),Detail.STEEL)
	for j in 6:
		room.part(Vector3(.31+.466*j,1.7,-2.876),Vector3(.031,1.24,.058),Detail.INK)
	room.part(Vector3(1.5,1.502,-2.874),Vector3(2.4,.036,.071),Detail.INK)
	room.part(Vector3(.107,.82,-.046),Vector3(.168,.004,.103),Detail.IVORY)
	for j in 4:
		room.part(Vector3(.103,.823,-.079+j*.023),Vector3(.138,.002,.003),Detail.STEEL)
	room.part(Vector3(.312,.797,.017),Vector3(.017,.017,.235),Detail.INK,Vector3(0,-.041,0))
	Detail.mount(stages[3],room,"Afternoon",true)


static func bind(form: Node3D, size: Vector2) -> void:
	var kit := Parts.new()
	kit.part(Vector3(0,0,-.006),Vector3(size.x+.025,size.y+.021,.009),Detail.JADE)
	kit.part(Vector3(0,size.y*.5,.003),Vector3(.12,.027,.009),Detail.STEEL)
	kit.part(Vector3(0,size.y*.5,.009),Vector3(.098,.008,.003),Detail.INK)
	for j in range(1,int(size.y/.056)):
		kit.part(Vector3(0,size.y*.5-.013-.056*j,.00082),Vector3(size.x-.028,.0014,.0003),Color("ada99c"))
	Detail.mount(form,kit,"Clipboard",true)
