extends RefCounted
## Bind imported poses to the original GLTF vertices without modifying the capture.

static func _columns(t: Transform3D) -> Array:
	var result := []
	for v: Vector3 in [t.basis.x,t.basis.y,t.basis.z,t.origin]:
		result.append([v.x,v.y,v.z])
	return result


static func state(hands: HandsView, camera: Camera3D, size: Vector2i, role: String) -> Dictionary:
	var view := camera.global_transform.affine_inverse()
	var details := {"role":role,"camera":_columns(camera.global_transform),"fov":camera.fov,
		"size":[size.x,size.y],"sides":{}}
	for which in ["L","R"]:
		if not hands._hands.has(which): continue
		var hand := hands.hand_node(which)
		if not hand.is_visible_in_tree(): continue
		var sk: Skeleton3D = hand.skeleton
		var skin := {}
		for i in sk.get_bone_count():
			var deform := sk.get_bone_global_pose(i) * sk.get_bone_global_rest(i).affine_inverse()
			skin[sk.get_bone_name(i)] = _columns(view * sk.global_transform * deform)
		var side := {"bones":skin,"prop_id":hand._attached}
		if is_instance_valid(hand._prop) and hand._prop.is_visible_in_tree():
			side["prop"] = _columns(view * hand._prop.global_transform)
		details.sides[which] = side
	return details
