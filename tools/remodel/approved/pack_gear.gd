extends SceneTree
## Bake Blender's small shared meshes into native Godot resources, without per-frame mesh generation.
func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		quit(2)
		return
	DirAccess.make_dir_recursive_absolute(args[1])
	for part: String in ["torch", "umbrella", "phone"]:
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join(part + ".json")))
		var vertices := PackedVector3Array()
		var normals := PackedVector3Array()
		var palette := PackedColorArray()
		for v: Array in data.vertices: vertices.append(Vector3(v[0], v[1], v[2]))
		for n: Array in data.normals: normals.append(Vector3(n[0], n[1], n[2]))
		for c: String in data.colors: palette.append(Color(c))
		var surface := []
		surface.resize(Mesh.ARRAY_MAX)
		surface[Mesh.ARRAY_VERTEX] = vertices
		surface[Mesh.ARRAY_NORMAL] = normals
		surface[Mesh.ARRAY_COLOR] = palette
		surface[Mesh.ARRAY_INDEX] = PackedInt32Array(data.indices)
		var material := StandardMaterial3D.new()
		material.resource_scene_unique_id = "Housing"
		material.vertex_color_use_as_albedo = true
		material.vertex_color_is_srgb = true
		material.roughness = .67 if part == "umbrella" else .32 if part == "torch" else .25
		material.metallic = .53 if part == "torch" else .05
		material.metallic_specular = .27 if part == "umbrella" else .44
		if part == "umbrella": material.cull_mode = BaseMaterial3D.CULL_DISABLED
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface)
		mesh.surface_set_material(0, material)
		var dst := args[1].path_join(part + ".tres")
		if mesh.get_surface_count() != 1 or ResourceSaver.save(mesh, dst) != OK:
			push_error("could not bake " + dst)
			quit(1)
			return
		print(part, " ", vertices.size(), " vertices, ", data.indices.size()/3, " triangles")
	quit()
