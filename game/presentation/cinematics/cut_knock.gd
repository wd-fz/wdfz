extends RefCounted
## Seven seconds at one closed dormitory door. The name, lock and trim
## live on the leaf. The light and the shoes are on its opposite side.
const Kit := preload("res://game/presentation/cinematics/cut_furniture.gd")
const GRAPHITE := preload("res://game/presentation/cinematics/name_card.gdshader")
const LIGHT := preload("res://game/presentation/cinematics/under_door.gdshader")
const BRASS := Color("9d8059")
const TRIM := Color("513625")
const DARK := Color("211919")
const NAME_HEIGHT := 1.75
var threshold := Node3D.new()
var leaf := Node3D.new()
var anchor := Node3D.new()
var ink := ShaderMaterial.new()
var cast_light := ShaderMaterial.new()
var lettering := MeshInstance3D.new()
var stroke := MeshInstance3D.new()
var feet: Array[MeshInstance3D] = []
var pitch := 0.
var lift := 0.
var writing := 0.
var inspect := 0.
var turn := 0.
var dim := 0.
var energy := 0.
var name_text := ""


func _init(parent: Node3D, stage: DeathStage, wood: StandardMaterial3D, tile: StandardMaterial3D) -> void:
	parent.add_child(threshold)
	threshold.name = "Threshold"
	parent.add_child(anchor)
	anchor.name = "Look"
	threshold.add_child(leaf)
	leaf.name = "DormitoryDoor"
	wood.normal_scale = .446
	wood.emission_enabled = true
	wood.emission_texture = wood.albedo_texture
	wood.emission = Color("ad927b")
	wood.emission_energy_multiplier = .196
	wood.uv1_scale = Vector3(.953,.575,.953)
	var jamb := Kit.new()
	for side in [-1,1]:
		jamb.part(Vector3(side*.505,1.07,-.017),Vector3(.088,2.14,.176),TRIM)
		jamb.part(Vector3(side*.47,1.07,-.108),Vector3(.008,2.14,.017),Color("845a40"))
		jamb.part(Vector3(side*.552,1.07,-.094),Vector3(.027,2.14,.048),DARK)
	jamb.part(Vector3(0,2.095,-.017),Vector3(.996,.093,.173),TRIM)
	jamb.part(Vector3(0,2.055,-.105),Vector3(.94,.012,.019),Color("8a6343"))
	jamb.part(Vector3(0,2.145,-.013),Vector3(1.128,.032,.204),DARK)
	_bake(jamb,"Frame",threshold)
	# At the gap the viewer can see the threshold, its warm grazing
	# light and the actual toe boxes that interrupt it.
	_box(Vector3(1.053,.031,.815),Vector3(0,-.016,-.212),tile,threshold)
	_box(Vector3(.911,1.974,.066),Vector3(0,1.063,0),wood,leaf)
	_hardware()
	_card(stage)
	_shoes()
	sample(0.,stage.shk)


func _hardware() -> void:
	var wood := Kit.new()
	for course: Vector2 in [Vector2(.529,.661),Vector2(1.299,.58)]:
		var h := course.y
		for side in [-1,1]:
			wood.part(Vector3(side*.307,course.x,-.034),Vector3(.023,h,.019),TRIM)
			wood.part(Vector3(side*.291,course.x,-.037),Vector3(.01,h-.031,.013),Color("35271c"))
			wood.part(Vector3(0,course.x+side*(h-.023)*.5,-.034),Vector3(.623,.023,.019),TRIM)
			wood.part(Vector3(0,course.x+side*(h-.051)*.5,-.037),Vector3(.581,.006,.013),DARK)
	wood.part(Vector3(0,.101,-.036),Vector3(.908,.049,.015),Color("493d2e"))
	wood.part(Vector3(0,.084,-.047),Vector3(.908,.006,.006),BRASS)
	_bake(wood,"Moulding",leaf)
	var lock := Kit.new()
	for i in 3:
		lock.part(Vector3(.458,.268+.746*i,-.048),Vector3(.024,.107,.023),BRASS)
		lock.part(Vector3(.457,.269+.746*i,-.058),Vector3(.028,.009,.018),DARK)
	lock.part(Vector3(-.379,1.012,-.042),Vector3(.062,.206,.019),BRASS)
	lock.part(Vector3(-.379,1.036,-.074),Vector3(.039,.039,.063),Color("675135"))
	lock.part(Vector3(-.379,.966,-.059),Vector3(.022,.031,.034),DARK,Vector3.ZERO,true)
	lock.part(Vector3(-.314,1.036,-.114),Vector3(.146,.023,.024),BRASS)
	lock.part(Vector3(-.314,1.043,-.127),Vector3(.136,.004,.003),Color("b8a582"))
	lock.part(Vector3(-.254,1.036,-.113),Vector3(.034,.029,.037),BRASS,Vector3.ZERO,true)
	lock.part(Vector3(0,1.478,-.04),Vector3(.035,.035,.021),BRASS,Vector3.ZERO,true)
	lock.part(Vector3(0,1.478,-.052),Vector3(.018,.018,.009),DARK,Vector3.ZERO,true)
	_bake(lock,"Lock",leaf,true)


func _card(stage: DeathStage) -> void:
	var surround := Kit.new()
	surround.part(Vector3(0,NAME_HEIGHT,-.038),Vector3(.397,.158,.012),DARK)
	surround.part(Vector3(0,NAME_HEIGHT,-.046),Vector3(.383,.149,.008),BRASS)
	surround.part(Vector3(0,NAME_HEIGHT,-.052),Vector3(.335,.124,.009),Color("493b2b"))
	for side in [-1,1]:
		surround.part(Vector3(.179*side,NAME_HEIGHT,-.056),Vector3(.012,.012,.006),Color("524333"),Vector3.ZERO,true)
		surround.part(Vector3(.179*side,NAME_HEIGHT,-.06),Vector3(.009,.002,.001),DARK,Vector3(0,0,.8*side))
		surround.part(Vector3(0,NAME_HEIGHT+.055*side,-.063),Vector3(.337,.009,.009),BRASS)
	_bake(surround,"Holder",leaf,true)
	var base := ReferenceFinishes.material("J02",0 if stage.low_detail else CampusData.tier)
	var paper := base.duplicate() as StandardMaterial3D if base!=null else StandardMaterial3D.new()
	paper.albedo_color = Color("ede2c9")
	paper.emission_enabled = true
	paper.emission = Color("907d62")
	paper.emission_energy_multiplier = .486
	_box(Vector3(.324,.113,.005),Vector3(0,NAME_HEIGHT,-.058),paper,leaf)
	name_text = String(StudentCast.PEOPLE[StudentCast.resolve(stage.character)]["name"])
	var title := TextMesh.new()
	title.text = name_text
	title.font = GameUI.BASE_THEME.default_font
	title.font_size = 88
	title.pixel_size = .088/88.
	title.depth = .0002
	title.curve_step = .83
	var bounds := title.get_aabb()
	ink.shader = GRAPHITE
	ink.set_shader_parameter("extent",Vector4(bounds.position.x,bounds.position.y,
		maxf(bounds.size.x,.0001),maxf(bounds.size.y,.0001)))
	lettering.mesh = title
	lettering.name = "Graphite"
	lettering.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lettering.material_override = ink
	lettering.rotation.y = PI
	lettering.position = Vector3(0,NAME_HEIGHT,-.061)-lettering.basis*bounds.get_center()
	leaf.add_child(lettering)
	# The tracing line grows from left to right in the plane of the card.
	var margin := Node3D.new()
	margin.name = "Writing"
	margin.position = Vector3(0,NAME_HEIGHT-.046,-.0611)
	margin.rotation.y = PI
	leaf.add_child(margin)
	var line := BoxMesh.new()
	line.size = Vector3(.02,.00143,.00054)
	var pencil := StandardMaterial3D.new()
	pencil.albedo_color = Color("413833")
	pencil.roughness = 1.
	stroke.name = "Underline"
	stroke.mesh = line
	stroke.material_override = pencil
	stroke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	margin.add_child(stroke)


func _shoes() -> void:
	var backlit := StandardMaterial3D.new()
	backlit.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	backlit.albedo_color = Color("c4ad84")
	_box(Vector3(.951,.121,.009),Vector3(0,.058,.043),backlit,threshold)
	var shoes := _toes()
	var leather := Kit.material()
	for side in [-1,1]:
		var toe := MeshInstance3D.new()
		toe.mesh = shoes
		toe.material_override = leather
		toe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		threshold.add_child(toe)
		toe.position = Vector3(.116*side,0,.123)
		toe.rotation.y = -.084*side
		feet.append(toe)
	var spill := MeshInstance3D.new()
	var pool := QuadMesh.new()
	pool.size = Vector2(1.401,1.)
	cast_light.shader = LIGHT
	spill.mesh = pool
	spill.material_override = cast_light
	spill.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spill.position = Vector3(0,.002,-.492)
	spill.rotation.x = PI*.5
	threshold.add_child(spill)


## The low camera sees the flat outsole below a rounded toe, with the
## instep rising behind the jamb. The pair shares the same mesh.
static func _toes() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sections := [
		Vector3(-.151,.001,.008),Vector3(-.145,.038,.026),Vector3(-.123,.053,.052),
		Vector3(-.096,.059,.061),Vector3(-.066,.061,.068),Vector3(-.023,.056,.082),
		Vector3(.041,.049,.127),Vector3(.103,.045,.115),Vector3(.123,.038,.081)
	]
	const STEPS := 16
	for i in sections.size():
		var section: Vector3 = sections[i]
		for j in STEPS+1:
			var angle := PI*j/STEPS
			var height := section.z*pow(maxf(sin(angle),0.),.615)
			st.set_color(Color("15191b") if height<.017 else Color("303336"))
			st.add_vertex(Vector3(section.y*cos(angle),height,section.x))
			if i*j==0: continue
			var b := (i-1)*(STEPS+1)+j-1
			var c := b+STEPS+1
			for index in [b,c,b+1,b+1,c,c+1]: st.add_index(index)
	st.generate_normals()
	return st.commit()


static func _box(size: Vector3, at: Vector3, surface: Material, parent: Node3D) -> void:
	var piece := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = size
	piece.mesh = shape
	piece.material_override = surface
	piece.position = at
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(piece)


static func _bake(kit: Kit, title: String, parent: Node3D, brass := false) -> MeshInstance3D:
	var piece := MeshInstance3D.new()
	piece.name = title
	piece.mesh = kit.finish()
	var mat := Kit.material()
	if brass:
		mat.metallic = .257
		mat.roughness = .37
	piece.material_override = mat
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(piece)
	return piece


func sample(t: float, motion: float) -> void:
	var seconds := 7.*t
	var shake := 0.
	for beat: float in [0.,.48,.96]:
		var x := seconds-beat
		if x>0.: shake += sin(x*95.)*exp(-21.*x)
	leaf.position.z = -.009*shake*motion
	writing = smoothstep(4.,5.6,seconds)
	ink.set_shader_parameter("amount",writing)
	stroke.position.x = -.12+.11*writing
	stroke.scale.x = 1.+11.*writing
	for foot in feet: foot.visible = seconds>2.
	cast_light.set_shader_parameter("occlude",1. if seconds>2. else 0.)
	inspect = smoothstep(2.,2.8,seconds) if seconds<4. else 0.
	turn = smoothstep(4.,4.6,seconds)
	dim = smoothstep(5.8,7.,seconds)
	pitch = -.05 if seconds<2. else (-.55*inspect if seconds<4. else .12*turn)
	lift = -.5*motion if seconds<2. else 0.
	# When the camera is locked the insert itself reframes under the
	# captured line of sight. Never modify the player's pose or FOV.
	var depth := 1.46-.127*smoothstep(.29,1.9,seconds)
	var ground := -1.592
	if seconds<4.:
		depth = lerpf(depth,.715,inspect)
		ground = lerpf(ground,depth*tan(pitch*motion+.104*motion-.027)-.035,inspect)
	else:
		depth = lerpf(.936,.428,turn*.678+.322*writing)
		ground = depth*tan(pitch*motion+.062)-NAME_HEIGHT
	threshold.position = Vector3(0,ground,depth)
	threshold.rotation.x = -.371*(1.-minf(motion,1.))*inspect
	var height := lerpf(NAME_HEIGHT,.039,inspect)
	anchor.position = threshold.transform*Vector3(0,height,leaf.position.z-.063)
	energy = (2.659-1.458*inspect-.898*turn)*(1.-.739*dim)
