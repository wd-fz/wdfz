class_name VisualGround
extends RefCounted
## Read the first rendered surface between 1.5 m above and 0.5 m below the local ground.
## Mesh BVHs are lazy and owned by this world; no global scene resource retention.
var outdoor_layout: Dictionary
var _model: Node3D
var _nodes: Array[GeometryInstance3D]=[]
var _trees: Dictionary={}
var _patches: Dictionary[Mesh, AABB] = {}
var _instances: Dictionary={}


func set_model(model: Node3D) -> void:
	_model = model
	_nodes.clear()
	_trees.clear()
	_patches.clear()
	_instances.clear()
	if model == null: return
	for n: Node in model.find_children("*","GeometryInstance3D",true,false):
		if n is MeshInstance3D or n is MultiMeshInstance3D: _nodes.append(n)


## A single dropped item can touch the bounds of every material batch on a floor.
## Build only the nearby portion of large static batches on the first query. Keep
## whole triangles crossing the patch even if all their vertices lie outside it.
func _first_patch(mesh: ArrayMesh, bounds: AABB) -> bool:
	if CampusBatches.triangle_count(mesh) < 2048: return false
	var lo := bounds.position
	var hi := bounds.end
	var faces := PackedVector3Array()
	for surface in mesh.get_surface_count():
		if mesh.surface_get_primitive_type(surface) != Mesh.PRIMITIVE_TRIANGLES: return false
		var arrays := mesh.surface_get_arrays(surface)
		if arrays.is_empty() or not arrays[Mesh.ARRAY_VERTEX] is PackedVector3Array: return false
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		if indices.is_empty(): indices = PackedInt32Array(range(vertices.size()))
		if indices.size() % 3 != 0: return false
		for i in range(0, indices.size(), 3):
			var u := vertices[indices[i]]
			var v := vertices[indices[i+1]]
			var w := vertices[indices[i+2]]
			if u.x < lo.x and v.x < lo.x and w.x < lo.x: continue
			if u.x > hi.x and v.x > hi.x and w.x > hi.x: continue
			if u.z < lo.z and v.z < lo.z and w.z < lo.z: continue
			if u.z > hi.z and v.z > hi.z and w.z > hi.z: continue
			faces.append(u)
			faces.append(v)
			faces.append(w)
	var tree: TriangleMesh
	if not faces.is_empty():
		tree = TriangleMesh.new()
		tree.create_from_faces(faces)
	_trees[mesh] = tree
	_patches[mesh] = bounds
	return true


func _hit(mesh: Mesh, transform: Transform3D, begin: Vector3, end: Vector3, local_patch: bool = false) -> float:
	if mesh==null: return -INF
	var inverse:=transform.affine_inverse()
	var a:=inverse*begin
	var b:=inverse*end
	if mesh.get_aabb().intersects_segment(a,b)==null: return -INF
	if not _trees.has(mesh):
		if not (local_patch and mesh is ArrayMesh and _first_patch(mesh, AABB(a, Vector3.ZERO).expand(b).grow(1.5))):
			_trees[mesh] = mesh.generate_triangle_mesh()
	elif _patches.has(mesh) and not (_patches[mesh].has_point(a) and _patches[mesh].has_point(b)):
		# Promote once for scattered queries instead of rescanning on each move.
		_patches.erase(mesh)
		_trees[mesh] = mesh.generate_triangle_mesh()
	var tree: TriangleMesh=_trees[mesh]
	if tree == null: return -INF
	var hit:=tree.intersect_segment(a,b)
	return (transform*(hit["position"] as Vector3)).y if not hit.is_empty() else -INF


func height(x: float, z: float) -> float:
	var base := CampusGeometry.outdoor_height(outdoor_layout, Vector2(x, z)) if not outdoor_layout.is_empty() else 0.0
	var begin := Vector3(x, base + 1.5, z)
	var end := Vector3(x, base - .5, z)
	var frame := _model.get_parent_node_3d() if is_instance_valid(_model) else null
	var inverse_frame := frame.global_transform.affine_inverse() if is_instance_valid(frame) else Transform3D.IDENTITY
	var highest:=-INF
	for n: GeometryInstance3D in _nodes:
		if not is_instance_valid(n) or not n.is_visible_in_tree(): continue
		var xf := inverse_frame * n.global_transform
		if n is MeshInstance3D:
			highest=maxf(highest,_hit(n.mesh,xf,begin,end,outdoor_layout.is_empty()))
		else:
			var mm: MultiMesh=n.multimesh
			var inverse:=xf.affine_inverse()
			if mm==null: continue
			if not _instances.has(n):
				var transforms: Array[Transform3D]=[]
				var box:=AABB()
				var data: PackedFloat32Array=n.get_meta("campus_transforms",PackedFloat32Array())
				for i in mm.instance_count:
					var o:=i*12
					var transform:=Transform3D(Basis(Vector3(data[o],data[o+1],data[o+2]),Vector3(data[o+3],data[o+4],data[o+5]),Vector3(data[o+6],data[o+7],data[o+8])),Vector3(data[o+9],data[o+10],data[o+11])) if data.size()>=o+12 else mm.get_instance_transform(i)
					transforms.append(transform)
					var bounds: AABB=transform*mm.mesh.get_aabb()
					box=bounds if i==0 else box.merge(bounds)
				_instances[n]={"xf":transforms,"box":box}
			var entry: Dictionary=_instances[n]
			if (entry["box"] as AABB).intersects_segment(inverse*begin,inverse*end)==null: continue
			var count:=mm.instance_count if mm.visible_instance_count<0 else mm.visible_instance_count
			for i in count: highest=maxf(highest,_hit(mm.mesh,xf*entry["xf"][i],begin,end))
	return highest if is_finite(highest) else base
