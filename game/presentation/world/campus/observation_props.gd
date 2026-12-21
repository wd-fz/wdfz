class_name ObservationProps
extends Node3D
## Local exhibits. Change only their small details when a retained room becomes active.
static var _cube: BoxMesh
static var _disk: CylinderMesh
static var _materials: Dictionary = {}
var _samples: Array[MeshInstance3D] = []
var _selected := ""
var _change: Node3D
var _duty: Label3D

const IRON := Color("#344341")
const WOOD := Color("#715139")
const SHEET := Color("#ede1b8")
const RED := Color("#9e4639")
const INK := Color("#27302e")
const SCALE := Color("#d4bb83")


func build(world: String, sites_here: Array, ground: Callable) -> void:
	for site: Dictionary in sites_here:
		var mount := Node3D.new()
		mount.name = String(site.id).replace(".", "_")
		var at: Vector2 = site.anchor
		var base := float(site.base)
		if world == "out": base = float(ground.call(at.x, at.y))
		mount.position = Vector3(at.x, base + (0.89 if world in ["link1", "link2"] else 1.50), at.y)
		var normal: Vector2 = site.normal
		mount.rotation.y = atan2(normal.x, normal.y)
		add_child(mount)
		if world == "out":
			_box(mount, Vector3(0.055, 1.46, 0.055), Vector3(0, -0.77, 0), IRON)
			_box(mount, Vector3(0.36, 0.04, 0.24), Vector3(0, -1.48, 0), IRON)
		if CampusObservations.REVISITS.has(site.id):
			_change = Node3D.new()
			_change.name = "Revisit"
			_change.visible = false
			mount.add_child(_change)
		match String(site.form):
			"tray": _tray(mount)
			"clock": _clock(mount)
			"tape": _tape(mount)
			"ruler": _ruler(mount)
			"height":
				var scale_marks := Node3D.new()
				mount.add_child(scale_marks)
				scale_marks.rotation.z = PI / 2
				_ruler(scale_marks)
			"chalk":
				_landing(mount, world, site.title)
				continue
			_:
				_sheet(mount, site.title, site.form == "drawing", site.id)
				continue
		var offset := -0.306 if site.form == "height" else (-0.126 if site.form == "tape" else -0.236)
		_box(mount, Vector3(0.47, 0.072, 0.016), Vector3(0, offset, 0.038), IRON)
		_label(mount, site.title, Vector3(0, offset, 0.049), 0.00083)


static func _material(color: Color) -> StandardMaterial3D:
	if not _materials.has(color):
		var material := StandardMaterial3D.new()
		material.albedo_color = color
		material.roughness = 0.85
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		_materials[color] = material
	return _materials[color]


func _piece(parent: Node3D, mesh: Mesh, at: Vector3, color: Color) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.mesh = mesh
	part.position = at
	part.material_override = _material(color)
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(part)
	return part


func _box(parent: Node3D, size: Vector3, at: Vector3, color: Color) -> MeshInstance3D:
	if _cube == null: _cube = BoxMesh.new()
	var part := _piece(parent, _cube, at, color)
	part.scale = size
	return part


func _round(parent: Node3D, radius: float, at: Vector3, color: Color) -> void:
	if _disk == null:
		_disk = CylinderMesh.new()
		_disk.radial_segments = 24
		_disk.rings = 0
	var part := _piece(parent, _disk, at, color)
	part.rotation.x = PI / 2
	part.scale = Vector3(radius * 2, 0.012, radius * 2)


func _label(parent: Node3D, caption: String, at: Vector3, pixel: float, color: Color = SHEET) -> Label3D:
	var label := Label3D.new()
	label.text = caption
	label.font_size = 48
	label.pixel_size = pixel
	label.outline_size = 0
	label.modulate = color
	label.position = at
	label.double_sided = false
	parent.add_child(label)
	return label


func sync_exhibit(world: String, book: InvestigationModule, day: int, night: bool) -> void:
	if _change != null:
		var changed := book.exhibit_changed(world, day)
		if _change.visible != changed: _change.visible = changed
	if _duty != null:
		var shift := "夜间值班中" if night else "熄灯后开窗"
		if _duty.text != shift: _duty.text = shift
	if world == "lab1": set_sample(book.paper_sample())


func _portrait(parent: Node3D, x: float) -> void:
	_box(parent, Vector3(.067, .081, .003), Vector3(x, .026, .062), IRON)
	_round(parent, .015, Vector3(x, .035, .069), SHEET)
	_box(parent, Vector3(.044, .018, .005), Vector3(x, .008, .068), SHEET)
	_box(parent, Vector3(.026, .026, .002), Vector3(x + .03, -.009, .067), SHEET).rotation.z = .76
	_label(parent, "准", Vector3(x + .029, -.009, .073), .00054, RED)


func _crack(parent: Node3D, a: Vector2, b: Vector2, depth: float) -> void:
	var mid := (a + b) / 2
	var line := _box(parent, Vector3(a.distance_to(b) + .003, .009, .004), Vector3(mid.x, mid.y, depth), INK)
	line.rotation.z = (b - a).angle()


func _sheet(mount: Node3D, title: String, drawing: bool, id: String = "") -> void:
	_box(mount, Vector3(0.38, 0.43, 0.034), Vector3(0, 0.035, 0.02), WOOD)
	var page := _box(mount, Vector3(0.31, 0.35, 0.009), Vector3(0.006, 0.03, 0.045), SHEET)
	RenderMaterials.set_override(page, ReferenceFinishes.material("P03", CampusData.tier))
	_box(mount, Vector3(0.13, 0.039, 0.018), Vector3(0, 0.207, 0.047), IRON)
	_label(mount, title, Vector3(0, 0.149, 0.052), 0.00065, INK)
	if id == "teach1":
		_box(mount, Vector3(.23, .108, .003), Vector3(0, .026, .053), SCALE)
		for x: float in [-.05, .05]:
			_box(mount, Vector3(.09, .098, .003), Vector3(x, .026, .057), SHEET)
		_label(mount, "窗", Vector3(-.127, .026, .057), .00054, INK)
		_portrait(mount, -.05)
		_portrait(_change, .05)
	elif id == "link2":
		_box(mount, Vector3(.26, .008, .003), Vector3(0, .015, .053), WOOD)
		for y: float in [.072, -.04]:
			_round(mount, .009, Vector3(-.094, y, .055), IRON)
		_crack(mount, Vector2(-.03, .118), Vector2(.01, .015), .054)
		_crack(mount, Vector2(.01, .015), Vector2(-.03, -.092), .054)
		var edge := Vector2(.002, -.145)
		_crack(mount, Vector2(-.03, -.092), edge, .054)
		_crack(_change, edge, Vector2(-.015, -.18), .041)
	elif drawing:
		_round(mount, 0.046, Vector3(-0.014, 0.034, 0.057), INK)
		_round(mount, 0.038, Vector3(-0.013, 0.028, 0.073), SHEET)
		for side: float in [-1, 1]:
			_box(mount, Vector3(0.014, 0.049, 0.005), Vector3(-0.014 + 0.051 * side, 0.004, 0.066), INK).rotation.z = side * 0.33
			_box(mount, Vector3(0.006, 0.075, 0.004), Vector3(-0.014 + 0.031 * side, -0.049, 0.058), INK).rotation.z = side * 0.47
	else:
		for i in 4:
			_box(mount, Vector3(0.22 - (i % 2) * 0.047, 0.006, 0.004), Vector3(-0.02, 0.091 - i * 0.043, 0.052), INK)
	_round(mount, 0.028, Vector3(0.092, -0.096, 0.057), RED)
	if id == "guard1":
		_box(mount, Vector3(.52, .112, .032), Vector3(0, .324, .023), IRON)
		_label(mount, "保安岗", Vector3(-.146, .324, .044), .00112)
		_box(mount, Vector3(.265, .082, .012), Vector3(.1, .324, .042), SHEET)
		_duty = _label(mount, "熄灯后开窗", Vector3(.1, .324, .051), .00091, INK)


func _landing(mount: Node3D, world: String, title: String) -> void:
	if world == "stair_teach_w":
		_box(mount, Vector3(0.23, 0.013, 0.006), Vector3(-0.05, 0.04, 0.012), SHEET).rotation.z = 0.13
		_box(mount, Vector3(0.19, 0.014, 0.006), Vector3(-0.035, -0.012, 0.012), SHEET).rotation.z = 0.22
		_label(mount, "又是二楼", Vector3(0.045, -0.090, 0.016), 0.00072)
		return
	var markings := {"stair_teach_e": "东梯", "stair_admin": "柜宽", "stair_lab": "箱顶", "stair_dormN": "↑ 巡房", "stair_dormS": "二楼补拍", "stair_garage": "积水"}
	# The two east stair landings carry documents, not chalk abbreviations.
	# A new landing can always use its own title without a second lookup table.
	if not markings.has(world):
		_sheet(mount, title, false)
		return
	_box(mount, Vector3(0.32, 0.009, 0.006), Vector3(0, -0.015, 0.012), SCALE)
	_label(mount, markings[world], Vector3(-0.025, 0.046, 0.016), 0.00073)


func _clock(mount: Node3D) -> void:
	var dial := SchoolObjectModels.make("clock_face", SchoolObjectModels.FIXTURES)
	dial.position = Vector3(0, .04, 0)
	mount.add_child(dial)
	var glass := ReferenceFinishes.material("P06", CampusData.tier).duplicate() as StandardMaterial3D
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.albedo_color = Color(.87, .94, .91, .13)
	glass.emission_enabled = false
	var cover := MeshInstance3D.new()
	cover.mesh = SchoolObjectModels.raw_mesh("clock_cover", SchoolObjectModels.FIXTURES)
	cover.position = Vector3(0, .04, .081)
	cover.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	RenderMaterials.set_override(cover, glass)
	mount.add_child(cover)
	if _change != null:
		_box(_change, Vector3(.012, .147, .004), Vector3(.06, .083, .095), RED).rotation.z = -.95
		_box(_change, Vector3(.006, .054, .004), Vector3(.119, .099, .095), RED)
		_round(_change, .006, Vector3(.119, .072, .095), RED)


func _tape(mount: Node3D) -> void:
	_box(mount, Vector3(0.45, 0.255, 0.064), Vector3(0, 0.03, 0.04), IRON)
	_box(mount, Vector3(0.37, 0.15, 0.012), Vector3(0, 0.052, 0.078), SCALE)
	for side: float in [-1.0, 1.0]:
		_round(mount, 0.052, Vector3(0.102 * side, 0.053, 0.09), INK)
		_round(mount, 0.017, Vector3(0.102 * side, 0.053, 0.107), SHEET)
	_box(mount, Vector3(0.12, 0.015, 0.008), Vector3(0, -0.054, 0.078), RED)


func _ruler(mount: Node3D) -> void:
	_box(mount, Vector3(0.54, 0.095, 0.024), Vector3(0, 0.01, 0.023), SCALE)
	for i in 13:
		var height := 0.049 if i % 3 == 0 else 0.026
		_box(mount, Vector3(0.006, height, 0.004), Vector3(-0.24 + i * 0.040, 0.054 - height / 2, 0.038), RED if i == 6 else INK)


func _tray(mount: Node3D) -> void:
	var envelope := SchoolObjectModels.make("envelope")
	envelope.position = Vector3(-.143, .095, .083)
	envelope.rotation = Vector3(PI/2, 0, -.08)
	mount.add_child(envelope)
	_box(mount, Vector3(0.63, 0.42, 0.07), Vector3(0, 0.03, 0.038), WOOD)
	_box(mount, Vector3(0.58, 0.36, 0.010), Vector3(0, 0.04, 0.078), IRON)
	for side: int in 2:
		var x := -0.145 if side == 0 else 0.145
		_samples.append(_piece(mount, paper_mesh(false), Vector3(x, 0.072, 0.09), SHEET))
		_label(mount, "甲" if side == 0 else "乙", Vector3(x, -0.104, 0.095), 0.0007)
	_box(mount, Vector3(0.052, 0.27, 0.05), Vector3(0, 0.06, 0.11), RED)


## The half-round cut removes geometry so the dark tray shows through at any angle.
static func paper_mesh(notched: bool) -> ArrayMesh:
	return SchoolObjectModels.raw_mesh("paper_sample_notch" if notched else "paper_sample", SchoolObjectModels.FIXTURES) as ArrayMesh


func set_sample(selected: String) -> void:
	if selected == _selected or _samples.size() != 2: return
	_selected = selected
	_samples[0].mesh = paper_mesh(selected == "甲")
	_samples[1].mesh = paper_mesh(selected == "乙")
