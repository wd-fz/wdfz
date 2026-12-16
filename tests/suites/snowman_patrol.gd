extends "res://tests/support/test_suite.gd"


func test_rules() -> void:
	var climate := CampusWeather.new()
	climate.set_seed(7)
	var event := climate.snowman
	var stand := func(_p: Vector2) -> bool: return true
	var los := func(_p: Vector2, _q: Vector2) -> bool: return true
	check(event.step(100, false, "out", Vector2.ZERO, 0, 100, stand, los) == "" and event.state.scene == "", "snowmen only spawn during snow")
	for i in 100:
		if event.step(25, true, "out", Vector2.ZERO, 0, 100, stand, los) == "spawn": break
	check(event.state.scene == "out", "seeded snow eventually spawns a snowman")
	var feet := Vector2(event.state.x, event.state.y)
	check(event.step(.1,true,"out",feet,0,15,stand,los) == "noticed", "passing triggers a warning and arms the follower")
	check(event.step(4,true,"out",feet,0,15,stand,los) == "follow", "exactly fifteen percent SAN survives")
	var copy := CampusWeather.new()
	var data: Dictionary = JSON.parse_string(JSON.stringify(climate.capture()))
	check(copy.validate(data) == "", "follower is a valid JSON save")
	copy.restore(data)
	check(copy.snowman.state.following, "loading retains a passed snowman")
	check(copy.snowman.step(4,false,"teach1",Vector2(100,100),0,14.99,stand,los) == "kill", "follower teleports indoors after snow and kills below fifteen percent")
	check(event.destroy("out",feet) and not event.destroy("out",feet), "destroy is near-only and once-only")
	check(event.step(4,false,"out",feet,0,1,stand,los) == "", "destroying cancels lethal pursuit")
	data.erase("snowman")
	check(copy.validate(data) == "", "old weather saves remain loadable")
	data["snowman"] = {"scene": "out"}
	check(copy.validate(data) != "", "partial follower saves are rejected")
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
	var point := CampusGeometry.tile_center(CampusData.layout("teach1"),28,17)
	var pos := CampusGeometry.to_scene(CampusData.layout("teach1"),point)
	sim.travel(a,"teach1",{"position":[pos.x,.05,pos.y],"yaw":0.0,"pitch":0.0})
	a.school().seated = false
	var climate := a.feature(&"school.weather") as CampusWeather
	climate.snowman.state.merge({"scene":"teach1","x":point.x,"y":point.y,"following":true,"timer":0.0},true)
	sim.gameplay.interact(a)
	check(climate.snowman.state.scene == "", "host interaction destroys the nearby snowman")
	check((b.feature(&"school.weather") as CampusWeather).snowman.state.scene == "", "personal snowman never aliases another student")
	climate.snowman.state.merge({"scene":"teach1","x":point.x,"y":point.y,"following":true,"timer":3.99},true)
	a.school().san = 14.99
	a.fate().diff = "hard"
	sim.gameplay.personal(a,.02)
	check(a.fate().dead and a.fate().death_source == "snowman", "authority runs the real snowman death path")
	check(not b.fate().over(), "snowman kills only its followed student")
	var data := sim.capture()
	check(CooperativeValidation.validate(data) == "", "authority snowman checkpoint validates")
	sim.queue_free()
	await _frames(2)
