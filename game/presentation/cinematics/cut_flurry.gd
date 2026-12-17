extends RefCounted
## Weather inside a cut. Flake positions, wind and the advancing ice front
## use the shot clock, so pausing and seeking never consume simulation time.
const DRIFT := preload("res://game/presentation/cinematics/snow_drift.gdshader")
const RIME := preload("res://game/presentation/cinematics/rime.gdshader")
var flurry: MultiMeshInstance3D
var drift: ShaderMaterial
var pane: MeshInstance3D
var film := ShaderMaterial.new()


func _init(parent: Node3D, stage: DeathStage, airborne := true) -> void:
	if airborne:
		drift = ShaderMaterial.new()
		drift.shader = DRIFT
		flurry = stage.inst(QuadMesh.new(),drift,208 if stage.low_detail else 516)
		flurry.name = "Snowfall"
		flurry.reparent(parent,false)
		for i in flurry.multimesh.instance_count:
			flurry.multimesh.set_instance_transform(i,Transform3D.IDENTITY)
		flurry.custom_aabb = AABB(Vector3(-4.3,-2.1,.13),Vector3(8.6,4.2,2.16))
	var sheet := QuadMesh.new()
	sheet.size = Vector2(2.,2.)
	film.shader = RIME
	film.render_priority = 80
	film.set_shader_parameter("plain",stage.low_detail)
	pane = stage.mesh(sheet,film,0,0,.25,parent)
	pane.custom_aabb = AABB(Vector3(-4.,-3.,.02),Vector3(8.,6.,2.4))
	pane.name = "Rime"


func sample(seconds: float, strength: float, wind: float, growth: float, breath: float, melt := 0.) -> void:
	if drift!=null:
		flurry.visible = strength>.001
		drift.set_shader_parameter("seconds",seconds)
		drift.set_shader_parameter("strength",strength)
		drift.set_shader_parameter("breeze",wind)
	film.set_shader_parameter("growth",growth)
	film.set_shader_parameter("breath",breath)
	film.set_shader_parameter("melt",melt)
