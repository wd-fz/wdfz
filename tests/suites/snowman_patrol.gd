extends "res://tests/support/test_suite.gd"


func test_rules() -> void:
	_test_drawers()
	_test_weather()
	_test_snowman()
	_test_opening()
	var school := SchoolModule.new()
	var reports := [0]
	school.sanity_report_due.connect(func() -> void: reports[0] += 1)
	school.san = 75.01
	check(reports[0] == 0, "no reports above first threshold")
	for level: int in SchoolModule.SAN_REPORT_LEVELS:
		var before: int = reports[0]
		school.san = level
		check(reports[0] == before + 1, "report at SAN %d" % level)
		school.san = level - .1
		check(reports[0] == before + 1, "no per-frame reports below SAN %d" % level)
	var saved := school.capture()
	var count: int = reports[0]
	school.restore(saved)
	check(reports[0] == count, "loading SAN does not create reports")
	var point := CampusGeometry.tile_center(CampusData.layout("teach1"),28,17)
	var patrol := CampusData.make_patrol()
	patrol.reset()
	patrol._put(PatrolNav.point("teach1",point.x,point.y))
	patrol.pat.safety = 0.0
	patrol.pat.afterBlink = 0.0
	patrol.pat.near = true
	patrol.set_context(_pctx("teach1",point + Vector2(4,0)))
	patrol.tick(.01)
	var kills := patrol.take_events().filter(func(e: Dictionary) -> bool: return e.kind == "kill")
	check(kills.size() == 1, "contact kills before lock acquisition and settles once per tick")
	patrol.reset()
	patrol._put(PatrolNav.point("teach1",point.x,point.y))
	patrol.pat.safety = 0.0
	patrol.pat.afterBlink = 0.0
	patrol.pat.near = true
	patrol.set_context(_pctx("teach1",point + Vector2(4,0), {"has_seal": true}))
	patrol.tick(.01)
	var protected := patrol.take_events()
	check(not protected.any(func(e: Dictionary) -> bool: return e.kind == "kill") and protected.any(func(e: Dictionary) -> bool: return e.kind == "remove_item" and e.id == "seal"), "contact preserves seal protection before lock acquisition")
	var kid := WudaKidModule.new()
	check(not kid.withstand_capture(), "ordinary students have no capture immunity")
	kid.start(true,1,false)
	for i in 3: check(kid.withstand_capture(), "Wuda gift release %d" % (i+1))
	kid.restore(kid.capture())
	check(not kid.withstand_capture(), "fourth capture is lethal after save/load")


func _test_drawers() -> void:
	var bag := InventoryModule.new(CampusData.rooms(), CampusData.campus())
	var slots := bag._sites_for("teach2").size()
	var full := 0
	var packs := 0
	for seed_value in 128:
		bag.set_seed(seed_value)
		bag.stocked_rooms.clear()
		bag.pending_loot.clear()
		bag.stock_room("teach2")
		full += bag.pending_loot.size()
		packs += bag.pending_loot.values().count(InventoryModule.LARGE_PACK)
	var empty := 1.0 - float(full) / (slots * 128)
	var pack_rate := float(packs) / full
	print("DRAWERS sites=%d empty=%.4f pack_per_full=%.4f" % [slots * 128, empty, pack_rate])
	check(absf(empty - .15) < .01 and absf(pack_rate - .015) < .004, "one empty roll, then the original pack chance")


func _test_weather() -> void:
	var climate := CampusWeather.new(CampusData.layout("out"))
	var days := SchoolModule.new()
	var storms := 0
	var first := 0
	var openings := 0
	for seed_value in 10000:
		climate.set_seed(seed_value)
		if climate.schedule.has("snow"): storms += 1
		if climate.schedule.get("snow") == 1: first += 1
		climate.step(days, .01, true, false)
		if climate.active == "snow" or climate.snow_level(1, days.tsec) != Vector2.ZERO: openings += 1
	print("WEATHER 10000 seeds snow=%d day1=%d openings=%d" % [storms, first, openings])
	check(storms > 900 and storms < 1100 and first > 250 and first < 410 and openings == 0, "seeded calendar has no opening snowfall")
	check(climate.open_sky(Vector2(121,112)*9) and not climate.open_sky(Vector2(110,288)*9), "shelter and snow ground agree")
	climate.reset()
	climate.schedule = {"snow":1,"frost":2}
	days.tsec = CampusWeather.FIRST_SNOW + 38
	check(climate.step(days, 1, true, true).is_empty() and not climate.warning.is_empty() and climate.drift > 0, "U-1 warning precedes risk")
	check(climate.step(days, 51, true, true, true) == "" and climate.chill() == 0, "U-1 protection")
	climate.step(days, 30, true, true)
	days.tsec = CampusWeather.FIRST_SNOW + 2
	check(climate.step(days, 30, true, true) == "" and climate.drift == 30.0, "U-1 lull pauses progress")
	days.tsec = CampusWeather.FIRST_SNOW + 38
	climate.step(days, 14.99, true, true)
	check(not climate.warning.is_empty() and climate.chill() > .99, "U-1 final warning")
	var checkpoint: Dictionary = JSON.parse_string(JSON.stringify(climate.capture()))
	check(climate.validate(checkpoint) == "", "U-1 checkpoint validates")
	climate.restore(checkpoint)
	check(climate.step(days, .02, true, true) == "whiteout" and climate.chill() == 0.0, "U-1 resolves once after restore")
	check(climate.step(days, 50, false, false) == "" and climate.drift == 0, "shelter clears both clocks")
	check(climate.step(days, 44, true, false, true) == "" and not climate.warning.is_empty(), "snow warns of cold")
	check(climate.step(days, 1, true, false, true) == "snow_weather", "snow cold lasts 45 seconds")
	climate.step(days, 25, true, true)
	days.tsec = SchoolClock.LIGHTS_OUT
	check(climate.step(days, 1, true, false) == "" and climate.active == "thaw" and climate.drift == 0.0 and not climate.warning.is_empty(), "thaw starts with a warning and no residual storm")
	days.day = 2
	days.tsec += 11.0
	check(climate.step(days, 43, true, false, true) == "" and climate.active == "thaw" and not climate.finished.has("frost"), "the nightly day increment cannot consume tomorrow's weather")
	check(climate.snow_level(days.day, days.tsec).y > 0 and climate.snow_level(days.day, days.tsec).x == 0, "snow cover persists after calendar rollover")
	checkpoint = JSON.parse_string(JSON.stringify(climate.capture()))
	check(climate.validate(checkpoint) == "", "thaw checkpoint validates")
	climate.reset()
	climate.restore(checkpoint)
	check(climate.step(days, 1, true, false) == "snow_weather" and climate.step(days, 50, true, true) == "", "thaw resumes with 1 second left, coat protects")
	days.tsec = SchoolClock.WAKE_TIME
	check(climate.step(days, 1, true, false) == "" and climate.active == "" and climate.snow_level(2,days.tsec) == Vector2.ZERO, "the thaw ends at dawn")
	days.tsec = SchoolClock.DAY_START
	check(climate.step(days, 30, true, false) == "frost_weather", "frost remains an independent 30-second risk")
	checkpoint.exposure = 45.01
	check(climate.validate(checkpoint) != "", "bad exposure is rejected")


func _test_snowman() -> void:
	var climate := CampusWeather.new()
	climate.set_seed(7)
	var event := climate.snowman
	var days := SchoolModule.new()
	var stand := func(_p: Vector2) -> bool: return true
	var los := func(_p: Vector2, _q: Vector2) -> bool: return true
	var wall := func(_p: Vector2, _q: Vector2) -> bool: return false
	var road := Vector2(222,0)
	event.step(100, false, "out", Vector2.ZERO, 0, days, stand, los)
	check(event.state.scene == "", "no followers without snow")
	event.step(80, true, "out", Vector2.ZERO, 0, days, stand, los)
	check(event.state.scene == "" and event.state.attempt == 0, "waiting at the exit is safe")
	for i in 100:
		if event.step(25, true, "out", road, 0, days, stand, los) == "spawn": break
	var feet := Vector2(event.state.x, event.state.y)
	check(event.state.scene == "out" and not event.state.following and feet.length() >= SnowmanEvent.ENTRY_RADIUS, "outdoor spawn clear of the exit before passing")
	check(event.step(.1, true, "out", feet, 0, days, stand, wall) == "" and not event.destroy("out", feet, wall), "no noticing or destroying through a wall")
	check(event.step(.1, true, "out", feet, 0, days, stand, los) == "noticed", "only passing the figure starts pursuit")
	days.seated = true
	event.step(5, true, "out", feet, 0, days, stand, los)
	days.seated = false
	event.step(5, true, "out", feet, 0, days, stand, los, false)
	check(days.san == 100 and event.state.timer == 0, "a seated or hidden student never suffers an unavoidable hit")
	days.san = 16
	event.step(2.5, true, "out", feet, 0, days, stand, los)
	check(days.san == 15 and event.state.danger == 0, "pursuit drains SAN but exactly fifteen survives")
	var away := feet + Vector2(200,0)
	check(event.step(2, true, "out", away, 0, days, stand, los) == "follow" and not event.near("out",away), "teleport leaves a search radius and never kills on arrival")
	feet = Vector2(event.state.x, event.state.y)
	check(event.step(.1, true, "out", feet, 0, days, stand, los) == "danger", "low SAN gets a final reaction window")
	var copy := CampusWeather.new()
	var data: Dictionary = JSON.parse_string(JSON.stringify(climate.capture()))
	check(copy.validate(data) == "", "follower is a valid JSON save")
	copy.restore(data)
	check(copy.snowman.state.following and copy.snowman.step(4, true, "out", feet, 0, days, stand, los) == "kill", "loading retains the lethal pursuit countdown")
	check(event.destroy("out",feet) and not event.destroy("out",feet), "destroy is near-only and once-only")
	copy.restore(data)
	copy.snowman.step(10, true, "teach1", feet, 0, days, stand, los)
	check(copy.snowman.state.scene == "" and not copy.snowman.state.following, "no indoor pursuit")
	copy.restore(data)
	copy.snowman.step(10, false, "out", feet, 0, days, stand, los)
	check(copy.snowman.state.scene == "", "no pursuit after snow")
	data.erase("snowman")
	data.erase("drift")
	check(copy.validate(data) == "", "old weather saves remain loadable")
	data["snowman"] = {"scene": "out"}
	check(copy.validate(data) != "", "partial follower saves are rejected")


func _test_opening() -> void:
	var patrol := CampusData.make_patrol()
	patrol.reset()
	patrol.begin_run()
	var point := Vector2(121,112)*9
	patrol._put(PatrolNav.point("out", point.x, point.y))
	patrol.set_context(_pctx("out", point, {"diff":"hard", "need_where":"自由"}))
	var before := patrol.position()
	patrol.tick(18)
	patrol.restore(patrol.capture())
	patrol.tick(12)
	check(patrol.position() == before and patrol.take_events().is_empty() and not patrol.pat.locked and patrol.pat.nightmare.blinks == 0, "first 30s survive a save without reactions, movement, or blink")
	patrol.tick(.1)
	check(patrol.pat.warning > 0 and patrol.take_events().is_empty(), "proximity warning still precedes contact")
	patrol.tick(3.6)
	check(patrol.take_events().filter(func(e: Dictionary) -> bool: return e.kind == "kill").size() == 1, "unprotected outdoor contact settles even between lessons")


func test_authority() -> void:
	var room := CooperativeRoom.new()
	for id: String in ["a", "b"]:
		room.add_member(id,id,id == "a")
		room.ready(id,true,"none")
	room.begin("snowman-test")
	for id: String in room.members: room.loaded(id)
	var sim := CooperativeSimulation.new()
	root.add_child(sim)
	sim.setup(room,486,false)
	var a := sim.actor("a")
	var b := sim.actor("b")
	for member: CooperativeActor in [a,b]: member.entrance_exam().wake()
	var point := Vector2(121,112)*9
	var pos := CampusGeometry.to_scene(null,point)
	sim.travel(a,"out",{"position":[pos.x,.05,pos.y],"yaw":0.0,"pitch":0.0})
	a.school().seated = false
	var climate := a.feature(&"school.weather") as CampusWeather
	climate.schedule = {"snow":1}
	a.school().tsec = 800
	climate.active = "snow"
	climate.snowman.state.merge({"scene":"out","x":point.x,"y":point.y,"following":true,"timer":0.0},true)
	sim.gameplay.interact(a)
	check(climate.snowman.state.scene == "", "host interaction destroys the nearby snowman")
	check((b.feature(&"school.weather") as CampusWeather).snowman.state.scene == "", "personal snowman never aliases another student")
	climate.snowman.state.merge({"scene":"out","x":point.x,"y":point.y,"following":true,"timer":3.99,"danger":.01,"entrance":[0,0],"outside":12.0},true)
	a.school().san = 14.99
	a.fate().diff = "hard"
	sim.gameplay.personal(a,.02)
	check(a.fate().dead and a.fate().death_source == "snowman", "authority runs the real snowman death path")
	check(not b.fate().over(), "snowman kills only its followed student")
	var data := sim.capture()
	check(CooperativeValidation.validate(data) == "", "authority snowman checkpoint validates")
	sim.queue_free()
	await _frames(2)


func test_live() -> void:
	var app: GameApp = APP.instantiate()
	app.saves = SaveStore.new(_test_path.get_base_dir().path_join("winter/slot.json"))
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	root.add_child(app)
	await _frames(1)
	app.wuda_roll = func() -> float: return 1.0
	app.start_new_game("hard", "none")
	app._opening_done(false)
	await _until_started(app)
	app.set_physics_process(false)
	app.set_process(false)
	app.player.set_physics_process(false)
	await _frames(1)
	app._stand_up()
	var weather := app.session.modules.feature(&"school.weather") as CampusWeather
	check(app.patrol().opening(), "app starts with protection")
	var sky := Vector2(121,112)*9.0
	var pos := CampusGeometry.to_scene(null,sky)
	check(app.travel("out", {"position":[pos.x,.05,pos.y],"yaw":0.0,"pitch":0.0},false) == "", "reach yard")
	weather.schedule = {"snow":1}
	app.school().tsec = 800.0
	app._campus_step(.1)
	check(weather.exposed and weather.snowman.state.scene == "" and not weather.warning.is_empty(),"app warning while exiting")
	weather.snowman.state.merge({"scene":"out","x":sky.x,"y":sky.y-17.0,"entrance":[0.0,0.0],"outside":12.0,"wait":25.0},true)
	app._campus_step(.1)
	check(weather.snowman.state.following and weather.warning == SnowmanEvent.WARNING,"app gets the inner caption")
	app._snowman_display()
	check(app._snowman_figure != null and app._snowman_figure.visible and app._snowman_near(),"app displays the nearby snowman")
	app._campus_interact()
	check(weather.snowman.state.scene.is_empty(),"app destroys through normal interact")
	app.school().tsec = CampusWeather.FIRST_SNOW + 38.0
	weather.drift = 44.99
	app._campus_step(.1)
	check(app.story().dead and app.story().death_source == "whiteout" and app.story().death_fx == "whiteout","app reaches U-1")
	check(app.archive_flow.rules.state.count.get("whiteout") == 1, "U-1 archive unlock")
	app.return_to_menu()
	app.queue_free()
	await process_frame
	await process_frame
