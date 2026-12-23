extends Node3D
## Outside the same gate. Twelve independent marks leave space for
## the pedestrian turnstiles, the running lane and the kerb at the lights.
const Street := preload("res://game/presentation/cinematics/north_avenue.gd")
const GateFrame := preload("res://game/presentation/cinematics/north_slider.gd")
const Stride := preload("res://game/presentation/cinematics/north_stride.gd")
const CONTACT := preload("res://game/presentation/cinematics/north_soles.gdshader")
const COUNT := 12
const SWITCH := 3.6
const LAYER := CampusLighting.CUT_LAYER
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
var leaves: Array[Node3D] = []
var street := Street.new()
var slider := GateFrame.new()
var figures: Array[OtherworldFigure] = []
var env := Environment.new()
var motion := 1.
var strides: Array[Stride] = []
var footprints := MultiMesh.new()
var _heard := -1.
var _sound: Callable
var _fill := OmniLight3D.new()
var _camera: Camera3D
var _far := .0


func build(sound: Callable) -> void:
	name = "LeavingTheGate"
	_sound = sound
	add_child(street)
	street.build(CampusData.tier<=0,false)
	_light()
	_crowd()
	for i in (7 if CampusData.tier<=0 else 16):
		var leaf := Detail.Parts.new()
		for side: float in [-1.,1.]:
			leaf.part(Vector3(side*.014,0,0),Vector3(.035,.006,.088),[Color("ce9749"),Color("b4b47a"),Color("855333")][i%3],Vector3(0,.18*side,.33*side),true)
		var part := Detail.mount(self,leaf,"Wake",false,.21)
		part.layers = CampusLighting.CUT_LAYER
		leaves.append(part)
	hide()


func locate(world: Node3D, gate: Vector3) -> void:
	global_transform = world.global_transform*Transform3D(Basis.IDENTITY,gate+Vector3.RIGHT*GateFrame.OFFSET)
	slider.open(world,gate)


func _light() -> void:
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("536d7b")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("9ab9cf")
	env.ambient_light_energy = .716
	env.fog_enabled = true
	env.fog_light_color = Color("94b0b5")
	env.fog_light_energy = .659
	env.fog_density = .0253
	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.light_cull_mask = LAYER | 1
	sun.light_energy = 1.064
	sun.light_color = Color("edd0a2")
	sun.rotation_degrees = Vector3(-24,43,0)
	_fill.light_cull_mask = LAYER
	_fill.light_energy = 5.87
	_fill.light_specular = .278
	_fill.light_color = Color("ffebc7")
	_fill.omni_range = 11.85
	_fill.omni_attenuation = 1.274
	add_child(_fill)


func _crowd() -> void:
	var shade := ShaderMaterial.new()
	shade.shader = CONTACT
	var sole := PlaneMesh.new()
	sole.size = Vector2.ONE
	footprints.transform_format = MultiMesh.TRANSFORM_3D
	footprints.use_custom_data = true
	footprints.mesh = sole
	footprints.instance_count = COUNT*3
	var batch := MultiMeshInstance3D.new()
	batch.name = "ContactShadows"
	batch.multimesh = footprints
	batch.layers = LAYER
	batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	RenderMaterials.set_override(batch,shade)
	add_child(batch)
	for i in COUNT:
		var actor := OtherworldFigure.make("person",null,i)
		actor.name = "Pursuer%d"%i
		add_child(actor)
		figures.append(actor)
		strides.append(Stride.new(actor,i))
		for part: MeshInstance3D in actor.find_children("*","MeshInstance3D",true,false):
			part.layers = LAYER
			part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func mark(u: float, i: int) -> Vector3:
	return Stride.mark(u,i)


static func lens(u: float) -> Vector3:
	var release := maxf(0.,u-4.087)
	var s := 2.967+u*(2.428+.133*u)+release*release*.867
	return Vector3(.089,1.218,-s)


func sample(t: float, camera: Camera3D) -> void:
	show()
	var u := clampf(t-SWITCH,.0,6.4)
	var surge := smoothstep(.083,1.12,u)
	var eye := lens(u)
	eye.x += .021*motion*sin(t*3.96)
	eye.y += .009*motion*sin(t*7.774)
	_fill.position = eye+Vector3(-1.838,1.277,1.652)
	var distance := -eye.z
	for i in leaves.size():
		var z := -2.41-1.338*i
		var flight := clampf((distance+z)/5.51,0.,1.)
		var sign_x := 1. if i%2 else -1.
		var gust := sin(PI*flight)
		var x := sign_x*(.62+.47*sin(i*1.77)+flight*1.76)
		leaves[i].position = Vector3(x,.038+gust*(.41+.357*cos(i*3.47)),z-1.25*flight)
		leaves[i].rotation = Vector3(gust*4.,i+3.*flight,sign_x*flight*TAU)
	var aim := eye+Vector3(.028,.061-.093*surge+.072*smoothstep(4.037,6.4,u),1.)
	if _camera==null:
		_camera = camera
		_far = camera.far
	# The gate masks the edge of the visible set. Keep that plane
	# fixed in the school while the camera recedes along the street.
	camera.far = distance+63.
	camera.environment = env
	camera.look_at_from_position(to_global(eye),to_global(aim),Vector3.UP)
	street.sample(t,Vector2(.279,-distance))
	for stride in strides:
		stride.sample(u,eye)
		_contacts(stride)
	_steps(u)


func _contacts(gait: Stride) -> void:
	var at := gait.body.position
	_decal(gait.index*3,at+Vector3(-.071,0.,.16),Vector2(1.273,1.669),.53)
	for side in 2:
		var ankle := gait.ankles[side]
		var shoe := Vector3(0,-.077,-.062)
		var p := at+(ankle+Basis(Vector3.RIGHT,gait.pitch[side])*shoe)*gait.scale
		var ink := 1.-smoothstep(.0,.215,p.y-Stride.floor_y(p.z))
		_decal(gait.index*3+1+side,p,Vector2(.389,.579),.786*ink)


func _decal(slot: int, p: Vector3, size: Vector2, ink: float) -> void:
	p.y = Stride.floor_y(p.z)+.0024
	var stretch := Basis.from_scale(Vector3(size.x,1.,size.y))
	footprints.set_instance_transform(slot,Transform3D(stretch,p))
	footprints.set_instance_custom_data(slot,Color(ink,0.,0.))


func _steps(u: float) -> void:
	if u<=_heard: return
	var previous := _heard
	_heard = u
	if u<.638 or u>5.84 or not _sound.is_valid(): return
	for index: int in [0,3]:
		var runner := strides[index]
		var cycle := runner.stamp*2.
		if floori(runner.cycle(maxf(.0,previous))*2.)>=floori(cycle): continue
		var impact := runner.body.to_global(runner.ankles[floori(cycle)%2])
		_sound.call("step.road",{"pos":impact,"world_pos":true,"unit":5.9,"max_distance":24.,
			"pitch":.874+.143*float(index>0),"k":.714-.147*float(index>0)})


func restore() -> void:
	park()
	slider.restore()


func park() -> void:
	if is_instance_valid(_camera): _camera.far = _far
	_camera = null
	hide()
