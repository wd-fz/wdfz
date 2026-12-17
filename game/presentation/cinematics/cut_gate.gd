extends RefCounted
## The exit and its repetitions are shallow effects in the measured gaze
## cone. Local units inside the road are metres. No changes to the map.
const Kit := preload("res://game/presentation/cinematics/cut_furniture.gd")
const ROAD := preload("res://game/presentation/cinematics/gate_road.gdshader")
const SCALE := .071
const IRON := Color("233034")
const SHAFT := Color("465056")
const EDGE := Color("858880")
const PLASTER := Color("a89e87")
const STONE := Color("655d51")
const BRICK := Color("794539")
const WARM := Color("e1bd7a")
const SPACING := 6.25
var road := Node3D.new()
var gates: Array[Node3D] = []
var leaves: Array[Node3D] = []
var barrier := Node3D.new()
var guard := OtherworldFigure.make("person")
var lamp: OmniLight3D
var sash := Node3D.new()
var return_sash := Node3D.new()
var pavement: ShaderMaterial
var metal := Kit.material()
var dull := Kit.material()
var lit := Kit.material()
var angle := 0.
var zoom := 0.
var stride := 0.
var look := 0.


func _init(parent: Node3D, stage: DeathStage) -> void:
	road.name = "GateApproach"
	parent.add_child(road)
	road.scale = Vector3.ONE*SCALE
	metal.roughness = .41
	metal.metallic = .39
	dull.roughness = .88
	lit.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var portal := _portal()
	var panes := _panes()
	var bars := _bars()
	for i in 4:
		var gate := Node3D.new()
		gate.name = "Gate%d" % (i+1)
		road.add_child(gate)
		gates.append(gate)
		_mount(gate,portal,dull)
		_mount(gate,panes,lit)
		_mount(gate,bars,metal)
	guard.name = "Attendant"
	gates[0].add_child(guard)
	guard.position = Vector3(3.59,.058,-.606)
	guard.scale = Vector3.ONE*1.073
	FigureGait.sample_clip(guard.animation,"idle",.44)
	var shutter := _shutter()
	gates[0].add_child(sash)
	_mount(sash,shutter,metal)
	gates[1].add_child(return_sash)
	_mount(return_sash,shutter,metal)
	var stand := Kit.new()
	stand.part(Vector3(-2.03,.436,-.724),Vector3(.31,.872,.297),Color("9c7941"))
	stand.part(Vector3(-2.03,.09,-.724),Vector3(.371,.18,.389),IRON)
	stand.part(Vector3(-2.03,.765,-.724),Vector3(.314,.046,.305),SHAFT)
	stand.part(Vector3(-2.03,.592,-.879),Vector3(.224,.261,.021),IRON)
	stand.part(Vector3(-2.03,.605,-.893),Vector3(.122,.116,.015),Color("b44b35"),Vector3.ZERO,true)
	_mount(gates[1],stand.finish(),dull)
	gates[1].add_child(barrier)
	barrier.position = Vector3(-2.03,.86,-.724)
	_mount(barrier,_arm(),dull)
	# Hinges for the first slit are independent of the virtual road, so
	# squeezing through does not need to move the actual camera through iron.
	var door := _leaf()
	for side in [-1.,1.]:
		var hinge := Node3D.new()
		parent.add_child(hinge)
		hinge.scale = Vector3.ONE*.322
		leaves.append(hinge)
		_mount(hinge,door,metal).rotation.y = PI if side>0 else 0.
	_build_lane(stage.low_detail)
	lamp = stage.motive_light(Vector3(3.467,2.011,-.965),Color("ffd69d"),.08,.39,gates[0])
	lamp.light_cull_mask = CampusLighting.CUT_LAYER if stage.live_scene else 1
	lamp.light_specular = .15
	sample(0.,false,1.)


static func _mount(parent: Node3D, mesh: Mesh, finish: Material) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	item.mesh = mesh
	item.material_override = finish
	item.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(item)
	return item


static func _portal() -> ArrayMesh:
	var kit := Kit.new()
	for sign_x in [-1.,1.]:
		var x: float = sign_x*2.51
		kit.part(Vector3(x,1.96,0),Vector3(.48,3.92,.62),PLASTER)
		kit.part(Vector3(x,.29,0),Vector3(.57,.58,.68),STONE)
		kit.part(Vector3(x,2,-.32),Vector3(.36,2.73,.019),BRICK)
		for i in 16:
			kit.part(Vector3(x,.7+i*.17,-.331),Vector3(.36,.012,.013),STONE)
		for y in [.57,3.41,3.52,3.94]:
			kit.part(Vector3(x,y,0),Vector3(.61,.078,.76),EDGE)
		for y in [.33,1.89,2.77]:
			kit.part(Vector3(sign_x*2.246,y,-.124),Vector3(.11,.17,.13),IRON)
		kit.part(Vector3(sign_x*5.95,.398,.28),Vector3(6.46,.796,.39),STONE)
		kit.part(Vector3(sign_x*5.95,.818,.28),Vector3(6.5,.085,.489),PLASTER)
	kit.part(Vector3(0,3.72,0),Vector3(4.55,.423,.46),Color("314542"))
	for y in [3.47,3.97]:
		kit.part(Vector3(0,y,0),Vector3(5.82,.092,.82),IRON)
	kit.part(Vector3(0,4.049,0),Vector3(5.96,.076,.88),SHAFT)
	# The booth projects a little way onto the near side of the arch.
	kit.part(Vector3(3.73,.535,.18),Vector3(2.1,1.07,2.526),Color("8c7762"))
	kit.part(Vector3(3.73,2.557,.18),Vector3(2.1,.548,2.526),STONE)
	for x in [2.71,4.764]:
		kit.part(Vector3(x,1.67,.181),Vector3(.068,1.27,2.446),Color("9b8961"))
		kit.part(Vector3(x,1.67,-1.042),Vector3(.115,1.28,.104),SHAFT)
	kit.part(Vector3(3.73,2.847,.18),Vector3(2.43,.136,3.04),IRON)
	kit.part(Vector3(3.73,2.927,.18),Vector3(2.51,.051,3.1),SHAFT)
	kit.part(Vector3(3.73,1.065,-1.105),Vector3(2.27,.073,.24),EDGE)
	kit.part(Vector3(3.73,1.001,-1.105),Vector3(2.27,.046,.14),IRON)
	for i in 8:
		kit.part(Vector3(3.73,.079+i*.124,-1.094),Vector3(2.085,.115,.018),
			Color("625a4a") if i<2 else Color("887a65"))
	kit.part(Vector3(3.73,1.536,.775),Vector3(2.087,1.54,.075),STONE)
	kit.part(Vector3(3.38,1.107,-.91),Vector3(.273,.012,.204),Color("c2b28b"),Vector3(0,.215,0))
	kit.part(Vector3(3.376,1.118,-.911),Vector3(.017,.013,.188),IRON,Vector3(0,-.249,0))
	kit.part(Vector3(3.73,2.52,-1.094),Vector3(1.392,.337,.053),Color("173738"))
	kit.part(Vector3(3.016,1.209,-.906),Vector3(.211,.265,.163),IRON)
	kit.part(Vector3(3.016,1.21,-.993),Vector3(.174,.109,.021),BRICK)
	for i in 3:
		kit.part(Vector3(4.248,1.128+.046*i,-.925),Vector3(.284,.044,.148),PLASTER if i==1 else STONE)
	return kit.finish()


static func _panes() -> ArrayMesh:
	var kit := Kit.new()
	kit.part(Vector3(3.73,1.67,.455),Vector3(2.048,1.26,.018),Color("d9af6a"))
	for i in 2:
		kit.part(Vector3(-1.32+i*2.64,3.408,-.14),Vector3(.642,.039,.221),Color("f5d7a4"))
	for i in 12:
		kit.part(Vector3(3.732,1.091+i*.103,.428),Vector3(2.063,.021,.024),Color("936d42"))
	kit.part(Vector3(3.73,2.238,-.74),Vector3(1.68,.048,.066),Color("f8dda4"))
	for x in [-2.51,2.51]:
		kit.part(Vector3(x,3.722,-.337),Vector3(.284,.242,.096),WARM)
		kit.part(Vector3(x,3.722,-.388),Vector3(.215,.199,.01),Color("f7dfa9"))
	return kit.finish()


static func _bars() -> ArrayMesh:
	var kit := Kit.new()
	for sign_x in [-1.,1.]:
		var span := 4.31 if sign_x>0. else 6.28
		for i in range(12 if sign_x>0. else 0,37):
			var x: float = sign_x*(2.896+i*.167)
			kit.part(Vector3(x,1.663,.14),Vector3(.034,1.632,.034),IRON)
			kit.part(Vector3(x,2.494,.14),Vector3(.079,.079,.054),SHAFT,Vector3(0,0,.785))
		for y in [1.06,2.24,2.364]:
			kit.part(Vector3(sign_x*(9.005-span*.5),y,.127),Vector3(span,.053,.071),SHAFT)
		# An open leaf against the return of each pillar.
		for i in 14:
			kit.part(Vector3(sign_x*2.206,1.552,.13+.154*i),Vector3(.043,2.726,.037),IRON)
		for y in [.206,.554,2.592,2.778]:
			kit.part(Vector3(sign_x*2.206,y,1.135),Vector3(.08,.081,2.142),SHAFT)
	for x in [2.833,4.604]:
		kit.part(Vector3(x,1.679,-1.088),Vector3(.053,1.20,.063),IRON)
	kit.part(Vector3(3.73,2.105,-1.083),Vector3(1.824,.039,.047),IRON)
	return kit.finish()


static func _shutter() -> ArrayMesh:
	var kit := Kit.new()
	for y in [-.47,.47]:
		kit.part(Vector3(0,y,0),Vector3(.912,.047,.038),EDGE)
	for x in [-.43,.43]:
		kit.part(Vector3(x,0,0),Vector3(.042,.953,.038),SHAFT)
	for i in 17:
		kit.part(Vector3(0,-.428+.054*i,0),Vector3(.827,.052,.02),SHAFT if i%2==0 else IRON,Vector3(.2,0,0))
	return kit.finish()


static func _arm() -> ArrayMesh:
	var kit := Kit.new()
	kit.part(Vector3(1.968,0,0),Vector3(4.122,.13,.114),Color("e8dbbf"))
	for i in 9:
		kit.part(Vector3(.211+i*.431,0,-.061),Vector3(.191,.126,.014),Color("a73f28"),Vector3(0,0,-.025))
	kit.part(Vector3.ZERO,Vector3(.307,.274,.209),IRON)
	return kit.finish()


static func _leaf() -> ArrayMesh:
	var kit := Kit.new()
	kit.part(Vector3(.625,0,0),Vector3(1.25,2.49,.044),IRON)
	for sign_z in [-1.,1.]:
		for i in 5:
			var x := .121+.246*i
			kit.part(Vector3(x,0,sign_z*.024),Vector3(.205,2.33,.021),Color("304043"))
			for y in [-.294,.292]:
				kit.part(Vector3(x,y,sign_z*.046),Vector3(.242,.084,.034),SHAFT)
				for dx in [-.085,.085]:
					kit.part(Vector3(x+dx,y,sign_z*.0645),Vector3(.022,.022,.011),EDGE,Vector3.ZERO,true)
		kit.part(Vector3(1.214,0,sign_z*.035),Vector3(.071,2.49,.047),SHAFT)
		kit.part(Vector3(1.12,.019,sign_z*.074),Vector3(.018,.371,.017),EDGE)
		kit.part(Vector3(1.179,-.046,sign_z*.06),Vector3(.029,.086,.011),STONE)
		kit.part(Vector3(1.181,-.027,sign_z*.068),Vector3(.013,.013,.004),IRON,Vector3.ZERO,true)
		kit.part(Vector3(1.181,-.043,sign_z*.068),Vector3(.007,.022,.004),IRON)
		for y in [-.158,.197]:
			kit.part(Vector3(1.12,y,sign_z*.051),Vector3(.022,.032,.053),SHAFT)
	return kit.finish()


func _build_lane(low: bool) -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(8.9,34.)
	pavement = ShaderMaterial.new()
	pavement.shader = ROAD
	pavement.set_shader_parameter("plain",low)
	var asphalt := ReferenceFinishes.material("D03",0 if low else CampusData.tier)
	if asphalt!=null: pavement.set_shader_parameter("road_stock",asphalt.albedo_texture)
	_mount(road,plane,pavement).position.z = 15.976
	var kit := Kit.new()
	for side in [-1.,1.]:
		kit.part(Vector3(side*4.38,.063,12.91),Vector3(4.22,.136,27.9),Color("585e57"))
		for i in 27:
			kit.part(Vector3(side*2.375,.110,i),Vector3(.185,.233,.98),
				Color("908c79") if i%2 else Color("4f5757"))
	_mount(road,kit.finish(),dull)


func sample(t: float, push_pull: bool, motion: float) -> void:
	var enter := smoothstep(.006,.171,t)
	for i in 2:
		var hinge := leaves[i]
		var side := float(i*2-1)
		hinge.visible = enter<1.
		hinge.rotation.y = side*.89*enter
		hinge.position = Vector3(side*(1.259+.542*enter*enter),-.074,.346-.394*enter)*hinge.scale.x
	var walk := smoothstep(.102,.455,t)
	var left := smoothstep(.286,.527,t)*(1.-smoothstep(.64,.788,t))
	var through := smoothstep(.668,.826,t)
	var recoil := smoothstep(.54,.651,t) if push_pull else 0.
	var pull := smoothstep(.395,.542,t)
	var depth := 10.25-5.61*walk-2.02*pull+1.03*recoil-(4.69+1.03*recoil)*through-.58*smoothstep(.828,1.,t)
	angle = -.226*left
	zoom = (-7.4*walk+15.*pull-16.6*recoil)*(1.-through) if push_pull else 0.
	stride = sin(66.*t)*.036*motion*(walk*(1.-left))*(1.-through)
	road.position = Vector3(-1.542*left,-1.586-stride,0)*SCALE
	for i in gates.size():
		var gate := gates[i]
		# Until the booth fills the frame the receding gates coincide.
		var repeat := smoothstep(.436+.028*i,.708+.032*i,t) if i>0 else 1.
		gate.position.z = depth+SPACING*i*repeat
		gate.visible = gate.position.z> -2.04 and repeat>.024
	pavement.set_shader_parameter("distance_to_arch",depth)
	look = .55-left*.14+.66*sin(56.*(t-.47))*smoothstep(.422,.481,t)*(1.-smoothstep(.647,.73,t))
	guard.face.rotation = Vector3(-.067-.051*cos(36.*t)*left,look,.042*left)
	sash.position = Vector3(4.25,1.599,-1.12)
	return_sash.position = sash.position-Vector3.RIGHT*.551*smoothstep(.857,.94,t)
	barrier.rotation.z = 1.46*(1.-smoothstep(.676,.847,t))+.035*sin(110.*t)*smoothstep(.839,.853,t)*(1.-smoothstep(.853,.888,t))
	var scale := road.global_basis.get_scale().x
	lamp.omni_range = 2.93*scale
	lamp.light_energy = 2.53*pow(scale,lamp.omni_attenuation)


func target() -> Vector3:
	return road.position+Vector3(1.72,1.74,maxf(2.78,gates[0].position.z))*SCALE
