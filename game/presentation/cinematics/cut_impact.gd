extends RefCounted
## Both road impacts start in the current saloon. One ends with a palm
## beyond the glass and empty hands. The guardrail ends with two telltales.
const Cockpit := preload("res://game/presentation/cinematics/cut_cockpit.gd")
const Laminate := preload("res://game/presentation/cinematics/cut_laminate.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
var cab: Cockpit
var pane: Laminate
var focus := Node3D.new()
var palm: Node3D
var lamps := StandardMaterial3D.new()
var beacon: OmniLight3D
var chase := false
var gentle := false
var contact := .4
var _rim_light: OmniLight3D
var _road_marks := Node3D.new()
var _anchor := Vector3.ZERO
var _normal := Vector3.ZERO


func _init(parent: Node3D, stage: DeathStage) -> void:
	cab = Cockpit.new(parent,stage,true)
	chase = stage.fx=="car_chase"
	gentle = stage.reduced_flash
	var sheet: Dictionary = DeathSceneCatalog.BEATS[stage.fx]
	contact = float(sheet.jolt) if sheet.jolt>=0 else float(sheet.loss[0])+.04
	pane = Laminate.new(cab.bay,cab.glass,chase,stage.low_detail,gentle)
	cab.bay.add_child(focus)
	focus.position = pane.at(pane.origin)
	cab.bay.add_child(_road_marks)
	if cab.road==null: _lane()
	if chase: _visitor()
	else: _indicators()
	sample(0.)


func _visitor() -> void:
	cab.instrument_clock()
	palm = HorrorKit.hand({"side":-1,"tone":Color("94897d"),"long":1.24,"thin":.54,
		"jointed_wrist":true,"arm":.45})
	cab.bay.add_child(palm)
	var soot := HorrorKit.skin("shadow")
	for chain: Array in HorrorKit.hand_joints(palm):
		for part: MeshInstance3D in chain.back().find_children("*","MeshInstance3D",true,false):
			part.material_override = soot
	var uv := Vector2(.431,.32)
	var across := pane.at(uv+Vector2(.04,0))-pane.at(uv-Vector2(.04,0))
	var up := pane.at(uv+Vector2(0,.05))-pane.at(uv-Vector2(0,.05))
	_normal = across.cross(up).normalized()
	_anchor = pane.at(uv)-_normal*.029
	palm.basis = Basis.looking_at(up.normalized()+across.normalized()*.17,-_normal)
	_rim_light = OmniLight3D.new()
	_rim_light.light_color = Color("b5c7ce")
	_rim_light.light_energy = .24
	_rim_light.light_specular = .11
	_rim_light.omni_range = .79
	_rim_light.position = _anchor + Vector3(-.196,.21,-.04)
	_rim_light.light_cull_mask = CampusLighting.CUT_LAYER | (0 if cab._stage.live_scene else 1)
	cab.bay.add_child(_rim_light)


func _indicators() -> void:
	var marks := Parts.new()
	for side: float in [-1.,1.]:
		var base := Vector3(.006+.127*side,-.174,-.585)
		marks.part(base,Vector3(.017,.0035,.001),Color.WHITE)
		for sign_y: float in [-1.,1.]:
			marks.part(base+Vector3(.006*side,sign_y*.003,0.),Vector3(.012,.0035,.001),
				Color.WHITE,Vector3(0,0,-side*sign_y*.72))
	var hazard := cab.shell.get_node("HazardSwitch") as MeshInstance3D
	for i in 3:
		var turn := TAU*i/3.
		var centre := Vector3(.0033*sin(turn),-.0033*cos(turn),.005)
		marks.part(hazard.position+centre,Vector3(.0116,.0013,.0004),Color.WHITE,Vector3(0,0,turn))
	var pair := MeshInstance3D.new()
	pair.name = "FourWays"
	pair.mesh = marks.finish()
	lamps.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pair.material_override = lamps
	cab.bay.add_child(pair)
	beacon = OmniLight3D.new()
	beacon.light_color = Color("ff983f")
	beacon.light_cull_mask = Cockpit.DRIVER | (0 if cab._stage.live_scene else 1)
	beacon.position = Vector3(.1,-.084,-.48)
	beacon.omni_range = 1.14
	beacon.light_specular = .25
	cab.bay.add_child(beacon)


## Standalone inspection has no highway. Use a short section of asphalt
## and reflectors only there. A live or archived road supplies its own.
func _lane() -> void:
	var road := Parts.new()
	road.part(Vector3(.13,-1.29,-14.),Vector3(11.,.08,32.),Color("282d30"))
	for side: float in [-1.,1.]:
		road.part(Vector3(.13+side*3.4,-1.24,-14.),Vector3(.11,.009,32.),Color("ada995"))
		road.part(Vector3(.13+side*3.92,-.64,-14.),Vector3(.072,.23,32.),Color("686d6c"))
		for i in 8:
			road.part(Vector3(.13+side*3.92,-.86,-3.*i-1.),Vector3(.085,.78,.084),Color("676b69"))
	var model := MeshInstance3D.new()
	model.mesh = road.finish()
	model.material_override = Parts.material()
	_road_marks.add_child(model)
	var gleam := Parts.new()
	for side: float in [-1.,1.]:
		for i in 8:
			gleam.part(Vector3(.13+side*3.92,-.425,-3.*i-1.),Vector3(.14,.11,.088),Color.WHITE)
	var studs := MeshInstance3D.new()
	studs.mesh = gleam.finish()
	studs.material_override = Cockpit._lamp(Color("ffe6a9"))
	_road_marks.add_child(studs)


func sample(t: float) -> void:
	var strike := smoothstep(contact-.058,contact,t)
	var stop := smoothstep(contact,contact+.286,t)
	var recoil := strike-smoothstep(contact,contact+.137,t)
	var beat := 0.
	if chase:
		var hand := smoothstep(.496,.624,t)
		palm.visible = hand>.001
		palm.position = _anchor-_normal*(1.-hand)*.43 + Vector3.DOWN*.136*(1.-hand)
		HorrorKit.pose_hand(palm,.18*(1.-hand)-.008,.46+.43*hand)
		_rim_light.light_energy = .36*hand
		cab.lose_wheel(smoothstep(.69,.82,t))
	else:
		# Two broad rises rather than a strobed full-frame flash.
		beat = smoothstep(.506,.6,t)*(1.-smoothstep(.632,.744,t))
		beat += smoothstep(.773,.867,t)*(1.-smoothstep(.908,.992,t))
		if gentle: beat = .46*smoothstep(.51,.746,t)
		lamps.albedo_color = Color("42362b").lerp(Color("ffae3d"),beat)
		beacon.light_energy = .283*beat
	pane.sample(t,contact,beat)
	cab.clock.visible = chase and t>.675
	cab.radio.visible = not chase or t<.69
	cab.stop_gauges(stop)
	var down := smoothstep(.65,.828,t)
	var bob := 0. if gentle else recoil
	var lean := .042*strike+.081*bob
	var twist := 0. if gentle else .051*recoil
	cab.pose(-.323*down-.051*bob,-.223*down+.036*strike,twist,
		Vector3((.091 if chase else .037)*down,.014*down,-lean-.028*down),-4.*strike-3.*down)
	cab.glow.light_energy = .56+.145*strike+.155*down
	var approach := minf(1.,t/contact)
	var distance := approach*(1.48-.48*approach)
	_road_marks.position.z = 7.6*distance
	if cab.road!=null:
		# The scripted barrier starts 7.5 m ahead. A real impact starts
		# at the nose, so the same shot runs into its final parked pose.
		cab.pass_road(5.24*distance if chase else (distance-1.)*7.42)


func restore() -> void:
	cab.restore()
