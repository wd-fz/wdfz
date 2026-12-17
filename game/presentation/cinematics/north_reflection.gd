extends RefCounted
## Rearward diorama. A second full campus was expensive and its vehicle
## entrance disappeared into the fog. In this tiny world the camera moves
## by the same distance as the car. The gate and the people never move.
const Mirror := preload("res://game/presentation/cinematics/cut_rearview.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Street := preload("res://game/presentation/cinematics/north_avenue.gd")
const GateFrame := preload("res://game/presentation/cinematics/north_slider.gd")
const SURFACE := preload("res://game/presentation/cinematics/north_glass.gdshader")
const GRAIN := preload("res://assets/campus/architecture/pavers.png")
const SIDE := preload("res://game/presentation/cinematics/north_door.gdshader")
const INTERIOR := 1 << 10
const STONE := Color("777770")
const CAP := Color("ae9d82")
const RAIL := Color("4b5457")
const PAVERS := Color("a09989")
const WIDTH := 37.8
const SCHOOL := Vector3(-3.2,0.,67.)
const WATCHERS := 7
var mirror: Mirror
var side_view := SubViewport.new()
var flank := Camera3D.new()
var chrome := ShaderMaterial.new()
var doors: MeshInstance3D
var faces: MultiMeshInstance3D


func _init(glass: Mirror, cabin: Node3D, low: bool, garage: Node3D = null) -> void:
	mirror = glass
	if garage!=null:
		_garage(garage,cabin,low)
		return
	var env := mirror.env
	env.background_color = Color("bec9ca")
	env.fog_enabled = true
	env.fog_light_color = Color("aabdc3")
	env.fog_light_energy = .785
	env.fog_density = .00249
	env.fog_sky_affect = 0.
	mirror.rear.far = 188.
	var frame := Parts.new()
	_gate(frame)
	_school(frame)
	_plane_trees(frame)
	doors = _static_surface(frame,false)
	doors.name = "SchoolInGlass"
	_ground()
	_watchers()
	_rear_seat()
	_side_mirror(cabin,low)


## The car is still parked. Draw the real garage once into both
## mirrors, excluding all the glass, dashboard and hands on CUT.
func _garage(stage: Node3D, cabin: Node3D, low: bool) -> void:
	mirror.env.background_color = Color("12202b")
	mirror.env.ambient_light_color = Color("9ab6c5")
	mirror.env.ambient_light_energy = .532
	mirror.env.fog_enabled = true
	mirror.env.fog_light_color = Color("788e96")
	mirror.env.fog_light_energy = .244
	mirror.env.fog_density = .046
	_side_mirror(cabin,low)
	_rear_seat()
	mirror.rear.cull_mask = 1 | INTERIOR
	var a := Vector3(.125,1.344,-.42)
	mirror.look(stage.to_global(a),stage.to_global(a+Vector3(-.026,-.096,1.)),41.7)
	var b := Vector3(-.657,1.12,-.442)
	flank.look_at_from_position(stage.to_global(b),stage.to_global(b+Vector3(-.367,-.121,1.)))
	flank.far = 43.
	mirror.feed.render_target_update_mode = SubViewport.UPDATE_ONCE
	side_view.render_target_update_mode = SubViewport.UPDATE_ONCE


## The left wing mirror looks down the adjacent lane. Share the
## small reflection world, excluding the headrests and the rear sill.
func _side_mirror(cabin: Node3D, low: bool) -> void:
	side_view.name = "NeighbouringLane"
	side_view.gui_disable_input = true
	side_view.handle_input_locally = false
	side_view.size = Vector2i(116,50) if low else Vector2i(198,86)
	side_view.world_3d = mirror.feed.find_world_3d()
	side_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	cabin.add_child(side_view)
	side_view.add_child(flank)
	flank.keep_aspect = Camera3D.KEEP_WIDTH
	flank.near = .04
	flank.far = 156.
	flank.fov = 50.
	flank.current = true
	flank.cull_mask = 1
	flank.environment = mirror.env
	var glass := cabin.get_node("DriverDoorMirror/LeftDoorMirror") as MeshInstance3D
	chrome.shader = SIDE
	chrome.set_shader_parameter("lane",side_view.get_texture())
	RenderMaterials.set_override(glass,chrome)


func park() -> void:
	side_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	mirror.feed.render_target_update_mode = SubViewport.UPDATE_DISABLED


func restore() -> void:
	park()
	chrome.set_shader_parameter("lane",null)


func sample(distance: float, day: float, visible: bool) -> void:
	var eye := Vector3(.12,1.437,-distance)
	# A fixed mirror angle and focal length. Only the car's travel
	# changes the apparent size and separation of the two silhouettes.
	mirror.look(eye,eye+Vector3(.007,.052,1.),WIDTH,day*.372)
	if flank.is_inside_tree():
		var wing := Vector3(-.652,1.132,-distance-.732)
		flank.transform = Transform3D(Basis.IDENTITY,wing).looking_at(wing+Vector3(-.341,-.022,1.),Vector3.UP)
		side_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	mirror.feed.render_target_update_mode = SubViewport.UPDATE_ALWAYS if visible else SubViewport.UPDATE_DISABLED


func _static_surface(parts: Parts, ground: bool) -> MeshInstance3D:
	var batch := Mirror.mount(mirror.room,parts)
	var finish := ShaderMaterial.new()
	finish.shader = SURFACE
	finish.set_shader_parameter("ground",ground)
	finish.set_shader_parameter("paving",GRAIN)
	RenderMaterials.set_override(batch,finish)
	return batch


func _gate(frame: Parts) -> void:
	var centre := -GateFrame.OFFSET
	for side: float in [-1.,1.]:
		var x := centre+6.*side
		frame.part(Vector3(x,3.057,0.),Vector3(.842,6.114,.929),STONE)
		frame.part(Vector3(x,6.133,0.),Vector3(1.078,.263,1.207),CAP)
		frame.part(Vector3(x,5.927,0.),Vector3(.913,.153,1.017),RAIL)
		frame.part(Vector3(x,1.4,-.478),Vector3(.675,2.77,.083),Color("857e6f"))
		for i in 6:
			var cell := Vector3(x+side*(i+.5)*4.,.0,.117)
			frame.part(cell+Vector3(0,.736,0),Vector3(4.,1.472,.352),STONE)
			frame.part(cell+Vector3(0,1.504,0),Vector3(4.,.082,.432),CAP)
			frame.part(cell+Vector3(side*2.,1.614,0),Vector3(.371,3.228,.427),STONE)
			for h: float in [1.764,2.874]:
				frame.part(cell+Vector3(0,h,0),Vector3(4.,.089,.087),RAIL)
			for j in 8:
				frame.part(cell+Vector3(j*.494-1.727,2.243,.0),Vector3(.067,1.52,.076),RAIL)
	frame.part(Vector3(centre,5.473,.0),Vector3(11.7,.783,.626),STONE)
	frame.part(Vector3(centre,5.502,-.324),Vector3(9.714,.634,.032),Color("544137"))
	frame.part(Vector3(centre,5.913,.0),Vector3(11.78,.082,.686),CAP)
	var plaque := Label3D.new()
	plaque.name = "GateName"
	plaque.text = "武汉大学附属中学"
	plaque.font = GameUI.BASE_THEME.default_font
	plaque.font_size = 48
	plaque.outline_size = 0
	plaque.pixel_size = .472/48.
	plaque.modulate = Color("e0c594")
	plaque.shaded = false
	plaque.rotation.y = PI
	plaque.position = Vector3(centre,5.502,-.355)
	mirror.room.add_child(plaque)
	for i in 3:
		var p := Vector3(4.602+i*1.048,.538,.34)
		frame.part(p,Vector3(.378,1.076,.829),RAIL)
		frame.part(p+Vector3(0,.432,.0),Vector3(.393,.119,.884),CAP)
	var hut := Vector3(-6.148,0,2.904)
	frame.part(hut+Vector3.UP*1.445,Vector3(3.844,2.89,4.12),Color("a49783"))
	frame.part(hut+Vector3.UP*2.875,Vector3(4.197,.262,4.472),RAIL)
	frame.part(hut+Vector3(0,1.82,-2.066),Vector3(3.204,1.257,.026),Color("39484e"))


func _school(frame: Parts) -> void:
	# Compress the long approach in the reflection. Keep the teaching
	# block's five galleries, the 3.2 m storeys and 19 structural bays.
	var white := Color("d6c9ad")
	var shade := Color("635750")
	var brick := Color("955e47")
	var step := 61.4/19.
	frame.part(SCHOOL+Vector3(.0,8.,5.5),Vector3(62.,16.,11.),brick)
	for floor_id in 5:
		var p := SCHOOL+Vector3.UP*(floor_id*3.2)
		frame.part(p+Vector3(0,1.823,-.017),Vector3(61.6,2.756,.081),shade)
		frame.part(p+Vector3(0,.106,-.59),Vector3(62.,.265,1.21),white)
		for i in 19:
			var bay := p+Vector3((i-9)*step,1.774,-.106)
			var glass := Color("465864") if (i*7+floor_id*3)%5!=0 else Color("a2a696")
			frame.part(bay,Vector3(2.298,1.667,.071),glass)
			frame.part(bay-Vector3(.0,0.,.054),Vector3(.086,1.667,.052),CAP)
		if floor_id>0:
			frame.part(p+Vector3(0,.537,-.973),Vector3(61.7,.697,.114),brick)
			frame.part(p+Vector3(0,1.057,-.983),Vector3(61.7,.117,.123),white)
	for i in 20:
		frame.part(SCHOOL+Vector3((i-9.5)*step,8.,-.814),Vector3(.343,16.,.429),white)
	frame.part(SCHOOL+Vector3(.0,16.246,.015),Vector3(62.391,.597,2.643),white)
	frame.part(SCHOOL+Vector3(1.385,17.579,3.127),Vector3(8.179,2.325,6.818),brick)
	frame.part(SCHOOL+Vector3(1.385,18.742,3.127),Vector3(8.691,.353,7.043),white)


func _plane_trees(frame: Parts) -> void:
	for side: float in [-1.,1.]:
		for i in 9:
			var a := Vector3(side*(8.39+2.184*sin(i*3.456)),0.,6.+i*6.64)
			var h := 4.537+.708*cos(i*2.583)
			frame.part(a+Vector3.UP*2.1,Vector3(.374,4.32,.361),Color("645143"))
			for j in 5:
				var p := a+Vector3(.731*(j-2),h+.791*sin(4.317*j+i),cos(2.4*j))
				var c := Color("59603d").lerp(Color("a69c53"),.41+.41*sin(i+j))
				c.a = .51
				frame.part(p,Vector3(2.84,2.779,3.861),c,Vector3(.143,i,.34*cos(j)),true)


func _ground() -> void:
	var verge := Parts.new()
	verge.part(Vector3(0,-.113,-11.),Vector3(114.,.194,158.),PAVERS)
	var middle := Street.CENTRE
	var cross := Street.CROSS
	verge.part(Vector3(middle,-.043,-42.),Vector3(2.*Street.VERGE,.079,84.),Color("596064"))
	verge.part(Vector3(middle,-.037,cross),Vector3(74.,.071,2.*Street.VERGE),Color("62696b"))
	for side: float in [-1.,1.]:
		var edge := middle+side*3.961
		verge.part(Vector3(edge,.009,-49.),Vector3(.11,.01,51.),Color("e7e2c9"))
		verge.part(Vector3(middle+side*.098,.014,-51.44),Vector3(.103,.01,50.),Color("cfa867"))
		for i in 12:
			var at := Vector3(middle+(i-5.5)*.678,.009,cross+side*6.18)
			verge.part(at,Vector3(.38,.012,2.74),Color("d0cbb8"))
		for i in 5:
			var p := Vector3(middle+side*5.249,0.,-27.611-i*8.)
			verge.part(p+Vector3.UP*1.73,Vector3(.24,3.46,.27),STONE)
			verge.part(p+Vector3.UP*4.217,Vector3(3.751,4.568,4.163),Color(.32,.37,.24,.51),Vector3.ZERO,true)
			var house := p+Vector3(side*6.337,5.41,.0)
			verge.part(house,Vector3(7.032,10.818,7.99),CAP)
			for h: float in [-4.,-1.,2.]:
				verge.part(house+Vector3(-3.5*side,h,.0),Vector3(.174,1.631,7.173),RAIL)
	_static_surface(verge,true).name = "CrossingBehind"


func _watchers() -> void:
	var shadow := SchoolObjectModels.raw_mesh("figure_person_m0",FigureModel.SHADOW)
	if shadow==null: return
	var group := MultiMesh.new()
	group.transform_format = MultiMesh.TRANSFORM_3D
	group.mesh = shadow
	group.instance_count = WATCHERS
	for i in WATCHERS:
		var at := Vector3((i-3)*.922,.0,1.113+fposmod(i*.735,1.34))
		var turn := Basis(Vector3.UP,cos(i*4.13)*.548).rotated(Vector3.FORWARD,.087*sin(i*4.63))
		var scale := Vector3(1.16,1.025+.051*sin(i*1.62),1.)
		group.set_instance_transform(i,Transform3D(turn.scaled(scale),at))
	faces = MultiMeshInstance3D.new()
	faces.name = "AtTheThreshold"
	faces.multimesh = group
	var suit := StandardMaterial3D.new()
	suit.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	suit.albedo_color = Color("0b1014")
	faces.material_override = suit
	faces.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mirror.room.add_child(faces)


func _rear_seat() -> void:
	var headrests := Parts.new()
	for side: float in [-1.,1.]:
		var tilt := Vector3(0.,.0,side*.084)
		headrests.part(Vector3(side*.551,-.252,-1.53),Vector3(.472,.255,.18),Color("20272a"),tilt,true)
		headrests.part(Vector3(side*.606,.0,-1.53),Vector3(.23,.56,.10),Color("222627"),-tilt)
	headrests.part(Vector3(0,-.242,-1.646),Vector3(1.245,.11,.247),Color("333935"))
	var seat := Mirror.mount(mirror.rear,headrests,true)
	seat.name = "BackSeat"
	seat.layers = INTERIOR
