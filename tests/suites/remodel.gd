extends "res://tests/support/test_suite.gd"
## The rebuilt figures (tools/remodel): same heights and stance as the old build's models, one continuous surface.

## Bounding boxes of the old exported figures (height, width, depth in metres), measured before the rebuild.
const OLD := {"tall": [2.560, 0.544, 0.319], "roam": [2.600, 0.518, 0.306], "person": [1.859, 0.526, 0.318],
	"teacher": [2.500, 0.532, 0.319], "neck": [2.970, 0.537, 0.313], "sit": [1.403, 0.457, 0.732]}


func _box(node: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for mi: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		var b := mi.transform * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box


func test_figures() -> void:
	for kind: String in FigureModel.KINDS:
		var packed := load("res://assets/campus/figures/%s.glb" % kind) as PackedScene
		var node := packed.instantiate() as Node3D
		var meshes := node.find_children("*", "MeshInstance3D", true, false)
		var box := _box(node)
		var old: Array = OLD[kind]
		check(meshes.size() == 1 and absf(box.end.y - float(old[0])) <= 0.02 and absf(box.position.y) <= 0.02,
			"%s stands on the ground and keeps the old height within 2 cm (%.3f, was %.3f)" % [kind, box.end.y, old[0]])
		check(absf(box.size.x - float(old[1])) <= 0.05 and absf(box.size.z - float(old[2])) <= 0.06 and absf(box.get_center().x) < 0.01,
			"%s keeps the old width and depth within a few centimetres and stays symmetric (%.3f × %.3f)" % [kind, box.size.x, box.size.z])
		var mesh := (meshes[0] as MeshInstance3D).mesh
		var fmt: int = mesh.surface_get_format(0)
		check(mesh.get_surface_count() == 1 and fmt & Mesh.ARRAY_FORMAT_NORMAL != 0 and fmt & Mesh.ARRAY_FORMAT_COLOR != 0, "%s is one surface with normals and the baked shade" % kind)
		node.free()
	# Seated: the hands still rest above the desk top (0.74 m) in front of the body.
	var sit := FigureModel.make("sit", Color.WHITE)
	var sbox := _box(sit.get_child(0) as Node3D)
	check(sbox.size.z > 0.7 and sbox.end.y < 1.42, "the seated figure reaches forward over the desk and stays under 1.42 m")
	sit.free()
	# FigureModel still tints the whole person and turns it to face Godot's forward.
	var made := FigureModel.make("person", Color("#465353"), true)
	var mi := made.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var mat := mi.material_override as StandardMaterial3D
	check(mat.albedo_color == Color("#465353") and mat.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED and not mat.vertex_color_use_as_albedo and is_equal_approx((made.get_child(0) as Node3D).rotation.y, PI),
		"the dark silhouettes are still a single unlit tint")
	made.free()
	# The patroller: the teacher's build at 1.12 with the old coat and cap.
	var patrol := (load("res://assets/campus/patrol/patrol_figure.glb") as PackedScene).instantiate() as Node3D
	var parts := patrol.find_children("*", "MeshInstance3D", true, false)
	var body := (parts[0] as MeshInstance3D).get_aabb()
	check(parts.size() == 2 and absf(body.end.y - 2.5 * 1.12) <= 0.03, "the patroller is the teacher's build at 1.12 (%.3f m) and keeps its coat and cap" % body.end.y)
	var body_mat := (parts[0] as MeshInstance3D).mesh.surface_get_material(0) as BaseMaterial3D
	check(body_mat.albedo_color.r < 0.05 and body_mat.albedo_color.g < 0.05, "its body stays near black")
	patrol.free()


## Keep the older dressed fixtures valid and check the rig now used in death scenes.
func test_dressed() -> void:
	var garments := {"person": ["skin", "jacket", "trim", "zip", "trousers", "shoes"], "sit": ["skin", "jacket", "trim", "zip", "trousers", "shoes"],
		"teacher": ["skin", "jacket", "trim", "trousers", "shoes", "shirt"], "roam": ["skin", "jacket", "trousers", "shoes"]}
	for kind: String in FigureModel.DRESSED:
		var packed := FigureModel.dressed(kind)
		check(packed != null, "%s has a dressed variant" % kind)
		if packed == null: continue
		var node := packed.instantiate() as Node3D
		var names: Array[String] = []
		for mi: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false): names.append(String(mi.name).get_slice("_", 2))
		var box := _box(node)
		var plain_node := (load("res://assets/campus/figures/%s.glb" % kind) as PackedScene).instantiate() as Node3D
		var plain := _box(plain_node)
		plain_node.free()
		check(names.size() == garments[kind].size() and names.all(func(n: String) -> bool: return garments[kind].has(n)),
			"%s is split into its garments %s (got %s)" % [kind, garments[kind], names])
		# Clothes cover the body: no taller (the head is uncovered), a few centimetres wider at most, same footing.
		check(absf(box.end.y - plain.end.y) <= 0.02 and absf(box.position.y - plain.position.y) <= 0.02,
			"%s keeps the plain figure's height and footing (%.3f, plain %.3f)" % [kind, box.end.y, plain.end.y])
		check(box.size.x - plain.size.x <= 0.08 and box.size.x >= plain.size.x - 0.005 and box.size.z - plain.size.z <= 0.09 and absf(box.get_center().x) < 0.01,
			"%s is covered, not reshaped: %.3f × %.3f against %.3f × %.3f" % [kind, box.size.x, box.size.z, plain.size.x, plain.size.z])
		node.free()
	# The cinematic body uses the same clothing and rig as the pupils in the classroom.
	var shots := DeathShots.new(null)
	shots.root = Node3D.new()
	var actor := shots._fig(Vector3.ZERO, "person", 1.0, Color("11141a"), {"tone": DeathShots.SKIN})
	var body := actor.get_node("Body") as OtherworldFigure
	var clothes := body.find_child("Uniform", true, false) as MeshInstance3D
	var labels: Array[String] = []
	if clothes != null:
		for i in clothes.mesh.get_surface_count():
			labels.append(clothes.get_active_material(i).resource_name)
	var base := OtherworldFigure.DIRECTORY % "person"
	var expected := ["Worn wool and hardware", "Weathered fabric", "Scuffed soles and uppers", "Fractured ash skin"]
	if CampusData.actor_key(base) != base:
		expected = ["Frayed warp", "X05 Weathered fabric", "X05 Scuffed soles and uppers", "X05 Fractured ash skin"]
	check(labels == expected,
		"the staged pupil has separate jacket, trousers, footwear and skin materials (%s)" % [labels])
	var head := actor.get_meta("head") as Node3D
	var joint := head.get_parent() as BoneAttachment3D
	check(body.animation != null and joint != null and joint.bone_name == "Head" and body.face.get_parent() == head and body.face.mesh != null,
		"the rig drives one modeled face through the cinematic head pivot")
	shots.root.free()
	DeathShots.clear_cache()
	_check_prop_fallbacks()


func _check_prop_fallbacks() -> void:
	var old_detail := CampusData.selected_model_detail
	var old_tier := CampusData.tier
	CampusData.selected_model_detail = 1
	var stock := SchoolObjectModels.raw_mesh("torch")
	CampusData.selected_model_detail = 2
	CampusData.tier = 2
	var fine := SchoolObjectModels.raw_mesh("torch")
	var battery := SchoolObjectModels.raw_mesh("battery")
	var key := CampusData.actor_key(SchoolObjectModels.OBJECTS)
	check(stock != null and fine != null and fine != stock and battery != null, "two populated prop catalogues")
	if fine != null and fine != stock:
		# Simulate a partially delivered GLB without changing imported files.
		var full := SchoolObjectModels._catalogue(key)
		var partial := full.duplicate()
		partial.erase("torch")
		var sample := fine.duplicate() as ArrayMesh
		var material := StandardMaterial3D.new()
		material.resource_name = "Finish_missing"
		sample.surface_set_material(0, material)
		partial["sample"] = sample
		SchoolObjectModels._catalogue_lock.lock()
		SchoolObjectModels._catalogues[key] = partial
		SchoolObjectModels._catalogue_lock.unlock()
		var fallback := SchoolObjectModels.raw_mesh("torch")
		var other := SchoolObjectModels.raw_mesh("battery")
		var finished := SchoolObjectModels.finished_mesh("sample", SchoolObjectModels.OBJECTS, 2)
		SchoolObjectModels._catalogue_lock.lock()
		SchoolObjectModels._catalogues[key] = full
		SchoolObjectModels._catalogue_lock.unlock()
		check(fallback == stock and other == battery, "only the absent part falls back to the original")
		check(finished != null and finished.surface_get_material(0) == material, "unavailable finish keeps the GLB material")
	var base := ReferenceFinishes.material("A06", 0)
	var high := ReferenceFinishes.material("A06", 2)
	check(high.albedo_texture != null and high.albedo_texture != base.albedo_texture and high.normal_enabled and high.ao_enabled,
		"available colour, normal and packed maps still apply at high detail")
	var missing := base.duplicate() as StandardMaterial3D
	ReferenceFinishes._apply_detail_maps(missing, "missing")
	check(missing.albedo_texture == base.albedo_texture and missing.roughness == base.roughness and not missing.normal_enabled and not missing.ao_enabled,
		"missing maps leave the original colour and roughness intact")

	var drops := GroundItems.new()
	root.add_child(drops)
	var list := [{"id": "torch", "x": .3, "y": 0.0, "z": 1.0}]
	drops.sync(list)
	drops.set_focus(0)
	var item := drops.get_child(0).get_node("Art") as MeshInstance3D
	var high_mesh := item.mesh
	var before := item.global_transform
	CampusData.selected_model_detail = 1
	CampusData.tier = 1
	drops.sync(list)
	check(item.mesh != null and item.mesh != high_mesh and item.global_transform == before and drops.focus() == 0,
		"lowering detail updates an existing drop in place without resetting the pickup target")
	CampusData.selected_model_detail = 2
	CampusData.tier = 2
	drops.sync(list)
	check(item.mesh == high_mesh, "restoring detail reuses the live high-detail mesh")
	drops.free()
	CampusData.selected_model_detail = old_detail
	CampusData.tier = old_tier
