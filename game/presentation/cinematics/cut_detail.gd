extends RefCounted
## Batch small fittings into one draw per moving assembly. All attachments
## are owned by the cut. None of them register with campus physics.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const BRASS := Color("c49758")
const STEEL := Color("86918e")
const INK := Color("1c282d")
const IVORY := Color("e2d8b9")
const JADE := Color("447169")


static func mount(parent: Node3D, kit: Parts, label: String, unlit := false, glow := 0.) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.name = label
	part.mesh = kit.finish()
	var finish := Parts.material()
	if unlit: finish.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	elif glow>0.:
		finish.emission_enabled = true
		finish.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
		finish.emission = Color.WHITE
		finish.emission_energy_multiplier = glow
	RenderMaterials.set_override(part,finish)
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(part)
	return part


static func point(parent: Node3D, at: Vector3, hue: Color, reach: float, energy: float) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.position = at
	lamp.light_color = hue
	lamp.light_energy = energy
	lamp.omni_range = reach
	lamp.light_specular = .24
	lamp.omni_attenuation = 1.45
	parent.add_child(lamp)
	return lamp


static func stroke(kit: Parts, start: Vector3, end: Vector3, thickness: float, tone: Color) -> void:
	var axis := end-start
	var up := Vector3.UP if absf(axis.normalized().y)<.99 else Vector3.RIGHT
	kit.part((start+end)*.5,Vector3(thickness,thickness,axis.length()),tone,Basis.looking_at(axis,up).get_euler())


static func tube(kit: Parts, path: PackedVector3Array, radius: float, tint: Color) -> void:
	for i in range(1,path.size()):
		kit.spindle(path[i-1],path[i],radius,radius,tint,6)


static func label(parent: Node3D, caption: String, at: Vector3, height: float, color: Color) -> Label3D:
	var text := Label3D.new()
	text.text = caption
	text.position = at
	text.modulate = color
	text.font_size = 56
	text.pixel_size = height/56.
	text.double_sided = false
	parent.add_child(text)
	return text


## Markers use the same soft sole material as the outdoor pursuit. The
## supplied points are in the local frame of the shot, never the run.
static func contacts(parent: Node3D, count: int) -> MultiMesh:
	var batch := MultiMeshInstance3D.new()
	var base := PlaneMesh.new()
	base.size = Vector2(1,1)
	var ink := ShaderMaterial.new()
	ink.shader = preload("res://game/presentation/cinematics/north_soles.gdshader")
	base.material = ink
	var shadows := MultiMesh.new()
	shadows.transform_format = MultiMesh.TRANSFORM_3D
	shadows.use_custom_data = true
	shadows.mesh = base
	shadows.instance_count = count
	batch.multimesh = shadows
	batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(batch)
	return shadows


static func shadow(batch: MultiMesh, slot: int, at: Vector3, width: float, length: float, weight: float, angle := .0) -> void:
	var basis := Basis(Vector3.UP,angle)*Basis.from_scale(Vector3(width,1.,length))
	batch.set_instance_transform(slot,Transform3D(basis,at))
	batch.set_instance_custom_data(slot,Color(weight,0,0))
