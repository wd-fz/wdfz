extends RefCounted
## Use the campus saloon at its native scale. Every altered finish is
## per-instance, including the lens that comes on after the lane empties.
const Finish := preload("res://game/presentation/cinematics/coachwork.gdshader")
const Lens := preload("res://game/presentation/cinematics/sedan_lens.gdshader")
const Spill := preload("res://game/presentation/cinematics/headlight_spill.gdshader")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
var lens: ShaderMaterial
var spill: ShaderMaterial
var car: MeshInstance3D
var lamps: Array[StandardMaterial3D] = []
var light: OmniLight3D
var lane := false
var rear := false
var gentle := false
var _parking: MultiMeshInstance3D
var _vacant: MultiMeshInstance3D
var _occupied := false
var _rim: OmniLight3D


## The garage batches all parked cars together. Identify the nearest bay
## in the player's line of sight, in metres, even on a translated floor.
static func nearby(world: Node3D, eye: Transform3D) -> Dictionary:
	if not world is CampusWorld: return {}
	var batch := world.find_child("ParkedCars",true,false) as MultiMeshInstance3D
	if batch==null or not batch.is_visible_in_tree() or batch.multimesh==null: return {}
	var result := {}
	var closest := 4.14
	for i in batch.multimesh.instance_count:
		var xf := batch.global_transform*CampusPreview.instance_transform(batch,i)
		var delta := (xf.origin-eye.origin).slide(Vector3.UP)
		var score := delta.length()+maxf(0.,delta.dot(eye.basis.z))
		if score>closest or absf(xf.origin.y-eye.origin.y)>2.4: continue
		closest = score
		var side := xf.basis.z.normalized()*(1. if xf.basis.z.dot(delta)<0. else -1.)
		var end := xf.basis.x.normalized()*(1. if xf.basis.x.dot(delta)>0. else -1.)
		var look := (side+.84*end).normalized()
		result = {"batch":batch,"slot":i,"frame":xf,"focus":xf.origin+Vector3.UP*1.063+side*.97,
			"site":Transform3D(Basis.looking_at(look,Vector3.UP),eye.origin)}
	return result


func _isolate(bay: Dictionary) -> void:
	_parking = bay.batch
	# The original instancing buffer and its CPU-side transform metadata
	# must remain paired. Reproduce only the neighbouring bays on the set.
	var stock := _parking.multimesh
	var mesh := MultiMesh.new()
	mesh.transform_format = MultiMesh.TRANSFORM_3D
	mesh.mesh = stock.mesh
	mesh.instance_count = stock.instance_count-1
	var poses := PackedFloat32Array()
	for i in stock.instance_count:
		if i==bay.slot: continue
		var xf := CampusPreview.instance_transform(_parking,i)
		for column: Vector3 in [xf.basis.x,xf.basis.y,xf.basis.z,xf.origin]:
			poses.append(column.x)
			poses.append(column.y)
			poses.append(column.z)
	if not poses.is_empty(): CampusPreview.upload_instances(mesh,poses,PackedFloat32Array())
	_vacant = MultiMeshInstance3D.new()
	_vacant.name = "AdjacentBays"
	_vacant.set_meta("campus_transforms",poses)
	_vacant.multimesh = mesh
	car.get_parent().add_child(_vacant)


func occupy(active: bool) -> void:
	if not is_instance_valid(_parking) or _occupied==active: return
	_occupied = active
	_parking.visible = not active


static func parked(low: bool, paint: Color, road := false) -> MeshInstance3D:
	var body := SchoolObjectModels.make("sedan_low" if low else "sedan",SchoolObjectModels.VEHICLE)
	for i in body.mesh.get_surface_count():
		var source := body.get_active_material(i) as StandardMaterial3D
		if source==null: continue
		var id := String(source.get_meta("reference_id",""))
		if id in ["N01","K04"]:
			var surface := ShaderMaterial.new()
			surface.shader = Finish
			surface.set_shader_parameter("paint",paint)
			surface.set_shader_parameter("grain",source.albedo_texture)
			surface.set_shader_parameter("glass",id=="K04")
			surface.set_shader_parameter("highway",road)
			RenderMaterials.set_surface_override(body,i,surface)
		elif id in ["L02","L04","N09"]:
			var part := source.duplicate() as StandardMaterial3D
			part.emission_enabled = true
			part.emission = Color("b53223") if id=="L04" else Color("ffebbe")
			part.emission_operator = BaseMaterial3D.EMISSION_OP_ADD
			part.emission_texture = null
			part.emission_energy_multiplier = .024
			RenderMaterials.set_surface_override(body,i,part)
	return body


func _init(parent: Node3D, stage: DeathStage, empty_lane: bool, bay: Dictionary = {}) -> void:
	lane = empty_lane
	rear = stage.fx=="drive_caught"
	gentle = stage.reduced_flash
	car = parked(stage.low_detail,Color("687b82"),rear)
	car.name = "AfterCar"
	parent.add_child(car)
	if not bay.is_empty(): _isolate(bay)
	for i in car.mesh.get_surface_count():
		var part := car.get_active_material(i) as StandardMaterial3D
		if part==null: continue
		var id := String(part.get_meta("reference_id",""))
		if id=="L02": lamps.append(part)
		if id==("L04" if rear else "N09"):
			lens = ShaderMaterial.new()
			lens.shader = Lens
			lens.set_shader_parameter("rear",rear)
			RenderMaterials.set_surface_override(car,i,lens)
	if not rear: _headlights()
	if rear: _tail()
	light = stage.motive_light(Vector3(-2.11 if rear else 2.17,.58,.075),
		Color("ed5433") if rear else Color("ffe3a6"),0.,2.8,car)
	light.light_cull_mask = CampusLighting.CUT_LAYER
	light.light_specular = .0
	if not stage.low_detail:
		_rim = stage.motive_light(Vector3.ZERO,Color("9ab7bd"),4.26,3.81,car)
		_rim.light_cull_mask = CampusLighting.CUT_LAYER
		_rim.light_specular = .11


func _headlights() -> void:
	var ground := MeshInstance3D.new()
	var patch := PlaneMesh.new()
	patch.size = Vector2(8.35,4.69)
	spill = ShaderMaterial.new()
	spill.shader = Spill
	ground.name = "HeadlightWash"
	ground.mesh = patch
	ground.material_override = spill
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ground.position = Vector3(1.18,.022,0)
	car.add_child(ground)


func _tail() -> void:
	var panel := Parts.new()
	panel.part(Vector3(-1.909,.534,0),Vector3(.028,.203,.511),Color("171f23"))
	panel.part(Vector3(-1.926,.534,0),Vector3(.014,.159,.46),Color("344951"))
	panel.part(Vector3(-1.929,.631,0),Vector3(.04,.018,.501),Color("878981"))
	for side: float in [-1.,1.]:
		panel.part(Vector3(-1.938,.577,side*.191),Vector3(.009,.012,.012),Color("a7a392"))
		panel.part(Vector3(-1.941,.624,side*.146),Vector3(.026,.009,.06),Color("cab99b"))
	var recess := MeshInstance3D.new()
	recess.mesh = panel.finish()
	recess.material_override = Parts.material()
	car.add_child(recess)


func park(eye: Vector3, bay: Dictionary = {}) -> void:
	if not bay.is_empty():
		car.global_transform = bay.frame
		_vacant.global_transform = _parking.global_transform
		_vacant.layers = _parking.layers
	else: _stage_car(eye)
	if _rim!=null:
		var to_eye := (eye-car.global_position).slide(Vector3.UP).normalized()
		_rim.global_position = car.global_position+Vector3.UP*1.93-to_eye*1.37+Vector3.UP.cross(to_eye)*1.62


func _stage_car(eye: Vector3) -> void:
	var toward := car.get_parent_node_3d().to_local(eye).slide(Vector3.UP).normalized()
	# Body nose is +X. See the rear quarter on the highway, dark side
	# window at the garage door and lit front of the distant parked car.
	var stagger := .119 if lane else (PI+.436 if rear else 1.182)
	car.rotation.y = atan2(-toward.z,toward.x)+stagger
	car.position = -toward*(1.84 if lane else (1.389 if rear else .483))
	if lane: car.position += Vector3.UP.cross(toward)*.55


func sample(fraction: float) -> void:
	var flash := 0.
	if lane:
		flash = smoothstep(.073,.351,fraction)*(1.-smoothstep(.408,.854,fraction))
		if gentle: flash = .48*sin(PI*fraction)
	elif rear: flash = .51*(1.-smoothstep(.106,.866,fraction))
	if lens!=null: lens.set_shader_parameter("power",flash)
	if spill!=null: spill.set_shader_parameter("power",flash)
	for mat: StandardMaterial3D in lamps:
		mat.emission_energy_multiplier = .021 if rear else .021+1.94*flash
	light.light_energy = .061+.87*flash
