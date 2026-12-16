extends Node3D
## A local strip of the street immediately west of the campus wall.
## +X points back at school. The centre of the road is local X = 0.
const Displays := preload("res://game/presentation/cinematics/west_displays.gd")
const Cycle := preload("res://game/presentation/cinematics/west_cycle.gd")
const Trees := preload("res://game/presentation/cinematics/west_trees.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Sedan := preload("res://game/presentation/cinematics/cut_sedan.gd")
const WHEELS := preload("res://game/presentation/cinematics/west_roll.gdshader")
const PAVING := preload("res://game/presentation/cinematics/west_paving.gdshader")
const WALL := preload("res://game/presentation/cinematics/west_masonry.gdshader")
const PAVERS := preload("res://assets/campus/architecture/pavers.png")
const THEME := preload("res://content/ui/theme.tres")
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
const TRIM := Color("d5ceba")
const BRICK := Color("996545")
const BAR := Color("314042")
const SKY := Color("7d9698")
const DARK := Color("233136")
const LAMP := Color("fff2cc")
const TITLES := ["文具店","图文印刷","书店","早点","花店"]
const COLOURS := [Color("a04531"),Color("28695f"),Color("8a432c"),Color("38586b"),Color("94663e")]
var bike: Cycle
var footway: ShaderMaterial
var road := ShaderMaterial.new()
var trees := Trees.new()
var _vehicles: Array[MeshInstance3D] = []
var _wheels: Array[ShaderMaterial] = []
var _low := false
var _displays: Displays


func _init() -> void:
	name = "OutsideWest"
	position = Vector3(-AXIS-RollcallCard.EXIT_OFFSET*CampusGeometry.U2M,-.007,0.)
	_low = CampusData.tier<=0
	var kit := Parts.new()
	var finish := ShaderMaterial.new()
	finish.shader = WALL
	finish.set_shader_parameter("grain",PAVERS)
	_displays = Displays.new(kit,_low)
	_ground(kit)
	_terrace(kit)
	_poles(kit)
	var block := MeshInstance3D.new()
	block.name = "StreetFront"
	block.mesh = kit.finish()
	_displays = null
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


func _terrace(kit: Parts) -> void:
	var count := 4 if _low else 6
	for i in range(-count,count+1):
		var z := i*6.6+.721
		var floors := 2+posmod(i+1,2)+int(i<0)
		var brick := BRICK if posmod(i,3)==0 else Color("c5b393")
		var height := 3.617+3.24*floors
		kit.part(Vector3(-12.4,height*.5,z),Vector3(8.,height,6.598),brick)
		kit.part(Vector3(-8.421,height,z),Vector3(.47,.217,6.624),CEMENT)
		kit.part(Vector3(-8.377,1.728,z),Vector3(.421,3.477,6.48),DARK)
		for side: float in [-1.,1.]:
			kit.part(Vector3(-8.221,1.707,z+side*3.12),Vector3(.57,3.416,.347),CEMENT)
		_window(kit,i,z)
		for floor_id in floors:
			var y := 3.581+3.24*floor_id
			kit.part(Vector3(-8.316,y,z),Vector3(.291,.159,6.597),TRIM)
			for j in 3:
				var p := Vector3(-8.398,y+1.611,z+1.967*(j-1))
				if absi(i)>2:
					kit.part(p,Vector3(.139,1.57,1.492),SKY if (j+i)%2==0 else DARK)
				else:
					_bay(kit,p,posmod(j*3+floor_id*4+i*7,5)>=2)
		kit.spindle(Vector3(-8.122,0,z-3.15),Vector3(-8.122,height,z-3.15),.053,.055,TRIM,8)
		kit.part(Vector3(-8.126,height+.31,z+2.),Vector3(.68,.611,1.09),CEMENT)
		kit.spindle(Vector3(-8.017,height,z+2.317),Vector3(-8.017,height+1.765,z+2.317),.025,.016,BAR,6)


func _window(kit: Parts, index: int, z: float) -> void:
	var kind := posmod(index+2,COLOURS.size())
	var colour: Color = COLOURS[kind]
	var sign_at := Vector3(-7.913,3.051,z)
	kit.part(sign_at,Vector3(.294,.841,5.963),colour)
	kit.part(sign_at+Vector3(.151,.373,0),Vector3(.022,.029,5.771),TRIM)
	kit.part(sign_at+Vector3(.151,-.373,0),Vector3(.022,.029,5.771),TRIM)
	var level := Vector3(-8.082,1.318,z)
	kit.part(level,Vector3(.327,.178,5.868)+Vector3.UP*2.33,Color("283938"))
	for i in 5:
		var centre := Vector3(-7.889,1.371,z+1.137*(i-2))
		var tint := Color("496c6b") if (i+index)%3==1 else Color("364f51")
		if kind==2 or kind==3: tint = Color("554637")
		if i==2: tint = DARK
		tint.a = .5
		kit.part(centre,Vector3(.019,2.183,1.124),tint)
		kit.part(centre+Vector3(.027,.757,0),Vector3(.036,.068,1.137),BAR)
		kit.part(centre+Vector3(.027,.014,.561),Vector3(.036,2.21,.047),TRIM)
		kit.part(centre+Vector3(.028,.931,0),Vector3(.039,.021,.79),LAMP)
		kit.part(centre+Vector3(.027,-.303,0),Vector3(.031,.045,1.137),colour)
		if i==2:
			kit.part(centre+Vector3(.044,-.262,-.49),Vector3(.053,.379,.034),TRIM)
			continue
		if absi(index)<=2: _displays.fill(kind,centre,i,colour)
	kit.part(Vector3(-7.91,.097,z),Vector3(.981,.197,6.17),CEMENT)
	if absi(index)>2: return
	var cover := Vector3(-7.425,2.562,z)
	kit.part(cover,Vector3(.91,.063,5.948),colour,Vector3(0,0,-.183))
	kit.part(cover+Vector3(.441,-.132,0),Vector3(.047,.137,5.945),colour)
	for side: float in [-1.,1.]:
		var end := cover+Vector3(.399,-.109,2.776*side)
		kit.spindle(end,end+Vector3(-.92,-.416,0),.011,.012,BAR,6)
	_displays.outside(kind,z,colour)
	_words(TITLES[kind],sign_at+Vector3(.171,0,0),.551)


func _words(words: String, at: Vector3, height: float) -> void:
	var sign := Label3D.new()
	sign.font = THEME.default_font
	sign.text = words
	sign.font_size = 64
	sign.pixel_size = height/64.
	sign.outline_size = 0
	sign.modulate = LAMP
	sign.rotation.y = PI*.5
	sign.position = at
	add_child(sign)


func _bay(kit: Parts, centre: Vector3, light: bool) -> void:
	kit.part(centre,Vector3(.125,1.71,1.548),BAR)
	kit.part(centre+Vector3(.067,0,0),Vector3(.054,1.507,1.422),SKY if light else DARK)
	kit.part(centre+Vector3(.116,-.82,0),Vector3(.343,.125,1.673),CEMENT)
	kit.part(centre+Vector3(.106,.436,0),Vector3(.026,.055,1.468),TRIM)
	kit.part(centre+Vector3(.106,0,.143),Vector3(.026,1.523,.047),TRIM)
	if light:
		kit.part(centre+Vector3(.106,-.163,-.49),Vector3(.029,1.161,.376),Color("b8b5a5"))
	elif not _low:
		kit.part(centre+Vector3(.35,-.966,.378),Vector3(.443,.537,.823),TRIM)
		kit.spindle(centre+Vector3(.565,-.966,.304),centre+Vector3(.589,-.966,.304),.22,.209,STEEL_GREY)
		for j in 7:
			kit.part(centre+Vector3(.591,-1.138+.057*j,.308),Vector3(.011,.014,.411),CEMENT)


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
