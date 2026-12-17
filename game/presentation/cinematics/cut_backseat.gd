extends RefCounted
## The intruder stays inside one reflection. In the garage a single wrist
## comes over the shoulder. On the road both palms start outside the window.
const Cockpit := preload("res://game/presentation/cinematics/cut_cockpit.gd")
const Mirror := preload("res://game/presentation/cinematics/cut_rearview.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Trace := preload("res://game/presentation/cinematics/cut_glass.gd")
const VINYL := Color("303937")
const TRIM := Color("62716a")
const HIDE_TONE := Color("3e4948")
const SEAM := Color("79837b")
const NIGHT := Color("181f20")
var cab: Cockpit
var mirror: Mirror
var door := Node3D.new()
var inside := OmniLight3D.new()
var key := OmniLight3D.new()
var spill := OmniLight3D.new()
var visitor := OtherworldFigure.garage_shadow()
var rig: Skeleton3D
var grip: Node3D
var shoulder: Node3D
var cloth: MeshInstance3D
var uniform_mat: ShaderMaterial
var dome: OmniLight3D
var fingers: Array[Node3D] = []
var marks: Array[ShaderMaterial] = []
var caught := false
var gentle := false
var opening := 0.
var warm := 0.
var approach := 0.
var _mount := Transform3D.IDENTITY


func _init(parent: Node3D, stage: DeathStage) -> void:
	caught = stage.fx=="drive_caught"
	gentle = stage.reduced_flash
	cab = Cockpit.new(parent,stage,caught)
	mirror = Mirror.new(cab,stage.low_detail)
	_bench()
	_side_door()
	_light(inside,Vector3(-.13,1.602,-.44),Color("ffd596"),2.3)
	_light(key,Vector3(.372,1.354,-.43),Color("c8d6d7"),2.22)
	_light(spill,Vector3(-1.01,1.256,.27),Color("b9ccdf"),1.92)
	mirror.room.add_child(visitor)
	visitor.name = "Stowaway"
	rig = visitor.find_child("Skeleton3D",true,false) as Skeleton3D
	var ancestor: Node3D = rig
	while ancestor!=null and ancestor!=visitor:
		_mount = ancestor.transform*_mount
		ancestor = ancestor.get_parent_node_3d()
	dome = stage.motive_light(Vector3(.1,.21,.024),Color("ffcd8c"),.02,1.382,cab.bay)
	dome.light_cull_mask = Cockpit.DRIVER | (0 if stage.live_scene else 1)
	dome.light_specular = .14
	if caught: _rear_glass()
	else: _shoulder(stage)
	sample(0.)


func _light(source: OmniLight3D, at: Vector3, tone: Color, span: float) -> void:
	mirror.room.add_child(source)
	source.position = at
	source.light_color = tone
	source.omni_range = span
	source.light_specular = .14
	source.omni_attenuation = 1.33


func _bench() -> void:
	var kit := Parts.new()
	kit.part(Vector3(0,.691,.536),Vector3(1.48,.542,.213),VINYL,Vector3(.12,0,0))
	kit.part(Vector3(0,.884,.711),Vector3(1.59,.092,.396),NIGHT)
	kit.part(Vector3(0,.438,.237),Vector3(1.44,.16,.52),VINYL)
	kit.part(Vector3(0,1.545,.21),Vector3(1.67,.113,1.97),HIDE_TONE)
	kit.part(Vector3(0,1.451,.649),Vector3(1.31,.09,.119),TRIM)
	for side: float in [-1.,1.]:
		kit.part(Vector3(side*.641,1.205,.696),Vector3(.202,.617,.19),HIDE_TONE,
			Vector3(-.226,.21*side,-.229*side))
		kit.part(Vector3(side*.712,.926,.59),Vector3(.08,1.19,.15),NIGHT)
		kit.part(Vector3(side*.621,.832,.375),Vector3(.041,.731,.025),NIGHT,
			Vector3(.21,-.132,side*.119))
		kit.part(Vector3(side*.413,.85,.467),Vector3(.405,.304,.171),HIDE_TONE,Vector3(.109,0.,0.),true)
		for start: float in [-.078,.078]:
			kit.part(Vector3(side*.412+start,1.014,.511),Vector3(.013,.168,.013),SEAM)
		kit.part(Vector3(side*.424,1.126,.497),Vector3(.345,.239,.16),VINYL,Vector3(.132,0,0),true)
		kit.part(Vector3(side*.424,1.126,.506),Vector3(.35,.252,.095),TRIM,Vector3(.132,0,0),true)
		kit.part(Vector3(side*.424,1.122,.474),Vector3(.317,.195,.133),HIDE_TONE,Vector3(.132,0,0),true)
		for row in 7:
			kit.part(Vector3(side*.411,.544+.046*row,.409+.006*row),Vector3(.369,.002,.013),TRIM)
	# A wiper shelf, stop strip and six fine demister filaments define the pane.
	for n in 6:
		var y := .984+.076*n
		kit.part(Vector3(0,y,.765-(y-.984)*.234),Vector3(1.257,.0024,.0024),Color("88614c"))
	kit.part(Vector3(0,.965,.689),Vector3(.289,.084,.085),NIGHT)
	Mirror.mount(mirror.room,kit)
	var lights := Parts.new()
	for k in 6:
		lights.part(Vector3((k-2.5)*.038,.967,.643),Vector3(.031,.015,.004),Color("923724"))
	if caught:
		for i in 6:
			for side: float in [-1.,1.]:
				lights.part(Vector3(side*2.92,.89,4.16+i*3.17),Vector3(.13,.12,.12),Color("f6d498"))
				lights.part(Vector3(side*3.25,3.063,4.62+i*5.32),Vector3(.49,.069,.132),Color("f1debf"))
	else:
		for x in [-2.,2.]:
			lights.part(Vector3(x,1.421,5.2),Vector3(.85,.07,.033),Color("d7cfac"))
			lights.part(Vector3(x,1.12,5.24),Vector3(.74,.245,.11),Color("2f584c"))
	Mirror.mount(mirror.room,lights,true)


func _side_door() -> void:
	var frame := Parts.new()
	frame.part(Vector3(.741,1.169,.098),Vector3(.113,.68,.827),HIDE_TONE)
	frame.part(Vector3(-.75,1.457,.165),Vector3(.086,.068,.872),NIGHT)
	frame.part(Vector3(-.754,.997,-.26),Vector3(.124,1.24,.111),HIDE_TONE)
	frame.part(Vector3(-.758,1.083,.634),Vector3(.14,.841,.122),HIDE_TONE)
	Mirror.mount(mirror.room,frame)
	door.name = "RearDoorHinge"
	mirror.room.add_child(door)
	door.position = Vector3(-.762,.934,-.214)
	var trim := Parts.new()
	trim.part(Vector3(0,-.244,.395),Vector3(.091,.473,.798),VINYL)
	trim.part(Vector3(.045,-.038,.383),Vector3(.093,.065,.774),HIDE_TONE)
	trim.part(Vector3(.064,-.107,.429),Vector3(.051,.065,.176),NIGHT)
	trim.part(Vector3(.092,-.095,.418),Vector3(.019,.017,.121),SEAM)
	trim.part(Vector3(.015,.242,.755),Vector3(.045,.546,.055),NIGHT)
	trim.part(Vector3(.012,.489,.392),Vector3(.045,.043,.762),NIGHT)
	trim.part(Vector3(0,.235,.042),Vector3(.043,.511,.043),TRIM)
	trim.part(Vector3(0,.241,.609),Vector3(.031,.503,.029),TRIM)
	Mirror.mount(door,trim)
	var glass := Parts.new()
	glass.part(Vector3(.0,.24,.389),Vector3(.009,.487,.758),Color("416272"))
	var pane := Mirror.mount(door,glass)
	var tint := pane.material_override as StandardMaterial3D
	tint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	tint.albedo_color.a = .32


func _rear_glass() -> void:
	for side: float in [-1.,1.]:
		var hand := HorrorKit.hand({"side":side,"arm":.44,"thin":.49,"long":1.19,
			"tone":Color("a9a595"),"jointed_wrist":true})
		mirror.room.add_child(hand)
		fingers.append(hand)
		hand.basis = Basis.looking_at(Vector3(.17*side,1.,-.234),Vector3(0.,.234,1.))*1.17
		var mark := Trace.trace(Vector2(.358,.405),Vector3(side*.154,1.194,.714),mirror.room,0.)
		mark.rotation.x = -.23
		var trace := mark.material_override as ShaderMaterial
		marks.append(trace)
		trace.set_shader_parameter("palm_uv",Vector2(.5,.51))
		trace.set_shader_parameter("palm_size",.663)
		trace.set_shader_parameter("flip_hand",side>0.)
		trace.set_shader_parameter("breath",.12)
		trace.set_shader_parameter("charcoal",true)


func _shoulder(stage: DeathStage) -> void:
	shoulder = Node3D.new()
	cab.bay.add_child(shoulder)
	shoulder.name = "RightShoulder"
	# The ellipsoid is the actual cloth surface. At rest the fingertips
	# clear the sleeve. Each chain wraps a different distance at full grip.
	cloth = MeshInstance3D.new()
	cloth.name = "UniformShoulder"
	var sleeve := SphereMesh.new()
	sleeve.radius = 1.
	sleeve.height = 2.
	sleeve.radial_segments = 44 if stage.low_detail else 64
	sleeve.rings = 24 if stage.low_detail else 39
	cloth.mesh = sleeve
	cloth.position = Vector3(.145,-.156,-.19)
	cloth.basis = Basis(Vector3.UP,.21).scaled_local(Vector3(.124,.077,.108))
	uniform_mat = ShaderMaterial.new()
	uniform_mat.shader = preload("res://game/presentation/cinematics/uniform_weave.gdshader")
	var student := StudentCast.resolve(stage.character)
	uniform_mat.set_shader_parameter("piping",Color(StudentCast.PEOPLE[student].color))
	cloth.material_override = uniform_mat
	shoulder.add_child(cloth)
	grip = HorrorKit.hand({"tone":Color("5b544e"),"side":-1,"thin":.61,"long":1.19,
		"jointed_wrist":true,"arm":.307,"quality":0 if stage.low_detail else 2})
	grip.name = "Clutch"
	shoulder.add_child(grip)


func _on_glass(t: float) -> void:
	for i in fingers.size():
		var side := -1. if i==0 else 1.
		var touch := smoothstep(.041+.076*i,.213+.068*i,t)
		var slide := smoothstep(.34+.06*i,.498+.024*i,t)
		var away := smoothstep(.453+.028*i,.59+.032*i,t)
		var hand := fingers[i]
		hand.visible = touch>0. and away<1.
		hand.position = Vector3(side*(.114+.026*touch),1.093-.31*(1.-touch)-.157*slide,
			.786+.54*(1.-touch)+.17*away+.039*slide)
		HorrorKit.pose_hand(hand,.38*(1.-touch)+.186*away,.375+touch*.548)
		var trace := .14*smoothstep(.896,1.,touch)+.59*smoothstep(.21,.944,slide)
		marks[i].set_shader_parameter("print_amount",trace*(1.-smoothstep(.571,.89,t)))


func _reach(t: float) -> void:
	var reach := smoothstep(.455,.56 if gentle else .537,t)
	var grasp := smoothstep(.541,.721,t)
	shoulder.visible = t>.365 and t<.887
	shoulder.basis = cab.bay.global_basis.orthonormalized().inverse()*cab._stage.cam.global_basis
	shoulder.position = cab.bay.to_local(cab._stage.cam.global_position)+Vector3.RIGHT*.183*(1.-reach)
	grip.visible = reach>0.
	grip.position = Vector3(.193,-.046,-.111).lerp(Vector3(.159,-.058,-.184),reach)
	uniform_mat.set_shader_parameter("tension",grasp)
	grip.basis = Basis.looking_at(Vector3(-.052,-.004,-.135),Vector3(.1,1.,0.))*.87
	HorrorKit.pose_hand(grip,.057+.294*grasp,.46-.173*grasp,
		[.615*grasp,.39*grasp,.405*grasp,.39*grasp,.355*grasp],Vector2(.027+.031*grasp,.11))


func _intruder(t: float, door_look: float) -> void:
	var lean := smoothstep(.314,.64,t)
	var crane := smoothstep(.458,.768,t)
	var stoop := lerpf(.171,1.,lean)
	if visitor.animation: FigureGait.sample_clip(visitor.animation,"idle",.29)
	visitor.set_limb("Spine",Vector3(-37.,-8.,2.)*stoop)
	visitor.set_limb("Chest",Vector3(-14.,3.,4.)*stoop)
	visitor.set_limb("Head",Vector3(37.,1.,-6.)*stoop)
	visitor.set_limb("ThighR",Vector3(24.,0.,-3.)*stoop)
	visitor.set_limb("KneeR",Vector3(-53.,0.,0.)*stoop)
	visitor.set_limb("ThighL",Vector3(33.,-5.,6.)*stoop)
	visitor.set_limb("KneeL",Vector3(-57.,0.,0.)*stoop)
	var head := (_mount*rig.get_bone_global_pose(rig.find_bone("Head"))).origin if rig else Vector3(0,1.5,0)
	var target := Vector3(.019-.093*crane,1.467-.282*lean,.447-.513*crane)
	visitor.rotation.y = .106-.216*crane
	visitor.face.rotation = Vector3(-.234+.398*lean,.101-.131*lean,-.08-.28*crane)
	if caught:
		target = Vector3(-1.164+.56*door_look,1.228-.035*lean,.273-.287*door_look)
		visitor.rotation.y = -.56*door_look
		visitor.visible = t>.414
	else:
		visitor.visible = t>.071
	visitor.position = target - visitor.basis*head


func sample(t: float) -> void:
	approach = smoothstep(.129,.415,t)
	var closer := smoothstep(.343,.575,t)
	var back := smoothstep(.555,.67,t)
	var door_look := smoothstep(.455,.707,t)*(1.-smoothstep(.781,.891,t))
	var glow := smoothstep(.011,.107,t)
	opening = smoothstep(.453,.587,t)*(1.-smoothstep(.766,.887,t))
	if caught:
		warm = opening*.64
		_on_glass(t)
		cab.stop_gauges(smoothstep(.13,.515,t))
	else:
		warm = glow*(1.-smoothstep(.723,.852,t))
		door_look = 0.
		opening = smoothstep(.01,.16,t)*(1.-smoothstep(.723,.838,t))
	door.rotation.y = -1.096*opening
	var eye := Vector3(-.036,1.238,-1.051+.119*closer)
	var aim := Vector3(0.,1.19,.532)
	if caught: aim += Vector3(-.713,.019,-.44)*door_look
	else: aim += Vector3(-.071,.035,-.2)*closer
	mirror.look(eye,aim,68.-14.*approach-4.*closer+3.*door_look,warm)
	_intruder(t,door_look)
	inside.light_energy = .046+.413*warm
	key.position.x = .372-.613*door_look if caught else .372
	key.light_energy = (.71+.571*door_look) if caught else .179+.534*warm
	spill.light_energy = opening*(1.62 if caught else .13)
	dome.light_energy = warm*.223
	cab.glow.light_energy = .36-.174*approach+.357*warm
	cab.pose(.256*approach+.019*back,-.254*approach,.011*closer,
		Vector3(.042*approach,.063*approach,-.126*approach-.074*closer+.033*back),-13.*approach-6.*closer)
	if not caught: _reach(t)


func restore() -> void:
	mirror.restore()
	cab.restore()
