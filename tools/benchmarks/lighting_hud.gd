extends SceneTree
## Script CPU microbenchmark. Run the same file on both imported revisions.
## The timed sections intentionally exclude rendering, input, I/O and asset setup.
const SAMPLES := 7
const ITERATIONS := 2000
const REGIONS := ["teach1", "stair_teach_e", "out"]


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var space := CampusSpace.new(CampusData.rooms(), CampusData.layout("out"), CampusData.campus())
	var at := Vector3.INF
	for portal: Dictionary in CampusConnections.resident_portals(space):
		if portal.a == "stair_teach_e" and portal.b == "teach1":
			at = portal.at + Vector3.UP * 1.6
			break
	if not at.is_finite():
		push_error("Missing classroom/stair landing for the lighting benchmark")
		quit(1)
		return
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position = at
	var regions: Array[CampusLighting] = []
	var lamps: Array[OmniLight3D] = []
	for id: String in REGIONS:
		var region := CampusLighting.new()
		region.resident = true
		region.transform = space.frame(id)
		root.add_child(region)
		region.setup(id, space.rooms.get(id), null, space.floor_height(id) if id.begins_with("stair_") else 0.0, id == "teach1")
		region.update(0.0, 1380.0, camera)
		regions.append(region)
		lamps.append_array(region.room_lights)
		lamps.append_array(region.lamp_pool)
	var ui: GameUI = preload("res://game/presentation/ui/game_ui.tscn").instantiate()
	root.add_child(ui)
	ui.set_mode("play")
	ui.set_touch_enabled(true)
	var ids := ["key", "phone"]
	var names := ["车钥匙", "手机"]
	var label := "1 · %s    2 · %s" % names
	var select_times: Array[float] = []
	var update_times: Array[float] = []
	var hud_times: Array[float] = []
	var signature := HashingContext.new()
	signature.start(HashingContext.HASH_SHA256)
	for sample in SAMPLES + 1:
		var start := Time.get_ticks_usec()
		for i in ITERATIONS:
			# Gameplay assembles a new array from each region, in the same order.
			CampusLighting.select_local_lights(lamps.duplicate(), at + Vector3.RIGHT * ((i % 80) * .02 - .8), 4)
		var selected := Time.get_ticks_usec()
		for i in ITERATIONS:
			for region: CampusLighting in regions:
				region.update(1.0 / 60.0, i * 1440.0 / ITERATIONS, camera)
		var updated := Time.get_ticks_usec()
		for i in ITERATIONS:
			ui.show_hot(label, ids, names)
			ui.show_sprint_available(true)
		var end := Time.get_ticks_usec()
		if sample == 0: continue
		select_times.append(float(selected - start) / ITERATIONS)
		update_times.append(float(updated - selected) / ITERATIONS)
		hud_times.append(float(end - updated) / ITERATIONS)
	for minute in [0.0, 350.0, 375.0, 700.0, 1110.0, 1380.0]:
		for region: CampusLighting in regions:
			region.update(1.0 / 60.0, minute, camera)
			signature.update(var_to_bytes([region.env.background_color, region.env.fog_light_color, region.env.ambient_light_energy]))
		for limit: int in [2, 3, 4]:
			CampusLighting.select_local_lights(lamps.duplicate(), at, limit)
			for lamp: OmniLight3D in lamps:
				signature.update(var_to_bytes([lamp.visible, lamp.light_color, lamp.light_energy, lamp.shadow_enabled]))
	select_times.sort()
	update_times.sort()
	hud_times.sort()
	print("LIGHTING_HUD ", JSON.stringify({"samples": SAMPLES, "iterations": ITERATIONS, "lamps": lamps.size(),
		"select_median_us": select_times[SAMPLES >> 1], "update_regions_median_us": update_times[SAMPLES >> 1],
		"hud_median_us": hud_times[SAMPLES >> 1], "lighting_sha256": signature.finish().hex_encode()}))
	for region: CampusLighting in regions: region.free()
	camera.free()
	ui.queue_free()
	await process_frame
	CampusData.clear_caches()
	quit()
