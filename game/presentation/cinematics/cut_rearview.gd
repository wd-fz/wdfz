extends RefCounted
## A mirror at the actual stay. Only the parked insert needs to see
## the real garage. Moving reflections live in an isolated world.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Cockpit := preload("res://game/presentation/cinematics/cut_cockpit.gd")
const SILVER := preload("res://game/presentation/cinematics/rear_silver.gdshader")
const GREY := Color("343b3e")
const BLACK := Color("181d21")
const EDGE := Color("6a7777")
const SIZE := Vector2(.329,.124)
var housing := Node3D.new()
var silver := MeshInstance3D.new()
var coating := ShaderMaterial.new()
var feed := SubViewport.new()
var room := Node3D.new()
var rear := Camera3D.new()
var env := Environment.new()
var _original: Dictionary[Node3D,bool] = {}


func _init(cab: Cockpit, low: bool, parked := false) -> void:
	for part: String in ["RearViewMirrorBack","RearViewMirrorMount"]:
		var old := cab.shell.get_node(part) as Node3D
		_original[old] = old.visible
		old.hide()
	housing.name = "InteriorMirror"
	cab.bay.add_child(housing)
	housing.position = Vector3(.166,.176,-.505)
	housing.rotation = Vector3(.263,-.268,0.)
	var mounting := cab.shell.get_node("RearViewMirrorMount") as Node3D
	var end := housing.transform.affine_inverse()*mounting.position
	var joint := Vector3(.0,.014,-.031)
	var body := Parts.new()
	body.part(end,Vector3(.049,.044,.052),BLACK)
	body.part((end+joint)*.5,Vector3(.018,.018,end.distance_to(joint)),
		GREY,Basis.looking_at(end-joint,Vector3.UP).get_euler())
	body.part(joint,Vector3(.045,.042,.048),BLACK,Vector3.ZERO,true)
	body.part(Vector3(0,0,-.024),Vector3(.295,.09,.04),BLACK)
	body.part(Vector3(0,0,-.011),Vector3(.338,.128,.022),GREY)
	body.part(Vector3(0,0,-.003),Vector3(.342,.135,.009),BLACK)
	body.part(Vector3(0,-.072,.002),Vector3(.036,.014,.021),GREY,Vector3(-.232,0,0))
	body.part(Vector3(.132,-.064,.003),Vector3(.007,.002,.002),EDGE)
	mount(housing,body)
	feed.name = "ReflectedInterior"
	var width := 264 if low else 504
	feed.size = Vector2i(width,roundi(width*SIZE.y/SIZE.x))
	feed.gui_disable_input = true
	feed.handle_input_locally = false
	feed.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	feed.own_world_3d = not parked
	cab.bay.add_child(feed)
	feed.add_child(room)
	room.add_child(rear)
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("192128")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("a9bdce")
	env.ambient_light_energy = .62
	rear.near = .025
	rear.far = 50.
	rear.keep_aspect = Camera3D.KEEP_WIDTH
	rear.environment = env
	rear.current = true
	var plane := QuadMesh.new()
	plane.size = SIZE
	silver.name = "ElectrochromicGlass"
	silver.mesh = plane
	coating.shader = SILVER
	coating.set_shader_parameter("view_behind",feed.get_texture())
	silver.material_override = coating
	silver.position.z = .0019
	silver.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	housing.add_child(silver)


static func mount(parent: Node3D, parts: Parts, lit := false) -> MeshInstance3D:
	var surface := MeshInstance3D.new()
	surface.mesh = parts.finish()
	var mat := Parts.material()
	if lit: mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	surface.material_override = mat
	surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(surface)
	return surface


func look(eye: Vector3, target: Vector3, width: float, warmth: float = 0.) -> void:
	rear.transform = Transform3D(Basis.IDENTITY,eye).looking_at(target,Vector3.UP)
	rear.fov = width
	coating.set_shader_parameter("warmth",warmth)


func restore() -> void:
	for old in _original:
		if is_instance_valid(old): old.visible = _original[old]
	_original.clear()
	if is_instance_valid(feed): feed.render_target_update_mode = SubViewport.UPDATE_DISABLED
	if is_instance_valid(room): room.hide()
	coating.set_shader_parameter("view_behind",null)
