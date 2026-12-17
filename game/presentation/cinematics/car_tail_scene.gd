class_name CarTailScene
extends Node3D
## The driver has already completed the escape. From this point the
## last intersection, the view through the mirror and the hands share
## one clock. No chase state or steering input is sampled or changed.
const Driver := preload("res://game/presentation/cinematics/north_driver.gd")
const Street := preload("res://game/presentation/cinematics/north_avenue.gd")
const GateFrame := preload("res://game/presentation/cinematics/north_slider.gd")
const Reflection := preload("res://game/presentation/cinematics/north_reflection.gd")
const EYE := 1.274
const SETTLE := 1.748
var cabin := Driver.new()
var street := Street.new()
var behind: Reflection
var env := Environment.new()
var sun := DirectionalLight3D.new()
var reduced := false
var motion := 1.
var _post: ScenePost
var _camera: Camera3D
var _mask := 0
var _clip := Vector2.ZERO


func begin(north_gate: Vector3, _world: Node3D, character: String = StudentCast.DEFAULT) -> void:
	name = "LeavingSchool"
	position = north_gate+Vector3.RIGHT*GateFrame.OFFSET
	var low := CampusData.tier<=0
	add_child(street)
	street.build(low,true)
	add_child(cabin)
	cabin.build(character,low,true)
	behind = Reflection.new(cabin.mirror,cabin.cab.shell,low)
	_sky()


func _sky() -> void:
	var morning := ProceduralSkyMaterial.new()
	morning.sky_top_color = Color("537f9e")
	morning.sky_horizon_color = Color("e5ddc4")
	morning.sky_curve = .253
	morning.ground_horizon_color = morning.sky_horizon_color
	morning.ground_bottom_color = Color("807e6a")
	morning.sun_angle_max = 5.
	env.sky = Sky.new()
	env.sky.sky_material = morning
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.fog_enabled = true
	env.fog_sky_affect = .16
	sun.light_cull_mask = CampusLighting.CUT_LAYER
	sun.layers = CampusLighting.CUT_LAYER
	sun.rotation_degrees = Vector3(-37.,119.,0.)
	sun.light_color = Color("ffe6b9")
	sun.light_specular = .343
	add_child(sun)


static func distance(t: float) -> float:
	return 8.49+t*(10.808-.137*t)


func apply(t: float, camera: Camera3D, ui: GameUI) -> void:
	if _camera==null:
		_post = ui.scene_post()
		_post.daylight_insert(true)
		_camera = camera
		_mask = camera.cull_mask
		_clip = Vector2(camera.near,camera.far)
	show()
	camera.environment = env
	camera.cull_mask = CampusLighting.CUT_LAYER | CampusLighting.HAND_LAYER
	camera.near = minf(.027,_clip.x)
	camera.far = maxf(241.,_clip.y)
	var day := smoothstep(.0,SETTLE,t)
	sun.light_energy = lerpf(.278,.919,day)
	env.ambient_light_color = Color("96b0c4").lerp(Color("dededa"),day)
	env.ambient_light_energy = lerpf(.42,.674,day)
	env.fog_light_color = Color("718491").lerp(Color("d0ceb8"),day)
	env.fog_light_energy = lerpf(.53,.781,day)
	env.fog_density = lerpf(.024,.008,day)
	env.background_energy_multiplier = lerpf(.518,.887,day)
	var travel := distance(t)
	cabin.position = Vector3(.0,EYE,-travel)
	cabin.drive(t,day)
	behind.sample(travel,day,t<4.622)
	street.sample(t,Vector2(.28,-travel))
	_eye(t,camera)
	ui.set_normal_world(day)
	ui.cut_caption("")
	ui.cut_fade(smoothstep(5.487 if reduced else 5.684,6.,t))


func _eye(t: float, camera: Camera3D) -> void:
	var glance := smoothstep(1.662,2.759,t)*(1.-smoothstep(3.462,4.261,t))
	var down := smoothstep(3.821,4.663,t)
	var at := Vector3(.047,.026,-.154)*glance
	var shoulder := motion*(1.-glance)*(1.-down)
	if shoulder>0.:
		at.x += (.006*sin(t*4.466)+.003*sin(t*9.7))*shoulder
		at.y += (.004*sin(t*5.121)+.0013*sin(t*17.7))*shoulder
	var centre := cabin.to_local(cabin.cab.wheel.global_position)
	var aim := Vector3(.006,-.035,-.818)
	aim = aim.lerp(cabin.mirror.housing.position,glance)
	aim = aim.lerp(centre+Vector3(.009,.009,.0),down)
	camera.look_at_from_position(cabin.to_global(at),cabin.to_global(aim),Vector3.UP)


func park() -> void:
	hide()
	if behind!=null: behind.park()
	if is_instance_valid(_camera):
		_camera.cull_mask = _mask
		_camera.near = _clip.x
		_camera.far = _clip.y
	_camera = null
	if is_instance_valid(_post): _post.daylight_insert(false)
	_post = null


func restore() -> void:
	park()
	if behind!=null: behind.restore()
	cabin.restore()
