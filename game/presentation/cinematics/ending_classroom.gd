class_name EndingClassroom
extends Node3D
## The actual first-floor classroom, its student desk and a readable physical clock.
const Models := preload("res://game/presentation/cinematics/wake_models.gd")
const Group := preload("res://game/presentation/cinematics/wake_group.gd")
const Dial := preload("res://game/presentation/cinematics/wake_dial.gd")
const Primer := preload("res://game/presentation/cinematics/wake_book.gd")
const Desk := preload("res://game/presentation/cinematics/wake_desk.gd")
var seat := Vector3.ZERO
var clock: Node3D
var reader: StudentAvatar
var group := Group.new()
var desk: Desk
var book: Primer
var env: Environment
var students: Array[StudentAvatar] = []
var _detail := ""
var _name := ""
var _sound: Callable


static func stage_model(id: String, tier := -1) -> Node3D:
	var model := CampusData.instantiate_model(id,tier)
	if model != null: CampusWorld.expand_instances(model)
	return model


static func seat_at(room: Dictionary, column: int, row: int) -> Vector3:
	var shift := .11 if ClassmatesModule.DESK_ROWS.find(row) % 2 == 0 else -.11
	return BeastScene.cell(room,column,row) + Vector3(.30,0,shift)


static func ink_box(parent: Node3D, dimensions: Vector3, at: Vector3, color: Color) -> MeshInstance3D:
	var shape := BoxMesh.new()
	shape.size = dimensions
	var mesh := MeshInstance3D.new()
	mesh.mesh = shape
	mesh.position = at
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = .92
	RenderMaterials.set_override(mesh, material)
	parent.add_child(mesh)
	return mesh


static func wall_clock(parent: Node3D, at: Vector3) -> Node3D:
	return Dial.make(parent,at)


static func paper_text(parent: Node3D, words: String, at: Vector3, height: float) -> Label3D:
	var label := Label3D.new()
	label.text = words
	label.font = preload("res://content/ui/theme.tres").default_font
	label.font_size = 48
	label.pixel_size = height / 48
	label.outline_size = 0
	label.modulate = Color("#474537")
	label.rotation.x = -PI / 2
	label.position = at
	parent.add_child(label)
	return label


func begin(id: String, character: String, sound: Callable) -> void:
	# The live campus can already have lights in this world. Keep the
	# room out of the renderer until every surface has its final layer.
	var reveal := visible
	hide()
	_detail = id
	_name = OpeningStory.student_name(character)
	_sound = sound
	var room := CampusData.layout("teach1")
	var at: Dictionary = room.start.seated
	seat = Vector3(at.scene_x,0,at.scene_z)
	var model := stage_model("teach1")
	if model != null: add_child(model)
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#c9d1d2")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#eee7da")
	env.ambient_light_energy = .678
	var sun := DirectionalLight3D.new()
	sun.light_color = Color("#ffdfbb")
	sun.light_energy = .869
	sun.rotation_degrees = Vector3(-29,145,0)
	# The room is on an isolated layer. Its afternoon light cannot affect the live campus.
	# The photo lens sees only CUT_LAYER. Include the lights themselves
	# as well as the geometry they illuminate.
	sun.layers = CampusLighting.CUT_LAYER
	sun.light_cull_mask = CampusLighting.CUT_LAYER
	add_child(sun)
	if CampusData.tier>=1:
		_window(seat+Vector3(-.41,1.774,-1.284),2.67,.91)
		_window(seat+Vector3(-1.451,2.032,.544),4.1,1.27)
	clock = wall_clock(self, Vector3(seat.x-3.746,2.592,seat.z-2.14))
	clock.get_parent_node_3d().rotation.y = PI / 2
	var seats := [[47,10],[47,11],[47,13],[47,8],[48,13],[48,10],[49,11],[50,10]]
	if id=="false_normal": seats = [[47,8],[50,11],[48,13],[49,10],[52,14],[51,7]]
	# Keep both packed sources resident while dressing this row. A skinned
	# instance alone holds its meshes and clips, not the source scene.
	var cast := [CampusData.actor_scene("cast/class_boy"),CampusData.actor_scene("cast/class_girl")]
	for placement in seats:
		var pupil := StudentAvatar.new()
		add_child(pupil)
		pupil.dress_classmate(students.size())
		pupil.position = seat_at(room,placement[0],placement[1])
		pupil.rotation.y = PI/2
		pupil.advance("sit",0)
		students.append(pupil)
		group.add(pupil)
	cast.clear()
	if id in ["portal","international"]:
		var roll_call := id=="international"
		var speaker := Group.Speaker.new()
		speaker.addressed = character
		reader = speaker
		if roll_call:
			reader.dress_teacher()
			reader.position = seat + Vector3(-2.972,0,-.39)
		else:
			reader.dress(Models.neighbour(character))
			reader.position = BeastScene.cell(room,46,14)
		add_child(reader)
		# Both points belong to the isolated classroom, which may be
		# several storeys below a moving or translated play world.
		reader.basis = Basis.looking_at(seat-reader.position,Vector3.UP)
		reader.advance("read" if roll_call else "idle",0.)
		group.lead(speaker,roll_call)
	book = Primer.new(_name,id=="face")
	add_child(book)
	desk = Desk.new(id,character,book)
	add_child(desk)
	desk.rotation.y = PI / 2
	desk.position = seat
	book.position = desk.transform*Desk.OPEN
	book.rotation.y = desk.rotation.y
	isolate(self)
	visible = reveal


static func isolate(branch: Node3D) -> void:
	for mesh: GeometryInstance3D in branch.find_children("*","GeometryInstance3D",true,false):
		mesh.layers = CampusLighting.CUT_LAYER


func _window(at: Vector3, reach: float, energy: float) -> void:
	var fill := OmniLight3D.new()
	fill.omni_range = reach
	fill.position = at
	fill.light_color = Color("ffe6c1")
	fill.light_energy = energy
	fill.layers = CampusLighting.CUT_LAYER
	fill.light_cull_mask = CampusLighting.CUT_LAYER
	add_child(fill)
