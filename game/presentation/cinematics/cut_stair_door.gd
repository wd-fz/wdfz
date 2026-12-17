extends RefCounted
## The existing stair lining supplies the wall, lintel and passage.
## This local insert adds the pair of leaves during the rooftop cut.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const GLASS := preload("res://game/presentation/cinematics/stair_glass.gdshader")
const HALF := CampusPortals.DOOR_HALF
const CLEAR := StairLining.CLEAR_HEIGHT
const WIDTH := 1.017
const PIVOT := HALF-.063
const LANE := PIVOT-WIDTH*.5
const PAINT := Color("566b69")
const SEAM := Color("243432")
const EDGE := Color("89938b")
const STEEL := Color("9ba39e")
const SOLE := Color("131d20")
var sill := Node3D.new()
var swing := Node3D.new()
var latch := Node3D.new()
var closer: MeshInstance3D
var glass := ShaderMaterial.new()
var light := ShaderMaterial.new()
var opening := 0.
var strike := 5.87


static func station(world: Node3D) -> Transform3D:
	if not world is CampusWorld or (world as CampusWorld).scene_id!="teach6":
		return Transform3D.IDENTITY
	for portal in CampusData.rules().stair_doorways("teach6"):
		var side: Vector2 = portal.lateral
		var n: Vector2 = portal.normal
		var at: Vector2 = portal.center-n*(StairLining.HALF_TILE-.063)
		var axes := Basis(Vector3(side.x,0.,side.y),Vector3.UP,Vector3(n.x,0.,n.y))
		return world.global_transform*Transform3D(axes,Vector3(at.x,.002,at.y))
	return Transform3D.IDENTITY


func _init(parent: Node3D) -> void:
	sill.name = "RoofLanding"
	parent.add_child(sill)
	sill.add_child(swing)
	swing.name = "MovingLeaf"
	swing.position = Vector3(PIVOT,0,.019)
	swing.add_child(latch)
	latch.name = "ReturnLever"
	latch.position = Vector3(.096-WIDTH,1.045,-.057)
	_frame()
	_hinged()
	_pane()
	_hardware()
	_lintel()
	sample(0.)


func _bake(parts: Parts, parent: Node3D, label: String) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.name = label
	m.mesh = parts.finish()
	m.material_override = Parts.material()
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(m)
	return m


func _frame() -> void:
	var frame := Parts.new()
	for sign_x in [-1.,1.]:
		frame.part(Vector3(sign_x*(HALF-.031),CLEAR*.5,.003),Vector3(.062,CLEAR,.118),SEAM)
		frame.part(Vector3(sign_x*(HALF-.041),CLEAR*.5,-.064),Vector3(.094,CLEAR,.017),PAINT)
		frame.part(Vector3(sign_x*(HALF-.023),CLEAR*.5,-.075),Vector3(.012,CLEAR,.008),EDGE)
		for y in [.175,1.05,2.028]:
			frame.part(Vector3(sign_x*(HALF-.049),y,-.075),Vector3(.018,.018,.009),STEEL,Vector3.ZERO,true)
	frame.part(Vector3(0,CLEAR-.041,-.011),Vector3(HALF*2,.079,.123),SEAM)
	frame.part(Vector3(0,CLEAR-.043,-.078),Vector3(HALF*2,.084,.013),PAINT)
	frame.part(Vector3(0,.013,0),Vector3(2.*HALF,.026,.102),STEEL)
	for z in [-.037,-.014,.014,.037]:
		frame.part(Vector3(0,.028,z),Vector3(2.*PIVOT,.004,.004),SEAM)
	# The narrow leaf stays bolted. Its folded kick plate and louvers
	# remain in place when the handle of the other leaf turns.
	var span := 2.*PIVOT-WIDTH-.005
	var x := -.5*WIDTH-.0025
	frame.part(Vector3(x,1.128,.018),Vector3(span,2.184,.053),PAINT.darkened(.126))
	frame.part(Vector3(x,.158,-.013),Vector3(span-.027,.228,.009),EDGE.darkened(.22))
	frame.part(Vector3(x,.56,-.016),Vector3(span-.152,.367,.012),SEAM)
	for i in 9:
		frame.part(Vector3(x,.426+i*.035,-.03),Vector3(span-.184,.03,.026),PAINT,Vector3(.367,0.,0.))
	frame.part(Vector3(PIVOT-WIDTH-.011,1.13,-.037),Vector3(.036,2.185,.018),SEAM)
	for y in [.166,2.058]:
		frame.part(Vector3(x+.204,y,-.038),Vector3(.034,.178,.024),STEEL)
		frame.part(Vector3(x+.204,y,-.058),Vector3(.018,.097,.019),SEAM)
	# A pressed metal floor number, high enough to clear the vent.
	frame.part(Vector3(x,1.637,-.011),Vector3(.348,.269,.014),SEAM)
	frame.part(Vector3(x,1.637,-.022),Vector3(.333,.254,.012),Color("d6cbb1"))
	frame.part(Vector3(x,1.637,-.032),Vector3(.301,.226,.008),Color("334844"))
	_bake(frame,sill,"JambAndFixedLeaf")
	var type := TextMesh.new()
	type.font = GameUI.BASE_THEME.default_font
	type.font_size = 82
	type.pixel_size = .00223
	type.text = "6F"
	type.depth = .003
	var plaque := MeshInstance3D.new()
	plaque.name = "LevelSix"
	sill.add_child(plaque)
	plaque.mesh = type
	plaque.rotation.y = PI
	plaque.position = Vector3(x,1.635,-.041)-plaque.basis*type.get_aabb().get_center()
	var cream := StandardMaterial3D.new()
	cream.albedo_color = Color("e4dfb8")
	cream.roughness = .81
	plaque.material_override = cream
	plaque.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _hinged() -> void:
	var kit := Parts.new()
	var centre := -WIDTH*.5
	# Cut the opening through the skin rather than covering a solid slab.
	kit.part(Vector3(centre,.648,0.),Vector3(WIDTH,1.224,.055),PAINT)
	kit.part(Vector3(centre,2.039,0.),Vector3(WIDTH,.362,.055),PAINT)
	for side in [-1.,1.]:
		kit.part(Vector3(centre+side*.367,1.559,0.),Vector3(WIDTH-.734,.598,.055),PAINT)
		kit.part(Vector3(centre+side*.223,1.559,-.031),Vector3(.046,.655,.036),SEAM)
		kit.part(Vector3(centre+side*.216,1.559,-.053),Vector3(.016,.632,.009),EDGE)
		kit.part(Vector3(centre,1.559+side*.309,-.037),Vector3(.483,.048,.026),SEAM)
		kit.part(Vector3(centre,1.559+side*.302,-.057),Vector3(.448,.015,.009),EDGE)
		kit.part(Vector3(centre+side*.491,1.132,-.032),Vector3(.012,2.138,.012),SEAM)
	for y in [.245,1.115,1.969]:
		kit.part(Vector3(-.039,y,-.035),Vector3(.081,.095,.013),STEEL)
		kit.part(Vector3(.0,y,-.033),Vector3(.021,.137,.026),EDGE)
		for k in 2:
			kit.part(Vector3(-.055,y+(k-.5)*.05,-.045),Vector3(.008,.008,.006),SOLE,Vector3.ZERO,true)
	kit.part(Vector3(centre,.158,-.034),Vector3(WIDTH-.062,.23,.013),EDGE.darkened(.22))
	for i in 7:
		kit.part(Vector3(-.114-.135*i,.071,-.043),Vector3(.01,.01,.005),SEAM,Vector3.ZERO,true)
	for i in 23:
		var at := Vector3(-.133-.726*absf(sin(i*3.469)),.068+.162*absf(sin(i*7.61)),-.042)
		kit.part(at,Vector3(.01+.088*absf(cos(i*4.68)),.0021,.002),STEEL,Vector3(0.,0.,.51*sin(i*3.81)))
	_bake(kit,swing,"Enamel")


func _pane() -> void:
	var pane := MeshInstance3D.new()
	pane.name = "WiredGlass"
	swing.add_child(pane)
	pane.position = Vector3(-WIDTH*.5,1.559,.014)
	var quad := QuadMesh.new()
	quad.size = Vector2(.456,.616)
	pane.mesh = quad
	pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glass.shader = GLASS
	pane.material_override = glass
	var spill := MeshInstance3D.new()
	sill.add_child(spill)
	spill.name = "LandingLight"
	spill.position = Vector3(LANE,.016,-.867)
	var floor_plane := PlaneMesh.new()
	floor_plane.size = Vector2(2.36,1.75)
	spill.mesh = floor_plane
	spill.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	light.shader = GLASS
	light.set_shader_parameter("ground",true)
	spill.material_override = light


func _lintel() -> void:
	# A caged lamp just inside the reveal is the source of the
	# amber strip under the door. Light only the passing costume.
	var housing := Parts.new()
	housing.part(Vector3(LANE,CLEAR-.015,.262),Vector3(.46,.03,.142),SEAM)
	housing.part(Vector3(LANE,CLEAR-.032,.262),Vector3(.431,.009,.123),EDGE)
	for i in 6:
		housing.part(Vector3(LANE-.2025+i*.081,CLEAR-.067,.262),Vector3(.005,.006,.099),SEAM)
		for side in [-1.,1.]:
			housing.part(Vector3(LANE-.2025+i*.081,CLEAR-.047,.262+side*.047),Vector3(.005,.036,.005),SEAM)
	_bake(housing,sill,"LampCage")
	var lamp := MeshInstance3D.new()
	lamp.name = "LandingTube"
	sill.add_child(lamp)
	var tube := BoxMesh.new()
	tube.size = Vector3(.41,.025,.086)
	lamp.mesh = tube
	lamp.position = Vector3(LANE,CLEAR-.05,.262)
	lamp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var bulb := StandardMaterial3D.new()
	bulb.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	bulb.albedo_color = Color("eed5ab")
	lamp.material_override = bulb
	var back := OmniLight3D.new()
	sill.add_child(back)
	back.position = Vector3(LANE,CLEAR-.158,.225)
	back.light_color = Color("ffc883")
	back.light_cull_mask = CampusLighting.CUT_LAYER
	back.light_specular = .112
	back.omni_range = 1.942
	back.light_energy = 1.243


func _hardware() -> void:
	var fixed := Parts.new()
	fixed.part(Vector3(latch.position.x,.996,-.037),Vector3(.068,.212,.019),EDGE)
	for y in [.943,1.045]:
		fixed.part(Vector3(latch.position.x,y,-.052),Vector3(.058,.058,.026),SEAM,Vector3.ZERO,true)
	fixed.part(Vector3(latch.position.x,.939,-.067),Vector3(.006,.022,.008),STEEL)
	fixed.part(Vector3(-.206,2.094,-.073),Vector3(.265,.118,.084),EDGE)
	fixed.part(Vector3(-.206,2.094,-.123),Vector3(.263,.076,.013),SEAM)
	_bake(fixed,swing,"Backplate")
	var lever := Parts.new()
	lever.part(Vector3(0,0,-.041),Vector3(.026,.027,.09),STEEL)
	lever.part(Vector3(.072,0,-.085),Vector3(.163,.029,.03),STEEL)
	lever.part(Vector3(.088,0,-.085),Vector3(.113,.031,.032),SEAM)
	lever.part(Vector3(.151,0,-.066),Vector3(.022,.029,.052),STEEL)
	_bake(lever,latch,"Grip")
	var arm := Parts.new()
	arm.part(Vector3.ZERO,Vector3(.021,.029,1.),STEEL)
	closer = _bake(arm,sill,"DoorCloser")


func sample(seconds: float) -> void:
	# The final foley has a short draw, then the steel stop .67 s in.
	var turn := smoothstep(3.62,3.897,seconds)
	var release := smoothstep(4.091,4.342,seconds)
	var hit := maxf(0.,seconds-strike)
	var bounce := sin(hit*29.)*exp(-hit*13.5)
	latch.rotation.z = -.433*(turn-release)+.084*bounce
	opening = 1.474*smoothstep(3.753,4.312,seconds)
	opening *= 1.-pow(smoothstep(strike-.67,strike,seconds),1.82)
	opening += .031*absf(bounce)
	swing.rotation.y = opening
	var from := Vector3(.152,2.265,-.13)
	var to := swing.transform*Vector3(-.206,2.114,-.119)
	closer.position = (from+to)*.5
	closer.basis = Basis.looking_at(to-from,Vector3.UP)*Basis.from_scale(Vector3(1.,1.,from.distance_to(to)))
	light.set_shader_parameter("angle",opening)
	glass.set_shader_parameter("angle",opening)
