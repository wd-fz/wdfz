class_name EndingClassroom
extends Node3D
## The actual first-floor classroom, its student desk and a readable physical clock.
var seat := Vector3.ZERO
var clock: Node3D
var reader: StudentAvatar
var hand: Node3D
var book: Node3D
var env: Environment
var students: Array[StudentAvatar] = []
var _detail := ""
var _name := ""
var _sound: Callable
var _played := {}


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
	var dial := Node3D.new()
	dial.name = "ClassClock"
	parent.add_child(dial)
	dial.position = at
	var bezel := MeshInstance3D.new()
	var rim := CylinderMesh.new()
	rim.top_radius = .272
	rim.bottom_radius = .269
	rim.height = .047
	rim.radial_segments = 64
	bezel.mesh = rim
	bezel.rotation.x = PI/2
	bezel.position.z = -.013
	var bakelite := StandardMaterial3D.new()
	bakelite.albedo_color = Color("383b37")
	RenderMaterials.set_override(bezel,bakelite)
	dial.add_child(bezel)
	var body := MeshInstance3D.new()
	var circle := CylinderMesh.new()
	circle.top_radius = .25
	circle.bottom_radius = .25
	circle.height = .028
	circle.radial_segments = 64
	body.mesh = circle
	body.rotation.x = PI / 2
	var ivory := StandardMaterial3D.new()
	ivory.albedo_color = Color("#e4ddc5")
	RenderMaterials.set_override(body, ivory)
	dial.add_child(body)
	for i in 12:
		var angle := TAU * float(i) / 12.0
		var mark := ink_box(dial, Vector3(.009,.027,.003),Vector3(sin(angle)*.213,cos(angle)*.213,.017),Color("#3c3933"))
		mark.rotation.z = -angle
	for angle: float in [-PI, -2.36]:
		var arm := ink_box(dial, Vector3(.015,.13,.004), Vector3(-sin(angle)*.065,cos(angle)*.065,.023), Color("#292c29"))
		arm.rotation.z = angle
	for number: int in [3,6,9,12]:
		var angle := TAU * number/12.
		var numeral := paper_text(dial,str(number),Vector3(.171*sin(angle),.171*cos(angle),.016),.044)
		numeral.rotation = Vector3.ZERO
	ink_box(dial,Vector3(.023,.023,.008),Vector3(0,0,.032),Color("582927"))
	var second := Node3D.new()
	dial.add_child(second)
	ink_box(second, Vector3(.005,.19,.004), Vector3(0,.073,.03), Color("#9a463c"))
	return second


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
	env.ambient_light_color = Color("#f4e6ce")
	env.ambient_light_energy = .88
	var sun := DirectionalLight3D.new()
	sun.light_color = Color("#ffdbad")
	sun.light_energy = 1.05
	sun.rotation_degrees = Vector3(-34,-62,0)
	sun.directional_shadow_max_distance = 16.0
	# The room is on an isolated layer. Its afternoon light cannot affect the live campus.
	sun.light_cull_mask = CampusLighting.CUT_LAYER
	add_child(sun)
	clock = wall_clock(self, Vector3(seat.x-3.746,2.592,seat.z-2.14))
	clock.get_parent_node_3d().rotation.y = PI / 2
	for placement in [[47,8],[50,11],[48,13],[49,10],[52,14],[51,7]]:
		var pupil := StudentAvatar.new()
		add_child(pupil)
		pupil.dress(StudentCast.IDS[(students.size()+1) % StudentCast.IDS.size()])
		pupil.position = seat_at(room,placement[0],placement[1])
		pupil.rotation.y = PI / 2
		pupil.advance("sit",0)
		students.append(pupil)
	if id in ["portal", "international"]:
		reader = StudentAvatar.new()
		add_child(reader)
		reader.dress(StudentCast.IDS[(StudentCast.IDS.find(character)+1) % StudentCast.IDS.size()])
		reader.position = BeastScene.cell(room,46,14)
		reader.look_at(seat,Vector3.UP)
		reader.advance("idle",0)
	book = Node3D.new()
	book.name = "OpenChineseTextbook"
	add_child(book)
	book.position = seat + Vector3(-.366,CampusGeometry.CLASSROOM_DESK_TOP+.006,-.025)
	book.rotation.y = PI/2
	ink_box(book,Vector3(.274,.002,.207),Vector3(0,-.005,0),Color("#47605d"))
	ink_box(book,Vector3(.003,.008,.201),Vector3(0,.0005,0),Color("#a79879"))
	ink_box(book,Vector3(.012,.001,.041),Vector3(-.012,-.001,.108),Color("#892e25"))
	for side: float in [-1,1]:
		ink_box(book,Vector3(.132,.009,.20),Vector3(side*.067,0,0),Color("#e5ddc5"))
		paper_text(book,"语 文" if side < 0 else _name,Vector3(side*.068,.006,-.049),.021)
		for line in 7:
			var width := [.076,.101,.096,.063,.089,.101,.077][line] as float
			ink_box(book,Vector3(width,.001,.0013),Vector3(side*.067-.05+width*.5,.0053,-.013+.012*line),Color("#8c8777"))
		paper_text(book,"36" if side < 0 else "37",Vector3(side*.105,.0055,.082),.008)
	if id == "face":
		ink_box(book, Vector3(.081,.001,.002),Vector3(.069,.0065,-.034),Color("#605c53"))
	if id in ["car_tail","cyber"]:
		hand = HandsView.make_world_hand(character, "R", "relax")
		add_child(hand)
		hand.position = seat + Vector3(-.25,CampusGeometry.CLASSROOM_DESK_TOP+.026,.125)
		# The seated student faces -X. The back of the resting hand faces up.
		hand.basis = Basis(Vector3.FORWARD, Vector3.LEFT, Vector3.UP)
	for mesh: GeometryInstance3D in find_children("*","GeometryInstance3D",true,false):
		mesh.layers = CampusLighting.CUT_LAYER
