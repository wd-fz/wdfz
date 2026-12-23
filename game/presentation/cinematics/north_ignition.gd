extends Node3D
## The first three seconds stay in the real garage. Local -Z follows
## a free aisle, with the driver's eye just left of the bonnet centre.
const Driver := preload("res://game/presentation/cinematics/north_driver.gd")
const Reflection := preload("res://game/presentation/cinematics/north_reflection.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Mirror := preload("res://game/presentation/cinematics/cut_rearview.gd")
const SPILL := preload("res://game/presentation/cinematics/north_spill.gdshader")
const DUST := preload("res://game/presentation/cinematics/north_dust.gdshader")
const GRAIN := preload("res://assets/campus/architecture/pavers.png")
const AXIS := .279
const LAMP_Z := 2.164
const FIGURE := Vector3(.105,.008,-4.917)
const EYE := 1.204
const REACH := 13.884
const COLD := Color("95c9cf")
const TUNGSTEN := Color("ffdb9c")
const LAYERS := CampusLighting.WORLD_LIGHT_MASK | CampusLighting.CUT_LAYER
var driver := Driver.new()
var reflected: Reflection
var shadow: OtherworldFigure
var beam := MeshInstance3D.new()
var spots: Array[SpotLight3D] = []
var spill := ShaderMaterial.new()
var dust := ShaderMaterial.new()
var env := Environment.new()
var origin := Vector3.ZERO
var reduced := false
var motion := 1.


## The parked car and the sight line used to find it are transverse to
## one another. Preserve the bay's X and move the insert to the clear
## space between the parked cars, pillars and wheel stops. Local axes
## are important when the resident garage is under a rotated building.
static func aisle(at: Vector3) -> Transform3D:
	var travel := 1. if at.x<=0. else -1.
	var lane := -5.89 if at.z< -2. else 1.103
	var p := Vector3(clampf(at.x,-19.18,19.18),0.,lane-travel*AXIS)
	return Transform3D(Basis.looking_at(Vector3.RIGHT*travel,Vector3.UP),p)


static func lights(t: float, gentle: bool) -> float:
	if gentle: return smoothstep(.422,1.763,t)
	var first := smoothstep(.546,.636,t)*(1.-smoothstep(.724,.941,t))
	var second := smoothstep(1.008,1.097,t)*(1.-smoothstep(1.351,1.485,t))
	var after := smoothstep(1.491,1.635,t)
	var tail := smoothstep(.611,.816,t)*.134
	return lerpf(tail,1.,maxf(maxf(first,second),after))


static func appears(t: float) -> bool:
	return t>=1.1 and t<1.35


func build(world: Node3D, at: Vector3, character: String) -> void:
	name = "Ignition"
	global_transform = world.global_transform*aisle(at)
	var low := CampusData.tier<=0
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("101c20")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("8aa9b9")
	env.ambient_light_energy = .542
	env.fog_enabled = true
	env.fog_density = .041
	env.fog_light_color = Color("759199")
	env.fog_light_energy = .238
	add_child(driver)
	driver.position = Vector3.UP*EYE
	driver.build(character,low,false)
	reflected = Reflection.new(driver.mirror,driver.cab.shell,low,self)
	driver.mirror.housing.position += Vector3(.017,.024,-.005)
	shadow = OtherworldFigure.garage_shadow()
	add_child(shadow)
	shadow.position = FIGURE
	shadow.rotation.y = PI+.008
	shadow.hide()
	origin = shadow.position
	var catchlight := OmniLight3D.new()
	catchlight.position = Vector3(-.233,1.835,-.537)
	catchlight.light_energy = 2.44 if reduced else 3.04
	catchlight.omni_range = 1.279
	catchlight.light_color = TUNGSTEN
	catchlight.light_specular = .489
	shadow.add_child(catchlight)
	_fixtures(low)
	_lights()
	_floor()
	_air(low)
	_studs()


func _studs() -> void:
	var kit := Parts.new()
	for sign_x: float in [-1.,1.]:
		for i in 6:
			var tile := Vector3(AXIS+sign_x*1.35,.022,-3.24-i*1.74)
			kit.part(tile,Vector3(.126,.026,.132),Color("242c2d"))
			kit.part(tile+Vector3(.0,.015,.046),Vector3(.097,.024,.047),Color("e6a844"),Vector3(-.4,0,0))
		var cone := Vector3(AXIS+sign_x*1.412,.02,-4.376)
		kit.part(cone,Vector3(.326,.041,.326),Color("242c2d"))
		for j in 5:
			var a := cone+Vector3.UP*(.02+.113*j)
			kit.spindle(a,a+Vector3.UP*.113,.136-.021*j,.115-.021*j,Color("c56031") if j%2==0 else Color("e1d9b5"))
	Mirror.mount(self,kit).layers = CampusLighting.CUT_LAYER


func _lights() -> void:
	for side: float in [-1.,1.]:
		var lamp := SpotLight3D.new()
		lamp.name = "Headlamp"
		lamp.position = Vector3(AXIS+side*.6595,.726,-LAMP_Z)
		lamp.rotation = Vector3(.088,-.023*side,0.)
		lamp.light_color = TUNGSTEN
		lamp.light_cull_mask = LAYERS
		lamp.light_specular = .456
		lamp.spot_range = REACH-LAMP_Z
		lamp.spot_attenuation = 1.36
		lamp.spot_angle = 30.46
		lamp.spot_angle_attenuation = 1.278
		spots.append(lamp)
		add_child(lamp)


func _floor() -> void:
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(7.429,REACH)
	sheet.center_offset = Vector3(AXIS,.0,-REACH*.5)
	beam.name = "LightOnConcrete"
	beam.mesh = sheet
	beam.position.y = .02
	beam.layers = CampusLighting.CUT_LAYER
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spill.shader = SPILL
	spill.set_shader_parameter("concrete",GRAIN)
	spill.set_shader_parameter("lamp_z",LAMP_Z)
	spill.set_shader_parameter("reach",REACH)
	spill.set_shader_parameter("centre",AXIS)
	RenderMaterials.set_override(beam,spill)
	add_child(beam)


func _fixtures(low: bool) -> void:
	var kit := Parts.new()
	var glass := Parts.new()
	for i in (3 if low else 5):
		var at := Vector3(AXIS,2.646,-4.461-i*7.712)
		kit.part(at,Vector3(1.735,.102,.311),Color("4a5758"))
		for side: float in [-1.,1.]:
			kit.part(at+Vector3(.691*side,.165,0.),Vector3(.042,.362,.04),Color("444842"))
			var bulb := at+Vector3(0,-.071,.086*side)
			glass.spindle(bulb-Vector3.RIGHT*.773,bulb+Vector3.RIGHT*.773,.026,.026,
				Color("b7dbd7") if i!=2 else Color("566665"),7)
		if i==2 or i>3 or (low and i==1): continue
		var bounce := OmniLight3D.new()
		bounce.position = at-Vector3.UP*.394
		bounce.light_color = COLD
		bounce.light_cull_mask = LAYERS
		bounce.light_energy = 1.429 if i==0 else 2.44
		bounce.omni_range = 6.267
		bounce.omni_attenuation = 1.173
		bounce.light_specular = .321
		add_child(bounce)
	Mirror.mount(self,kit).name = "CeilingLights"
	Mirror.mount(self,glass,true).name = "ColdTubes"
	var outline := OmniLight3D.new()
	outline.position = Vector3(-.417,1.908,-6.011)
	outline.omni_range = 3.648
	outline.light_color = Color("7db8c9")
	outline.light_energy = 1.619
	outline.light_cull_mask = LAYERS
	add_child(outline)


func _air(low: bool) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 256143
	var flecks := SurfaceTool.new()
	flecks.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in (46 if low else 158):
		var z := rng.randf_range(3.209,10.52)
		var p := Vector3(AXIS+(.658 if i%2==0 else -.658)+rng.randf_range(-.127,.127)*z,
			.742+rng.randf_range(-.071,.147)*z,-z)
		flecks.set_color(Color(rng.randf(),rng.randf(),rng.randf(),rng.randf()))
		for uv: Vector2 in [Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.ZERO,Vector2.ONE,Vector2.DOWN]:
			flecks.set_uv(uv)
			flecks.add_vertex(p)
	var specks := MeshInstance3D.new()
	specks.name = "DustInTheBeams"
	specks.mesh = flecks.commit()
	specks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	specks.layers = CampusLighting.CUT_LAYER
	specks.extra_cull_margin = .135
	dust.shader = DUST
	RenderMaterials.set_override(specks,dust)
	add_child(specks)


func sample(t: float, camera: Camera3D) -> void:
	var power := lights(t,reduced)
	shadow.visible = appears(t)
	if shadow.visible:
		var lean := smoothstep(1.099,1.378,t)
		shadow.position = origin+Vector3(-.107*lean,0,.309*lean)
		FigureGait.sample_clip(shadow.animation,"idle",.184+lean*.414)
		shadow.rotation.z = .028+.054*lean
		shadow.face.rotation = Vector3(-.19+.12*lean,.081-.131*lean,-.231-.109*lean)
	driver.ignition(t,power)
	for spot in spots:
		spot.light_energy = 15.61*power
		spot.visible = power>.001
	spill.set_shader_parameter("strength",power)
	spill.set_shader_parameter("figure",1. if shadow.visible else 0.)
	spill.set_shader_parameter("feet",Vector2(shadow.position.x-AXIS,-shadow.position.z-LAMP_Z))
	dust.set_shader_parameter("strength",power*(.457 if reduced else .751))
	dust.set_shader_parameter("seconds",t)
	beam.visible = power>.001
	var shiver := motion*(.00196*sin(43.1*t)+.0013*sin(61.68*t))*smoothstep(1.423,1.891,t)
	var lean := smoothstep(.768,1.59,t)*(1.-smoothstep(1.691,2.924,t))
	var eye := Vector3(.009*lean*motion,EYE+shiver,-.047*lean*motion)
	var looking := Vector3(.128,1.045+.137*lean,-6.01)
	camera.look_at_from_position(to_global(eye),to_global(looking),Vector3.UP)
	camera.environment = env


func park() -> void:
	reflected.park()
	reflected.mirror.room.hide()
	shadow.hide()
	beam.hide()
	for lamp in spots: lamp.hide()
	hide()


func restore() -> void:
	reflected.restore()
	driver.restore()
