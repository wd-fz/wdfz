extends RefCounted
## The door and its frame have independent transforms; the rubber lip
## travels with the steel leaf. Fittings share the cabin's opacity.
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Detail.Parts
var rails: MeshInstance3D
var trim: Array[MeshInstance3D] = []
var backlight: MeshInstance3D
var slit: MeshInstance3D


func enter(cabin: Node3D, doors: Array) -> void:
	var kit := Parts.new()
	kit.part(Vector3(0,2.22,-.033),Vector3(.272,.219,.012),Detail.INK)
	for i in 2:
		var s := i*2.-1.
		var lip := Parts.new()
		for j in 2:
			lip.part(Vector3(s*(.191-.389*j),0,-.018),Vector3(.006,2.08,.003),Color("757d7b"))
		lip.part(Vector3(-s*.227,0,-.015),Vector3(.015,2.081,.017),Detail.INK)
		lip.part(Vector3(0,-.813,-.016),Vector3(.432,.227,.006),Color("4a5559"))
		for j in 3:
			lip.part(Vector3(0,-.757-.029*j,-.022),Vector3(.346,.009,.002),Detail.INK)
		trim.append(Detail.mount(doors[i],lip,"Sill",true))
		kit.part(Vector3(s*.465,1.055,-.056),Vector3(.061,2.148,.044),Detail.STEEL)
		kit.part(Vector3(s*.49,1.055,-.088),Vector3(.03,2.148,.03),Detail.INK)
		kit.part(Vector3(s*.687,1.05,-1.32),Vector3(.048,.054,1.373),Detail.STEEL)
		for j in 3:
			kit.part(Vector3(s*.707,1.051,-.698-.588*j),Vector3(.081,.03,.046),Detail.INK)
		for j in 12:
			kit.part(Vector3(.559*s,2.376,-.21-j*.144),Vector3(.108,.017,.041),Detail.INK)
	for j in 8:
		var at := Vector3(.691,.888+.091*j,-.32)
		kit.spindle(at,at+Vector3.LEFT*.016,.032,.027,Detail.INK,12)
		kit.spindle(at+Vector3.LEFT*.016,at+Vector3.LEFT*.021,.019,.019,Detail.IVORY,10)
	kit.part(Vector3(0,2.096,-.061),Vector3(.93,.034,.047),Detail.STEEL)
	rails = Detail.mount(cabin,kit,"CabinTrim",true)
	trim.append(rails)
	var guide := Parts.new()
	for sign_x: float in [-1.,1.]:
		for j in 7:
			guide.part(Vector3(sign_x*.646,.235,-.175-j*.137),Vector3(.015,.021,.071),Color("6caca4"))
		guide.part(Vector3(sign_x*.445,1.027,-.085),Vector3(.005,2.05,.005),Color("33565a"))
	backlight = Detail.mount(cabin,guide,"EmergencyStrip",true)


func dim(lamps: int) -> void:
	for panel in trim:
		panel.material_override.albedo_color = Color.WHITE*(.056+.29*lamps)
	backlight.material_override.albedo_color = Color.WHITE*(.9-.142*lamps)


func escape(panel: Node3D, cabin: Node3D) -> void:
	var hardware := Parts.new()
	for side: float in [-1.,1.]:
		hardware.part(Vector3(0,.861*side,.025),Vector3(.78,.046,.024),Detail.INK)
		hardware.part(Vector3(.443*side,0,.025),Vector3(.016,2.058,.018),Color("435255"))
	hardware.part(Vector3(.31,.023,.021),Vector3(.079,.22,.012),Detail.STEEL)
	hardware.spindle(Vector3(.31,.052,.036),Vector3(.31,.052,.086),.026,.026,Detail.BRASS)
	hardware.spindle(Vector3(.31,.052,.086),Vector3(.16,.052,.086),.017,.017,Detail.BRASS)
	Detail.mount(panel,hardware,"Latch",true)
	var rim := Parts.new()
	rim.part(Vector3(.477,1.027,.022),Vector3(.015,2.046,.015),Color("d3c1a1"))
	slit = Detail.mount(cabin,rim,"DoorLight",true)


func arrival(strip: Node3D) -> void:
	var kit := Parts.new()
	kit.part(Vector3(.033,0,-.013),Vector3(.681,.137,.021),Detail.INK)
	for side: float in [-1.,1.]:
		kit.part(Vector3(.033,.082*side,-.019),Vector3(.687,.017,.023),Detail.BRASS)
		kit.part(Vector3(.033+.353*side,0,-.019),Vector3(.012,.173,.023),Detail.STEEL)
	for i in 5:
		kit.part(Vector3((i-2)*.1,0,-.003),Vector3(.071,.068,.009),Detail.STEEL)
	Detail.mount(strip,kit,"Annunciator",true)
