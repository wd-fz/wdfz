extends Node3D
## The outdoor eleven seconds of 《白名单》. Keep the active campus
## and all its collisions. Only the temporary camera gets a new sky/fog.
const Sound := preload("res://game/presentation/cinematics/west_sound.gd")
const Windows := preload("res://game/presentation/cinematics/west_windows.gd")
const Fog := preload("res://game/presentation/cinematics/west_fog.gd")
const Watch := preload("res://game/presentation/cinematics/west_watch.gd")
const Street := preload("res://game/presentation/cinematics/west_street.gd")
const Reader := preload("res://game/presentation/cinematics/west_reader.gd")
const Walk := preload("res://game/presentation/cinematics/west_walk.gd")
var crowd := Watch.new()
var street: Street
var reader: Reader
var figures: Array[OtherworldFigure] = []
var fixed: Node3D
var windows := Windows.new()
var bank: Fog
var _bounce := OmniLight3D.new()
var normal := .0
var motion := 1.
var paper := false
var reduced := false
var ambience := true
var _borrowed := false
var _was_visible := false
var _light: DirectionalLight3D
var _backlight: DirectionalLight3D
var _environment: Environment
var _fog := Color("82929a")
var _heard := -.1
var _sound: Callable
var air: Sound


func begin(world: Node3D, gate: Vector3, student: String, sound: Callable, mixer: AudioFx = null) -> void:
	_sound = sound
	fixed = world.get_node_or_null("FixedProps/WestGateReader") as Node3D
	var site := world as CampusWorld
	if fixed!=null:
		position = get_parent_node_3d().to_local(fixed.global_position)
	else:
		position = gate+Vector3(RollcallCard.EXIT_OFFSET,0,-RollcallCard.EXIT_NORTH)*CampusGeometry.U2M
	reader = Reader.new(OpeningStory.student_name(student),paper)
	add_child(reader)
	_environment = Environment.new()
	if site!=null and is_instance_valid(site.lighting) and is_instance_valid(site.lighting.env):
		_environment = site.lighting.env.duplicate()
		_fog = _environment.fog_light_color
	_environment.fog_enabled = true
	_environment.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	_light = _sun(Vector3(-36,67,0),Color("ffe7c3"),1.18)
	if CampusData.tier>0:
		_backlight = _sun(Vector3(-26,-132,0),Color("b3d8eb"),.71)
	street = Street.new()
	add_child(street)
	if ambience and is_instance_valid(mixer) and mixer.enabled and not mixer.muted:
		air = Sound.new()
		air.setup(street,mixer)
	_bounce.position = Vector3(-3.186,2.068,-.744)
	_bounce.omni_range = 5.928
	_bounce.omni_attenuation = 1.316
	_bounce.light_color = Color("afcbd2")
	_bounce.light_cull_mask = CampusLighting.CUT_LAYER
	_bounce.light_specular = .32
	add_child(_bounce)
	bank = Fog.new(CampusData.tier<=0)
	add_child(bank)
	add_child(windows)
	windows.build(world)
	crowd.gather(self)
	figures = crowd.figures


func _sun(angles: Vector3, tint: Color, intensity: float) -> DirectionalLight3D:
	var light := DirectionalLight3D.new()
	light.light_energy = intensity
	light.light_color = tint
	light.light_cull_mask = CampusLighting.CUT_LAYER
	light.rotation_degrees = angles
	add_child(light)
	return light


func active(value: bool) -> void:
	visible = value
	if value==_borrowed: return
	if not value and air!=null: air.stop()
	_borrowed = value
	if not is_instance_valid(fixed): return
	if value:
		_was_visible = fixed.visible
		fixed.hide()
	else:
		fixed.visible = _was_visible


func _exit_tree() -> void:
	active(false)


func sample(t: float, camera: Camera3D, ui: GameUI, tint: Color) -> void:
	active(true)
	reader.sample(t,tint)
	street.sample(t)
	var eye := Walk.eye(t,motion)
	camera.look_at_from_position(to_global(eye),to_global(eye+Walk.direction(t)),Vector3.UP)
	crowd.sample(t,eye)
	bank.sample(t,reduced)
	windows.sample(t,camera)
	var outside := smoothstep(2.521,3.751,t)
	var back := smoothstep(4.59,5.832,t)
	var warm := outside*(1.-back)
	var mist := smoothstep(9.5,11.,t)
	_bounce.visible = back>.001
	_bounce.light_energy = 1.536*back*(1.-mist)
	camera.environment = _environment
	_environment.fog_light_color = _fog.lerp(Color("e2d6bf"),warm*.61).lerp(Color("8e9fa6"),mist)
	_environment.fog_density = lerpf(.019-.011*warm,.19,mist)
	ui.set_normal_world(lerpf(normal,1.,.143+.749*warm+.095*back))
	var blink := minf(absf(t-Windows.START),absf(t-Windows.STOP))
	var dip := (1.-smoothstep(.006,.179,blink))*(.723 if reduced else .346)
	ui.cut_fade(maxf(dip,smoothstep(10.498,11.,t)))
	if air!=null: air.sample(t)
	_sounds(t)


func _sounds(t: float) -> void:
	if t<=_heard: return
	var previous := _heard
	_heard = t
	if not _sound.is_valid() or t>=Walk.TURN: return
	for i in range(Walk.FEET.size()-1,-1,-1):
		var at: float = Walk.FEET[i]
		if t>=at:
			if previous<at and t<at+.31:
				var sole := Walk.eye(at,motion)
				sole.y -= 1.53
				sole.z += .12 if i%2==0 else -.12
				_emit("step.road",sole,.51,1.45)
			return
	if t>=Reader.LATCH and previous<Reader.LATCH and not paper:
		_emit("scene.gateBeep",reader.DISPLAY,.93,.9)


func _emit(sound_id: String, at: Vector3, gain: float, distance: float) -> void:
	_sound.call(sound_id,{"k":gain,"pos":to_global(at),"world_pos":true,"unit":distance})
