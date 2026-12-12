class_name GroundItems
extends Node3D
## Items the player dropped (InventoryModule.ground) lying on the floor of this scene. Each one is the item's
## own solid model resting on a soft contact shadow. The item in reach lifts over a dim pool of light.
## No collision: a dropped item never blocks a door, a desk or the patrol path.

const SIZE := 0.34
const LIFT := 0.012         # above the floor, clear of z-fighting

var ground_height: Callable
var _data: Array = []
var _models: Array[MeshInstance3D] = []
var _model_detail := -1
var _tier := -1
var _focus := -1
var _falling: MeshInstance3D
var _t := 0.0
static var _shadow_texture: Texture2D
static var _pack_meshes: Dictionary = {}


func _init() -> void:
	name = "GroundItems"
	set_process(false)


func count() -> int:
	return _models.size()


## Rebuild only when the list for this scene actually changed (positions and ids).
func sync(list: Array) -> void:
	var changed := _model_detail != CampusData.selected_model_detail or _tier != CampusData.tier
	_model_detail = CampusData.selected_model_detail
	_tier = CampusData.tier
	if list == _data:
		if changed: _refresh_models()
		return
	_data = list.duplicate(true)
	_falling = null
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_models.clear()
	set_process(false)
	_focus = -1
	for i in _data.size():
		_build(i, _data[i])


## A settings change does not alter the drop list. Preserve the live pickup
## target, its transform and any ongoing fall instead of rebuilding the nodes.
func _refresh_models() -> void:
	for i in _models.size():
		var id := String(_data[i].id)
		if InventoryModule.is_pack(id): continue
		var mesh := SchoolObjectModels.finished_mesh(id, SchoolObjectModels.OBJECTS, _tier)
		if mesh == null or mesh == _models[i].mesh: continue
		_models[i].mesh = mesh
		_fit_shadow(_models[i].get_node("../Shadow") as Sprite3D, mesh)


static func find_unit(entries: Array, id: String, at: Vector3, uid: String) -> int:
	for i in range(entries.size() - 1, -1, -1):
		var e: Dictionary = entries[i]
		if e.id != id or (not uid.is_empty() and e.get("uid", "") != uid): continue
		if Vector3(e.x, e.y, e.z).distance_squared_to(at) < .000001: return i
	return -1


func unit_pose(id: String, at: Vector3, uid: String) -> Transform3D:
	var index := find_unit(_data, id, at, uid)
	return _models[index].global_transform if index >= 0 else Transform3D(Basis.IDENTITY, Vector3.INF)


func fall_from(index: int, release: Transform3D) -> void:
	if index < 0 or index >= _models.size() or not release.origin.is_finite(): return
	var item := _models[index]
	var landed := item.transform
	if item.global_position.distance_squared_to(release.origin) > 6.25: return
	_falling = item
	item.global_transform = release
	var tween := item.create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_property(item, "transform", landed, .20)
	tween.tween_callback(func() -> void:
		if _falling == item: _falling = null)


func _floor_y(x: float, y: float, z: float) -> float:
	if ground_height.is_valid():
		var gy := float(ground_height.call(x, z))
		if is_finite(gy) and absf(gy - y) < 0.35:
			return gy
	return y


## Only the four starting desks have an authored height checked against all
## model tiers. Avoid indexing an entire classroom on its first visible frame.
static func _on_starting_desk(entry: Dictionary, at: Vector3) -> bool:
	if entry.id != InventoryModule.STANDARD_PACK or entry.get("world", "") != "teach1": return false
	if not entry.has("yaw") or float(entry.yaw) != 0.0: return false
	var room := CampusData.layout("teach1")
	for col in range(48, 52):
		if at.distance_squared_to(InventoryModule.seat_pack_position(room, col, 11)) < 1e-10:
			return true
	return false


func _build(i: int, entry: Dictionary) -> void:
	var holder := Node3D.new()
	holder.name = "Ground_%d_%s" % [i, String(entry["id"])]
	var at := Vector3(entry.x, entry.y, entry.z)
	if not _on_starting_desk(entry, at):
		at.y = _floor_y(float(entry.x), float(entry.y), float(entry.z))
	holder.position = at
	# A stable small turn per item so a pile does not look stamped.
	holder.rotation.y = float(entry.get("yaw", float(hash("%s:%d" % [entry["id"], i]) % 628) / 100.0))
	add_child(holder)
	var shadow := Sprite3D.new()
	shadow.name = "Shadow"
	shadow.texture = _shadow()
	shadow.axis = Vector3.AXIS_Y
	shadow.pixel_size = SIZE * 1.25 / 64.0
	shadow.modulate = Color(0, 0, 0, 0.55)
	shadow.position.y = LIFT * 0.5
	shadow.shaded = false
	shadow.transparent = true
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(shadow)
	var id := String(entry["id"])
	var art := _pack_model(id) if InventoryModule.is_pack(id) else SchoolObjectModels.make(id)
	art.name = "Art"
	art.position.y = LIFT
	holder.add_child(art)
	if art.mesh != null: _fit_shadow(shadow, art.mesh)
	_models.append(art)


static func _fit_shadow(shadow: Sprite3D, mesh: Mesh) -> void:
	var bounds := mesh.get_aabb()
	shadow.scale = Vector3(maxf(.06, bounds.size.x) / SIZE, 1.0, maxf(.06, bounds.size.z) / SIZE)


static func _pack_model(id: String) -> MeshInstance3D:
	if not _pack_meshes.has(id):
		var large := id == InventoryModule.LARGE_PACK
		var mesh := ArrayMesh.new()
		var cloth := _pack_shell()
		var length := 0.43 if large else 0.31
		var width := 0.31 if large else 0.23
		var color := Color("695340") if large else Color("303d50")
		_pack_surface(mesh, cloth, [[Vector3(width, .135, length), Vector3(0, .072, 0)]], color)
		_pack_surface(mesh, cloth, [[Vector3(width * .84, .038, length * .49), Vector3(0, .124, length * .16)]], color.lightened(.16))
		var trim := BoxMesh.new()
		_pack_surface(mesh, trim, [
			[Vector3(width * .70, .006, .007), Vector3(0, .144, length * .11)],
			[Vector3(.020, .017, length * .71), Vector3(-width * .28, .017, 0)],
			[Vector3(.020, .017, length * .71), Vector3(width * .28, .017, 0)],
			[Vector3(.070, .014, .021), Vector3(0, .039, -length * .48)],
		], Color("242126"))
		_pack_surface(mesh, trim, [[Vector3(.040, .004, .016), Vector3(.028, .144, length * .24)]], Color("aa9983"))
		_pack_meshes[id] = mesh
	var model := MeshInstance3D.new()
	model.mesh = _pack_meshes[id]
	model.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return model


## Turn the round stock into a padded shell with a flatter face and rounded corners.
static func _pack_shell() -> ArrayMesh:
	var stock := SphereMesh.new()
	stock.radial_segments = 28
	stock.rings = 14
	var arrays := stock.get_mesh_arrays()
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	for i in vertices.size():
		var p := vertices[i] * 2.0
		var direction := p.sign()
		var axes := p.abs()
		vertices[i] = .5 * direction * Vector3(pow(axes.x, .51), pow(axes.y, .62), pow(axes.z, .51))
		normals[i] = (direction * Vector3(pow(axes.x, 1.49), pow(axes.y, 1.38), pow(axes.z, 1.49))).normalized()
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	var shell := ArrayMesh.new()
	shell.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return shell


static func _pack_surface(mesh: ArrayMesh, source: Mesh, parts: Array, color: Color) -> void:
	var fabric := StandardMaterial3D.new()
	fabric.albedo_color = color
	fabric.roughness = .97
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for part: Array in parts:
		surface.append_from(source, 0, Transform3D(Basis.from_scale(part[0]), part[1]))
	surface.set_material(fabric)
	surface.commit(mesh)


## index is the position in this scene's list (InventoryModule.ground_in order), -1 for none.
func set_focus(index: int) -> void:
	if _focus == index: return
	if _focus >= 0 and _focus < _models.size() and _models[_focus] != _falling: _models[_focus].position.y = LIFT
	_focus = index
	if _focus >= 0 and _focus < _models.size() and _models[_focus] != _falling: _models[_focus].position.y = LIFT + .016
	set_process(_focus >= 0)


func focus() -> int:
	return _focus


func _process(delta: float) -> void:
	_t += delta
	if _focus >= 0 and _focus < _models.size() and _models[_focus] != _falling:
		_models[_focus].position.y = LIFT + .016 + .003 * sin(_t * 3.2)


static func _shadow() -> Texture2D:
	if _shadow_texture == null:
		var gradient := Gradient.new()
		gradient.set_color(0, Color(1, 1, 1, 1))
		gradient.set_color(1, Color(1, 1, 1, 0))
		var texture := GradientTexture2D.new()
		texture.gradient = gradient
		texture.fill = GradientTexture2D.FILL_RADIAL
		texture.fill_from = Vector2(0.5, 0.5)
		texture.fill_to = Vector2(0.5, 0.0)
		texture.width = 64
		texture.height = 64
		_shadow_texture = texture
	return _shadow_texture
