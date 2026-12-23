extends "res://tests/support/test_suite.gd"

func fixture() -> Dictionary:
	var bytes := FileAccess.get_file_as_bytes("res://tests/fixtures/archive-reference.json.gz")
	return JSON.parse_string(bytes.decompress_dynamic(8*1024*1024,FileAccess.COMPRESSION_GZIP).get_string_from_utf8())

func ids(entries: Array) -> Array: return entries.map(func(e: Dictionary) -> String: return e["id"])

func test_reference() -> void:
	var original := fixture()
	var rules := ArchiveRules.new(CampusData.archive())
	var new_deaths := ["snow_weather", "frost_weather", "fog_weather"] + CarChaseRules.DEATHS + ["snowman"]
	var new_cuts := ["end:jump", "end:boss_true"]
	for group: String in ["deaths", "cuts"]:
		var number := 0
		for entry: Dictionary in rules.catalogue[group]:
			number += 1
			check(entry.get("no") == number and entry.has("cut") == (group == "cuts"), "number and type for " + entry.id)
	for source: String in new_deaths + ["whiteout"]:
		rules.restore(null)
		check(rules.record(source, "grip", false, false, null, 123456) == source, "first real death is recorded: " + source)
		var saved := rules.state.duplicate(true)
		rules.restore(saved)
		check(rules.is_open(rules.entries[source]) and rules.state.count[source] == 1, "record survives reload: " + source)
	for sample: Dictionary in original["migrations"]:
		rules.restore(null)
		rules.migrate(sample["log"])
		check(same_json(rules.state,sample["state"]),"original once-only archive migration")
		check(same_json(ids(rules.visible("deaths")),sample["visible"] + new_deaths),"original secret death visibility")
		var snapshot := rules.state.duplicate(true)
		rules.migrate({"sources":{"san":100},"counts":{"san":100}})
		check(same_json(rules.state,snapshot),"later debug logs never reimport")
	for sample: Dictionary in original["deaths"]:
		rules.restore(null)
		rules.migrate({})
		var first := rules.record(sample["source"],sample["fx"],sample["debug"],sample["replay"],sample["ctx"],123456)
		var second := rules.record(sample["source"],sample["fx"],sample["debug"],sample["replay"],sample["ctx"],123456)
		check(first == str(sample["first"] if sample["first"] != null else "") and second == str(sample["second"] if sample["second"] != null else "") and same_json(rules.state,sample["state"]),"original real/developer/replay archive record "+str(sample["source"]))
	rules.restore(null)
	rules.migrate({})
	check(same_json(ids(rules.visible("deaths")),original["before"]["deaths"] + new_deaths) and same_json(ids(rules.visible("cuts")),original["before"]["cuts"]),"unopened archive keeps previous entries and appends public deaths")
	check(not rules.mark_seen("cut:void_in",true) and rules.mark_seen("cut:void_in") and not rules.mark_seen("cut:void_in"),"maze cut marks once only outside replay")
	var locked := rules.locked(original["ends"], original["opening"])
	var additions := [EntranceExam.CAUGHT_SOURCE, "whiteout"] + new_deaths + new_cuts
	check(same_json(rules.state, original["seen"]) and additions.all(func(id: String) -> bool: return locked.has(id))
		and same_json(locked.filter(func(id: String) -> bool: return not additions.has(id)), original["locked"] + ["end:false_normal"]),
		"new archive entries extend the legacy unlock list while the retired paper ending stays out")
	check(ids(rules.visible("cuts", {"face": 1, "facePaper": 1})).has("end:facePaper") and not rules.real(rules.entries["end:face"], {"face": 1, "facePaper": 1}, false), "historic paper replays still open without unlocking the electronic ending")
	rules.grant(rules.locked())
	check(rules.state["unlocked"].is_empty() and rules.state["count"].is_empty() and rules.locked().is_empty(),"direct unlock never fabricates a death, first timestamp or ending")
	var raw := rules.state.duplicate(true)
	raw["unlocked"]["unknown"] = true
	raw["granted"]["x.bad key"] = 1
	raw["granted"]["x.valid-rule"] = 1
	raw["seen"]["end:car"] = 1
	rules.restore(raw)
	check(not rules.state["unlocked"].has("unknown") and not rules.state["granted"].has("x.bad key") and rules.state["granted"].has("x.valid-rule") and not rules.state["seen"].has("end:car"),"unknown record IDs are discarded without remapping")

func files(dir: String) -> Dictionary:
	var out := {}
	for file: String in DirAccess.get_files_at(dir): out[file] = FileAccess.get_file_as_bytes(dir.path_join(file))
	for child: String in DirAccess.get_directories_at(dir): out[child] = files(dir.path_join(child))
	return out

func ready_for_replay(flow: ArchiveFlow) -> void:
	var cover := flow.app.ui.loading_screen
	for frame in 1200:
		if not flow.preparing(): break
		await _frames(1)
	check(not flow.preparing() and flow.active() and flow.stage.on,"replay starts after preparation")
	check(flow.stage.drawn and not flow.stage.covered and not flow.stage.audio.holding_cues,
		"only a completed draw hands the first shot to the player")
	check(not is_instance_valid(cover) or not cover.is_visible_in_tree(),
		"no loading footer or oil overlay obscures the first playable archive frame")


func test_app() -> void:
	var app: GameApp = APP.instantiate()
	app.saves = SaveStore.new(_test_path.get_base_dir()+"/archive/slot.json")
	app.settings = GameSettings.new(_test_path.get_base_dir()+"/archive-settings.json")
	root.add_child(app)
	await _frames(2)
	app.wuda_roll = func() -> float: return 1
	app.start_new_game("hard","none")
	app.set_physics_process(false)
	app.player.set_physics_process(false)
	var flow := app.archive_flow
	app.items().add("elixir")
	app.kill("protected","grip","patrol")
	check(not app.story().dead and flow.rules.state["unlocked"].is_empty(),"protection runs before archive record")
	app.kill("real","grip","patrol")
	check(flow.rules.state["count"].get("patrol",0) == 1,"real death records its source, not generic grip effect")
	app.debug_flow.revive()
	app._toggle_debug()
	app.kill("debug","vignette","san")
	check(not flow.rules.state["unlocked"].has("san"),"visible developer panel blocks actual death archive")
	app.debug_flow.revive()
	app.debug_panel.dismiss()
	app.kill("real after panel","vignette","san")
	check(flow.rules.state["count"].get("san",0) == 1 and not app.runscore().trusted,"archive experiences follow original current-context rule separately from sticky achievement trust")
	app.debug_flow.revive()
	app.save_game()
	app.return_to_menu()
	flow.open()
	await _frames(4)
	check(Rect2(Vector2.ZERO,root.get_visible_rect().size).encloses(app.ui.ach_panel.get_global_rect()),"first archive opening is inside the viewport after layout")
	check(not flow.play("cut:opening") and not flow.play("end:face"),"unseen opening and ending cannot be replayed")
	var real: Dictionary = flow.rules.state["unlocked"].duplicate(true)
	flow.unlock_all()
	check(same_json(real,flow.rules.state["unlocked"]) and app._read_side("ends.json") == null,"unlock-all cannot invent played deaths or completed endings")
	check(not flow.play("end:facePaper"), "a new profile cannot unlock the retired ending")
	app._write_side("ends.json", {"face": 1, "facePaper": 1})
	var motion := app.settings.get_int("camera_motion")
	var shake := app.settings.get_int("shake")
	app.settings.set_value("shake",1)
	app.settings.set_value("camera_motion",40)
	var original_files := files(app.saves.path.get_base_dir())
	var original_pose := app.player.capture_pose().duplicate(true)
	var original_audio := app.audio._rng.state
	flow._select_entry("patrol")
	check(flow._preview == null,"focus changes never synchronously load a shot")
	flow._read_after = 0
	flow._select_entry("patrol")
	check(flow._preview != null and not flow.active() and flow.stage == null,"a settled selection can only warm resources")
	flow._select_entry("end:car")
	app.ui.ach_panel.hide()
	flow._preview_selection()
	check(flow._preview == null and not flow.is_processing(),"closing the list stops speculative reading")
	flow.open()
	flow._select_entry("patrol")
	flow._read_after = 0
	flow._select_entry("patrol")
	flow._notification(Node.NOTIFICATION_OS_MEMORY_WARNING)
	check(flow._preview == null and flow._selection.is_empty(),"memory pressure clears the archive selection")
	flow._select_entry("patrol")
	flow._read_after = 0
	flow._select_entry("patrol")
	var selected := flow._preview
	check(flow.play("patrol") and flow.preparing() and app.ui.loading() and not flow.stage.on,
		"replay acknowledges input before the stage clock starts")
	check(flow._pending == selected and flow._preview == null,"a validated click adopts the selected read")
	check(not flow.play("patrol"),"repeated clicks do not start another load")
	await _frames(1)
	var abandoned := flow.stage
	app.ui.loading_screen.leave_requested.emit()
	await _frames(2)
	check(not flow.active() and not app.ui.loading() and not is_instance_valid(abandoned) and app.ui.ach_panel.visible,
		"leaving a partially prepared replay restores the archive")
	check(flow.play("end:car"),"start a replay with an immediate sound cue")
	for frame in 1200:
		if flow.stage.on: break
		await process_frame
	var first := flow.stage
	check(flow.preparing() and app.ui.loading() and first.covered and first.on and first.elapsed == 0.
		and not first._skip.visible and not first.can_process() and not first.cut.can_process()
		and first.audio.played.is_empty(), "the hidden first shot cannot advance, play sound or intercept the cancel button")
	app.ui.loading_screen.leave_requested.emit()
	check(flow.play("patrol"),"a replacement may start while the cancelled first shot is being disposed")
	await ready_for_replay(flow)
	check(not is_instance_valid(first) and flow.stage.death.fx=="patrol","the previous draw cannot reveal the replacement")
	flow.stop(true)
	await _frames(2)
	var art := preload("res://tests/suites/archive_art.gd").new(_runner)
	var list := flow.rules.entries.values()
	list.append(ArchiveFlow.KNOCK)
	for entry: Dictionary in list:
		print("ARCHIVE: ",entry["id"])
		check(flow.play(entry["id"]),"unlocked entry starts: "+String(entry["id"]))
		await ready_for_replay(flow)
		if not flow.active(): continue
		var stage := flow.stage
		if entry.get("cut","") in ["jump","boss_true","false_normal","inception","knife"]:
			check(not stage.router.world_instance().has_node("Model"), "private sets do not build a second campus")
		if entry.get("cut","") in ["portal","dismissal","cyber","international","face"] and entry.id!="end:facePaper":
			check(stage.router.world_instance().has_node("Model"), "on-site cameras keep their actual backdrop")
		if entry.get("cut","")=="car":
			check(stage.router.warm("out"),"the road is ready before the camera leaves the garage")
			check(stage.audio.played.count("scene.engine")==1,"the initial engine cue survives the handoff exactly once")
		if entry["id"]=="end:face":
			var gate := stage.cut as EndingCut
			check(stage.player.view_motion.shake_enabled and is_equal_approx(stage.player.view_motion.shake_strength,.4)
				and gate!=null and gate._west!=null and is_equal_approx(gate._west.motion,.4),
				"archive west-gate steps use the live camera motion percentage")
		stage.set_process(false)
		if is_instance_valid(stage.cut):
			stage.cut.set_process(false)
			art.inspect_cut(stage.cut)
		check(app.session == null and app.router.world_instance() == null and stage.player != app.player,"isolated archive world and player: "+String(entry["id"]))
		if stage.death != null:
			var backdrop := stage.router.world_instance() as CampusWorld
			var expected:=DeathCG.resolve(String(entry["id"]),String(entry["fx"]))
			var onsite := DeathSceneCatalog.uses_live_world(expected)
			check(backdrop!=null and backdrop.lighting!=null and backdrop.has_node("Model")==onsite and backdrop.has_node("Collision")==onsite and (stage.death.shots is DeathInPlace)==onsite,"archive loads the real death site and geometry only for a visible campus scene: "+String(entry.id))
			check(stage.death.fx==expected and is_equal_approx(stage.duration,DeathCG.duration(expected,0)),"archive uses the same source and duration as live death: "+String(entry["id"]))
			for t: float in [.2,.55,.85]: stage.death.update(stage.duration*t)
			art.inspect_death(stage.death)
		elif stage.cut is MazeCut:
			for k: float in [.2,.5,.85]: stage.cut.apply_frame(k)
		else:
			for _i in 3: stage.cut.tick(1.0)
		await _frames(2)
		flow.stop(true)
		await _frames(2)
		check(not flow.active() and app.ui.menu.visible and app.ui.ach_panel.visible and same_json(app.player.capture_pose(),original_pose),"every replay exit restores menu without touching live camera: "+String(entry["id"]))
		check(files(app.saves.path.get_base_dir()) == original_files and app.audio._rng.state == original_audio,"replay leaves every side file, slot and gameplay audio RNG unchanged: "+String(entry["id"]))
	app.settings.set_value("camera_motion",motion)
	app.settings.set_value("shake",shake)
	flow.open("结算")
	for grade: Dictionary in ScoreRules.GRADES:
		var id := "x.grade."+String(grade["g"])
		check(flow.play(id),"directly granted grade preview opens "+id)
		check(app.ui.results_panel.current["source"]=="archive" and app.ui.results_panel.current["grade"]==grade["g"],"unearned grade uses isolated sample "+id)
		app.ui.results_panel.back_pressed.emit()
		check(not flow.active() and app.ui.ach_panel.visible,"grade back button restores archive")
		check(not app.ui.results_panel.hero.is_processing(),"closing a grade cancels its delayed reveal sound")
	check(files(app.saves.path.get_base_dir())==original_files,"grade previews never add a clear, grade or replay record")
	var earned := ScoreRules.sample_meta("A","face")
	earned["source"]="play"
	var real_id := app.runs().add(earned)
	check(flow.play("x.grade.A") and app.ui.results_panel.current["id"]==real_id,"earned grade opens the real best clear rather than a sample")
	app.ui.results_panel.back_pressed.emit()
	flow.open("死亡")
	check(flow.play("patrol"),"replay starts for skip lifecycle")
	await ready_for_replay(flow)
	flow.stage.elapsed = .5
	var key := InputEventKey.new()
	key.physical_keycode = KEY_ESCAPE
	key.pressed = true
	Input.parse_input_event(key)
	await _frames(2)
	key.pressed = false
	Input.parse_input_event(key)
	check(not flow.active() and app.ui.ach_panel.visible,"actual Escape stops replay and reopens archive")
	flow.play("cut:void_out")
	var stage := flow.stage
	app.start_new_game("hard","none")
	await _frames(2)
	check(not flow.active() and not is_instance_valid(stage) and app.session != null and app.session.world_id == "teach1","new game cancels an unfinished exit without applying its transfer")
	flow.open()
	check(not flow.play("patrol"),"live run cannot be replaced by archive replay")
	app.return_to_menu()
	flow.open("结算")
	flow.play("x.grade.SSS")
	app.return_to_menu()
	check(not flow.active() and not app.ui.results_panel.visible,"menu/new-session boundary clears archive grade page")
	for value: String in ["1","xu"]:
		var marker:=FileAccess.open(app.saves.side_path("opening_seen"),FileAccess.WRITE)
		marker.store_string(value)
		marker.close()
		flow.open("演出")
		check(flow.play("cut:opening"),"recorded opening can be replayed from the menu")
		await ready_for_replay(flow)
		var replay:=flow.stage.cut as OpeningCut
		check(replay._me.character==StudentCast.resolve(value) and flow.stage.player.seated,"archive restores the selected character and seat, including legacy markers")
		var chair := SchoolModule.new(CampusData.rooms(),{},CampusData.campus())
		var at: Array = chair.start_seated("teach1").position
		check(replay._me.position.is_equal_approx(Vector3(at[0],0,at[2])) and replay._classroom._card_text.text==OpeningStory.student_name(value),
			"replay uses the actual desk and a matching name card even with a legacy marker")
		replay._apply(.83)
		check(not replay._me.visible and is_zero_approx(angle_difference(replay.cam.rotation.y, replay._seat_yaw)), "the first-person replay wakes facing the classroom from the player's seat")
		flow.stop(false)
		await _frames(1)
	app.queue_free()
	await _frames(3)
	CampusData.clear_caches()
