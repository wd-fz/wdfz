extends RefCounted
## The wrong fork passes through the school gate. The same arch and arm
## disappear over the bonnet and then fall into the interior mirror.
const Cockpit := preload("res://game/presentation/cinematics/cut_cockpit.gd")
const Mirror := preload("res://game/presentation/cinematics/cut_rearview.gd")
const Gate := preload("res://game/presentation/cinematics/cut_gate.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Facade := preload("res://game/presentation/cinematics/cut_facade.gd")
const STONE := Color("727a76")
const METAL := Color("344044")
const WARM := Color("f9c879")
var cab: Cockpit
var mirror: Mirror
var street := Node3D.new()
var gate := Node3D.new()
var school := Node3D.new()
var lamps: Array[StandardMaterial3D] = []
var _road_visible := true
var reflected := Node3D.new()
var front_bar := Node3D.new()
var back_bar := Node3D.new()
var leaves: Array[Node3D] = []
var focus := Node3D.new()
var road_light := OmniLight3D.new()
var rear_light := OmniLight3D.new()
var distance := 0.
var shut := 0.
var _radio: StandardMaterial3D
var _amber := 0.
var _still := false


func _init(parent: Node3D, stage: DeathStage) -> void:
	cab = Cockpit.new(parent,stage,true)
	mirror = Mirror.new(cab,stage.low_detail)
	_radio = cab.radio.material_override as StandardMaterial3D
	_still = stage.reduced_flash
	parent.add_child(street)
	street.name = "LastTurn"
	if cab.road!=null:
		street.global_basis = Basis(Vector3.UP,stage.cam.global_rotation.y+PI)
		# The failed fork has a closed gate baked into the road batch.
		# Exchange that strip only, keeping the driver and dash in place.
		_road_visible = cab.road._highway.visible
		cab.road._highway.hide()
	street.add_child(school)
	street.add_child(gate)
	gate.name = "SchoolEntrance"
	gate.add_child(focus)
	focus.position = Vector3(0,1.71,0)
	mirror.room.add_child(reflected)
	reflected.name = "ClosingGate"
	# The leaves remain open while the vehicle is under the lintel.
	var frame := Gate._portal()
	var bars := Gate._bars()
	var panels := Gate._panes()
	var arm := Gate._arm()
	var flap := Gate._leaf()
	var metal := Parts.material()
	metal.roughness = .46
	metal.metallic = .32
	var matte := Parts.material()
	var bulbs := Parts.material()
	bulbs.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var seat := Parts.new()
	seat.part(Vector3(-2.04,.432,-.695),Vector3(.315,.87,.325),Color("8c723e"))
	seat.part(Vector3(-2.04,.817,-.695),Vector3(.36,.15,.36),METAL)
	seat.part(Vector3(-2.04,.116,-.695),Vector3(.374,.229,.394),STONE)
	var pedestal := seat.finish()
	for shell: Node3D in [gate,reflected]:
		Gate._mount(shell,frame,matte)
		Gate._mount(shell,bars,metal)
		Gate._mount(shell,panels,bulbs)
		Gate._mount(shell,pedestal,matte)
		var traffic := front_bar if shell==gate else back_bar
		shell.add_child(traffic)
		traffic.position = Vector3(-2.04,.923,-.695)
		Gate._mount(traffic,arm,matte)
		for side: float in [-1.,1.]:
			var hinge := Node3D.new()
			shell.add_child(hinge)
			hinge.position = Vector3(2.24*side,1.297,.161)
			var door := Gate._mount(hinge,flap,metal)
			door.scale.x = 1.79
			if side>0.: door.rotation.y = PI
			leaves.append(hinge)
		var key := road_light if shell==gate else rear_light
		key.light_color = Color("ffe3ae")
		key.omni_range = 6.91
		key.position = Vector3(.03,3.199,-1.51)
		key.light_energy = 6.58
		key.light_specular = .22
		shell.add_child(key)
	var sign := Label3D.new()
	sign.text = "武 大 附 中"
	sign.font = GameUI.BASE_THEME.default_font
	sign.font_size = 72
	sign.pixel_size = .00467
	sign.modulate = Color("e0ca99")
	sign.outline_size = 0
	sign.position = Vector3(0,3.72,-.24)
	sign.rotation.y = PI
	gate.add_child(sign)
	_behind_gate(stage.low_detail)
	_rear_window()
	mirror.env.ambient_light_energy = .98
	sample(0.)


func _behind_gate(low: bool) -> void:
	var campus := Facade.models()
	var matte := Parts.material()
	var lit := Parts.material()
	lit.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	lit.albedo_color = Color("c1b391")
	for i in range(-1,2):
		var wing := Node3D.new()
		school.add_child(wing)
		wing.position = Vector3(i*12.021,14.782,25.12-3.1*absi(i))
		wing.scale = Vector3.ONE*2.296
		Gate._mount(wing,campus.wall,matte)
		Gate._mount(wing,campus.glass,lit)
	_entrance()
	_driveway(low)


func _entrance() -> void:
	var porch := Parts.new()
	var inside := Parts.new()
	for i in 4:
		porch.part(Vector3(0,.072+i*.144,22.1+i*.281),Vector3(6.4,.144,.282),STONE)
	porch.part(Vector3(0,.288,23.94),Vector3(6.4,.576,1.75),STONE)
	porch.part(Vector3(0,3.649,23.491),Vector3(6.71,.237,3.65),Color("7d5143"))
	porch.part(Vector3(0,3.554,23.456),Vector3(6.91,.099,3.75),STONE)
	porch.part(Vector3(0,2.042,24.698),Vector3(6.32,3.04,.069),METAL)
	for i in 6:
		var x := (i-2.5)*1.035
		inside.part(Vector3(x,1.875,24.636),Vector3(.947,2.301,.065),Color("69594a"))
		inside.part(Vector3(x,3.255,24.636),Vector3(.947,.315,.065),Color("c3af8d"))
		porch.part(Vector3(x,1.741,24.581),Vector3(1.034,.074,.082),STONE)
		porch.part(Vector3(x+(.331 if i%2 else -.331),1.65,24.542),Vector3(.029,.398,.044),METAL)
	for side: float in [-1.,1.]:
		porch.part(Vector3(side*2.855,2.019,22.448),Vector3(.35,3.,.35),STONE)
		inside.part(Vector3(side*1.626,3.493,22.943),Vector3(1.21,.053,.179),WARM)
	Mirror.mount(school,porch)
	Mirror.mount(school,inside,true)


func _driveway(low: bool) -> void:
	var lane := PlaneMesh.new()
	lane.size = Vector2(30.,74.)
	var asphalt := ReferenceFinishes.world_material("D03",CampusData.tier).duplicate() as StandardMaterial3D
	asphalt.uv1_scale = Vector3(lane.size.x/8.,lane.size.y/8.,1.)
	asphalt.roughness = .46
	Gate._mount(school,lane,asphalt).position.z = -8.
	var kerb := Parts.new()
	for i in 19:
		kerb.part(Vector3(0,.008,-41.+i*3.5),Vector3(.109,.014,1.46),Color("aea793"))
	for i in range(-4,5):
		kerb.part(Vector3(i*.591,.009,11.67),Vector3(.336,.015,2.81),Color("b8b49f"))
	for side: float in [-1.,1.]:
		kerb.part(Vector3(2.935*side,.007,-9.),Vector3(.111,.012,62.),STONE)
		kerb.part(Vector3(3.195*side,.071,-10.),Vector3(.216,.142,66.),STONE)
		kerb.part(Vector3(7.06*side,.047,-10.),Vector3(7.522,.094,66.),Color("434b43"))
		for i in 14:
			var z := -35.2+i*4.
			if absf(z)<2.6: continue
			kerb.part(Vector3(side*3.198,.149,z),Vector3(.151,.03,.25),Color("bd9663"))
			if i%2==0:
				kerb.part(Vector3(side*5.024,.392,z),Vector3(1.93,.601,6.92),Color("283c2c"),Vector3.ZERO,true)
	for i in (5 if low else 7):
		var pair := Parts.new()
		var z := -16.52+i*6.
		for side: float in [-1.,1.]:
			var at := Vector3(side*3.72,0.,z)
			kerb.part(at+Vector3.UP*1.95,Vector3(.092,3.9,.092),METAL)
			kerb.part(at+Vector3.UP*.334,Vector3(.214,.669,.214),STONE)
			kerb.part(at+Vector3(-side*.47,3.89,0),Vector3(1.034,.08,.13),STONE)
			pair.part(at+Vector3(-side*.797,3.812,0),Vector3(.49,.076,.187),WARM)
		lamps.append(Mirror.mount(school,pair,true).material_override)
	Mirror.mount(school,kerb)


func _rear_window() -> void:
	var sill := Parts.new()
	sill.part(Vector3(0,.871,.727),Vector3(1.73,.241,.251),Color("242d2f"))
	for side: float in [-1.,1.]:
		sill.part(Vector3(.69*side,1.167,.698),Vector3(.102,.749,.264),METAL,Vector3(.14,0.,-.191*side))
		sill.part(Vector3(.42*side,1.077,.5),Vector3(.409,.304,.189),Color("252e2d"),Vector3.ZERO,true)
	for i in 4:
		sill.part(Vector3(0,1.063+i*.117,.694),Vector3(1.37,.002,.002),METAL)
	Mirror.mount(mirror.room,sill)
	var verge := Parts.new()
	verge.part(Vector3(0,-.07,10.),Vector3(19.,.14,26.),Color("364245"))
	for side: float in [-1.,1.]:
		verge.part(Vector3(2.92*side,.01,9.),Vector3(.13,.018,23.),STONE)
	Mirror.mount(mirror.room,verge)


func sample(t: float) -> void:
	var p := minf(1.,t/.925)
	var run := 26.1*(p+.35*p*(1.-p))
	distance = 20.24-run
	gate.position = Vector3(-.31,-CarChaseView.EYE,distance)
	school.position = gate.position
	for i in lamps.size():
		var level := .061+.939*smoothstep(.014+.056*i,.159+.056*i,t)
		lamps[i].albedo_color = Color(level,level,level)
	reflected.position = Vector3(.21,0.,-distance)
	gate.visible = distance>-.89
	reflected.visible = distance<-.35
	shut = smoothstep(.653,.845,t)
	var lift := smoothstep(.116,.422,t)
	front_bar.rotation.z = 1.486*lift
	back_bar.rotation.z = 1.486*(1.-smoothstep(.686,.837,t))
	for i in leaves.size():
		var rotation := 1.521 if i<2 else 1.521*(1.-shut)
		leaves[i].rotation.y = rotation*(1. if i%2 else -1.)
	var reach := smoothstep(.49,.741,t)
	var look := smoothstep(.544,.788,t)
	var tick := sin(32.*t)*sin(47.*t)
	_amber = .72+.24*tick if not _still else .71
	_radio.albedo_color = Color("f9b457")*_amber
	cab.glow.light_energy = .43+.22*_amber+.39*lift*(1.-reach)
	cab.stop_gauges(smoothstep(.421,.925,t))
	cab.pose(.069*lift+.204*look,-.255*look,0.,
		Vector3(.054*look,.044*look,-.186*reach),-7.*lift-12.*look)
	var width := lerpf(78.,54.,smoothstep(.674,.844,t))
	mirror.look(Vector3(-.092,1.267,-1.035),Vector3(.146,1.49,5.),width,.273)


func restore() -> void:
	if is_instance_valid(cab.road): cab.road._highway.visible = _road_visible
	mirror.restore()
	cab.restore()
