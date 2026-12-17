extends RefCounted
## Six sliding panels span the vehicle lane. Graphics presets regroup
## them into one or more batches. Neither the posts nor the turnstiles
## move with them. Keep the gameplay transforms and collisions intact.
const OFFSET := -2.05
const PANEL := 1.2
const COUNT := 6
var _parts: Array[MultiMeshInstance3D] = []
var _closed: Array[Transform3D] = []


func open(world: Node3D, gate: Vector3) -> void:
	restore()
	if world==null: return
	var model := world.get_node_or_null("Model") as Node3D
	if model==null: return
	var frame := world.global_transform.affine_inverse()
	var mask := 0
	for batch: MultiMeshInstance3D in model.find_children("*","MultiMeshInstance3D",true,false):
		var stock := batch.multimesh
		if stock==null or stock.mesh==null or stock.instance_count<1 or stock.instance_count>COUNT: continue
		var local := frame*batch.global_transform
		var bounds := stock.mesh.get_aabb()
		var found := 0
		var slots := 0
		for i in stock.instance_count:
			var box := local*CampusPreview.instance_transform(batch,i)*bounds
			var center := box.get_center()-gate
			if absf(box.size.x-PANEL)>.025 or box.size.y<2.4 or box.size.y>2.71 or box.size.z>.16: break
			if absf(center.z)>.04 or absf(box.position.y-gate.y)>.16: break
			var slot := (center.x-OFFSET)/PANEL+2.5
			var index := roundi(slot)
			if index<0 or index>=COUNT or absf(slot-index)>.03: break
			if (found&(1<<index))!=0: break
			found |= 1<<index
			slots += 1
		if found==0 or (mask&found)!=0 or slots!=stock.instance_count: continue
		mask |= found
		_parts.append(batch)
		_closed.append(batch.transform)
	if mask!=(1<<COUNT)-1:
		restore()
		return
	# They have already slid aside under cover of the cut from the garage.
	for panel in _parts:
		panel.global_position += world.global_basis*Vector3(-7.15,0.,.263)


func restore() -> void:
	for i in _parts.size():
		if is_instance_valid(_parts[i]): _parts[i].transform = _closed[i]
	_parts.clear()
	_closed.clear()
