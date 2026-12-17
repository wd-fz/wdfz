extends Node3D
## A cutaway to the classroom side of the real school. The front has
## open galleries and high vents; the full-height sashes face the field.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const PANE := preload("res://game/presentation/cinematics/west_panes.gdshader")
const SHADE := preload("res://game/presentation/cinematics/west_silhouette.gdshader")
const GLASS := preload("res://game/presentation/cinematics/west_reflex.gdshader")
const GRAIN := preload("res://assets/campus/architecture/pavers.png")
const START := 7.264
const STOP := 8.821
const FLOORS := 5
const BAYS := 14
const SPACING := 61.4/19.
const INK := Color("2c3d42")
const RAIL := Color("718380")
var shades: MultiMeshInstance3D


func build(world: Node3D) -> void:
	name = "ClassroomWindows"
	var front := DayBanner.facade(CampusData.layout("out"))
	var rear := front*Transform3D(Basis(Vector3.UP,PI),Vector3(0,0,-22))
	transform = get_parent_node_3d().global_transform.affine_inverse()*world.global_transform*rear
	_batch("Curtains",_plane(.067),_shader(PANE))
	var shadow := SchoolObjectModels.raw_mesh("figure_person_m0",FigureModel.SHADOW)
	if shadow!=null: shades = _batch("Shadows",shadow,_shader(SHADE))
	var trim := Parts.new()
	trim.part(Vector3(.0,1.75,.114),Vector3(.043,1.202,.041),INK)
	trim.part(Vector3(.0,2.069,.114),Vector3(1.792,.042,.037),INK)
	trim.part(Vector3(.0,1.705,.127),Vector3(.056,.118,.048),RAIL)
	for side: float in [-1.,1.]:
		trim.part(Vector3(side*.862,1.751,.107),Vector3(.051,1.21,.043),RAIL)
		trim.part(Vector3(.0,1.75+side*.591,.112),Vector3(1.79,.045,.047),RAIL)
	_batch("Frame",trim.finish(),Parts.material())
	if CampusData.tier>0: _batch("Reflections",_plane(.096),_shader(GLASS))
	hide()


func _plane(z: float) -> QuadMesh:
	var quad := QuadMesh.new()
	quad.size = Vector2(1.76,1.203)
	quad.center_offset = Vector3(0,1.75,z)
	return quad


func _shader(source: Shader) -> ShaderMaterial:
	var surface := ShaderMaterial.new()
	surface.shader = source
	if source!=SHADE: surface.set_shader_parameter("grain",GRAIN)
	return surface


func _batch(title: String, mesh: Mesh, material: Material) -> MultiMeshInstance3D:
	var cells := MultiMesh.new()
	cells.transform_format = MultiMesh.TRANSFORM_3D
	cells.use_custom_data = true
	cells.mesh = mesh
	cells.instance_count = FLOORS*BAYS
	for floor_id in FLOORS:
		for col in BAYS:
			var i := floor_id*BAYS+col
			var at := Vector3((col-4)*SPACING,floor_id*3.2,0.)
			cells.set_instance_transform(i,Transform3D(Basis.IDENTITY,at))
			cells.set_instance_custom_data(i,Color(fposmod(1.761*i,.999),fposmod(.414*i,.999),
				fposmod(.661*i,.999),fposmod(.536*i,.999)))
	var batch := MultiMeshInstance3D.new()
	batch.name = title
	batch.multimesh = cells
	batch.layers = CampusLighting.CUT_LAYER
	batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	batch.extra_cull_margin = .793
	RenderMaterials.set_override(batch,material)
	add_child(batch)
	return batch


func sample(t: float, camera: Camera3D) -> void:
	visible = t>=START and t<STOP
	if not visible: return
	var scan := smoothstep(START-.28,STOP+.28,t)
	var eye := Vector3(3.49+scan*.913,5.978+scan*.514,5.206-scan*.393)
	var point := Vector3(5.072+scan*1.192,6.226+scan*.583,.0)
	camera.look_at_from_position(to_global(eye),to_global(point),Vector3.UP)
