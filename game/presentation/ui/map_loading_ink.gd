extends ColorRect
## The upper edge belongs below the HUD. Never take input or add a minimum
## travel time. Fast crossings finish before the shader is shown.
const SHOW_AFTER := 0.12
const FADE_TIME := 0.16
const MAX_HOLD := 5.0
const OIL := preload("res://game/presentation/ui/loading_oil.gdshader")

var _school: CampusResident
var _room: CampusWorld
var _elapsed := 0.0
var _fade := -1.0
var _ink: ShaderMaterial
var _calm := false


func track(school: CampusResident, room: CampusWorld, calm: bool) -> void:
	_school = school
	_room = room
	_calm = calm
	name = "MapLoadingInk"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	focus_mode = Control.FOCUS_NONE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hide()


func _process(delta: float) -> void:
	if not is_instance_valid(_school) or not is_instance_valid(_room) or _school.active != _room.scene_id:
		hide()
		queue_free()
		return
	_elapsed += delta
	if _fade >= 0.0 or _room.geometry_ready or _elapsed >= MAX_HOLD:
		if not visible:
			queue_free()
			return
		if _fade < 0.0: _fade = modulate.a
		_fade = maxf(0.0, _fade - delta / FADE_TIME)
		modulate.a = _fade
		if _fade <= 0.0: queue_free()
		return
	if _elapsed < SHOW_AFTER: return
	if _ink == null:
		_ink = ShaderMaterial.new()
		_ink.shader = OIL
		_ink.set_shader_parameter("overlay_only", true)
		material = _ink
		show()
	var t := _elapsed - SHOW_AFTER
	modulate.a = 0.84 * smoothstep(0.0, 0.12, t)
	_ink.set_shader_parameter("aspect", size.x / maxf(1.0, size.y))
	_ink.set_shader_parameter("flow_time", 0.0 if _calm else t)
	_ink.set_shader_parameter("level", 0.025 if _calm else lerpf(-0.05, 0.055, smoothstep(0.0, 0.45, t)))
