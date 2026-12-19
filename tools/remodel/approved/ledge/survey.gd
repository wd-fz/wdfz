extends "res://tools/remodel/approved/wraith/capture.gd"
## Export the planted pose in the east fence's axes, after root tracking.


func _run() -> void:
	output = OS.get_cmdline_user_args()[0]
	var props := AnomalyProps.new()
	root.add_child(props)
	props.build("necker", {}, null, Vector3(206., 0., 20.), Vector2.RIGHT, 2)
	actor = props.items[0] as OtherworldFigure
	model = actor.get_child(0)
	rig = model.find_child("Skeleton3D", true, false)
	skin = model.find_child("Uniform", true, false).skin
	var x := actor.position.x
	var outside := CampusData.layout("out")
	var terrace := float(outside.terrace.edge_z)
	var foot := actor.get_node("WallFooting") as MeshInstance3D
	var size := (foot.mesh as BoxMesh).size
	var file := FileAccess.open(output.path_join("fence.bin"), FileAccess.WRITE)
	var samples: Array[Vector3] = []
	# Traverse both sorts of bay, the stepped change of height and the
	# return at each corner. Include the near and far ends of the retreat.
	var south := (terrace - 10.57) / 63.
	var north := (434.43 - terrace) / 43.
	for post: float in [10.57, terrace - 19. * south, terrace, terrace + 11. * north, 434.43]:
		for i in range(-14, 15):
			var z := post + float(i) * .075
			if z >= 10. and z <= 435.:
				samples.append(Vector3(z, 1.43 * sin(z * 4.8), .71 * z))
	for yaw: float in [-1.55, -.30, -.22, -.12, 0., .12, .22, .30, 1.55]:
		for step in range(13):
			samples.append(Vector3(terrace + north * .5, yaw, PI * step / 4.5))
	for sample: Vector3 in samples:
		actor.position.z = sample.x
		var eye := Vector3(x - cos(sample.y), 0, sample.x + sin(sample.y))
		props.advance(0., {}, null, eye, 0., Vector2.ZERO, sample.z)
		var aligned := Transform3D(Basis(Vector3.UP, -PI * .5), Vector3.ZERO) * actor.transform
		# 24 matrices, the footing pose, its dimensions and root position.
		_pose(file, aligned * model.transform)
		_write(file, aligned * foot.transform)
		_write(file, Transform3D(Basis.from_scale(size), actor.position))
	file.close()
	props.free()
	quit()
