extends RefCounted
## Continuous fall past the concrete ribbons and paired panes of the school.
## One mesh for the facade and one for the glazing. The two silhouette
## batches share the same centres, with independently turning heads.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const RISE := .91
const BAY := .74
const FRAME := Color("38484c")
const SILL := Color("b0aaa0")
const INK := Color("11191d")
var facade := Node3D.new()
var rail := Node3D.new()
var heads: MultiMesh
var positions: PackedVector3Array
var hands: Array[Node3D] = []


static func models() -> Dictionary:
	var wall := Parts.new()
	var glass := Parts.new()
	var places := PackedVector3Array()
	wall.part(Vector3(0,-3.25,.044),Vector3(5.22,7.8,.085),Color("78665f"))
	for level in 8:
		var y := -level*RISE
		wall.part(Vector3(0,y+.398,-.017),Vector3(5.24,.121,.096),Color("868580"))
		wall.part(Vector3(0,y+.438,-.052),Vector3(5.26,.024,.117),SILL)
		wall.part(Vector3(0,y+.318,-.012),Vector3(5.23,.038,.048),Color("4b4846"))
		for column in range(-3,4):
			var x := column*BAY
			var lit := (column+level*5)%3 == 0 or (level>2 and (column+level)%2==0) or level>5
			var tint := Color("c8b78c") if lit else Color("203239")
			var cool := Color("647274") if lit else Color("213440")
			wall.part(Vector3(x,y-.248,-.055),Vector3(.58,.041,.13),SILL)
			glass.part(Vector3(x,y+.003,-.012),Vector3(.525,.464,.015),tint)
			glass.part(Vector3(x,y+.19,-.023),Vector3(.52,.079,.009),cool)
			if lit:
				glass.part(Vector3(x-.06,y+.183,-.031),Vector3(.234,.012,.005),Color("d9d5bc"))
				places.append(Vector3(x+(.082 if (level+column)%2==0 else -.082),y,-.057))
			for j in [-1,0,1]:
				wall.part(Vector3(x+j*.263,y,-.044),Vector3(.018,.487,.035),FRAME)
			for height in [-.231,.138,.238]:
				wall.part(Vector3(x,y+height,-.044),Vector3(.539,.017,.032),FRAME)
			if (column+level)%4==1:
				# A half-drawn curtain behind the right pane.
				for fold in 4:
					glass.part(Vector3(x+.169+.022*fold,y-.04,-.029),Vector3(.023,.36,.01),
						Color("283839") if fold%2==0 else Color("354546"))
	for x in [-1.104,1.104]:
		wall.part(Vector3(x,-3.15,-.096),Vector3(.042,7.35,.04),Color("768283"))
		for level in 8:
			wall.part(Vector3(x,-level*RISE+.14,-.061),Vector3(.058,.026,.125),FRAME)
	var body := Parts.new()
	body.part(Vector3(0,-.139,0),Vector3(.113,.177,.043),INK)
	body.part(Vector3(0,-.061,0),Vector3(.155,.072,.055),INK,Vector3.ZERO,true)
	body.part(Vector3(0,-.012,0),Vector3(.041,.068,.034),INK)
	body.part(Vector3(0,-.063,-.027),Vector3(.015,.062,.004),Color("4c4f49"))
	var head := Parts.new()
	head.part(Vector3.ZERO,Vector3(.084,.109,.071),INK,Vector3.ZERO,true)
	head.part(Vector3(0,-.012,-.023),Vector3(.066,.076,.045),Color("736653"),Vector3.ZERO,true)
	for side in [-1,1]:
		head.part(Vector3(side*.014,-.005,-.044),Vector3(.015,.007,.004),Color("07090c"))
	return {"wall":wall.finish(),"glass":glass.finish(),"body":body.finish(),"head":head.finish(),"places":places}


func _init(c: DeathStage, root: Node3D, library: Dictionary) -> void:
	root.add_child(facade)
	root.add_child(rail)
	var masonry := Parts.material()
	var window := Parts.material()
	window.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	c.mesh(library.wall,masonry,0,0,0,facade)
	c.mesh(library.glass,window,0,0,0,facade)
	positions = library.places
	var bodies := _batch(library.body,window)
	heads = _batch(library.head,window)
	for i in positions.size():
		bodies.set_instance_transform(i,Transform3D(Basis.IDENTITY,positions[i]))
	var bars := Parts.new()
	bars.part(Vector3.ZERO,Vector3(2.55,.039,.041),Color("8d9692"))
	bars.part(Vector3(0,.012,-.021),Vector3(2.55,.006,.004),Color("d7ddcd"))
	for i in range(-5,6):
		bars.part(Vector3(i*.22,-.55,0),Vector3(.022,1.08,.024),FRAME)
	c.mesh(bars.finish(),window,0,0,0,rail)
	for side in [-1,1]:
		var hand := HandsView.make_world_hand(c.character,"R" if side < 0 else "L","cylinder")
		rail.add_child(hand)
		hands.append(hand)


func _batch(mesh: Mesh, material: Material) -> MultiMesh:
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.instance_count = positions.size()
	var group := MultiMeshInstance3D.new()
	group.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	group.multimesh = batch
	group.material_override = material
	facade.add_child(group)
	return batch


func sample(t: float) -> void:
	var drop := clampf((t-.072)/.733,0.,1.)
	var distance := 6.08*drop*drop
	facade.position = Vector3(.09*sin(t*5.4),-.38+distance,1.59-.42*drop)
	facade.rotation.y = .095-.146*drop
	for i in positions.size():
		var at := positions[i]
		var turn := smoothstep(-.97,-.11,at.y+facade.position.y+t*.22)
		var angle := (1.53 if i%2==0 else -1.53)*(1.-turn)+.05*at.x
		heads.set_instance_transform(i,Transform3D(Basis(Vector3.UP,angle),at+Vector3.UP*.036))
	rail.position = Vector3(0,-.13+2.6*distance,.54)
	rail.rotation.x = .08*sin(PI*smoothstep(.08,.21,t))
	rail.visible = t<.34
	for i in hands.size():
		var release := smoothstep(.04+i*.025,.202+i*.021,t)
		var side := i*2-1
		var hand := hands[i]
		hand.fingers("cylinder","spread",release)
		hand.position = Vector3(side*(.177+.16*release),.027-release*.63-distance*2.6,-.09-.1*release)
		hand.basis = Basis.from_euler(Vector3(1.39-.58*release,side*.11,-side*.20*release))*Basis(Vector3.UP,PI)
		hand.visible = release<1.
