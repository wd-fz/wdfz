extends RefCounted
## The camera stays in the world. A scaled, hollow extension of the genuine
## cup passes over the lens and reveals a miniature classroom beyond its foot.
const GLAZE := preload("res://game/presentation/cinematics/cup_glaze.gdshader")
const Furniture := preload("res://game/presentation/cinematics/cut_furniture.gd")
const HEIGHT := .170
const RADIUS := .045
var view := Node3D.new()
var cup := Node3D.new()
var lid: Node3D
var body: Node3D
var lining: MeshInstance3D
var base: MeshInstance3D
var well := Node3D.new()
var focus := Node3D.new()


func _init(c: DeathStage, root: Node3D, desk: Mesh) -> void:
	root.add_child(view)
	view.add_child(focus)
	view.add_child(cup)
	body = FallingProps.model("cup",CampusData.tier)
	c.put(body,0,-HEIGHT*.5,0,cup)
	lid = FallingProps.model("lid",CampusData.tier)
	cup.add_child(lid)
	var clay := ShaderMaterial.new()
	clay.shader = GLAZE
	for part: MeshInstance3D in body.find_children("*","MeshInstance3D",true,false):
		for surface in part.mesh.get_surface_count():
			var paint := part.mesh.surface_get_material(surface) as BaseMaterial3D
			if paint != null and paint.albedo_texture != null:
				clay.set_shader_parameter("transfer",paint.albedo_texture)
				clay.set_shader_parameter("show_transfer",1.)
	var shell := CylinderMesh.new()
	shell.top_radius = RADIUS-.004
	shell.bottom_radius = RADIUS-.014
	shell.height = HEIGHT-.021
	shell.cap_top = false
	shell.cap_bottom = false
	shell.radial_segments = 40 if c.low_detail else 72
	lining = c.mesh(shell,clay,0,.0105,0,cup)
	var rim := c.torus(.044,.0019,c._mat(Color("c9c4ae")),0,.085,0,cup,6,shell.radial_segments)
	rim.rotation.x = PI/2
	base = c.disc(.0314,Color("2d3a40"),1.,0,0,0,48)
	base.reparent(cup,false)
	base.position.y = -.063
	base.rotation.x = PI/2
	view.add_child(well)
	var rows := MultiMeshInstance3D.new()
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = desk
	batch.use_colors = true
	batch.instance_count = 15
	for i in batch.instance_count:
		var at := Vector3((i%3-1)*.196,0,.54+(i/3)*.273)
		batch.set_instance_transform(i,Transform3D(Basis.IDENTITY.scaled(Vector3.ONE*.165),at))
		var gain := .76-.129*(i/3)
		batch.set_instance_color(i,Color(gain,gain,gain*.94))
	rows.multimesh = batch
	var distant := Furniture.material()
	distant.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rows.material_override = distant
	rows.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	well.add_child(rows)
	var back := BoxMesh.new()
	back.size = Vector3(3.5,2.8,.02)
	c.mesh(back,c._mat(Color("0f191d")),0,0,1.96,well)
	var floor_mesh := BoxMesh.new()
	floor_mesh.size = Vector3(2.,.01,1.77)
	c.mesh(floor_mesh,c._mat(Color("293a3c")),0,-.269,1.17,well)


func sample(t: float, camera: Camera3D) -> void:
	var unit := view.get_parent_node_3d().global_basis.get_scale().x
	camera.near = minf(camera.near,maxf(.001,unit*.034))
	view.global_transform = camera.global_transform.orthonormalized()*Transform3D(
		Basis(Vector3.UP,PI).scaled(Vector3.ONE*unit),Vector3.ZERO)
	var descend := smoothstep(.026,.365,t)
	var turn := smoothstep(.27,.480,t)
	var plunge := smoothstep(.396,.607,t)
	var through := smoothstep(.566,.842,t)
	var open := smoothstep(.57,.709,t)
	var size := lerpf(1.86,2.55,descend)
	var centre := lerpf(1.84,.54,descend) - .518*plunge - .093*through
	cup.position = Vector3(-.16,.84,0)*(1.-descend)+Vector3(0,0,centre)
	cup.scale = Vector3.ONE*size
	cup.rotation = Vector3(-.11*(1.-turn)-PI*.5*turn,0,.25*sin(PI*descend))
	var toss := smoothstep(.245,.449,t)
	lid.visible = t<.46
	lid.position = Vector3(-.244*toss,.081+.27*toss,.064*toss)
	lid.rotation = Vector3(toss,0,toss*3.1)
	# Hide the original sealed base only once the lip is beyond the frame.
	body.visible = centre-.085*size > .032
	well.visible = not body.visible
	base.visible = open < 1.
	(base.material_override as StandardMaterial3D).albedo_color.a = 1.-open
	well.rotation.x = -.269-.097*through
	well.position = Vector3(.013*through,-.125,-.134*through)
	focus.position = cup.position
	focus.position.z = maxf(centre,.31)
