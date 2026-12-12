extends SceneTree
## Isolate campus physics and cast creation. The first pass warms the data
## adapters. Each subsequent pass owns a fresh, initially hidden CampusResident.
const SAMPLES := 7


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var times: Array[int] = []
	var memory: Array[int] = []
	for sample in SAMPLES + 1:
		var school := CampusResident.new()
		school.space = CampusSpace.new(CampusData.rooms(), CampusData.layout("out"), CampusData.campus())
		school.hide()
		root.add_child(school)
		var before := OS.get_static_memory_usage()
		var start := Time.get_ticks_usec()
		for id: String in school.space.frames:
			school.prepare(id, false)
		var elapsed := Time.get_ticks_usec() - start
		var allocated := OS.get_static_memory_usage() - before
		if sample == 0:
			print("COLLISION LAYOUT ", JSON.stringify(_layout(school)))
		else:
			times.append(elapsed)
			memory.append(allocated)
		school.free()
		await process_frame
	times.sort()
	memory.sort()
	print("COLLISION BUILD ", JSON.stringify({"samples": SAMPLES, "microseconds": times,
		"median_us": times[SAMPLES >> 1], "median_static_bytes_delta": memory[SAMPLES >> 1]}))
	_benchmark_classmates()
	CampusData.clear_caches()
	quit()


func _layout(school: CampusResident) -> Dictionary:
	var count := 0
	var resources := {}
	var hash_state := HashingContext.new()
	hash_state.start(HashingContext.HASH_SHA256)
	for world: CampusWorld in school.regions.values():
		for body_name: String in ["Collision", "Doors"]:
			var body := world.get_node_or_null(body_name) as StaticBody3D
			if body == null: continue
			for collider: CollisionShape3D in body.get_children():
				var shape := collider.shape as BoxShape3D
				if shape == null: continue
				count += 1
				resources[shape.get_instance_id()] = true
				hash_state.update(var_to_bytes([world.scene_id, world.transform, body_name, collider.transform,
					collider.get_meta("kind", ""), collider.disabled, shape.size]))
	return {"regions": school.regions.size(), "boxes": count, "box_resources": resources.size(),
		"box_geometry_sha256": hash_state.finish().hex_encode()}


func _benchmark_classmates() -> void:
	# Report the first seated model separately from the following instances.
	# Do not let a previous sample keep the PackedScene alive.
	CampusData.selected_model_detail = CampusData.EXTENDED_MIN_DETAIL
	var seats: Array = ClassmatesModule.new(CampusData.rooms()).layout("teach1").seats
	var first: Array[int] = []
	var remaining: Array[int] = []
	for sample in SAMPLES + 1:
		var actors: Array[OtherworldFigure] = []
		var start := Time.get_ticks_usec()
		actors.append(OtherworldFigure.make("sit"))
		var loaded := Time.get_ticks_usec()
		for seat in range(1, seats.size()):
			actors.append(OtherworldFigure.make("sit", null, seat * 7 + seat / 4))
		var elapsed := Time.get_ticks_usec() - loaded
		if sample > 0:
			first.append(loaded - start)
			remaining.append(elapsed)
		for actor in actors: actor.free()
	first.sort()
	remaining.sort()
	print("CLASSROOM CAST ", JSON.stringify({"samples": SAMPLES, "seats": seats.size(),
		"first_median_us": first[SAMPLES >> 1], "remaining_median_us": remaining[SAMPLES >> 1],
		"remaining_us": remaining}))
