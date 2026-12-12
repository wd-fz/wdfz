extends "res://tests/support/test_suite.gd"


func test_extension() -> void:
	var app := APP.instantiate() as GameApp
	app.saves = SaveStore.new(_test_path.get_base_dir().path_join("campus-extension/slot.json"))
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	app.settings.set_value("quality", 0)
	root.add_child(app)
	await _frames(3)
	var pack := {
		"format": CampusExtensionModule.FORMAT, "api": 1, "id": "evening_notice",
		"name": "晚间便签", "version": "1.0.0", "requires": ["campus.world"],
		"on_enter": {
			"teach1": {"text": "走廊里有一张晚间便签。"},
			"admin1": {"text": "值班簿还摊在桌上。", "once": false},
		},
	}
	var profile := SaveStore.new(app.saves.side_path("campus_extension.json"))
	if DisplayServer.get_name() == "headless":
		check(app.campus_extension.install(JSON.stringify(pack)).is_empty(), "a valid portable campus extension installs")
	else:
		var clipboard := DisplayServer.clipboard_get()
		DisplayServer.clipboard_set(JSON.stringify(pack))
		app.rules_dlc_flow.menu()
		app._choice_made(3)
		app._choice_made(0)
		check(profile.exists() and app.ui.choice_open(), "clipboard import through the rendered game menu installs the extension")
		DisplayServer.clipboard_set(clipboard)
	check(profile.read().data.enabled == false, "importing waits for the player to enable the extension")
	var invalid := pack.duplicate(true)
	invalid.api = 2
	check(not app.campus_extension.install(JSON.stringify(invalid)).is_empty(), "an unknown extension interface is rejected")
	invalid = pack.duplicate(true)
	invalid.requires = ["module.unknown"]
	check(not app.campus_extension.install(JSON.stringify(invalid)).is_empty()
		and profile.read().data.manifest.id == pack.id, "missing dependency does not replace the installed extension")
	app.rules_dlc_flow.menu()
	app._choice_made(3)
	check(app.ui.choice_open() and app.ui._choice_text.text.begins_with("校园扩展"), "the actual DLC menu opens extension management")
	app._choice_made(1)
	check(profile.read().data.enabled == true, "the extension management button enables the next local run")
	check(app.start_new_game(), "the normal new game entry uses the enabled extension")
	var module := app.session.modules.get_module(CampusExtensionModule.MODULE_ID) as CampusExtensionModule
	check(not app.runscore().trusted and app.ui._last_notice == pack.on_enter.teach1.text,
		"the opening notice is visible and the extension run is unrated")
	check(module.enter("teach1").is_empty(), "the one-off entry notice is consumed")
	check(app.travel("admin1", app.campus().default_spawn("admin1"), false).is_empty()
		and app.ui._last_notice == pack.on_enter.admin1.text, "the actual router delivers an extension notice on entry")
	check(module.enter("admin1") == pack.on_enter.admin1.text, "repeatable entry notices remain available")
	var snapshot := app.session.capture(app.player.capture_pose())
	check(app.session.validate(snapshot, app.router.known_ids()).is_empty(), "valid extension state saves with the run")
	var forged := snapshot.duplicate(true)
	forged.modules["progress.score"].data.trusted = true
	check(not app.session.validate(forged, app.router.known_ids()).is_empty(), "a saved extension run cannot be rated")
	invalid = snapshot.duplicate(true)
	invalid.modules[String(CampusExtensionModule.MODULE_ID)].version += 1
	check(not app.session.validate(invalid, app.router.known_ids()).is_empty(), "unknown persisted module version is rejected")
	check(app.saves.write(snapshot).is_empty(), "the active extension run is written through SaveStore")
	app.campus_extension.menu()
	app._choice_made(2)
	check(profile.read().data.is_empty() and module.manifest.id == pack.id, "removing the installed extension leaves the current run intact")
	app.load_game()
	await _frames(3)
	module = app.session.modules.get_module(CampusExtensionModule.MODULE_ID) as CampusExtensionModule
	check(module.manifest.id == pack.id and module.enter("teach1").is_empty()
		and not app.runscore().trusted, "Continue restores the saved manifest and seen state after uninstalling")
	check(app.start_new_game(), "uninstalling allows a fresh ordinary game")
	module = app.session.modules.get_module(CampusExtensionModule.MODULE_ID) as CampusExtensionModule
	check(module.manifest.is_empty() and app.runscore().trusted, "a new ordinary run restores normal scoring")
	check(profile.write({"manifest": pack, "enabled": true}).is_empty(), "an enabled local extension remains available for ordinary solo play")
	app.speedrun.arm("easy")
	check(app.start_new_game(), "a speedrun still starts with a local extension enabled")
	module = app.session.modules.get_module(CampusExtensionModule.MODULE_ID) as CampusExtensionModule
	check(module.manifest.is_empty(), "speedruns leave the local extension dormant")
	app.queue_free()
	await _frames(2)
