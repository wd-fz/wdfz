class_name OtherworldMazeView
extends Node3D

var layout: OtherworldLayout
var boss := false
var collision_only := false
var _faces: Array[OtherworldFigure] = []


func _ready() -> void:
	if layout == null: layout = OtherworldLayout.new(0, boss)
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	add_child(body)
	MazePhysics.build(body, layout.geometry)
	if collision_only: return
	var surface := StandardMaterial3D.new()
	surface.albedo_color = Color("#55514f" if boss else "#838087")
	surface.roughness = .98
	var unit := BoxMesh.new()
	unit.size = Vector3.ONE
	unit.material = surface
	var boxes := layout.geometry.solid_boxes()
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = unit
	batch.instance_count = boxes.size()
	for i in boxes.size():
		var box := boxes[i]
		batch.set_instance_transform(i, Transform3D(Basis.from_scale(box.size), box.get_center()))
	var rooms := MultiMeshInstance3D.new()
	rooms.multimesh = batch
	add_child(rooms)
	var lights := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#101319")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#bbb8be")
	env.ambient_light_energy = .38
	env.fog_enabled = true
	env.fog_light_color = Color("#202029")
	env.fog_density = .07
	lights.environment = env
	add_child(lights)
	_mark(layout.exit_cell, "出口", Color("#9db9a5"))
	for cell: Vector2i in layout.hazards:
		_mark(cell, "出口 →" if layout.hazards[cell] == "echo" else "近路", Color("#92918c"))
	for cell: Vector2i in layout.links:
		if layout.links[cell].size() >= 3:
			var label := Label3D.new()
			label.text = "%02d" % (cell.x * layout.size.y + cell.y)
			label.font_size = 38
			label.pixel_size = .009
			label.modulate = Color("#bbb9b1")
			label.position = OtherworldLayout.centre(cell) + Vector3(0, 2.05, 0)
			label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			add_child(label)


func _mark(cell: Vector2i, text: String, tint: Color) -> void:
	var sign := Label3D.new()
	sign.text = text
	sign.font_size = 42
	sign.pixel_size = .012
	sign.modulate = tint
	sign.outline_size = 9
	sign.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sign.position = OtherworldLayout.centre(cell) + Vector3(0, 2.15, 0)
	add_child(sign)


func present(branch: OtherworldBranch, dt: float) -> void:
	if not boss or branch.stage != "maze": return
	var positions: Array[Vector3] = [branch.pursuer]
	for ghost: Dictionary in branch.replicas:
		positions.append(OtherworldBranch._read(ghost["position"]))
	while _faces.size() < positions.size():
		var figure := OtherworldFigure.make("patroller" if _faces.is_empty() else "person", null, _faces.size())
		if not _faces.is_empty():
			# The pale visitor and its lettering identify a nonlethal replica.
			var label := Label3D.new()
			label.text = "残影"
			label.font_size = 31
			label.pixel_size = .008
			label.modulate = Color("#9bbbc5")
			label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			label.position.y = 1.99
			figure.add_child(label)
		_faces.append(figure)
		add_child(figure)
	for i in _faces.size():
		var figure := _faces[i]
		figure.visible = i < positions.size()
		if not figure.visible: continue
		var before := figure.position
		var next := positions[i]
		figure.position = next if before.distance_to(next) >= 5.0 else before.lerp(next, 1.0 - exp(-16.0 * dt))
		var motion := figure.position - before
		if motion.length_squared() > .0001:
			figure.rotation.y = atan2(-motion.x, -motion.z)
			FigureGait.step(figure, minf(.16, motion.length()), dt)
