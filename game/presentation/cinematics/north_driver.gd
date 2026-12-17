extends Node3D
## The driver's eye is the local origin, looking down -Z. The chase
## owns its moving cabin. This instance owns only the two film inserts.
const Cockpit := preload("res://game/presentation/cinematics/cut_cockpit.gd")
const Mirror := preload("res://game/presentation/cinematics/cut_rearview.gd")
const Sheet := preload("res://game/presentation/cinematics/cut_laminate.gd")
const Column := preload("res://game/presentation/cinematics/north_column.gd")
const HIDE := preload("res://game/presentation/cinematics/north_leather.gdshader")
const WASH_START := 2.047
const WASH_END := 3.532
const RELEASE := 4.188
const GONE := 5.651
var cab: Cockpit
var mirror: Mirror
var pane: Sheet
var trim: Array[ShaderMaterial] = []


func build(character: String, low: bool, daylight: bool) -> void:
	name = "DriverSeat"
	cab = Cockpit.new(self,null,true,character)
	cab.bay.rotation.y = 0.
	Column.fit(cab)
	mirror = Mirror.new(cab,low,not daylight)
	if daylight:
		mirror.feed.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		pane = Sheet.new(cab.bay,cab.glass,false,low,false,false)
		for i in cab.wheel.mesh.get_surface_count():
			var original := cab.wheel.get_active_material(i) as ShaderMaterial
			if original==null: continue
			var cover := ShaderMaterial.new()
			cover.shader = HIDE
			for key: String in ["hide_grain","graphite","sidelight"]:
				cover.set_shader_parameter(key,original.get_shader_parameter(key))
			RenderMaterials.set_surface_override(cab.wheel,i,cover)
			trim.append(cover)
	for part: GeometryInstance3D in cab.bay.find_children("*","GeometryInstance3D",true,false):
		if mirror.room.is_ancestor_of(part): continue
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		part.layers = CampusLighting.CUT_LAYER
		if cab.hands.is_ancestor_of(part): part.layers |= CampusLighting.HAND_LAYER
	for lamp: Light3D in cab.bay.find_children("*","Light3D",true,false):
		lamp.layers = CampusLighting.CUT_LAYER
	cab.glow.light_cull_mask = CampusLighting.CUT_LAYER
	cab.glow.light_specular = .087
	cab.glow.position = Vector3(.018,.019,-.206)


func light(energy: float, tint: Color) -> void:
	cab.glow.light_color = tint
	cab.glow.light_energy = energy
	cab.hands.light(energy,tint,false)


func ignition(t: float, lamps: float) -> void:
	light(.173+.154*lamps,Color("a4c3d4"))
	cab.stop_gauges(1.-smoothstep(.321,1.97,t))


func drive(t: float, daylight: float) -> void:
	light(.341+.232*daylight,Color("b1ccda").lerp(Color("ffedce"),daylight))
	var move := smoothstep(WASH_START,WASH_END,t)
	pane.sweep(t*.253,move,.0)
	var away := clampf((t-RELEASE)/(GONE-RELEASE),0.,1.)
	for cover in trim:
		cover.set_shader_parameter("daylight",daylight)
		cover.set_shader_parameter("vanish",away)
	cab.wheel.visible = away<1.
	cab.stop_gauges(.306*smoothstep(1.681,5.863,t))


func restore() -> void:
	if mirror!=null: mirror.restore()
	if cab!=null: cab.restore()
