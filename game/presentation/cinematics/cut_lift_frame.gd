extends RefCounted
## A single landing, seen first from the car and then from the corridor.
## Local origin is the centre of the sill. Each leaf slides away from x=0.
const Kit := preload("res://game/presentation/cinematics/cut_furniture.gd")
const STEEL := preload("res://game/presentation/cinematics/lift_steel.gdshader")
const HALF := .277
const HEIGHT := 2.08
const BLACK := Color("121a1d")
const TRIM := Color("6a7476")
const LIP := Color("a8b2b2")
var sill := Node3D.new()
var leaves: Array[MeshInstance3D] = []
var faces: Array[ShaderMaterial] = []
var floor_number := 2
var display: MeshInstance3D
var opening := 0.


func _init(parent: Node3D, number: int, outside: bool, low: bool) -> void:
	floor_number = number if DeathStage.LIFT_DIGIT.has(number) else 2
	sill.name = "Landing" if outside else "Car"
	parent.add_child(sill)
	if outside: sill.rotation.y = PI
	var steel := ReferenceFinishes.material("N06",0 if low else CampusData.tier)
	var trim := Kit.new()
	for side in [-1,1]:
		var face := ShaderMaterial.new()
		face.shader = STEEL
		if steel!=null: face.set_shader_parameter("steel",steel.albedo_texture)
		face.set_shader_parameter("inner_edge",-side*HALF)
		faces.append(face)
		var slab := _box(Vector3(HALF*2.,HEIGHT,.041),Vector3(0,HEIGHT/2.+.009,0),face)
		slab.name = "LeafLeft" if side>0 else "LeafRight"
		leaves.append(slab)
		var edges := Kit.new()
		edges.part(Vector3(-side*(HALF-.005),0,-.02),Vector3(.010,HEIGHT,.009),TRIM)
		edges.part(Vector3(-side*HALF,0,0),Vector3(.002,HEIGHT,.025),BLACK)
		edges.part(Vector3(0,-.98,-.021),Vector3(HALF*2.,.086,.005),TRIM)
		slab.add_child(_bake(edges,"Edge"))
		trim.part(Vector3(side*.551,1.06,-.082),Vector3(.088,2.12,.107),TRIM)
		trim.part(Vector3(side*.512,1.041,-.139),Vector3(.009,2.082,.013),LIP)
		trim.part(Vector3(side*.594,1.041,-.14),Vector3(.01,2.082,.017),BLACK)
		for i in 6:
			trim.part(Vector3(side*.563,.085+i*.399,-.138),Vector3(.012,.012,.005),BLACK,Vector3.ZERO,true)
	trim.part(Vector3(0,2.19,-.082),Vector3(1.189,.252,.107),TRIM)
	trim.part(Vector3(0,2.066,-.142),Vector3(1.026,.017,.01),BLACK)
	trim.part(Vector3(0,2.087,-.143),Vector3(1.14,.008,.012),LIP)
	trim.part(Vector3(0,.016,-.022),Vector3(1.04,.012,.23),LIP)
	for j in 4:
		trim.part(Vector3(0,.022,-.11+.045*j),Vector3(1.018,.004,.014),BLACK)
	var led := Kit.new()
	_gauge(trim,led)
	if outside: _landing(trim,led,low)
	else: _cab(trim,led)
	var casing := _bake(trim,"Casing")
	if outside:
		var stone := casing.material_override as StandardMaterial3D
		stone.roughness = .643
		stone.metallic_specular = .233
	sill.add_child(casing)
	display = _bake(led,"FloorLight",true)
	sill.add_child(display)
	slide(0.)


func _gauge(metal: Kit, lamps: Kit) -> void:
	metal.part(Vector3(0,2.191,-.137),Vector3(.324,.169,.013),LIP)
	metal.part(Vector3(0,2.191,-.146),Vector3(.308,.152,.009),BLACK)
	var digit: String = DeathStage.LIFT_DIGIT[floor_number]
	for key: String in DeathStage.LIFT_SEG:
		var q: Array = DeathStage.LIFT_SEG[key]
		var at := Vector3(-float(q[0]),2.191+float(q[1]),-.152)
		var span := Vector3(q[2],q[3],.003)
		if digit.contains(key): lamps.part(at,span,Color("ffaf57"))
		else: metal.part(at,span,Color("382a22"))
	for side in [-1,1]:
		for i in 2:
			metal.part(Vector3(.093*side+.012*(i*2-1),2.19,-.151),Vector3(.029,.006,.004),
				Color("393830"),Vector3(0,0,.72*side*(i*2-1)))


func _cab(metal: Kit, lamps: Kit) -> void:
	# Splayed recesses and a handrail frame the view out into the real hall.
	for side in [-1,1]:
		metal.part(Vector3(side*.797,1.173,-.082),Vector3(.4,2.345,.112),Color("465256"))
		metal.part(Vector3(side*.977,1.171,-.866),Vector3(.038,2.342,1.61),TRIM)
		for j in 3:
			metal.part(Vector3(side*.956,1.163,-.46-.48*j),Vector3(.008,2.315,.013),BLACK)
		metal.part(Vector3(side*.899,.939,-.858),Vector3(.035,.048,1.32),LIP)
		for j in 3:
			metal.part(Vector3(side*.929,.923,-.273-.56*j),Vector3(.051,.024,.03),TRIM)
		metal.part(Vector3(side*.799,.063,-.15),Vector3(.403,.125,.024),BLACK)
	metal.part(Vector3(0,2.496,-.26),Vector3(2.012,.34,.58),TRIM)
	metal.part(Vector3(0,2.327,-.889),Vector3(1.97,.027,1.7),Color("384145"))
	lamps.part(Vector3(0,2.305,-.704),Vector3(.85,.016,.435),Color("a9c2c8"))
	# Recessed call panel, speaker grille and key switch.
	metal.part(Vector3(-.752,1.386,-.154),Vector3(.199,1.13,.036),TRIM)
	metal.part(Vector3(-.752,1.391,-.172),Vector3(.181,1.098,.007),BLACK)
	for j in 6:
		metal.part(Vector3(-.752,1.83-.016*j,-.179),Vector3(.107,.004,.006),TRIM)
	for j in 5:
		var y := 1.602-j*.121
		metal.part(Vector3(-.752,y,-.181),Vector3(.063,.063,.017),Color("879397"),Vector3.ZERO,true)
		var lit := floor_number==5-j
		var material := lamps if lit else metal
		material.part(Vector3(-.752,y,-.19),Vector3(.051,.051,.011),
			Color("e0a760") if lit else Color("4b5356"),Vector3.ZERO,true)
		metal.part(Vector3(-.752,y,-.196),Vector3(.036,.036,.01),TRIM,Vector3.ZERO,true)
	metal.part(Vector3(-.752,.946,-.18),Vector3(.05,.05,.019),TRIM,Vector3.ZERO,true)
	metal.part(Vector3(-.752,.946,-.192),Vector3(.025,.007,.01),BLACK)


func _landing(metal: Kit, lamps: Kit, low: bool) -> void:
	# The camera faces this same opening from the other side. Back wall,
	# rail and ceiling light can be seen through the two empty leaves.
	var tile := ReferenceFinishes.world_material("Q03",0 if low else CampusData.tier)
	for side in [-1,1]:
		_box(Vector3(.746,3.14,.189),Vector3(side*.971,1.568,-.012),tile)
		metal.part(Vector3(side*.974,.092,-.12),Vector3(.768,.184,.052),TRIM)
		metal.part(Vector3(side*.591,1.031,.567),Vector3(.092,2.079,1.135),TRIM)
		_box(Vector3(.126,3.14,1.674),Vector3(side*1.281,1.568,.912),tile)
		metal.part(Vector3(side*1.349,1.55,-.109),Vector3(.037,3.1,.032),TRIM)
		metal.part(Vector3(side*1.345,.092,.811),Vector3(.035,.184,1.784),TRIM)
		metal.part(Vector3(side*.612,1.177,-.122),Vector3(.009,2.354,.051),BLACK)
	# One landing panel. Relief chevrons make the buttons distinguishable
	# at low detail even in the absence of a specular highlight.
	metal.part(Vector3(-.761,1.311,-.123),Vector3(.138,.411,.043),TRIM)
	metal.part(Vector3(-.761,1.311,-.149),Vector3(.122,.398,.016),BLACK)
	for i in 2:
		var y := 1.226+.157*i
		metal.part(Vector3(-.761,y,-.161),Vector3(.086,.086,.038),LIP,Vector3.ZERO,true)
		for side in [-1,1]:
			metal.part(Vector3(-.761+.011*side,y,-.181),Vector3(.027,.008,.004),
				BLACK,Vector3(0,0,-.67*side*(i*2-1)))
	_box(Vector3(1.204,.828,.185),Vector3(0,2.731,.004),tile)
	metal.part(Vector3(0,1.042,1.089),Vector3(1.24,2.083,.082),Color("506268"))
	metal.part(Vector3(0,.032,.558),Vector3(1.174,.038,1.063),Color("394345"))
	metal.part(Vector3(0,2.081,.558),Vector3(1.174,.04,1.075),TRIM)
	lamps.part(Vector3(0,2.055,.579),Vector3(.7,.016,.589),Color("d4dbcd"))
	for i in 4:
		metal.part(Vector3((i-1.5)*.302,1.039,1.041),Vector3(.012,2.079,.018),BLACK)
	metal.part(Vector3(0,.882,.933),Vector3(1.106,.044,.038),LIP)
	for side in [-1,1]:
		metal.part(Vector3(side*.37,.868,1.),Vector3(.032,.033,.113),TRIM)


func _box(dim: Vector3, at: Vector3, mat: Material) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = dim
	var part := MeshInstance3D.new()
	part.mesh = box
	part.material_override = mat
	part.position = at
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sill.add_child(part)
	return part


static func _bake(kit: Kit, title: String, lit := false) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.mesh = kit.finish()
	part.name = title
	var finish := Kit.material()
	if lit: finish.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	else:
		finish.metallic_specular = .38
		finish.roughness = .439
	part.material_override = finish
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return part


func slide(width: float, strength := 1., grip := 0., y := 0.) -> void:
	opening = clampf(width,.002,1.034)
	for i in 2:
		var x := (2*i-1)*(HALF+.5*opening)
		leaves[i].position.x = x
		faces[i].set_shader_parameter("offset",x)
		faces[i].set_shader_parameter("brightness",strength)
		faces[i].set_shader_parameter("grip",grip if i==1 else 0.)
		faces[i].set_shader_parameter("grip_height",y-leaves[i].position.y)


func empty_at(u: float) -> void:
	var gap := .653*(1.-smoothstep(.0,.298,u))+.914*smoothstep(.451,.853,u)
	slide(gap)
