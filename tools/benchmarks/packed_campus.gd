extends SceneTree
## Read native remaps from --main-pack without the editor's import cache.
## Use the same Godot build on both sides. Subresource IDs may change on rebake.
var _hasher: HashingContext
var _count := 0
var _meshes := {}
var _models := 0
var _failed := false


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	_scan("res://assets")
	print("NATIVE MODELS ", _models)
	for tier: int in CampusData.MODEL_TIERS:
		var node := CampusWorld.BakedExterior.instantiate(tier)
		if node == null or not node.has_meta(CampusWorld.BakedExterior.FACADES):
			printerr("Missing baked exterior for tier ", tier)
			_failed = true
		else:
			_hasher = HashingContext.new()
			_hasher.start(HashingContext.HASH_SHA256)
			_count = 0
			_meshes.clear()
			_walk(node)
			print("EXTERIOR ", tier, " ", _count, " ", _meshes.size(), " ", _hasher.finish().hex_encode())
		if node != null: node.free()
	CampusData.clear_caches()
	quit(int(_failed or _models == 0))


func _scan(folder: String) -> void:
	for name in DirAccess.get_files_at(folder):
		if not name.ends_with(".glb.remap"): continue
		var path := folder.path_join(name.trim_suffix(".remap"))
		var scene := ResourceLoader.load(path, "PackedScene") as PackedScene
		var node := scene.instantiate() if scene != null else null
		if node == null or node.find_children("*", "MeshInstance3D", true, false).is_empty():
			printerr("Missing model geometry: ", path)
			_failed = true
		if node != null: node.free()
		_models += 1
	for name in DirAccess.get_directories_at(folder):
		_scan(folder.path_join(name))


func _walk(node: Node) -> void:
	_count += 1
	var transform: Transform3D = node.transform if node is Node3D else Transform3D()
	_hasher.update(var_to_bytes([node.name, node.get_class(), transform]))
	var mesh: Mesh
	if node is MeshInstance3D: mesh = node.mesh
	if node is MultiMeshInstance3D:
		var mm: MultiMesh = node.multimesh
		if mm != null:
			mesh = mm.mesh
			_hasher.update(var_to_bytes([mm.instance_count, mm.get_aabb(), node.get_meta("campus_colors", [])]))
			for index in mm.instance_count:
				_hasher.update(var_to_bytes(CampusPreview.instance_transform(node, index)))
	if mesh != null:
		var id := mesh.get_instance_id()
		if not _meshes.has(id):
			_meshes[id] = _meshes.size()
			for i in mesh.get_surface_count():
				var material := mesh.surface_get_material(i)
				var format: Variant = mesh.surface_get_format(i) if mesh is ArrayMesh else mesh.get_class()
				_hasher.update(var_to_bytes([format, mesh.surface_get_arrays(i), material.resource_name if material else ""]))
		_hasher.update(var_to_bytes(_meshes[id]))
	for child in node.get_children(): _walk(child)
