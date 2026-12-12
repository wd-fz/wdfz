class_name OtherworldEndingScene
extends Node3D
## Two epilogues staged with the shipped campus, characters and server props.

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
	_stage = CampusData.instantiate_model("teach1" if kind == "jump" else "lab1", 0)
	if _stage != null: add_child(_stage)
	if kind == "jump":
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
		_indicator.pixel_size = .005
		_indicator.modulate = Color("#b84746")
		_indicator.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		_indicator.position = Vector3(-20.0, 1.5, 7.8)
		add_child(_indicator)
		_lamp.light_color = Color("#da5650")
		_lamp.omni_range = 3.5
		_lamp.light_energy = 1.45
		_lamp.position = Vector3(-20.0, 1.4, 7.8)
		add_child(_lamp)


func present(t: float, dt: float, cam: Camera3D) -> Dictionary:
	cam.environment = _env
	if _kind == "jump":
		# The exterior corridor camera stays on the transport, then cuts to the classroom leaving.
		var pickup := smoothstep(.14, .35, t)
		var carry := smoothstep(.35, .58, t)
		var walker := Vector3(-6.8 + 4.4 * pickup + 6.6 * carry, 0, 5.5)
		var stride := minf(.3, walker.distance_to(_watcher.position))
		_watcher.position = walker
		_watcher.rotation.y = -PI * .5
		FigureGait.step(_watcher, stride, dt)
		_fallen.position = Vector3(-2.4 + 6.6 * carry, lerpf(.18, 1.18, smoothstep(.27, .39, t)), 5.5)
		_watcher.visible = t < .66
		_fallen.visible = t < .66
		for i in _students.size():
			var student := _students[i]
			var departure := smoothstep(.58 + i * .018, .91 + i * .012, t)
			student.visible = t >= .57
			student.position = Vector3(-3.6 + 9.6 * departure - i * .66, 0, 5.5 + .4 * (i % 2))
			student.rotation.y = -PI * .5
			student.advance("walk" if departure > 0.0 and departure < 1.0 else "idle", dt)
		var pos := Vector3(-5.4 + 6.3 * smoothstep(.2, .74, t), 1.9, 8.4)
		cam.look_at_from_position(pos, Vector3(-2.3 + 6.4 * smoothstep(.33, .91, t), .9, 5.5))
		return {"caption": "［广播］今晚不用留校。现在按顺序离开。" if t > .58 else "［脚步停在楼下］", "fade": smoothstep(.87, 1.0, t)}
	var cut := smoothstep(.36, .58, t)
	_lamp.light_energy = 1.45 * (1.0 - cut)
	_indicator.text = "安超派智能\nSERVICE OFFLINE" if t > .48 else "安超派智能\nANTHROPRANK · SERVICE ONLINE"
	_indicator.modulate = Color("#bdc4bd") if t > .48 else Color("#b84746")
	_env.ambient_light_energy = lerpf(.46, .76, smoothstep(.57, .9, t))
	cam.look_at_from_position(Vector3(-23.5 + 1.2 * smoothstep(0, .38, t), 1.62, 8.4 + .32 * t), Vector3(-20.0, 1.22, 7.8))
	return {"caption": "［风扇停了。外面传来放学铃］" if t > .59 else "［最后一台机柜仍在运转］", "fade": smoothstep(.91, 1.0, t)}
