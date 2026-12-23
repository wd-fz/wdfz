class_name OtherworldEndingScene
extends Node3D
## Two epilogues staged with the shipped campus, characters and server props.

const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
var _rotor: Node3D
var _aisle: OmniLight3D
var _footing: MultiMesh
var _power: MeshInstance3D
var _kind: String
var _fallen: StudentAvatar
var _watcher: OtherworldFigure
var _students: Array[StudentAvatar] = []
var _stage: Node3D
var _console: Node3D
var _indicator: Label3D
var _lamp: OmniLight3D
var _env: Environment


func setup(kind: String, character: String) -> void:
	_kind = kind
	var stage_env := WorldEnvironment.new()
	_env = Environment.new()
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = Color("#1c2026")
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color("#bac2cd")
	_env.ambient_light_energy = .56
	_env.fog_enabled = true
	_env.fog_density = .024
	_env.fog_light_color = Color("#282e35")
	stage_env.environment = _env
	add_child(stage_env)
	_stage = EndingClassroom.stage_model("teach1" if kind == "jump" else "lab1", 0)
	if _stage != null: add_child(_stage)
	if kind == "jump":
		_footing = Detail.contacts(self,8)
		_aisle = Detail.point(self,Vector3(-2.,2.67,7.63),Color("f4b874"),6.,2.08)
		Detail.point(self,Vector3(.3,1.72,6.7),Color("99bfc5"),6.43,1.04)
		_watcher = OtherworldFigure.make("patroller")
		add_child(_watcher)
		_fallen = StudentAvatar.new()
		_fallen.dress(character)
		add_child(_fallen)
		_fallen.rotation.z = PI * .5
		for i in 6:
			var student := StudentAvatar.new()
			student.dress_classmate(i)
			add_child(student)
			_students.append(student)
	else:
		_indicator = Label3D.new()
		_lamp = OmniLight3D.new()
		_console = load("res://assets/campus/props/server_console.glb").instantiate() as Node3D
		if _console != null:
			add_child(_console)
			_console.position = Vector3(-20.0, .0, 7.8)
		_indicator.text = "安超派智能\nANTHROPRANK · SERVICE ONLINE"
		_indicator.font_size = 44
		_indicator.pixel_size = .00108
		_indicator.modulate = Color("#b84746")
		_indicator.rotation.y = -PI*.5
		_indicator.position = Vector3(-20.651, 1.52, 7.8)
		add_child(_indicator)
		_lamp.light_color = Color("#da5650")
		_lamp.omni_range = 3.5
		_lamp.light_energy = 1.45
		_lamp.position = Vector3(-21.11, 1.47, 7.8)
		add_child(_lamp)
		_rack()


func _rack() -> void:
	var body := Detail.Parts.new()
	body.part(Vector3(0,1.15,0),Vector3(.3,2.29,1.46),Detail.INK)
	for s: float in [-1.,1.]:
		body.part(Vector3(-.154,1.15,s*.711),Vector3(.055,2.29,.036),Detail.STEEL)
		for i in 15:
			body.part(Vector3(-.164,1.71+.032*i,s*.442),Vector3(.018,.014,.431),Detail.STEEL)
	body.part(Vector3(-.166,1.524,0),Vector3(.022,.23,1.34),Color("090f15"))
	var pins := Detail.Parts.new()
	for i in 10:
		var layer := Vector3(-.171,.14+.123*i,.269)
		body.part(layer,Vector3(.027,.106,.74),Color("47525a"))
		body.part(layer+Vector3(.022,0,.028),Vector3(.021,.065,.494),Detail.INK)
		pins.part(layer+Vector3(.025,0,.324),Vector3(.014,.039,.024),Color("ff553c"))
	var panel := Detail.mount(self,body,"FrontPlate",false,.15)
	panel.position = Vector3(-20.45,0,7.8)
	_power = Detail.mount(panel,pins,"ServiceLights",true)
	var blades := Detail.Parts.new()
	for i in 8:
		var a := TAU*i/8.
		blades.part(Vector3(0,.139*sin(a),.139*cos(a)),Vector3(.034,.065,.189),Detail.STEEL,Vector3(.42-a,0,.38))
	blades.spindle(Vector3.ZERO,Vector3.LEFT*.05,.067,.062,Detail.IVORY,12)
	_rotor = Detail.mount(panel,blades,"Extract",false,.24)
	_rotor.position = Vector3(-.193,1.,-.393)


func present(t: float, _dt: float, cam: Camera3D) -> Dictionary:
	cam.environment = _env
	if _kind == "jump":
		# The exterior corridor camera stays on the transport, then cuts to the classroom leaving.
		_env.ambient_light_energy = .86+.33*smoothstep(.46,.74,t)
		var pickup := smoothstep(.14, .35, t)
		var carry := smoothstep(.35, .58, t)
		var walker := Vector3(-6.8 + 4.4 * pickup + 6.6 * carry, 0, 6.77)

		_watcher.position = walker
		_watcher.rotation.y = -PI * .5
		FigureGait.sample_clip(_watcher.animation,"walk",pickup*3.5+carry*5.2)
		_fallen.position = Vector3(-1.58+6.6*carry,lerpf(.23,1.217,smoothstep(.27,.39,t)),7.09)
		_watcher.visible = t < .66
		_fallen.visible = t < .66
		for i in _students.size():
			var student := _students[i]
			var departure := smoothstep(.58 + i * .018, .91 + i * .012, t)
			student.visible = t >= .57
			student.position = Vector3(-1.94 + 7.6 * departure - i * .66, 0, 6.77 + .4 * (i % 2))
			student.rotation.y = -PI * .5
			FigureGait.sample_clip(student.animation,"walk" if departure>0. and departure<1. else "idle",departure*7.65+i*.17)
			Detail.shadow(_footing,i+2,student.position+Vector3.UP*.019,.85,1.13,.73 if student.visible else 0.,1.48)
		_aisle.position.x = lerpf(walker.x,0.,smoothstep(.5,.66,t))
		Detail.shadow(_footing,0,walker+Vector3.UP*.018,.98,1.057,.8 if _watcher.visible else 0.)
		Detail.shadow(_footing,1,Vector3(_fallen.position.x-.82,.019,7.09),2.1,.83,.7 if _fallen.visible else 0.)
		cam.fov = 58.+6.*smoothstep(.4,.65,t)
		var pos := Vector3(-5.16+6.32*smoothstep(.22,.51,t),1.37+.29*carry,9.41)
		cam.look_at_from_position(pos, Vector3(lerpf(-3.08+6.93*carry,1.58,smoothstep(.51,.65,t)),1.08,6.77))
		return {"caption": "［广播］今晚不用留校。现在按顺序离开。" if t > .58 else "［脚步停在楼下］", "fade": smoothstep(.87, 1.0, t)}
	cam.fov = 46.
	var cut := smoothstep(.36, .58, t)
	var coast := clampf(t-.36,0.,.23)
	_rotor.rotation.x = 37.*(minf(t,.36)+coast-coast*coast/.46)
	_power.visible = t<=.48
	_lamp.light_energy = 2.12 * (1.0 - cut)
	_indicator.text = "安超派智能\nSERVICE OFFLINE" if t > .48 else "安超派智能\nANTHROPRANK · SERVICE ONLINE"
	_indicator.modulate = Color("#d4dfd5") if t > .48 else Color("#fd8059")
	_env.ambient_light_energy = lerpf(.46, .76, smoothstep(.57, .9, t))
	cam.look_at_from_position(Vector3(-23.38+1.15*smoothstep(0,.38,t),1.54,8.21-.28*t), Vector3(-20.66,1.28,7.8))
	return {"caption": "［风扇停了。外面传来放学铃］" if t > .59 else "［最后一台机柜仍在运转］", "fade": smoothstep(.91, 1.0, t)}
