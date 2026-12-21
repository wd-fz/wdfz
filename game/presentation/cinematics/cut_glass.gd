extends RefCounted
## One bounded reflection for one cut. A camera on the pane sees only the
## character layers, never the pane itself. The real window observer doesn't
## move, even while the reflected student and the lens move independently.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const WET := preload("res://game/presentation/cinematics/cut_glass.gdshader")
const CAST_LAYER := 1 << 16
const PUPIL_LAYER := 1 << 17
const GLASS_LAYERS := CAST_LAYER | PUPIL_LAYER
const TRIM := Color("535652")
const SEAM := Color("242d30")
const CHROME := Color("949990")
const BASE_SCREW := Color("282b2b")
var viewport := SubViewport.new()
var scene := Node3D.new()
var lens := Camera3D.new()
var pane := Node3D.new()
var picture := MeshInstance3D.new()
var frame := MeshInstance3D.new()
var film := ShaderMaterial.new()
var cast: DeathDouble
var key: OmniLight3D
var rim: OmniLight3D
var observer_key: OmniLight3D
var visitor: OtherworldFigure
var home := Vector3.ZERO
var window := false
var _cornea: StandardMaterial3D
var _eye_surfaces: Dictionary[int,Material] = {}
var _eye: Camera3D
var _mask := 0
var _height := 1.
var _borrowed: Dictionary[GeometryInstance3D,int] = {}


static func _layers(node: Node3D, layer: int) -> void:
	for part: GeometryInstance3D in node.find_children("*","GeometryInstance3D",true,false):
		part.layers = layer
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _init(c: DeathStage, parent: Node3D, window_shot: bool, sight: WindowGazeView) -> void:
	window = window_shot
	if sight!=null and (not is_instance_valid(sight.pupil) or not is_instance_valid(sight.eyes)):
		sight = null
	var size := 256 if c.low_detail else 448
	if not window: size = 320 if c.low_detail else (704 if CampusData.tier>=2 else 544)
	viewport.name = "GlassActors"
	viewport.size = Vector2i(size,size if window else roundi(size*1.25))
	viewport.transparent_bg = window
	viewport.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	viewport.gui_disable_input = true
	viewport.handle_input_locally = false
	viewport.own_world_3d = sight==null
	parent.add_child(viewport)
	viewport.add_child(scene)
	scene.add_child(lens)
	lens.cull_mask = GLASS_LAYERS
	lens.near = .025
	lens.far = 9.
	lens.current = true
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("182026")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("abc0c6")
	env.ambient_light_energy = .56 if window else .64
	lens.environment = env
	cast = DeathDouble.make(c.character)
	_height = float(StudentCast.PEOPLE[cast.character]["height"])
	scene.add_child(cast)
	_layers(cast,CAST_LAYER)
	key = _light(Vector3(-.47,2.32,-.90),Color("d6e2e1"),CAST_LAYER)
	rim = _light(Vector3(.59,1.81,.36),Color("8eb9bf"),CAST_LAYER)
	if window:
		observer_key = _light(Vector3(.4,1.72,-.62),Color("a1bec4"),PUPIL_LAYER)
		if sight!=null:
			# Keep the borrowed mesh in its real location. Its original layer
			# assignment is restored on skip, normal end and deletion.
			_eye = c.cam
			_mask = _eye.cull_mask
			_eye.cull_mask = _mask & ~GLASS_LAYERS
			visitor = sight.pupil
			scene.global_transform = visitor.global_transform.orthonormalized()
			# Drop the campus light pairs before borrowing the pupil for the pane.
			var was_visible := visitor.visible
			visitor.hide()
			for part: GeometryInstance3D in visitor.find_children("*","GeometryInstance3D",true,false):
				_borrowed[part] = part.layers
				part.layers = PUPIL_LAYER
			visitor.visible = was_visible
		else:
			visitor = OtherworldFigure.make("x07")
			scene.add_child(visitor)
			visitor.raise_palm(1.)
			_layers(visitor,PUPIL_LAYER)
		_catchlight()
	else:
		_room()
	parent.add_child(pane)
	pane.name = "Condensation" if window else "WashroomMirror"
	pane.add_child(picture)
	pane.add_child(frame)
	var glass := QuadMesh.new()
	glass.size = Vector2.ONE if window else Vector2(.87,1.09)
	picture.mesh = glass
	picture.rotation.y = PI
	picture.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	film.shader = WET
	film.set_shader_parameter("mirror",not window)
	film.set_shader_parameter("reduced",c.distortion==0)
	film.set_shader_parameter("reflection",viewport.get_texture())
	film.set_shader_parameter("progress",1.)
	picture.material_override = film
	frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	frame.mesh = frame_mesh(window)
	frame.material_override = Parts.material()
	if window:
		# The sightline, rather than a room number, determines the pane's
		# centre. Unwitnessed previews still have their own bounded pane.
		var projected := Vector3(0,-.012,1)
		var span := .5
		if sight!=null:
			var pos := parent.to_local(sight.eyes.global_position)
			if pos.z>.07 and absf(pos.x/pos.z)<.48 and absf(pos.y/pos.z)<.34:
				projected = pos/pos.z
				var distance := sight.eyes.global_position.distance_to(c.cam.global_position)
				span = clampf(1.32/maxf(distance,.1),.12,.55)
		home = projected*1.84
		pane.scale = Vector3.ONE*(span*home.z)
	else:
		home = Vector3(0,-.037,1.03)
	pane.position = home


func _light(at: Vector3, color: Color, layer: int) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.position = at
	lamp.light_cull_mask = layer
	lamp.light_color = color
	lamp.light_specular = .25
	lamp.omni_range = 3.3
	lamp.omni_attenuation = 1.56
	scene.add_child(lamp)
	return lamp


## The original corneas catch the light through the steam. Never change
## the shared atlas or another instance's UVs.
func _catchlight() -> void:
	if not is_instance_valid(visitor.face) or visitor.face.mesh==null: return
	for i in visitor.face.mesh.get_surface_count():
		var stock := visitor.face.get_active_material(i) as StandardMaterial3D
		if stock==null or not stock.resource_name.to_lower().contains("cornea"): continue
		_eye_surfaces[i] = visitor.face.get_surface_override_material(i)
		_cornea = stock.duplicate() as StandardMaterial3D
		_cornea.emission_enabled = true
		_cornea.emission = Color("b2c9bf")
		RenderMaterials.set_surface_override(visitor.face,i,_cornea)


func restore() -> void:
	# Release the observer light while the pupil still has its reflection
	# mask. Otherwise the renderer cannot unpair the old layer on scene exit.
	if is_instance_valid(viewport): viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	if is_instance_valid(scene): scene.hide()
	if is_instance_valid(visitor) and is_instance_valid(visitor.face):
		for i in _eye_surfaces: RenderMaterials.set_surface_override(visitor.face,i,_eye_surfaces[i])
	_eye_surfaces.clear()
	if is_instance_valid(_eye): _eye.cull_mask = _mask
	for part in _borrowed:
		if is_instance_valid(part): part.layers = _borrowed[part]
	_borrowed.clear()
	_eye = null
	# The viewport is freed with the shot. Drop the texture reference before
	# the rendering server starts releasing the last frame.
	film.set_shader_parameter("reflection",null)


## A damp window with an aluminium sash, or a tarnished metal mirror over
## a ceramic ledge. Bake the metalwork and bevels into a single draw.
static func frame_mesh(is_window: bool) -> Mesh:
	var kit := Parts.new()
	var w := .50 if is_window else .435
	var h := .50 if is_window else .545
	for side in [-1.,1.]:
		kit.part(Vector3(side*(w+.012),0,0),Vector3(.036,2*h+.068,.056),TRIM)
		kit.part(Vector3(0,side*(h+.016),0),Vector3(2*w+.027,.039,.056),TRIM)
		kit.part(Vector3(side*(w-.003),0,-.025),Vector3(.009,2*h+.013,.012),SEAM)
		kit.part(Vector3(0,side*(h-.002),-.025),Vector3(2*w,.009,.012),SEAM)
		kit.part(Vector3(side*(w+.013),0,-.031),Vector3(.006,2*h+.065,.009),CHROME)
		kit.part(Vector3(0,side*(h+.014),-.031),Vector3(2*w+.02,.006,.009),CHROME)
		for y in [-h+.027,h-.027]:
			kit.part(Vector3(side*(w+.012),y,-.038),Vector3(.012,.012,.008),BASE_SCREW,Vector3.ZERO,true)
	if is_window:
		kit.part(Vector3(0,.301,-.021),Vector3(1.,.022,.026),SEAM)
		kit.part(Vector3(0,.292,-.034),Vector3(1.,.005,.005),TRIM)
		kit.part(Vector3(0,-.533,-.034),Vector3(1.17,.039,.17),CHROME)
		kit.part(Vector3(-.477,-.213,-.058),Vector3(.038,.095,.042),TRIM)
		kit.part(Vector3(-.428,-.176,-.082),Vector3(.123,.017,.024),CHROME)
	else:
		_sink(kit)
	return kit.finish()


static func _sink(kit: Parts) -> void:
	var porcelain := Color("acb6ac")
	kit.part(Vector3(0,-.645,-.056),Vector3(1.065,.095,.18),porcelain)
	kit.part(Vector3(0,-.754,-.235),Vector3(.76,.14,.414),Color("737f77"),Vector3.ZERO,true)
	kit.part(Vector3(0,-.62,-.115),Vector3(.12,.061,.087),TRIM)
	kit.part(Vector3(0,-.52,-.116),Vector3(.041,.185,.043),CHROME)
	kit.part(Vector3(0,-.428,-.178),Vector3(.045,.048,.162),CHROME)
	kit.part(Vector3(0,-.456,-.247),Vector3(.041,.05,.041),TRIM)
	for side in [-1.,1.]:
		kit.part(Vector3(.383*side,-.654,-.239),Vector3(.126,.154,.36),porcelain,Vector3.ZERO,true)
		kit.part(Vector3(side*.083,-.563,-.119),Vector3(.041,.091,.041),TRIM)
		kit.part(Vector3(side*.096,-.521,-.119),Vector3(.086,.018,.02),CHROME)
		var dot := Color("9f4840") if side>0 else Color("4c818f")
		kit.part(Vector3(side*.12,-.514,-.12),Vector3(.013,.008,.013),dot)
	kit.part(Vector3(0,-.656,-.389),Vector3(.85,.099,.098),porcelain,Vector3.ZERO,true)
	kit.part(Vector3(-.305,-.577,-.065),Vector3(.123,.02,.08),Color("579288"))
	kit.part(Vector3(-.305,-.562,-.065),Vector3(.086,.028,.066),Color("d6cbae"),Vector3.ZERO,true)
	kit.part(Vector3(0,.641,-.028),Vector3(.723,.053,.14),TRIM)
	kit.part(Vector3(0,.617,-.07),Vector3(.663,.033,.047),Color("deebd3"))


func _room() -> void:
	var kit := Parts.new()
	kit.part(Vector3(0,1.4,2.12),Vector3(5.2,3.4,.1),Color("575b5c"))
	kit.part(Vector3(0,-.05,.63),Vector3(5.,.09,4.),SEAM)
	for i in range(-7,8):
		for j in 7:
			kit.part(Vector3(.34*i,.17+j*.34,2.057),Vector3(.331,.331,.024),
				Color("899b99") if (i+j)%3==0 else Color("798988"))
	kit.part(Vector3(.48,.995,1.95),Vector3(.95,2.06,.08),SEAM)
	kit.part(Vector3(.48,.99,1.89),Vector3(.871,1.98,.053),Color("424d50"))
	kit.part(Vector3(.18,1.08,1.85),Vector3(.178,.021,.04),CHROME)
	for i in 4:
		kit.part(Vector3(.48,.167+.042*i,1.85),Vector3(.54,.021,.034),TRIM)
	var room := MeshInstance3D.new()
	room.mesh = kit.finish()
	room.material_override = Parts.material()
	room.layers = CAST_LAYER
	room.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	scene.add_child(room)


func _aim(at: Vector3, target: Vector3, fov: float) -> void:
	lens.transform = Transform3D(Basis.IDENTITY,at).looking_at(target,Vector3.UP)
	lens.fov = fov


func _contact(weight: float) -> void:
	# Keep the wrist inside the lens even as the observer crowds the pane.
	var wrist := Vector3(-.166,1.392,-.281) if window else Vector3(-.153,1.403,-.31)
	var palm := Basis.from_euler(Vector3(-.094,1.42,PI+.114))
	cast.reach("R",wrist,palm,weight)
	if not window or cast.skeleton==null: return
	var fingertip := cast.skeleton.find_bone(&"FingersR")
	if fingertip<0: return
	# Project the target pose even after release. Rewinding directly into
	# the fading print must not require having seen the contact frame.
	var finger := cast.skeleton.get_bone_rest(fingertip).origin
	var centre := cast.skeleton.to_global(wrist+palm*(finger*.74))
	if lens.is_position_behind(centre): return
	var uv := lens.unproject_position(centre)/Vector2(viewport.size)
	film.set_shader_parameter("palm_uv",Vector2(1.-uv.x,uv.y))


func window_frame(t: float, seconds: float) -> void:
	var mist := smoothstep(.04,.32,t)
	var press := smoothstep(.564,.623,t)
	var turn := smoothstep(.413,.584,t)
	var enter := smoothstep(.302,.497,t)
	var hold := 1.-smoothstep(.716,.814,t)
	var lean := smoothstep(.13,.44,t)
	_aim(Vector3(.025+.058*enter,1.492,-1.19+.29*lean),
		Vector3(.038+.031*enter,1.513,0),43.-6.*lean)
	observer_key.light_energy = (2.7+23.7*mist)*(1.-.54*enter)
	if _cornea!=null: _cornea.emission_energy_multiplier = .48*smoothstep(.14,.31,t)
	key.light_energy = 2.12*enter
	rim.light_energy = .86*enter
	cast.visible = enter>.001
	cast.position = Vector3(lerpf(.61,.158,enter),1.527-1.545*_height,-.135-.033*press)
	cast.rotation.y = -.934*(1.-turn)
	cast.sample("idle",seconds,.18*(1.-turn),-.081*turn,.034*turn)
	_contact(press*hold)
	film.set_shader_parameter("progress",smoothstep(0.,.09,t))
	film.set_shader_parameter("breath",.74*mist-.57*lean+.58*press)
	film.set_shader_parameter("damp",mist)
	film.set_shader_parameter("print_amount",smoothstep(.61,.645,t))
	film.set_shader_parameter("palm_size",.58)


func mirror_frame(t: float, seconds: float, still: bool) -> void:
	var approach := smoothstep(.14,.58,t)
	var contact := smoothstep(.22,.44,t)*(1.-smoothstep(.626,.75,t))
	var tilt := smoothstep(.405,.57,t)*(1.-smoothstep(.69,.81,t))
	var cross := smoothstep(.70,.80,t)
	var adjust := smoothstep(.745,.806,t)*(1.-smoothstep(.818,.868,t))
	var turn := smoothstep(.832,.926,t)
	var leave := smoothstep(.88,.995,t)
	var light := 1.-smoothstep(.914,.97,t)
	# A continuous move carries the frame past the edges of the captured
	# view. The player camera itself stays inside its measured clear volume.
	var distance := .275 if not still else .52
	pane.position = home.lerp(Vector3(-.023 if still else 0.,0,distance),cross)
	pane.position.x += (.048*tilt if still else 0.)
	_aim(Vector3(0,1.451,-1.104),Vector3(-.035*turn,1.417+.074*approach-.055*cross,0.),
		52.+21.*cross)
	cast.position = Vector3(.045*approach-.48*leave,1.544-1.545*_height,
		.22-.499*approach+.57*cross+.838*leave)
	cast.rotation.y = -.071*approach+2.62*turn
	var retreat := smoothstep(.70,.728,t)*(1.-smoothstep(.769,.80,t))
	var stride := maxf(retreat,smoothstep(.88,.906,t))
	var phase := .72*leave if leave>0. else .62*(1.-cross)
	cast.step(seconds,phase,stride,Vector3(.05*tilt-.094*adjust,-.081*tilt,-.24*tilt))
	_contact(contact)
	cast.reach("R",Vector3(-.129,1.347+.018*adjust,-.129),Basis.from_euler(Vector3(.052,-.226,1.912)),adjust)
	key.light_energy = (3.3-1.25*approach+2.72*cross)*light
	rim.light_energy = .84*light
	film.set_shader_parameter("split",smoothstep(.54,.689,t)*(1.-cross))
	film.set_shader_parameter("exposure",.042+.958*light)


static func trace(size: Vector2, position: Vector3, parent: Node3D, amount: float) -> MeshInstance3D:
	var shape := QuadMesh.new()
	shape.size = size
	var surface := ShaderMaterial.new()
	surface.shader = WET
	surface.set_shader_parameter("trace_only",true)
	surface.set_shader_parameter("progress",1.)
	surface.set_shader_parameter("breath",.54)
	surface.set_shader_parameter("print_amount",amount)
	surface.set_shader_parameter("palm_uv",Vector2(.43,.48))
	surface.set_shader_parameter("palm_size",.44)
	surface.set_shader_parameter("damp",.87)
	var pane_mark := MeshInstance3D.new()
	pane_mark.mesh = shape
	pane_mark.material_override = surface
	pane_mark.position = position
	pane_mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(pane_mark)
	return pane_mark
