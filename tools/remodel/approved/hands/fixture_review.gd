extends RefCounted
## Supplemental V05 views. Attach actual campus geometry to the grasp points.
## Opt-in only. The original bare-background captures are used in the RGB test.


static func _piece(path: String, piece: String = "") -> Node3D:
	var root := (load(path) as PackedScene).instantiate() as Node3D
	var node := root
	if piece != "":
		node = root.find_child(piece,true,false) as Node3D
		assert(node != null,"Missing fixture "+piece)
		node.get_parent().remove_child(node)
		root.free()
	for mesh: MeshInstance3D in node.find_children("*","MeshInstance3D",true,false):
		for i in mesh.mesh.get_surface_count():
			if mesh.mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR:
				var mat := mesh.mesh.surface_get_material(i).duplicate() as BaseMaterial3D
				mat.vertex_color_use_as_albedo = true
				mesh.set_surface_override_material(i,mat)
	return node


static func dress(studio: Variant, action: String, t: float) -> void:
	if action not in ["door","drawer","keyboard"]: return
	var view := Node3D.new()
	studio.stage.add_child(view)
	# These non-world gestures share the camera-local near scale of HandsView.
	view.scale = Vector3.ONE*.82
	var room := "res://assets/campus/scenes/admin1.glb"
	match action:
		"door":
			var door := _piece(room,"door_closed__5_16__5")
			view.add_child(door)
			door.rotation.y = PI
			door.position = Vector3(.075,-.073,-.535) - door.basis*Vector3(-20.739,1.02,5.8075)
		"drawer":
			var tray := _piece(room,"admin1_reception-drawer_tray__2")
			view.add_child(tray)
			LootFixtures.finish_pull(tray)
			tray.basis = Basis.IDENTITY
			tray.position = Vector3(.064,-.068,-.552) - Vector3(0,.574,.024)
			tray.position.z += .067*smoothstep(.407,.673,t)
			studio.desk_at(Vector3(.064,.048,-.816))
			var desk: MeshInstance3D = studio.stage.get_child(-1)
			desk.reparent(view,false)
		"keyboard":
			var panel := _piece("res://assets/campus/props/terminal_controls.glb")
			view.add_child(panel)
			view.basis = HandsView.Gestures.axes(Vector3.RIGHT,Vector3(0,.454,.891)).scaled(Vector3.ONE*.82)
			var pad := Vector3(.031,1.069,.1355)
			view.position = Vector3(.067,-.060,-.489)*.82 - view.basis*pad
			studio.desk_at(Vector3(0,1.053,.07))
			var desk: MeshInstance3D = studio.stage.get_child(-1)
			desk.reparent(view,false)
