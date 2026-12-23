extends Node3D
## West pedestrian lane. Its origin is the white stripe on the campus.
## Local +X is the reader's face and local -X leads out of school.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const METAL := preload("res://game/presentation/cinematics/west_steel.gdshader")
const SCAN := preload("res://game/presentation/cinematics/west_scan.gdshader")
const THEME := preload("res://content/ui/theme.tres")
const LATCH := 1.26
const OPEN := 1.92
const AXIS := .623
const PIVOT := -.039
const WIDTH := .601
const DISPLAY := Vector3(.149,1.167,-1.14)
const ALLOY := Color("a4afb0")
const STEEL := Color("637477")
const SEAM := Color("263339")
const INK := Color("111a24")
const SEAL := Color("101518")
const LABEL := Color("eae9dc")
var pivots: Array[Node3D] = []
var signal_lamp := StandardMaterial3D.new()
var display := ShaderMaterial.new()
var status: Label3D
var _case := ShaderMaterial.new()
var optics: Node3D
var _paper := false
var _ready_word := ""


func _init(student: String, paper: bool) -> void:
	name = "WestLane"
	_paper = paper
	_ready_word = "已核验" if paper else "请通行"
	var steel := ReferenceFinishes.material("N06",CampusData.tier)
	_case.shader = METAL
	_case.set_shader_parameter("plain",CampusData.tier==0)
	if steel!=null: _case.set_shader_parameter("steel",steel.albedo_texture)
	var body := Parts.new()
	var lights := Parts.new()
	_housing(body,lights)
	for side: float in [-1.,1.]: _hinge(body,side)
	_bake(self,body,_case,"Case")
	signal_lamp.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	signal_lamp.emission_enabled = true
	signal_lamp.emission_energy_multiplier = .82
	_bake(self,lights,signal_lamp,"Indicators")
	_screen(student)
	_optics()
	for part: GeometryInstance3D in find_children("*","GeometryInstance3D",true,false):
		part.layers = CampusLighting.CUT_LAYER


func _optics() -> void:
	var bracket := Parts.new()
	var center := Vector3(.032,1.556,DISPLAY.z)
	bracket.part(center,Vector3(.157,.142,.359),SEAM,Vector3(0,0,.065))
	bracket.part(center+Vector3(.03,.072,0),Vector3(.218,.015,.382),ALLOY)
	for side: float in [-1.,1.]:
		for j in 4:
			var bulb := center+Vector3(.082,0,side*(.082+.021*j))
			bracket.spindle(bulb,bulb+Vector3.RIGHT*.003,.005,.005,LABEL,8)
	for i in 9:
		var edge := Vector3(.177,.032,(i-4)*.104)
		bracket.part(edge,Vector3(.154,.022,.082),Color("c09848"))
		for j in 3:
			bracket.part(edge+Vector3(.044*(j-1),.013,0),Vector3(.019,.006,.069),SEAM)
	_bake(self,bracket,_case,"SensorHood")
	var iris := Parts.new()
	for j in 3:
		var start := Vector3(.009*j,0,0)
		iris.spindle(start,start+Vector3.RIGHT*.009,.058-j*.013,.056-j*.013,[INK,STEEL,Color("152638")][j],20)
	iris.part(Vector3(.028,.017,.009),Vector3(.004,.009,.024),Color("a4c4c5"),Vector3(.38,0,0))
	optics = _bake(self,iris,_case,"Lens")
	optics.position = center+Vector3.RIGHT*.069


func sample(t: float, tint: Color) -> void:
	var green := _paper or t>=LATCH
	optics.rotation.z = .049+.197*smoothstep(.16,.83,t)*(1.-smoothstep(LATCH,OPEN,t))
	var angle := smoothstep(LATCH,OPEN,t)*PI*.5
	for i in pivots.size(): pivots[i].rotation.y = (-angle if i==0 else angle)
	signal_lamp.albedo_color = tint
	signal_lamp.emission = tint
	display.set_shader_parameter("indicator",tint)
	display.set_shader_parameter("progress",1. if green else smoothstep(.117,LATCH,t))
	display.set_shader_parameter("accepted",float(green))
	status.modulate = LABEL.lerp(tint,.38)
	var line := _ready_word if green else "核验中"
	if status.text!=line: status.text = line


func _bake(parent: Node3D, data: Parts, material: Material, title: String) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.name = title
	part.mesh = data.finish()
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	RenderMaterials.set_override(part,material)
	parent.add_child(part)
	return part


func _housing(body: Parts, lights: Parts) -> void:
	# The original paper slot is 57 cm across and 77.5 cm above ground.
	var at := Vector3(0,0,DISPLAY.z)
	body.part(at+Vector3(0,.039,0),Vector3(.29,.078,.99),SEAM)
	body.part(at+Vector3(0,.761,0),Vector3(.228,1.378,.864),ALLOY)
	body.part(at+Vector3(0,.758,0),Vector3(.162,1.367,.94),STEEL)
	for s: float in [-1.,1.]:
		for back: float in [-1.,1.]:
			var c := at+Vector3(.08*back,.075,.435*s)
			body.spindle(c,c+Vector3.UP*1.367,.035,.035,ALLOY)
		body.part(at+Vector3(.115,.75,.381*s),Vector3(.004,1.314,.006),SEAM)
		body.part(at+Vector3(-.114,.748,.366*s),Vector3(.003,1.302,.005),SEAM)
		for height: float in [.142,.873,1.391]:
			var screw := at+Vector3(.115,height,.408*s)
			body.spindle(screw,screw+Vector3(.004,0,0),.008,.006,STEEL,10)
			body.part(screw+Vector3(.004,0,0),Vector3(.0014,.0022,.009),SEAL,Vector3(.68*s,0,0))
	body.part(at+Vector3(.117,.444,0),Vector3(.008,.488,.71),SEAM)
	body.part(at+Vector3(.121,.444,0),Vector3(.006,.473,.695),STEEL)
	for line in 10:
		body.part(at+Vector3(.125,.268+line*.021,0),Vector3(.005,.011,.45),INK)
	body.part(at+Vector3(.116,.775,0),Vector3(.034,.115,.639),SEAM)
	body.part(at+Vector3(.132,.775,0),Vector3(.012,.072,.591),ALLOY)
	body.part(at+Vector3(.14,.775,0),Vector3(.008,.055,.57),SEAL)
	body.part(at+Vector3(.164,.746,0),Vector3(.066,.012,.596),STEEL,Vector3(0,0,-.11))
	body.part(at+Vector3(0,1.446,0),Vector3(.244,.032,.941),SEAM)
	body.part(at+Vector3(0,1.474,0),Vector3(.255,.022,.949),ALLOY)
	lights.part(at+Vector3(.117,1.447,0),Vector3(.014,.021,.848),LABEL)
	lights.part(at+Vector3(0,1.446,.47),Vector3(.209,.021,.009),LABEL)
	var second := Vector3(0,0,.791)
	body.part(second+Vector3.UP*.039,Vector3(.285,.078,.277),SEAM)
	body.part(second+Vector3.UP*.585,Vector3(.229,1.047,.228),ALLOY)
	body.part(second+Vector3.UP*1.109,Vector3(.244,.054,.24),INK)
	lights.part(second+Vector3.UP*1.136,Vector3(.237,.024,.236),LABEL)
	body.part(second+Vector3.UP*1.166,Vector3(.242,.035,.242),STEEL)
	var span := RollcallCard.EXIT_HALF_WIDTH*2.*CampusGeometry.U2M
	body.part(Vector3(0,.036,0),Vector3(.14,.025,span),LABEL)


func _screen(student: String) -> void:
	var rim := Parts.new()
	rim.part(DISPLAY-Vector3.RIGHT*.023,Vector3(.032,.384,.671),INK)
	rim.part(DISPLAY-Vector3.RIGHT*.009,Vector3(.009,.35,.639),SEAM)
	rim.part(DISPLAY+Vector3(-.004,.196,0),Vector3(.092,.014,.68),STEEL)
	rim.part(DISPLAY+Vector3(-.013,-.26,0),Vector3(.029,.082,.572),INK)
	for s: float in [-1.,1.]:
		rim.part(DISPLAY+Vector3(.001,-.26,.226*s),Vector3(.008,.013,.072),ALLOY)
	_bake(self,rim,_case,"Bezel")
	var panel := MeshInstance3D.new()
	panel.name = "Display"
	var glass := QuadMesh.new()
	glass.size = Vector2(.61664,.328)
	display.shader = SCAN
	glass.material = display
	panel.mesh = glass
	panel.position = DISPLAY
	panel.rotation.y = PI*.5
	panel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(panel)
	_text("西小门",Vector3(.007,-.259,0),.062,LABEL)
	_text(student,Vector3(.006,.062,-.092),.105,LABEL)
	status = _text("",Vector3(.006,-.042,-.092),.064,LABEL)


func _text(words: String, at: Vector3, size: float, color: Color) -> Label3D:
	var label := Label3D.new()
	label.text = words
	label.font = THEME.default_font
	label.font_size = 80
	label.pixel_size = size/80.
	label.outline_size = 0
	label.modulate = color
	label.rotation.y = PI*.5
	label.position = DISPLAY+at
	label.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(label)
	return label


func _hinge(body: Parts, side: float) -> void:
	var pivot := Node3D.new()
	pivot.position = Vector3(PIVOT,0,side*AXIS)
	add_child(pivot)
	pivots.append(pivot)
	var hardware := Parts.new()
	for height: float in [.337,.92]:
		var at := pivot.position+Vector3.UP*height
		body.part(at+Vector3(0,0,side*.049),Vector3(.136,.148,.081),SEAM)
		body.spindle(at-Vector3.UP*.066,at+Vector3.UP*.066,.051,.051,STEEL)
		hardware.part(Vector3(0,height,-side*.076),Vector3(.059,.092,.151),ALLOY)
		for d: float in [.053,.126]:
			var bolt := Vector3(0,height,-side*d)
			hardware.spindle(bolt-Vector3.RIGHT*.037,bolt+Vector3.RIGHT*.037,.012,.012,SEAM,10)
	hardware.spindle(Vector3.UP*.155,Vector3.UP*1.04,.025,.025,ALLOY)
	var centre := Vector3(0,.632,-side*WIDTH*.5)
	for d: float in [-1.,1.]:
		hardware.part(centre+Vector3(0,d*.398,0),Vector3(.023,.017,WIDTH),STEEL)
	hardware.part(centre+Vector3(0,0,-side*WIDTH*.5),Vector3(.024,.804,.012),SEAM)
	hardware.part(centre+Vector3(0,.019,0),Vector3(.019,.021,WIDTH),LABEL)
	for j in 5:
		hardware.part(centre+Vector3(0,-.034,side*(j-2)*.087),Vector3(.019,.047,.033),
			LABEL,Vector3(-side*.54,0,0))
	_bake(pivot,hardware,_case,"Hinges")
	var pane := Parts.new()
	pane.part(centre,Vector3(.013,.795,WIDTH-.008),Color.WHITE)
	var acrylic := StandardMaterial3D.new()
	acrylic.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	acrylic.albedo_color = Color(.42,.69,.76,.39)
	acrylic.roughness = .23
	acrylic.emission_enabled = true
	acrylic.emission = Color("43626c")
	acrylic.emission_energy_multiplier = .49
	_bake(pivot,pane,acrylic,"Glass")
