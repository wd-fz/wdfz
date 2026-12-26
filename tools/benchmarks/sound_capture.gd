extends SceneTree
## Record the real Master bus. The PCM sample clock drives the same inputs on both
## revisions, independently of rendering speed. See pictures/声音重做/场景衔接/.
const UI := preload("res://game/presentation/ui/game_ui.tscn")
const ROAD := "res://game/presentation/audio/drive_sounds.gd"
const HZ := 60
const TAKE := 132
var capture := AudioEffectCapture.new()
var directory: String
var rate: int


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not args[0].is_absolute_path() or DirAccess.make_dir_recursive_absolute(args[0]) != OK:
		push_error("Pass an absolute output directory after --")
		quit(1)
		return
	directory = args[0]
	rate = int(AudioServer.get_mix_rate())
	capture.buffer_length = 2.0
	var ok := await _drive()
	if ok:
		var settings := GameSettings.new("user://sound-bench-%d/settings.json" % Time.get_ticks_usec())
		settings.set_value("vol", 100)
		settings.set_value("quality", 0)
		var ui: GameUI = UI.instantiate()
		root.add_child(ui)
		await process_frame
		var rules := ArchiveRules.new(CampusData.archive())
		for pair: Array in [["an:rain", "rain"], ["drive_crash", "crash"], ["liftdoor", "short"]]:
			ok = await _replay(rules.entries.get(pair[0], {}), pair[1], settings, ui)
			if not ok: break
		ui.queue_free()
		await process_frame
	AudioServer.remove_bus_effect(0, AudioServer.get_bus_effect_count(0) - 1)
	quit(0 if ok else 1)


func _drive() -> bool:
	var ear := Camera3D.new()
	root.add_child(ear)
	ear.make_current()
	var fx := AudioFx.new()
	root.add_child(fx)
	fx.volume = 1.0
	# AudioFx installs the compressor and limiter on first use. Capture after both.
	AudioServer.add_bus_effect(0, capture)
	var d := CarChaseRules.new_state()
	d.merge({"speed": 24.0, "hp": 3, "incidents": {"active": {}}}, true)
	# The old GameApp only adjusted pitch and pursuit. No artificial cue
	# is added for a road event missing from that revision.
	var road: Variant = load(ROAD).new() if ResourceLoader.exists(ROAD) else null
	var step := func(frame: int) -> void:
		match frame:
			0: fx.play("scene.engine", {"owner": "car_engine", "loop": true})
			240: d.incidents.active = {"kind": "skid"}
			270: d.steering = 1.0
			300: d.steering = 0.0
			330: d.incidents.active = {}
			360: d.merge({"x": 3.0, "scraping": true, "hp": 2}, true)
			420: d.scraping = false
			450: d.incidents.active = {"kind": "rough"}
			510: d.incidents.active = {}
			540: d.merge({"speed": 8.0, "hp": 1}, true)
		var pace := float(d.speed) / CarChaseRules.MAX_SPEED
		if road != null:
			road.step(fx, d, 1.0 / HZ)
			fx.update(1.0 / HZ, {"road": pace})
		else:
			fx.call("set_owned_pitch", "car_engine", lerpf(1.0, 2.2, pace))
		fx.drive_pursuit(1.0 / HZ, 0.85 if frame >= 120 and frame < 240 else 0.0, 1.0)
	var ok := await _record("drive", fx, 11.0, step)
	fx.queue_free()
	ear.queue_free()
	await process_frame
	return ok


func _replay(entry: Dictionary, clip: String, settings: GameSettings, ui: GameUI) -> bool:
	if entry.is_empty() or entry.get("secret", false):
		push_error("Expected a public replay: " + clip)
		return false
	var stage := ArchiveStage.new()
	root.add_child(stage)
	stage.covered = true
	var maps: Array[WorldDefinition] = [load("res://content/worlds/campus/%s.tres" % ArchiveStage.location(entry))]
	var error := stage.begin(entry, maps, ui, settings)
	stage.set_process(false)
	if not error.is_empty() or not stage.drawn or not is_instance_valid(stage.death):
		push_error("Cannot prepare headless replay %s: %s" % [clip, error])
		stage.queue_free()
		return false
	# Replays always use the long cut. Borrow the same site and listener for a
	# third live death, discarding all queued sounds from the unshown long cut.
	if clip == "short":
		var cause := stage.death.fx
		stage.death.finish()
		stage.death.free()
		stage.audio.stop_all()
		stage.death = DeathCG.new()
		stage.add_child(stage.death)
		stage.death.audio = stage.audio
		stage.death.options = settings
		stage.death.begin_live(cause, stage.player, stage.router.world_instance(), ui, stage.duration,
				false, DeathSceneCatalog.variant_for(cause, 3))
		stage.duration = stage.death.dur
	var step := func(frame: int) -> void:
		if frame == 0: stage.reveal()
		else: stage._process(1.0 / HZ)
	var ok := await _record(clip, stage.audio, stage.duration + 0.25, step)
	stage.cancel()
	stage.queue_free()
	await process_frame
	return ok


func _record(clip: String, fx: AudioFx, seconds: float, step: Callable) -> bool:
	await create_timer(0.5).timeout
	seed(TAKE)
	fx._rng.seed = TAKE
	fx.played.clear()
	capture.clear_buffer()
	var lost := capture.get_discarded_frames()
	var samples := PackedVector2Array()
	var cues := []
	var target := roundi(seconds * rate)
	var frame := 0
	var deadline := Time.get_ticks_msec() + int(3000 * seconds)
	while samples.size() < target:
		if Time.get_ticks_msec() > deadline or capture.get_discarded_frames() != lost:
			push_error("Master stalled or dropped frames during " + clip)
			return false
		while frame * rate <= samples.size() * HZ:
			step.call(frame)
			for id: String in fx.played: cues.append([frame, id])
			fx.played.clear()
			frame += 1
		await process_frame
		var n := mini(target - samples.size(), capture.get_frames_available())
		if n > 0: samples.append_array(capture.get_buffer(n))
	var pcm := FileAccess.open(directory.path_join(clip + ".f32le"), FileAccess.WRITE)
	var log_file := FileAccess.open(directory.path_join(clip + ".json"), FileAccess.WRITE)
	if pcm == null or log_file == null or cues.is_empty(): return false
	pcm.store_buffer(samples.to_byte_array())
	log_file.store_line(JSON.stringify({"rate": rate, "frames": target, "hz": HZ, "cues": cues}))
	print(clip, " ", rate, " Hz, ", target, " frames, ", cues)
	return pcm.get_error() == OK and log_file.get_error() == OK
