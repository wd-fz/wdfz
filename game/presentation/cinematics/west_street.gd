extends Node3D
## A local strip of the street immediately west of the campus wall.
## +X points back at school. The centre of the road is local X = 0.
const Terrace := preload("res://game/presentation/cinematics/street_terrace.gd")
const Cycle := preload("res://game/presentation/cinematics/west_cycle.gd")
const Trees := preload("res://game/presentation/cinematics/west_trees.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Sedan := preload("res://game/presentation/cinematics/cut_sedan.gd")
const WHEELS := preload("res://game/presentation/cinematics/west_roll.gdshader")
const PAVING := preload("res://game/presentation/cinematics/west_paving.gdshader")
const WALL := preload("res://game/presentation/cinematics/west_masonry.gdshader")
const PAVERS := preload("res://assets/campus/architecture/pavers.png")
const AXIS := 6.75
const ASPHALT := -.128
const RADIUS := .311
const NEAR_AT := 3.889
const FAR_AT := 2.757
const WIDTH := 3.522
const FAR_WALK := 4.981
const OFF_CAMERA := 5.889
const STEEL_GREY := Color("778482")
const CEMENT := Color("9c9889")
const BAR := Color("314042")
const DARK := Color("233136")
const LAMP := Color("fff2cc")
var bike: Cycle
var footway: ShaderMaterial
var road := ShaderMaterial.new()
var trees := Trees.new()
var _vehicles: Array[MeshInstance3D] = []
var _wheels: Array[ShaderMaterial] = []
var _low := false


func _init() -> void:
	name = "OutsideWest"
	position = Vector3(-AXIS-RollcallCard.EXIT_OFFSET*CampusGeometry.U2M,-.007,0.)
	_low = CampusData.tier<=0
	var kit := Parts.new()
	var finish := ShaderMaterial.new()
	finish.shader = WALL
	finish.set_shader_parameter("grain",PAVERS)
	_ground(kit)
	var count := 4 if _low else 6
	Terrace.new().build(self,kit,_low,-count,count)
	_poles(kit)
	var block := MeshInstance3D.new()
	block.name = "StreetFront"
	block.mesh = kit.finish()
	RenderMaterials.set_override(block,finish)
	add_child(block)
	trees.plant(self,_low)
	bike = Cycle.new(_low)
	add_child(bike)
	for paint: Color in [Color("9da8a6"),Color("5a3931")]:
		var saloon := Sedan.parked(_low,paint,true)
		_fit_wheels(saloon)
		add_child(saloon)
		saloon.rotation.y = PI*.5 if _vehicles.is_empty() else -PI*.5
		_vehicles.append(saloon)
	for part: GeometryInstance3D in find_children("*","GeometryInstance3D",true,false):
		part.layers = CampusLighting.CUT_LAYER
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func near_car() -> MeshInstance3D:
	return _vehicles[0]


func far_car() -> MeshInstance3D:
	return _vehicles[1]


func _fit_wheels(saloon: MeshInstance3D) -> void:
	for i in saloon.mesh.get_surface_count():
		var source := saloon.get_active_material(i)
		if source is ShaderMaterial and source.shader==Sedan.Finish:
			source.set_shader_parameter("street",true)
		if source is not StandardMaterial3D: continue
		var index := ["N04","K06","N02"].find(String(source.get_meta("reference_id","")))
		if index<0: continue
		var stock := source as StandardMaterial3D
		var roll := ShaderMaterial.new()
		roll.shader = WHEELS
		roll.set_shader_parameter("finish",index)
		roll.set_shader_parameter("grain",stock.albedo_texture)
		RenderMaterials.set_surface_override(saloon,i,roll)
		_wheels.append(roll)


func sample(t: float) -> void:
	# The camera has turned into the school. Park the unseen traffic at
	# one reproducible pose, including on a seek directly into the fog.
	if t>=OFF_CAMERA and not visible: return
	visible = t<OFF_CAMERA
	t = minf(t,OFF_CAMERA)
	var y := ASPHALT-(.009 if _low else .007)
	var near := Vector3(1.745,y,(NEAR_AT-t)*9.451)
	var far := Vector3(-1.694,y,(t-FAR_AT)*6.634)
	_vehicles[0].position = near
	_vehicles[1].position = far
	# Both saloons drive nose first; their local axes are opposite.
	for i in _wheels.size():
		var travel := -near.z if i*2<_wheels.size() else far.z
		_wheels[i].set_shader_parameter("angle",-travel/RADIUS)
	road.set_shader_parameter("car",Vector2(near.x,near.z))
	road.set_shader_parameter("second_car",Vector2(far.x,far.z))
	trees.leaves.set_shader_parameter("seconds",t)
	bike.sample(t)
	if bike.visible: footway.set_shader_parameter("cycle",Vector2(bike.position.x+WIDTH+FAR_WALK*.5,bike.position.z))


func _slab(at: Vector3, size: Vector2, surface: ShaderMaterial) -> void:
	var mesh := PlaneMesh.new()
	mesh.size = size
	mesh.material = surface
	var strip := MeshInstance3D.new()
	strip.mesh = mesh
	strip.position = at
	add_child(strip)


func _ground(kit: Parts) -> void:
	road.shader = PAVING
	road.set_shader_parameter("paving",PAVERS)
	road.set_shader_parameter("simple",_low)
	var stock := ReferenceFinishes.material("D03",CampusData.tier)
	if stock!=null: road.set_shader_parameter("asphalt",stock.albedo_texture)
	_slab(Vector3(0,ASPHALT,0),Vector2(WIDTH*2.,145.),road)
	footway = road.duplicate() as ShaderMaterial
	footway.set_shader_parameter("pavement",true)
	for side: float in [-1.,1.]:
		var width := 3.218 if side>0. else FAR_WALK
		var paving := (footway.duplicate() as ShaderMaterial) if side>0. else footway
		_slab(Vector3((WIDTH+width*.5)*side,-.008,0),Vector2(width,145.),paving)
		kit.part(Vector3(side*(WIDTH+.064),-.074,0),Vector3(.153,.151,141.),CEMENT)
		for i in range(-17,18):
			kit.part(Vector3(side*(WIDTH+.052),.003,float(i)*1.087),Vector3(.154,.002,.013),BAR)
			if i%4!=1: continue
			var cover := Vector3(side*3.314,ASPHALT+.003,i*.978)
			kit.part(cover,Vector3(.348,.011,.606),DARK)
			for j in 10:
				kit.part(cover+Vector3(0,.006,.056*j-.256),Vector3(.31,.009,.018),STEEL_GREY)


func _poles(kit: Parts) -> void:
	for side: float in [-1.,1.]:
		for i in range(-3,4):
			var a := Vector3(side*4.037,0,i*16.24+side*5.77)
			var b := a+Vector3.UP*6.982
			kit.spindle(a,b,.097,.052,BAR,9)
			kit.spindle(a,a+Vector3.UP*.861,.132,.107,STEEL_GREY,9)
			var lamp := b+Vector3(-side*1.276,.396,0)
			kit.spindle(b,lamp,.058,.041,BAR,7)
			kit.part(lamp,Vector3(.947,.111,.417),STEEL_GREY,Vector3.ZERO,true)
			kit.part(lamp-Vector3.UP*.034,Vector3(.819,.117,.312),LAMP,Vector3.ZERO,true)
			if i==-3 or side>0.: continue
			for wire in 2:
				var eye := b-Vector3.UP*(.65+.23*wire)
				for piece in 9:
					var s := piece/9.
					var t := s+1./9.
					var p := eye+Vector3(0,-.374*sin(s*PI),-16.24*s)
					var q := eye+Vector3(0,-.374*sin(t*PI),-16.24*t)
					kit.spindle(p,q,.014,.014,BAR,4)
