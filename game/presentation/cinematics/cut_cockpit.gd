extends RefCounted
## One coordinate frame for the live driver and the detached preview.
## The shell's authored units are metres with -Z through the windscreen.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const CABIN := 1 << (CarChaseView.CABIN_LAYER-1)
const DRIVER := CABIN | CampusLighting.CUT_LAYER | CampusLighting.HAND_LAYER
var bay := Node3D.new()
var road: CarChaseView
var shell: Node3D
var wheel: MeshInstance3D
var hands: HandsView
var glass: MeshInstance3D
var glow := OmniLight3D.new()
var clock := MeshInstance3D.new()
var radio := MeshInstance3D.new()
var _stage: DeathStage
var _rim_alpha := 0.
var _rim_shown := false
var _live_hands: HandsView
var _was_shown := false
var _steer := 0.
var stopped := 0.                      # how far the car has run down: the engine is heard with the needles
var _needles: Array[Node3D] = []
var _needle_angles := Vector2.ZERO
var _asphalt := Vector3.ZERO
var _dash_skin: Material
var _pad: MeshInstance3D


## The north-gate ending uses the detached cabin without a death camera.
func _init(parent: Node3D, stage: DeathStage, driving: bool, driver := StudentCast.DEFAULT) -> void:
	_stage = stage
	if stage!=null: road = stage._world as CarChaseView
	bay.name = "CockpitInsert"
	parent.add_child(bay)
	bay.rotation.y = PI
	if road!=null:
		shell = road.camera.get_node("Dash/CabinShell")
		wheel = road._wheel as MeshInstance3D
		_steer = float(road._state.get("steering",0.))
		_asphalt = road._highway.position
		_needles = [road._speed_needle,road._tach_needle]
		_needle_angles = Vector2(road._speed_needle.rotation.z,road._tach_needle.rotation.z)
		_live_hands = road.camera.get_node_or_null("Hands") as HandsView
		if _live_hands!=null:
			_was_shown = _live_hands.visible
			_live_hands.hide()
	else:
		wheel = CarChaseView.build_cabin(bay,true) as MeshInstance3D
		# Parked previews also need the matte dial covers. Only the road
		# camera owns live instruments, so build the same pair on this shell.
		_needles = [CarChaseView.gauge_needle(bay,-.057),CarChaseView.gauge_needle(bay,.067)]
		_needle_angles = Vector2(.129,-.063) if driving else Vector2(2.17,2.17)
		stop_gauges(0.)
		var body := CarChaseView.CABIN.new()
		bay.add_child(body)
		var dim := StandardMaterial3D.new()
		dim.albedo_color = Color("384447")
		dim.roughness = .14
		body.build(dim)
		shell = body
	_rim_shown = wheel.visible
	_rim_alpha = wheel.transparency
	glass = shell.get_node("LaminatedWindscreen")
	_pad = shell.get_node("DashboardShell")
	_dash_skin = _pad.material_override
	if _dash_skin is StandardMaterial3D:
		# A metre of hide has the same grain on the curved brow and the
		# narrow lower return, even when the lens dips below the wheel.
		var leather := _dash_skin.duplicate() as StandardMaterial3D
		leather.uv1_triplanar = true
		leather.uv1_scale = Vector3.ONE*3.8
		leather.emission_energy_multiplier = .24
		_pad.material_override = leather
	_knee_pad()
	if driving:
		hands = HandsView.new()
		bay.add_child(hands)
		hands.set_character(stage.character if stage!=null else driver)
		hands.set_driving(true,_steer)
		hands.update(0.,false,false,false,true,false,false)
		hands.light(.46,Color("baccd9"),false)
	glow.name = "DashboardSpill"
	glow.light_cull_mask = DRIVER | (0 if stage==null or stage.live_scene else 1)
	glow.light_color = Color("a6c8d6")
	glow.light_energy = .46
	glow.light_specular = .19
	glow.position = Vector3(.025,.13,-.26)
	glow.omni_range = 1.55
	glow.omni_attenuation = 1.1
	bay.add_child(glow)
	var screen := shell.get_node("RadioDisplay") as MeshInstance3D
	bay.add_child(clock)
	clock.name = "Clock1800"
	clock.position = screen.position+Vector3(.051,0,.003)
	clock.scale = Vector3(1.24,1.15,1.)
	clock.mesh = _digits()
	clock.material_override = _lamp(Color("c7d9b4"))
	bay.add_child(radio)
	radio.name = "RadioScale"
	radio.position = screen.position+Vector3(-.039,0,.003)
	var scale := Parts.new()
	for i in 16:
		var h := .0034 if i%4!=0 else .007
		scale.part(Vector3((i-7.5)*.0042,0.,0.),Vector3(.0013,h,.0006),Color.WHITE)
	scale.part(Vector3(-.006,.001,.001),Vector3(.002,.013,.0008),Color.WHITE)
	radio.mesh = scale.finish()
	radio.material_override = _lamp(Color("c6ac7a"))
	clock.visible = false


## The radio display drops below a locked panoramic view. Put the readout
## on a small instrument pod above the two vents, inside every framing.
func instrument_clock() -> void:
	var case := Node3D.new()
	case.name = "DashClock"
	bay.add_child(case)
	case.position = Vector3(.339,-.141,-.577)
	case.rotation.y = -.419
	var housing := Parts.new()
	housing.part(Vector3(0,-.031,0.),Vector3(.125,.033,.076),Color("353f3d"))
	housing.part(Vector3(0,-.002,0.),Vector3(.157,.063,.058),Color("474f4c"))
	housing.part(Vector3(0,0,.028),Vector3(.148,.051,.007),Color("182321"))
	housing.part(Vector3(0,.025,.025),Vector3(.153,.006,.032),Color("272f31"))
	for side in [-1.,1.]:
		housing.part(Vector3(side*.068,-.004,.033),Vector3(.005,.005,.003),Color("7b8581"),Vector3.ZERO,true)
	var body := MeshInstance3D.new()
	body.mesh = housing.finish()
	body.material_override = Parts.material()
	case.add_child(body)
	clock.reparent(case,false)
	clock.position = Vector3(-.004,0.,.033)
	clock.scale = Vector3.ONE*2.08


func _knee_pad() -> void:
	var pad := Parts.new()
	pad.part(Vector3(0,-.487,-.357),Vector3(.56,.42,.13),Color("1b2122"),Vector3(-.196,0.,0.))
	pad.part(Vector3(0,-.337,-.43),Vector3(.186,.149,.24),Color("252a2b"),Vector3(-.47,0.,0.))
	pad.part(Vector3(.392,-.561,-.363),Vector3(.299,.471,.176),Color("252b2b"),Vector3(-.18,0.,0.))
	pad.part(Vector3(.392,-.393,-.298),Vector3(.243,.048,.058),Color("393f3f"))
	var model := MeshInstance3D.new()
	model.name = "ColumnShroud"
	model.mesh = pad.finish()
	model.material_override = Parts.material()
	bay.add_child(model)


## Move only the visual road. Follow its centre line and grade under
## the stationary cabin without changing the chase, its lamps or its RNG.
func pass_road(metres: float) -> void:
	if road==null: return
	var state := road._state
	var s := float(state.distance)
	var side := CarChaseRules.world_x(state,s)-CarChaseRules.world_x(state,s+metres)
	var height := road._grade(s)-road._grade(s+metres)
	road._highway.position = _asphalt+Vector3(side,height,metres)


static func _lamp(tint: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = tint
	return mat


static func _digits() -> ArrayMesh:
	var panel := Parts.new()
	const LAYOUT := ["bc","abcdefg","abcdef","abcdef"]
	for i in 4:
		var x := (i-1.5)*.012+(-.002 if i<2 else .002)
		for key: String in DeathStage.LIFT_SEG:
			if not LAYOUT[i].contains(key): continue
			var seg: Array = DeathStage.LIFT_SEG[key]
			panel.part(Vector3(x+.155*seg[0],.155*seg[1],0.),
				Vector3(.154*seg[2],.154*seg[3],.0006),Color.WHITE)
	for y: float in [-.003,.003]:
		panel.part(Vector3(0.,y,0.),Vector3(.0019,.0019,.0007),Color.WHITE)
	return panel.finish()


func stop_gauges(amount: float) -> void:
	stopped = amount
	for i in _needles.size():
		_needles[i].rotation.z = lerpf(_needle_angles[i],2.17,amount)


func lose_wheel(amount: float) -> void:
	wheel.visible = _rim_shown and amount<.999
	wheel.transparency = lerpf(_rim_alpha,1.,amount)


func pose(pitch: float, yaw: float, roll: float, offset: Vector3, zoom: float) -> void:
	var cam := _stage.cam
	var k := _stage.shk
	var view := bay.global_basis.orthonormalized()
	var turn := Basis.from_euler(Vector3(pitch,yaw,roll)*k)
	cam.global_transform = Transform3D(view*turn,bay.to_global(offset*k))
	cam.fov = _stage._camera_fov+(zoom*k if _stage.distortion>=2 else 0.)


func restore() -> void:
	if is_instance_valid(wheel): lose_wheel(0.)
	if is_instance_valid(_live_hands): _live_hands.visible = _was_shown
	if is_instance_valid(_pad): _pad.material_override = _dash_skin
	if is_instance_valid(road):
		pass_road(0.)
		stop_gauges(0.)
		road = null
