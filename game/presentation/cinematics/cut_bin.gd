extends RefCounted
## Inside the service bin. Local Y points out of the mouth and local +Z
## is its numbered front, opposite the hinge. The fixed exterior is part
## of the original room mesh, so it never needs hiding or duplicating.
const Sight := preload("res://game/presentation/cinematics/cut_sight.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const FILM := preload("res://game/presentation/cinematics/bin_film.gdshader")
const GREEN := Color("405e50")
const LIP := Color("305043")
const DARK := Color("1c3029")
const BOLT := Color("7b8074")
const REAR := -.399
const SPAN := .806
const SEAL := .032
var mouth := Node3D.new()
var lid := Node3D.new()
var lining := ShaderMaterial.new()
var label := Node3D.new()
var focus := Node3D.new()
var knock_times := PackedFloat32Array()
var exposure := 1.
var angle := 0.
var depth := .63
var _duration := 5.6
var _click := 4.8
var _noise := 1.
var _sound := Vector3.ZERO
var _lamp: OmniLight3D
var _bounce: OmniLight3D
var ceiling: SubViewport
var _screen: StandardMaterial3D


static func gaze(eye: Transform3D, amount: float) -> Transform3D:
	if amount<=0.: return eye
	# Look up through the mouth at the actual overhead fittings, retaining
	# the player's yaw. Do not change the controller's seated or walk pose.
	var frame := Basis.from_euler(Vector3(1.284,eye.basis.get_euler().y,0.))
	return Transform3D(eye.basis.slerp(frame,amount),eye.origin)


func _init(parent: Node3D, stage: DeathStage) -> void:
	_duration = float(DeathSceneCatalog.SCENES.trash[2])
	for event: Array in DeathCueSheet.script_for("trash"):
		if event[1]=="dread.knock": knock_times.append(float(event[0])*_duration)
		if event[1]=="foley.drawerShut": _click = float(event[0])*_duration
	_noise = .22 if stage.reduced_flash else 1.
	var fov := deg_to_rad(stage.cam.fov)*.5
	var viewport := stage.cam.get_viewport().get_visible_rect().size
	var slope := tan(fov)
	if stage.cam.keep_aspect==Camera3D.KEEP_WIDTH:
		slope *= viewport.y/maxf(1.,viewport.x)
	depth = clampf(.46/slope,.495,.935)
	mouth.name = "ThirdBin"
	parent.add_child(mouth)
	mouth.rotation.x = PI*.5
	mouth.position = Vector3(0,.014,depth)
	mouth.add_child(focus)
	mouth.add_child(lid)
	lid.name = "HingedCover"
	lid.position = Vector3(0,SEAL,REAR)
	_case()
	_cover()
	_liner(stage.low_detail)
	_tag()
	if not stage.live_scene: _ceiling(stage)
	elif stage.shk<.92 and stage._world is CampusWorld:
		_sight(parent,stage)
	sample(0.)


static func _mount(parent: Node3D, pieces: Parts, title: String) -> MeshInstance3D:
	var model := MeshInstance3D.new()
	model.name = title
	model.mesh = pieces.finish()
	model.material_override = Parts.material()
	parent.add_child(model)
	return model


func _case() -> void:
	var shell := Parts.new()
	for side: float in [-1.,1.]:
		shell.part(Vector3(.402*side,-.469,0),Vector3(.031,.936,.81),GREEN)
		shell.part(Vector3(0,-.469,.391*side),Vector3(.793,.936,.027),LIP)
		shell.part(Vector3(.405*side,-.006,0),Vector3(.049,.023,.832),GREEN)
		shell.part(Vector3(0,-.006,.39*side),Vector3(.819,.023,.046),GREEN)
		for h: float in [-.218,-.417,-.636]:
			shell.part(Vector3(0,h,.383*side),Vector3(.785,.018,.026),DARK)
			shell.part(Vector3(.387*side,h,0),Vector3(.026,.018,.748),DARK)
		for dx: float in [-.048,.048]:
			shell.part(Vector3(.286*side+dx,-.037,REAR),Vector3(.02,.119,.061),LIP)
			shell.part(Vector3(.286*side+dx,-.041,REAR+.034),Vector3(.02,.02,.011),BOLT,Vector3.ZERO,true)
		shell.part(Vector3(.286*side,SEAL,REAR),Vector3(.152,.014,.014),BOLT)
	shell.part(Vector3(0,-.953,0),Vector3(.81,.044,.81),DARK)
	_mount(mouth,shell,"MouldedRim")


func _cover() -> void:
	var cover := Parts.new()
	cover.part(Vector3(0,.015,.402),Vector3(.862,.032,.831),GREEN)
	cover.part(Vector3(0,.026,.414),Vector3(.747,.023,.692),LIP)
	# A rolled edge seats around the rim. The latch and its two fasteners
	# have the same pivot as the ribs; there is no detached moving plate.
	for side: float in [-1.,1.]:
		cover.part(Vector3(.423*side,-.01,.406),Vector3(.016,.04,.829),LIP)
		cover.part(Vector3(0,-.009,.403+.412*side),Vector3(.845,.04,.016),LIP)
		cover.part(Vector3(.286*side,.0,.025),Vector3(.067,.042,.086),DARK,Vector3.ZERO,true)
		cover.part(Vector3(.338*side,-.007,.389),Vector3(.01,.016,.664),LIP)
		cover.part(Vector3(.068*side,-.02,.788),Vector3(.018,.048,.046),DARK)
		cover.part(Vector3(.068*side,-.044,.787),Vector3(.011,.005,.011),BOLT,Vector3.ZERO,true)
		cover.part(Vector3(.276*side,-.014,.117),Vector3(.102,.019,.007),LIP,Vector3(0,-.78*side,0))
		cover.part(Vector3(.276*side,-.014,.645),Vector3(.102,.019,.007),LIP,Vector3(0,.78*side,0))
	cover.part(Vector3(0,-.041,.793),Vector3(.159,.012,.023),BOLT)
	for x in 5:
		cover.part(Vector3((x-2)*.116,-.009,.39),Vector3(.009,.023,.668),LIP)
	for z in 4:
		cover.part(Vector3(0,-.008,.062+z*.218),Vector3(.684,.018,.008),LIP)
	_mount(lid,cover,"PressedUnderside")


func _liner(low: bool) -> void:
	# A continuous rounded rectangle turns over the rim and down the
	# outside. More material gathers at the corners than on the flat sides.
	var cloth := SurfaceTool.new()
	cloth.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sides := 84 if low else 156
	var rows := 11 if low else 21
	for i in sides+1:
		var u := float(i)/sides
		var a := TAU*u
		var axis := Vector2(cos(a),sin(a))
		axis /= pow(pow(absf(axis.x),9.)+pow(absf(axis.y),9.),1./9.)
		var corner := absf(axis.x*axis.y)
		var draw := .065+.022*sin(5.*a)+.024*sin(9.*a+.12)
		for j in rows+5:
			var v := minf(1.,float(j)/rows)
			var height := lerpf(-.916,-.026,v)
			var fold := .5+.34*sin(27.*a+v*5.+2.*cos(7.*a))+.16*sin(37.*a-3.*v)
			var inset := ((.016+.069*corner)*fold+.068*(1.-v))*(1.-smoothstep(.87,1.,v))
			var radius := .373-inset
			match j-rows:
				1:
					radius = .378
					height = .008+.003*fold
				2:
					radius = .411
					height = .009+.005*fold
				3:
					radius = .433
					height = -.004
				4:
					radius = .43+.009*fold
					height = -draw
			cloth.set_uv(Vector2(u,height))
			cloth.add_vertex(Vector3(axis.x*(radius+.008),height,axis.y*(radius-.012)))
			if i>0 and j>0:
				var k := i*(rows+5)+j
				var back := k-rows-5
				for idx in [back-1,k-1,back,k-1,k,back]: cloth.add_index(idx)
	cloth.generate_normals()
	var liner := MeshInstance3D.new()
	liner.name = "FoldedLiner"
	liner.mesh = cloth.commit()
	lining.shader = FILM
	liner.material_override = lining
	mouth.add_child(liner)


func _tag() -> void:
	# A folded corner of the waste slip stays pinched in the seal. It
	# echoes the torn edge in the final view from the front of the bin.
	mouth.add_child(label)
	label.name = "PaperCorner"
	label.position = Vector3(.176,.011,.372)
	var tag := Parts.new()
	var paper := Color("cdc5a8")
	tag.part(Vector3(0,0,-.036),Vector3(.096,.0012,.075),paper)
	tag.part(Vector3(.012,.001,-.006),Vector3(.107,.0014,.028),Color("a8a58f"))
	for i in 7:
		tag.part(Vector3(.012,.0011,-.026-i*.0054),Vector3(.043+.013*sin(i*7.1),.0008,.001),Color("69675d"))
	for i in 13:
		tag.part(Vector3((i-6)*.007,.0,-.074),Vector3(.007,.001,.006+.005*sin(i*5.1)),paper)
	_mount(label,tag,"Perforations")


## A fixed forward gaze would look through the rim straight at the
## exterior of the same bin. Capture the overhead view from that eye
## once, in the original room, before the lid covers it. The player's
## camera and world layers are left alone.
func _sight(parent: Node3D, stage: DeathStage) -> void:
	var eye := stage.cam
	var size := 272 if stage.low_detail else 480
	ceiling = Sight.capture(parent,eye,gaze(eye.global_transform,1.),size,rad_to_deg(2.*atan2(.456,depth)),14.)
	ceiling.name = "ServiceCeiling"
	var far_edge := depth+SPAN+.097
	var pane := QuadMesh.new()
	pane.size = Vector2.ONE*.912*(far_edge/depth)
	var ink := StandardMaterial3D.new()
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_screen = ink
	ink.albedo_texture = ceiling.get_texture()
	ink.disable_fog = true
	var background := MeshInstance3D.new()
	background.name = "AboveRim"
	background.mesh = pane
	background.material_override = ink
	background.rotation.y = PI
	background.position = Vector3(0,.014*far_edge/depth,far_edge)
	background.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(background)


func restore() -> void:
	if is_instance_valid(ceiling): ceiling.render_target_update_mode = SubViewport.UPDATE_DISABLED
	if _screen!=null: _screen.albedo_texture = null


func _ceiling(stage: DeathStage) -> void:
	# Only used by standalone inspection. Actual gameplay sees the
	# service room through the opening, lit by its own fixtures.
	var ceiling_panels := Parts.new()
	ceiling_panels.part(Vector3(0,1.69,0),Vector3(5.,.1,5.),Color("696e67"))
	for i in 7:
		ceiling_panels.part(Vector3((i-3)*.6,1.638,0),Vector3(.012,.008,5.),DARK)
		ceiling_panels.part(Vector3(0,1.638,(i-3)*.6),Vector3(5.,.008,.012),DARK)
	ceiling_panels.part(Vector3(-.16,1.601,.14),Vector3(1.32,.093,.269),LIP)
	ceiling_panels.part(Vector3(-.16,1.543,.14),Vector3(1.28,.028,.242),BOLT)
	_mount(mouth,ceiling_panels,"UtilityCeiling")
	var tubes := Parts.new()
	for side: int in [-1,1]:
		tubes.part(Vector3(-.16,1.52,.14+.051*side),Vector3(1.21,.024,.034),Color("dfe4d3"))
	var lamp := _mount(mouth,tubes,"FluorescentTubes")
	(lamp.material_override as StandardMaterial3D).shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_lamp = stage.motive_light(Vector3(-.16,1.34,.14),Color("cedacb"),1.,3.5,mouth)
	_bounce = stage.motive_light(Vector3(.116,-.52,.109),Color("abc1c7"),.24,1.54,mouth)


func sample(t: float) -> void:
	var seconds := t*_duration
	var hits := Vector3(seconds-knock_times[0],seconds-knock_times[1],seconds-knock_times[2])
	_sound = Vector3(.34,-.13,.13)
	if hits.z>=0.: _sound = Vector3(.19,-.12,.33)
	elif hits.y>=0.: _sound = Vector3(-.26,-.14,-.32)
	# The hinge sticks as the liner catches. Then gravity carries the
	# leading edge to the seal at the click. No light survives closure.
	angle = 1.726-1.005*smoothstep(.61,2.46,seconds)
	angle -= .441*smoothstep(2.62,3.64,seconds)
	angle -= .112*smoothstep(3.82,4.31,seconds)
	var drop := clampf((seconds-4.36)/(_click-4.36),0.,1.)
	angle = maxf(0.,angle*(1.-drop*drop))
	lid.rotation.x = -angle
	exposure = smoothstep(0.,.92,angle)
	var tug := sin(PI*smoothstep(.04,.75,seconds))+.73*sin(PI*smoothstep(.34,1.22,seconds))
	label.rotation.x = -.17-.54*smoothstep(.16,.61,angle)+.37*tug*_noise
	lining.set_shader_parameter("age",hits)
	lining.set_shader_parameter("motion",_noise)
	lining.set_shader_parameter("crinkle",tug)
	lining.set_shader_parameter("opening",exposure)
	if _lamp!=null:
		_lamp.light_energy = 1.92*exposure
		_bounce.light_energy = .39*sqrt(exposure)
	focus.position = Vector3(0,.012,-.015)


func sound_position() -> Vector3:
	return mouth.to_global(_sound)


## Use the layout's existing service point and sight the number plate,
## just outside its collision box. Keep the actual eye for path tests.
static func station(world: Node3D) -> Transform3D:
	if not world is CampusWorld or (world as CampusWorld).scene_id!="trash1": return Transform3D.IDENTITY
	var room := (world as CampusWorld).layout
	for row in room.get("grid",[]).size():
		var col := String(room.grid[row]).find("X")
		if col<0: continue
		var cell := CampusGeometry.tile_center(room,col,row)
		var at := CampusGeometry.to_scene(room,cell)
		return world.global_transform*Transform3D(Basis.IDENTITY,Vector3(at.x,0,at.y))
	return Transform3D.IDENTITY


## At the original bin only the materials caught in the seal and the
## paper number sit above the existing model. The plain test site has no
## fixture, so supply a complete little closed cart in that case.
func outside(parent: Node3D, original: bool) -> void:
	var skin := Parts.new()
	var rim := Parts.new()
	var steel := Color("78807c")
	if not original:
		for side: float in [-1.,1.]:
			skin.part(Vector3(side*.357,.586,0),Vector3(.037,.948,.718),GREEN,Vector3(0,0,-.046*side))
			skin.part(Vector3(0,.586,.357*side),Vector3(.711,.948,.037),LIP,Vector3(.046*side,0,0))
			skin.part(Vector3(side*.293,.114,-.304),Vector3(.086,.223,.223),Color("171b1b"),Vector3.ZERO,true)
			skin.part(Vector3(side*.334,.114,-.304),Vector3(.022,.097,.097),steel,Vector3.ZERO,true)
			skin.part(Vector3(.304*side,.122,.276),Vector3(.072,.235,.084),DARK)
		skin.part(Vector3(0,.141,0),Vector3(.667,.052,.674),DARK)
		skin.part(Vector3(0,1.043,0),Vector3(.804,.061,.8),LIP)
		skin.part(Vector3(0,1.135,0),Vector3(.86,.079,.842),GREEN)
		for j in 5:
			skin.part(Vector3((j-2)*.166,1.179,0),Vector3(.026,.027,.72),GREEN)
		_mount(parent,skin,"ServiceCart")
	var reflection := OmniLight3D.new()
	reflection.name = "ReflectedWorkLight"
	reflection.position = Vector3(-.90,1.29,.78)
	reflection.omni_range = 1.74
	reflection.light_color = Color("d6e5d6")
	reflection.light_energy = 3.84
	reflection.light_specular = .18
	reflection.light_cull_mask = CampusLighting.WORLD_LIGHT_MASK
	parent.add_child(reflection)
	# The two pressed corner strips follow the measured taper from
	# the wheel shelf to the integral lip on the existing cart.
	for side: float in [-1.,1.]:
		rim.part(Vector3(.312*side,.592,.373),Vector3(.018,.849,.018),LIP)
		rim.part(Vector3(.379*side,.592,.276),Vector3(.026,.851,.024),LIP,Vector3(0,0,-.041*side))
		rim.part(Vector3(.373*side,1.022,0),Vector3(.033,.038,.739),GREEN)
		rim.part(Vector3(.401*side,1.099,0),Vector3(.038,.026,.789),LIP)
	rim.part(Vector3(0,.169,.371),Vector3(.7,.031,.03),LIP)
	rim.part(Vector3(0,1.029,.38),Vector3(.776,.036,.022),GREEN)
	var bag := Color("22272b")
	for i in 48:
		var a := float(i)/48.
		var x := lerpf(-.398,.398,a)
		var fold := .046+.017*cos(39.*a)+.011*sin(77.*a)
		rim.part(Vector3(x,1.093-fold*.5,.404),Vector3(.025,fold,.013+.01*sin(93.*a)),bag,
			Vector3(.092*cos(58.*a),.33*sin(51.*a),0.))
	rim.part(Vector3(0,1.167,.403),Vector3(.814,.011,.013),LIP)
	rim.part(Vector3(0,.851,.386),Vector3(.354,.345,.035),DARK)
	for i in 4:
		rim.part(Vector3(0,.36+i*.047,.372),Vector3(.43,.009,.008),DARK)
	rim.part(Vector3(0,.85,.406),Vector3(.315,.313,.012),Color("706e61"))
	rim.part(Vector3(0,.85,.414),Vector3(.301,.297,.009),Color("a6a28f"))
	for side: float in [-1.,1.]:
		rim.part(Vector3(.126*side,.969,.421),Vector3(.015,.015,.007),steel,Vector3.ZERO,true)
		rim.part(Vector3(.127*side,.734,.42),Vector3(.011,.01,.006),DARK,Vector3.ZERO,true)
	# A stamped block numeral, with all three strokes on the face of
	# the card. The baked paint underneath cuts off the upper stroke.
	for j in 3:
		rim.part(Vector3(0,.85+(j-1)*.09,.42),Vector3(.122,.021,.003),DARK)
	rim.part(Vector3(.053,.85,.42),Vector3(.019,.187,.003),DARK)
	_mount(parent,rim,"SeamAndNumber")
	var remnant := label.duplicate() as Node3D
	parent.add_child(remnant)
	remnant.name = "CaughtSlip"
	remnant.position = Vector3(-.176,1.088,.42)
	remnant.rotation = Vector3(-1.87,0.,.033)
