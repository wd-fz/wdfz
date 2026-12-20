extends "res://tools/capture/capture_reference_finishes.gd"
## Render catalogue meshes with the actual runtime material resolver, including
## optical transmission, polished metal and per-vertex linear tints.
const LIBRARIES := ["school_objects", "school_fixtures", "garage_vehicle"]
const SHOTS := {
	"K01": ["torch", Vector3(1,.56,-.4)],
	"K02": ["torch", Vector3(.34,.26,-1)],
	"K03": ["battery", Vector3(.84,.5,1)],
	"K04": ["phone", Vector3(.9,.89,.5)],
	"K05": ["key", Vector3(.23,1,.46)],
	"K06": ["cabinet_latch", Vector3(.4,.19,1)],
	"K07": ["can", Vector3(.63,.8,1)],
	"K08": ["bottle", Vector3(-.6,.33,1)],
	"K09": ["brolly", Vector3(.94,.51,.44)],
	"J01": ["paper", Vector3(.75,.72,.51)],
	"J02": ["notebook", Vector3(.73,.93,.62)],
	"J03": ["envelope", Vector3(.52,.8,.31)],
	"J07": ["card", Vector3(.29,.85,.57)],
	"J08": ["map", Vector3(.35,.94,.72)],
	"J09": ["anniversary_cloth", Vector3(.46,.24,1), Vector3(.7,0,0), 1.65],
	"L06": ["mirror_frame+mirror_glass", Vector3(.39,.15,1)],
	"P06": ["clock_face+clock_cover", Vector3(.22,.17,1)],
	"P07": ["campus_print", Vector3(.38,.89,.31)],
	"N01": ["sedan", Vector3(.8,.47,1)],
	"N02": ["dashboard", Vector3(.30,.24,1), Vector3(.105,-.24,-.57),.55],
	"N03": ["driver_rim", Vector3(.24,.28,1)],
	"N04": ["sedan", Vector3(.29,.11,1), Vector3(-1.2,.32,.77), .86],
	"N05": ["dashboard", Vector3(.55,.92,.62), Vector3(0,-.795,-.51), .64],
	"N09": ["sedan", Vector3(.9,.14,.38), Vector3(1.8,.58,.52), .83],
	"N09-detail": ["sedan", Vector3(.95,.21,.34), Vector3(1.895,.639,.543),.265],
	"N09-low": ["sedan_low", Vector3(.95,.21,.34), Vector3(1.895,.639,.543),.265],
	"N04-detail": ["sedan", Vector3(.69,.16,1), Vector3(-1.407,.353,.82),.442],
	"K07-detail": ["can", Vector3(.57,.54,1), Vector3(0.,.102,0.),.070],
	"K08-detail": ["bottle", Vector3(-.45,.06,1), Vector3(0.,.035,0.),.073],
	"L07": ["rain_ripple", Vector3(.38,.68,.44)],
	"M05": ["concrete_fracture", Vector3(.51,1,.29)],
	"O06": ["reagent_meniscus", Vector3(.39,.83,.34)],
}


func _frame_joint() -> void:
	# Crop to a near view of the laid courses, leaving world projection in metres.
	var span := minf(1.37, studio.scale.x)
	studio.scale = Vector3.ONE * span
	camera.size = 1.22 * span
	camera.near = .015 * span
	camera.far = 18 * span


func _run() -> void:
	var path := OS.get_cmdline_user_args()[0]
	if DirAccess.make_dir_recursive_absolute(path) != OK:
		quit(1)
		return
	_setup()
	var selection := OS.get_cmdline_user_args().slice(1)
	for id in ["A01","A02","B02","B03","B05","B07","B08","C08","D01","O07","Q03"]:
		if selection.is_empty() or id in selection:
			call_deferred("_frame_joint")
			if not await _shot(path, id):
				quit(1)
				return
	for id in selection:
		if id.begins_with("sample-") and not await _shot(path, id.trim_prefix("sample-")):
			quit(1)
			return
	studio.scale = Vector3.ONE
	root.size = Vector2i(640, 448)
	root.msaa_3d = Viewport.MSAA_2X
	samples.hide()
	stripes.hide()
	backing_plate.hide()
	var stock := {}
	for library in LIBRARIES:
		var pack := load("res://assets/campus/props/approved/"+library+".glb") as PackedScene
		var scene := pack.instantiate()
		for item: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			stock[String(item.name)] = item.mesh
		scene.free()
	for id: String in SHOTS:
		if not selection.is_empty() and not id in selection:
			continue
		if OS.get_environment("WDFZ_NATIVE_CELLS") == "1":
			root.size = Vector2i(512, 342 if int(id.substr(1,2)) in [4, 5, 6] else 341)
		var group := Node3D.new()
		studio.add_child(group)
		var shot: Array = SHOTS[id]
		var code_id := id.left(3)
		var bounds := AABB()
		var codes := PackedStringArray()
		# Keep the bound meshes alive until all instances are removed. The
		# renderer queries their material dependencies while detaching them.
		var mounted: Array[Mesh] = []
		for part in String(shot[0]).split("+"):
			var mesh := stock[part].duplicate() as Mesh
			mounted.append(mesh)
			for i in mesh.get_surface_count():
				var code := mesh.surface_get_material(i).resource_name.trim_prefix("Finish_")
				var polished := code == "K06" and part in ["torch", "sedan", "sedan_low"]
				mesh.surface_set_material(i, SchoolObjectModels.finish(code, 0 if part == "sedan_low" else 2, true, polished))
				codes.append(code)
			var model := _mesh(group, mesh)
			# Relative offsets and lens transmission match the scene mounts.
			if part == "clock_cover":
				model.position.z = .081
				var cover := Finishes.material("P06", 2).duplicate() as StandardMaterial3D
				cover.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				cover.albedo_color = Color(.87, .94, .91, .13)
				cover.emission_enabled = false
				mesh.surface_set_material(0, cover)
			if part == "mirror_frame":
				model.position.z = -.007
			var local := model.transform * mesh.get_aabb()
			bounds = bounds.merge(local) if bounds.has_volume() else local
		if not code_id in codes:
			push_error("Absent material "+id)
			quit(1)
			return
		var center: Vector3 = shot[2] if shot.size() == 4 else bounds.get_center()
		var extent := bounds.size.length()
		camera.position = center + (shot[1] as Vector3).normalized() * extent * 2
		camera.look_at(center)
		camera.near = .01 * extent
		camera.far = 4 * extent
		var size := 0.
		for i in 8:
			var v := camera.basis.inverse() * (bounds.get_endpoint(i) - center)
			size = maxf(size, maxf(absf(v.x)*.70, absf(v.y)))
		camera.size = shot[3] if shot.size() == 4 else size * 2.13
		await process_frame
		await RenderingServer.frame_post_draw
		if root.get_texture().get_image().save_png(path.path_join("mesh-"+id+".png")) != OK:
			quit(1)
			return
		group.free()
		mounted.clear()
	quit()
