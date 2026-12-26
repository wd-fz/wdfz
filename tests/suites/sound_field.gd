extends "res://tests/support/test_suite.gd"
## Where sounds are, what stands between, and which gesture makes which noise.

const AUDIO := "res://assets/audio/"


func _ear(at: Vector3 = Vector3.ZERO) -> Camera3D:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.global_position = at
	camera.make_current()
	return camera


func _wall(size: Vector3, at: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	root.add_child(body)
	body.global_position = at
	return body


func _last(audio: AudioFx) -> AudioStreamPlayer3D:
	return audio._pool3[posmod(audio._next3 - 1, AudioFx.POOL_3D)]


func _pair(voice: AudioStreamPlayer3D) -> AudioEffectChorus:
	return AudioServer.get_bus_effect(AudioServer.get_bus_index(voice.bus), 0)


## By how much the left ear hears a voice later than the right one, in ms.
func _late(voice: AudioStreamPlayer3D) -> float:
	return _pair(voice).get_voice_delay_ms(0) - _pair(voice).get_voice_delay_ms(1)


## The index, the files and the names the code asks for agree.
func test_bank() -> void:
	var audio := AudioFx.new()
	root.add_child(audio)
	var index: Dictionary = audio._index
	var missing: Array = []
	var looping: Array = []
	var named := {}
	for id: String in index["sfx"]:
		var d: Dictionary = index["sfx"][id]
		var files: Array = d["files"].duplicate()
		for take: Dictionary in d["files"]: files.append_array((take.get("tails", {}) as Dictionary).values())
		for f: Dictionary in files:
			named[f["file"]] = true
	for name: String in index["beds"]:
		var stream := audio._stream("beds/" + name + ".ogg", true) as AudioStreamOggVorbis
		if stream == null or not stream.loop or absf(stream.get_length() - float(index["beds"][name]["len"])) > 0.03: looping.append(name)
	for b: Dictionary in index["bell_tails"]:
		for f: Dictionary in b["files"]: named[f["file"]] = true
	for f: String in named:              # an import that failed still exists; only loading tells
		var stream := ResourceLoader.load(AUDIO + "sfx/" + f, "", ResourceLoader.CACHE_MODE_IGNORE) as AudioStreamOggVorbis
		if stream == null or stream.get_length() <= 0.0: missing.append(f)
	check(missing.is_empty(), "every take and tail in the index loads: %s" % [missing])
	check(looping.is_empty(), "every bed loads as a loop of its length: %s" % [looping])
	var stray: Array = []
	for f: String in ResourceLoader.list_directory(AUDIO + "sfx"):
		if f.ends_with(".ogg") and not named.has(f): stray.append(f)
	check(stray.is_empty(), "no recording is left over from an older bank: %s" % [stray])
	var asked: Array = AudioFx.STINGERS + AudioFx.LEGACY.values() + ["ui.beep", "threat.deep", "music.box", Foley.LOCKED[0]] + Foley.GESTURES.values()
	for list: Array in AudioFx.SETTLING.values() + Foley.TURNS.values(): asked.append_array(list)
	for stuff: String in ["paper", "metal", "glass", "cloth", "wrap", "hard"]: asked.append_array(["take." + stuff, "drop." + stuff])
	check(asked.all(func(id: String) -> bool: return id.is_empty() or audio.has(id)), "every name the player and the hands ask for has a sound")
	var beds: Array = ["lamp", "lift", "brolly", "rain_in", "insects", "engine"]
	for list: Array in AudioFx.AROUND.values(): beds.append_array(list)
	check(beds.all(func(name: String) -> bool: return index["beds"].has(name)), "every standing loop is in the bank")
	audio.queue_free()
	await _frames(1)


## A sound keeps its place in the world while the head turns.
func test_direction() -> void:
	var before := root.get_camera_3d()
	var camera := _ear()
	var audio := AudioFx.new()
	root.add_child(audio)
	for side: Array in [[Vector3(6, 0, 0), "right"], [Vector3(-6, 0, 0), "left"], [Vector3(0, 0, -6), "ahead"]]:
		audio.play("world.pipe", {"pos": side[0], "world_pos": true})
		var late := _late(_last(audio))
		check(late > 0.5 if side[1] == "right" else (late < -0.5 if side[1] == "left" else late == 0.0), "a sound to the %s reaches the nearer ear first (by %.2f ms)" % [side[1], late])
		var top := func(ear: int) -> float: return _pair(_last(audio)).get_voice_cutoff_hz(ear)
		check((top.call(0) < 2500.0) == (side[1] == "right") and (top.call(1) < 2500.0) == (side[1] == "left"), "and only the other one without its top")
	check(_pair(_last(audio)).get_voice_pan(0) == -1.0 and _pair(_last(audio)).get_voice_depth_ms(0) == 0.0, "the first of the two is the left ear, and it does not waver")
	audio.play("dread.hum", {"bearing": PI * 0.5, "metres": 10.0})
	var voice := _last(audio)
	var spot := voice.global_position
	check(spot.distance_to(Vector3(10, 0, 0)) < 0.01, "a bearing is a direction from the eyes, clockwise")
	var bus := voice.bus
	var was := _late(voice)
	var leap := 0.0
	for i in 60:
		camera.rotation.y += PI / 60.0
		audio._process(0.0)
		leap = maxf(leap, absf(_late(voice) - was))
		was = _late(voice)
	check(voice.playing and voice.global_position.is_equal_approx(spot) and was < -0.5, "turning round leaves it where it was: now it is on the other side")
	check(voice.bus == bus and leap < 0.06, "it stays on its bus while the ears turn, or the engine clicks (%.3f ms at a time)" % leap)
	check(audio._pool3.all(func(other: AudioStreamPlayer3D) -> bool: return other == voice or other.bus != bus), "and the ears are its own")
	camera.rotation.y = PI * 0.5
	audio._process(0.0)
	var behind := voice.attenuation_filter_db
	camera.rotation.y = -PI * 0.5
	audio._process(0.0)
	check(behind < voice.attenuation_filter_db - 0.5, "the same sound is duller from behind than from ahead")
	camera.rotation.y = 0.0
	audio.play("dread.knock", {"place": {"pan": 0.45, "behind": true, "muffled": false, "m": 8.0}})
	var knock := _last(audio).global_position
	check(knock.x > 1.0 and knock.z > 1.0 and absf(knock.length() - 8.0) < 0.01, "a place behind and to the right is behind and to the right, at its distance")
	audio.play("dread.run", {"bearing": 0.4, "metres": 12.0})
	var runner := _last(audio)
	var from := runner.global_position
	audio._process(0.5)
	check(absf(from.distance_to(runner.global_position) - 0.5 * float(AudioFx.MOVES["dread.run"])) < 0.05, "running feet cross the place while they are heard")
	audio.play("threat.crowd", {"bearing": 1.0})
	check((audio._pool[posmod(audio._next - 1, AudioFx.POOL)] as AudioStreamPlayer).playing, "a take that already has its own directions is not turned into a point")
	audio.stop_all()
	audio.queue_free()
	camera.queue_free()
	if is_instance_valid(before): before.make_current()
	await _frames(2)


## Walls take the top and some of the level; a corridor answers longer than a classroom; a locker shuts all of it out.
func test_walls() -> void:
	var before := root.get_camera_3d()
	var far := Vector3(900, 0, 900)
	var camera := _ear(far)
	var wall := _wall(Vector3(12, 4, 0.2), far + Vector3(0, 0, -3))
	await _frames(2)
	var world := camera.get_world_3d()
	check(SoundField.walls(world, far, far + Vector3(0, 0, -8)) == 1.0 and SoundField.walls(world, far, far + Vector3(0, 0, 8)) == 0.0, "a wall is between or it is not")
	var edge := SoundField.walls(world, far + Vector3(6.2, 0, 0), far + Vector3(6.2, 0, -8))
	check(edge > 0.0 and edge < 1.0, "past the edge of a wall it is half open")
	var audio := AudioFx.new()
	root.add_child(audio)
	audio.play("dread.steps", {"pos": far + Vector3(0, 0, 8), "world_pos": true})
	var open := _last(audio)
	audio.play("dread.steps", {"pos": far + Vector3(0, 0, -8), "world_pos": true})
	var shut := _last(audio)
	check(float(shut.get_meta(&"shut")) > 0.8 and float(open.get_meta(&"shut")) == 0.0 and shut.unit_size < open.unit_size * 0.7
		and shut.attenuation_filter_db < open.attenuation_filter_db - 4.0 and shut.attenuation_filter_cutoff_hz < 1500.0, "behind the wall it is quieter and only the low end is left")
	var room := [wall]
	for side: Array in [[Vector3(12, 4, 0.2), Vector3(0, 0, 3)], [Vector3(0.2, 4, 12), Vector3(5, 0, 0)], [Vector3(0.2, 4, 12), Vector3(-5, 0, 0)]]: room.append(_wall(side[0], far + side[1]))
	await _frames(2)
	var reach := SoundField.reach(world, far)
	check(reach > 4.0 and reach < 8.0, "the longest look in a closed room is its size (%.1f m)" % reach)
	var ctx := {"scene": "teach1", "out": false, "san": 100.0, "surface": "tile"}
	audio.stop_all()
	audio.update(0.5, ctx)
	check(audio._space == "room", "a closed room of ten metres is a classroom")
	audio.step_on("tile")
	check(_last(audio).has_meta(&"tail"), "a step in it is answered")
	for body: Node in room.slice(1): body.queue_free()
	var long := [_wall(Vector3(0.2, 4, 60), far + Vector3(5, 0, 0)), _wall(Vector3(0.2, 4, 60), far + Vector3(-5, 0, 0)), _wall(Vector3(12, 4, 0.2), far + Vector3(0, 0, 20))]
	await _frames(2)
	audio.update(0.5, ctx)
	check(audio._space == "hall", "twenty metres down the same floor is the corridor")
	audio.step_on("tile")
	var tail := _last(audio).get_meta(&"tail") as AudioStreamPlayer
	check(tail != null and tail.playing and tail.stream.resource_path.contains(".hall"), "and the corridor's own tail answers the step")
	var beds := AudioServer.get_bus_index("Beds")
	check(not AudioServer.is_bus_effect_enabled(beds, 0), "out in the open the air is not filtered")
	ctx["hiding"] = true
	for i in 6: audio.update(0.1, ctx)
	check(audio._space == "locker" and AudioServer.is_bus_effect_enabled(beds, 0) and (AudioServer.get_bus_effect(beds, 0) as AudioEffectLowPassFilter).cutoff_hz < 1000.0, "inside a locker the building is behind steel")
	ctx["hiding"] = false
	for i in 6: audio.update(0.1, ctx)
	check(not AudioServer.is_bus_effect_enabled(beds, 0), "stepping out opens it again")
	audio.stop_all()
	audio.queue_free()
	camera.queue_free()
	for body: Node in long + [wall]: body.queue_free()
	if is_instance_valid(before): before.make_current()
	await _frames(2)


## What the engine makes of a voice `metres` away.
func _heard(voice: AudioStreamPlayer3D, metres: float) -> float:
	return minf(voice.volume_db + linear_to_db(float(voice.get_meta(&"unit")) / metres), voice.max_db)


## Somebody coming closer can be heard to come closer, and a warning comes through the wind.
func test_warning() -> void:
	var before := root.get_camera_3d()
	var camera := _ear()
	var audio := AudioFx.new()
	root.add_child(audio)
	audio.step_on("tile", 1.5, {"pos": Vector3(0, 0, -5), "world_pos": true})
	var feet := _last(audio)
	var rise: Array[float] = []
	for metres: float in [16.0, 8.0, 5.0, 3.5, 2.6]: rise.append(_heard(feet, metres))
	check(range(1, rise.size()).all(func(i: int) -> bool: return rise[i] > rise[i - 1] + 2.0), "every stretch closer is louder, down to arm's length (%s)" % [rise])
	check(is_equal_approx(_heard(feet, 0.5) - _heard(feet, 5.0), AudioFx.NEAR_DB), "but never more than that much louder")
	audio.play("world.pipe", {"pos": Vector3(0, 0, -5), "world_pos": true})
	check(is_equal_approx(_heard(_last(audio), 0.5), _heard(_last(audio), 5.0)), "a thing one stands next to is not amplified")
	var heard := {}
	for space: String in ["hall", "out"]:
		audio._space = space
		for id: String in ["dread.door", "threat.breath", "world.pipe"]:
			audio._rng.seed = 7
			audio.play(id, {"k": 0.22, "place": {"pan": 0.3, "behind": false, "muffled": false, "m": 18.0}} if id != "world.pipe" else {"k": 0.22, "bearing": 0.3})
			heard[space + id] = _last(audio).volume_db
	var lift := linear_to_db(AudioFx.OPEN_AIR)
	check(is_equal_approx(heard["outdread.door"] - heard["halldread.door"], lift) and is_equal_approx(heard["outthreat.breath"] - heard["hallthreat.breath"], lift), "outdoors a warning is lifted over the wind")
	check(is_equal_approx(heard["outworld.pipe"], heard["hallworld.pipe"]), "and the scenery is not")
	audio.stop_all()
	audio.queue_free()
	camera.queue_free()
	if is_instance_valid(before): before.make_current()
	await _frames(2)


## Silence is the ground state: what is always on stays far below what happens.
func test_stillness() -> void:
	var before := root.get_camera_3d()
	var camera := _ear(Vector3(-900, 0, 900))
	var audio := AudioFx.new()
	root.add_child(audio)
	var calm := {"scene": "teach1", "out": false, "san": 100.0, "surface": "tile", "tubes": [{"at": Vector3(-900, 2, 899), "k": 1.0, "m": 2.2}]}
	for i in 60: audio.update(0.1, calm)
	var air := audio.bed_gain("pad_in_calm")
	check(air > 0.0 and air <= AudioFx.loud(-35.9) and audio.bed_gain("pad_in_tense") < 0.001 and audio.bed_gain("tension") < 0.001, "with nothing wrong the building is close to silence")
	check((audio._stands["tube0"]["player"] as AudioStreamPlayer3D).playing and (audio._stands["tube0"]["player"] as AudioStreamPlayer3D).global_position.is_equal_approx(Vector3(-900, 2, 899)), "the nearest tube buzzes where it hangs")
	check((audio._stands["far_window"]["player"] as AudioStreamPlayer3D).playing, "a window, somewhere")
	var worse := calm.duplicate()
	worse["anomaly"] = "chalk"
	worse["san"] = 30.0
	for i in 60: audio.update(0.1, worse)
	check(audio.bed_gain("pad_in_tense") > air and audio.bed_gain("tension") > 0.001, "tension lets the metal into it")
	var dark := calm.duplicate()
	dark["blackout"] = true
	for i in 20: audio.update(0.1, dark)
	check(not (audio._stands["tube0"]["player"] as AudioStreamPlayer3D).playing, "a blackout takes the tube with it")
	var field := {"scene": "out", "out": true, "san": 100.0, "night": 1.0}
	for i in 160: audio.update(0.1, field)
	var insects := audio.bed_gain("insects")
	field["threat"] = true
	for i in 20: audio.update(0.1, field)
	check(insects > AudioFx.loud(-38.5) and audio.bed_gain("insects") < insects * 0.05, "the insects stop before anything is seen")
	audio.duck(2.0)
	field["threat"] = false
	for i in 15: audio.update(0.1, field)
	check(audio.bed_gain("pad_night_calm") < AudioFx.loud(-42.0), "a sudden quiet takes the air away")
	audio.stop_all()
	check(audio._stands.values().all(func(s: Dictionary) -> bool: return not (s["player"] as AudioStreamPlayer3D).playing), "stop_all stops the loops that stand in the world")
	audio.queue_free()
	camera.queue_free()
	if is_instance_valid(before): before.make_current()
	await _frames(2)


func _names(sounds: Array) -> Array:
	return sounds.map(func(s: Array) -> String: return s[0])


## Hands and state changes name their sounds; the first look and a loaded game are silent.
func test_foley() -> void:
	var audio := AudioFx.new()
	root.add_child(audio)
	var silent: Array = []
	for item: String in (CampusData.campus()["items"] as Dictionary):
		for action: String in ["pickup", "drop"]:
			var made := Foley.hand(action, item, {}, Vector3.ONE)
			if made.size() != 1 or not audio.has(made[0][0]) or not (made[0][1] as Dictionary).has("at"): silent.append(action + " " + item)
	check(silent.is_empty(), "taking and putting down any item is heard when the hand closes on it: %s" % [silent])
	check(_names(Foley.hand("door", "", {"door": {"open": true}})) == ["foley.doorOpen"] and _names(Foley.hand("door", "", {"door": {"open": false}})) == ["foley.doorClose"]
		and _names(Foley.hand("drawer", "", {"shut": true})) == ["foley.drawerShut"] and _names(Foley.hand("drawer", "", {"cell": [1, 1]})) == ["foley.drawer"], "opening and closing are different sounds")
	check(_names(Foley.hand("key", "archivekey", {"door": {"open": true}})) == ["foley.key", "foley.lockTurn", "foley.doorOpen"] and _names(Foley.hand("key", "key", {})) == ["foley.key"], "a key turns the lock before the door opens")
	check(_names(Foley.hand("card", "seat_card", {})) == ["foley.paper"] and _names(Foley.hand("card", "receipt", {"fixture": "west_reader"})) == ["foley.paper"]
		and _names(Foley.hand("card", "card", {"fixture": "west_reader"})) == ["foley.card"], "paper rustles, a card runs through the reader")
	check(Foley.hand("chalk", "chalk", {}).is_empty() and Foley.hand("no such gesture", "", {}).is_empty(), "a gesture without a sound of its own stays silent")
	var foley := Foley.new()
	var still := {"run": 1, "hidden": false, "seated": true, "bag": false, "phone": false, "torch": true, "cell": 40.0, "brolly": false, "coat": false, "search": false, "trying": false}
	var with := func(change: Dictionary) -> Dictionary: return still.merged(change, true)
	check(foley.turns(still, 0.1).is_empty() and foley.turns(still, 0.1).is_empty(), "the first look only remembers")
	check(_names(foley.turns(with.call({"torch": false}), 0.1)) == ["foley.torchOff"] and _names(foley.turns(still, 0.1)) == ["foley.torchOn"], "a switch clicks both ways")
	check(foley.turns(with.call({"torch": false, "cell": 0.0}), 0.1).is_empty(), "a torch that dies has no click")
	check(_names(foley.turns(with.call({"torch": false, "cell": 90.0}), 0.1)) == ["foley.battery"], "new cells go in")
	foley.turns(with.call({"torch": false, "cell": -1.0}), 0.1)
	check(foley.turns(with.call({"torch": false, "cell": 90.0}), 0.1).is_empty(), "finding a torch does not change its cells")
	foley.turns(still, 0.1)
	check(_names(foley.turns(with.call({"seated": false, "hidden": true}), 0.1)) == ["foley.lockerIn", "foley.stand"], "getting up and into the locker")
	foley.forget()
	check(foley.turns(still, 0.1).is_empty(), "after a cut nothing is caught up on")
	check(foley.turns(with.call({"run": 2, "torch": false, "hidden": true}), 0.1).is_empty(), "a loaded game starts silent")
	foley.forget()
	foley.turns(still, 0.1)
	var heard: Array = []
	for i in 9: heard.append(_names(foley.turns(with.call({"search": i < 8}), 0.1)))
	check(heard.find(["foley.search"]) in [2, 3, 4] and heard.count(["foley.search"]) == 1 and heard[8] == ["foley.drawerShut"], "one 0.8 s search: the drawer runs out, the hand goes in, the drawer shuts: %s" % [heard])
	audio.queue_free()
	await _frames(1)


## A ride heard from the floor it is called to and from inside the car.
func test_lift() -> void:
	var module := ElevatorModule.new(CampusData.rooms())
	module.reset()
	var foley := Foley.new()
	foley.lift(module, "teach1")
	var state: Dictionary = module.lifts["teach"]
	state.merge({"floor": 3, "phase": "waiting", "target": 1}, true)
	check(_names(foley.lift(module, "teach1")) == ["lift.button"], "calling it presses the button")
	check(foley.lift(module, "teach1").is_empty(), "waiting is quiet")
	state.merge({"floor": 1, "phase": "idle", "dir": 1}, true)
	var arrive := foley.lift(module, "teach1")
	check(_names(arrive) == ["lift.ding", "lift.doors"] and arrive[1][1].get("owner") == "lift.doors", "it rings, then the leaves run back")
	state["dir"] = 0
	foley.lift(module, "teach1")
	state["dir"] = -1
	check(_names(foley.lift(module, "teach1")) == ["lift.doorsClose"] and foley.lift(module, "lab1").is_empty(), "closing has its own sound; another building's lift has none here")
	foley.forget()
	module.ride = {"host": "teach", "phase": "moving"}
	foley.lift(module, "lift_teach")
	check(foley.riding(), "between floors the car is heard")
	module.ride = {}
	check(_names(foley.lift(module, "lift_teach")).has("lift.ding") and not foley.riding(), "and it rings when it arrives")
	await _frames(1)


## A new place starts its loops one after another, not all in the frame that enters it.
func test_loops_take_turns() -> void:
	var before := root.get_camera_3d()
	var camera := _ear()
	var audio := AudioFx.new()
	root.add_child(audio)
	var playing := func() -> Array: return audio.get_children().filter(func(voice: Node) -> bool: return (voice.name.begins_with("Bed_") or voice.name.begins_with("Stand_")) and voice.playing)
	var was: Array = []
	var most := 0
	for place: Dictionary in [{"scene": "teach1", "lit": true}, {"scene": "out", "out": true, "anomaly": "rain"}]:
		for i in 20:
			audio.update(0.016, place)
			var now: Array = playing.call()
			most = maxi(most, now.filter(func(voice: Node) -> bool: return not was.has(voice)).size())
			was = now
	var names := was.map(func(voice: Node) -> String: return voice.name)
	check(most == 1, "no step starts more than one loop")
	check(["Bed_pad_day_tense", "Bed_wind", "Bed_rain", "Bed_rain2", "Stand_far_trees", "Stand_far_wire"].all(func(name: String) -> bool: return names.has(name)), "and a third of a second later the whole place is there")
	var had: int = playing.call().size()
	for i in 3: audio.update(0.016, {"scene": "garage1", "picture": 7})
	check(playing.call().size() == had + 1, "nor do several steps that catch up in one picture")
	audio.queue_free()
	camera.queue_free()
	if is_instance_valid(before): before.make_current()
	await _frames(2)


## The library is read before it is needed, and given back when memory runs short.
func test_read_ahead() -> void:
	var fx := AudioFx.new()
	root.add_child(fx)
	var files := fx.recordings()
	var disk := PackedStringArray()
	for folder: String in ["beds", "sfx"]:
		for name in DirAccess.get_files_at("res://assets/audio/" + folder):
			if name.ends_with(".ogg"): disk.append(folder + "/" + name)
	var listed := files.duplicate()
	listed.sort()
	disk.sort()
	check(listed == disk and files[0].begins_with("beds/"), "every recording is in the index once, and the loops are read first")
	var ready := func() -> int: return Array(files).filter(func(file: String) -> bool: return ResourceLoader.has_cached("res://assets/audio/" + file)).size()
	check(ready.call() < files.size() / 2, "nothing has been read yet")
	fx.read_ahead()
	var reader := fx._reader
	fx.read_ahead()
	check(fx._reader == reader, "the library is only read once")
	var limit := Time.get_ticks_msec() + 60000
	while reader.is_alive() and Time.get_ticks_msec() < limit: await _frames(1)
	check(not reader.is_alive() and ready.call() == files.size(), "a first play finds its recording in memory")
	reader = null           # a finished thread keeps what it returned
	fx._bed("far_wire", 0.01, 0.1, 0.1)
	fx.get_tree().call_group(&"spare_memory", &"release_ahead")
	check(fx._reader == null and fx.bed_playing("far_wire") and ready.call() < files.size() / 2, "short of memory, only what has been played stays")
	var garage := {"scene": "garage1"}
	fx.update(0.016, garage)
	check(not fx._beds.has("pad_garage_calm") and not fx._beds.has("rumble"), "from then on no loop is read in the middle of a frame")
	while not (fx.bed_playing("pad_garage_calm") and fx.bed_playing("rumble")) and Time.get_ticks_msec() < limit:
		await _frames(1)
		fx.update(0.0, garage)       # however long the thread takes, the minute below is a minute
	check(fx.bed_playing("pad_garage_calm") and fx.bed_playing("rumble"), "they start by themselves once a thread has read them")
	var menu := {"menu": true}
	fx.update(AudioFx.READ_AGAIN_SEC - 1.0, menu)
	fx.release_ahead()
	fx.update(AudioFx.READ_AGAIN_SEC - 1.0, menu)
	check(fx._reader == null, "every further warning puts off reading the library again")
	fx.update(1.5, menu)
	check(fx._reader != null, "after a quiet minute it is read again")
	fx.release_ahead()
	fx.update(AudioFx.READ_AGAIN_SEC + 1.0, menu)
	check(fx._reader == null, "if that was too much, it waits longer the next time")
	fx.read_ahead()
	fx.queue_free()
	await _frames(2)
	check(not is_instance_valid(fx), "it can leave in the middle of reading")


## Loading a save is another moment: nothing of the last one goes on ringing in it.
func test_moments() -> void:
	var before := root.get_camera_3d()
	var camera := _ear()
	var audio := AudioFx.new()
	root.add_child(audio)
	var hall := {"scene": "teach1", "lit": true}
	var heard := func(id: String) -> Array: return (audio._pool + audio._pool3).filter(func(voice: Node) -> bool: return voice.playing and voice.stream.resource_path.get_file().begins_with(id))
	for i in 12: audio.update(0.016, hall)
	audio.play("scene.engine")
	audio.play("dread.hum", {"pan": 0.4})
	audio.play("ui.achieve.epic")
	audio.play("dread.knock", {"at": 2.0})
	audio.long_bell(true)
	audio.update(0.016, hall)
	check(heard.call("event.dismissal").size() == 1, "the long bell starts")
	audio.change_moment()
	audio.play("foley.locked")
	for fade: Tween in audio._voice_fades.values(): fade.custom_step(0.4)
	check(["scene.engine", "dread.hum", "event.dismissal"].all(func(id: String) -> bool: return heard.call(id).is_empty()) and audio._voice_fades.is_empty(), "what was ringing fades within a third of a second")
	check(heard.call("ui.achieve").size() == 1 and heard.call("foley.locked").size() == 1 and audio.bed_playing("hum"), "the button, the loops and whatever the new moment brings go on")
	audio.played.clear()
	audio.update(13.0, hall)
	check(not audio.played.has("dread.knock") and not audio.played.has("event.dismissal"), "and nothing that was still to come arrives")
	# One section after another, and at once if the last one ran out behind the pause menu.
	audio.long_bell(true)
	audio.update(0.016, hall)
	audio.long_bell(true)
	audio.update(AudioFx.BELL_SECTION_SEC - 1.0, hall)
	check(heard.call("event.dismissal").size() == 1, "one section at a time")
	audio.update(1.1, hall)
	check(heard.call("event.dismissal").size() == 2, "the next one starts under the end of the last")
	for voice: Node in heard.call("event.dismissal"): voice.stop()
	audio.update(0.016, hall)
	check(heard.call("event.dismissal").size() == 1, "after a long pause it does not keep silent until the next section")
	audio.stop_all()
	audio.update(13.0, {"menu": true})
	check(heard.call("event.dismissal").is_empty(), "it does not come back in the menu")
	audio.queue_free()
	camera.queue_free()
	if is_instance_valid(before): before.make_current()
	await _frames(2)


## A stand-in for tools/web/sound.js: keeps what it is told.
class Page:
	var said: Dictionary = {}
	func effects(bus: int, wanted: String) -> void: said[AudioServer.get_bus_name(bus)] = JSON.parse_string(wanted)
	func ears(bus: int, left_ms: float, right_ms: float, left_hz: float, right_hz: float, at_once: bool) -> void:
		said[AudioServer.get_bus_name(bus) + " turned"] = [left_ms - right_ms, left_hz, right_hz, at_once]
	func shelf(_id: String, _db: float, _hz: float) -> void: pass


## A browser plays the voices itself, so the page has to hear about every effect and every change of it.
func test_browser() -> void:
	var before := root.get_camera_3d()
	var camera := _ear()
	var page := Page.new()
	WebSound.page = page
	var fx := AudioFx.new()
	root.add_child(fx)
	var told := func(bus: String) -> Array: return (page.said.get(bus, []) as Array).map(func(e: Dictionary) -> String: return e["kind"])
	var whole := true
	for bus in AudioServer.bus_count: whole = whole and told.call(AudioServer.get_bus_name(bus)).size() == AudioServer.get_bus_effect_count(bus)
	check(whole and told.call("Master") == ["compress", "compress"] and told.call("Beds") == ["low_pass", "give_way"]
		and told.call("Room") == ["room"] and told.call(fx._pool3[0].bus) == ["ears"], "the page hears about every effect of every bus")
	check(is_equal_approx(page.said["Master"][1]["after_db"], AudioFx.OUTPUT_GAIN_DB) and page.said["Beds"][0]["hz"] == null
		and AudioServer.get_bus_name(int(page.said["Beds"][1]["to"])) == "Sfx", "with its gain, its switch and the bus it listens to")
	fx._set_space("garage")
	fx._enclose(1.0, 1.0)
	fx.ear_pressure(1.0)
	check(is_equal_approx(page.said["Room"][0]["size"], AudioFx.SPACES["garage"]["size"]) and is_equal_approx(page.said["Beds"][0]["hz"], 700.0)
		and page.said["AtmosWorld"][0]["hz"] != null, "and again when the room, the locker door or the pressure changes")
	fx.play("dread.hum", {"pos": Vector3(6, 0, 0), "world_pos": true})
	var heard: Array = page.said[_last(fx).bus + " turned"]
	check(heard[0] > 0.5 and heard[1] < 2500.0 and heard[3], "a sound has its ears turned before it starts")
	camera.rotation.y = PI
	fx._process(0.0)
	heard = page.said[_last(fx).bus + " turned"]
	check(heard[0] < -0.5 and heard[2] < 2500.0 and not heard[3], "and they glide when the head turns")
	var lengths := {}
	var fair := true
	for bed: String in fx._index["beds"]:
		var length := fx.loop_of(bed).get_length()
		var full := (load("res://assets/audio/beds/" + bed + ".ogg") as AudioStream).get_length()
		lengths[snappedf(length, 0.01)] = true
		fair = fair and length <= full and length > minf(full, WebSound.LOOP_S + WebSound.FOLD_S) - 0.01 and length < WebSound.LOOP_S + WebSound.FOLD_S + 8.0
	check(fair, "the page gets no loop longer than it has to decode")
	check(lengths.size() > fx._index["beds"].size() / 2, "and they do not all come round together")
	WebSound.page = null
	check(fx.loop_of("wind").get_length() < 20.0 and WebSound.chain(AudioServer.get_bus_index("Sfx")).is_empty(), "a bus without effects has none to tell")
	fx.ear_pressure(0.0)
	fx.queue_free()
	camera.queue_free()
	if is_instance_valid(before): before.make_current()
	await _frames(2)


## The road: what the tyres, the rail and the others on it say, and a cabin that carries its own directions.
func test_road() -> void:
	var before := root.get_camera_3d()
	var camera := _ear()
	var fx := AudioFx.new()
	root.add_child(fx)
	fx._rng.seed = 3
	var road := DriveSounds.new()
	var d := CarChaseRules.new_state()
	d.merge({"speed": 20.0, "hp": 3, "incidents": {"active": {}}}, true)
	var ride := func(seconds: float, change: Dictionary = {}) -> Array:
		fx.played.clear()
		d.merge(change, true)
		for i in roundi(seconds * 60.0): road.step(fx, d, 1.0 / 60.0)
		return fx.played.duplicate()
	var event := func(kind: String, more: Dictionary = {}) -> Dictionary:
		return {"incidents": {"active": {"id": 1, "kind": kind, "remaining": 3.0, "duration": 3.0, "at": 0.0, "blocked": 1, "crossing": false}.merged(more, true)}}
	fx.play("scene.engine", {"owner": AudioFx.ENGINE, "loop": true})
	var same := d.duplicate(true)
	check(ride.call(1.0).is_empty() and is_equal_approx(fx.engine_pitch(), AudioFx.revs(20.0 / CarChaseRules.MAX_SPEED)), "on an even road there is only the engine, as high as the needle says")
	check(ride.call(0.5, {"hp": 2}) == ["scene.crash"], "a barrier is one blow: %s" % [fx.played])
	check(ride.call(0.1, {"hp": 1, "x": 2.2, "scraping": true}) == ["scene.scrape", "scene.hump"], "the rail gives a scrape instead: %s" % [fx.played])
	var rubbing: Array = ride.call(3.0)
	check(rubbing.size() in [2, 3] and rubbing.all(func(id: String) -> bool: return id == "scene.scrape"), "which goes on for as long as the car leans on it: %s" % [rubbing])
	check(ride.call(0.5, {"scraping": false}).is_empty() and fx._owned(DriveSounds.RAIL) == null, "and stops when it comes away")
	check(ride.call(1.0, event.call("skid")) == ["scene.spray"] and ride.call(1.0, event.call("rough")) == ["scene.rumble"], "standing water and broken asphalt are told apart")
	check(ride.call(0.5, {"incidents": {"active": {}}}).is_empty() and fx._owned(DriveSounds.ROAD) == null, "neither outlasts its stretch of road")
	ride.call(3.0, {"speed": 29.0})
	fx.played.clear()
	for i in 80:
		d["speed"] = maxf(0.0, float(d["speed"]) - 11.0 / 60.0)
		road.step(fx, d, 1.0 / 60.0)
	check(fx.played == ["scene.skid"], "braking hard squeals, once: %s" % [fx.played])
	ride.call(5.0, {"speed": 26.0})
	check(ride.call(0.3, {"steering": -1.0, "lateralSpeed": -0.4}) == ["scene.skid"], "so does tearing the wheel round")
	ride.call(2.0, {"steering": 0.0, "lateralSpeed": 0.0, "speed": 28.0})
	var turned := fx.engine_pitch()
	ride.call(1.0 / 60.0, {"speed": 14.0})
	var after := fx.engine_pitch()
	ride.call(1.0)
	check(after > turned * 0.9 and absf(fx.engine_pitch() - AudioFx.revs(14.0 / CarChaseRules.MAX_SPEED)) < 0.01, "what stops the car does not stop its engine in the same instant (%.2f, %.2f, %.2f)" % [turned, after, fx.engine_pitch()])
	# The other car keeps coming at ten metres a second.
	d.merge({"steering": 0.0, "lateralSpeed": 0.0, "speed": 20.0, "x": -1.0, "distance": 0.0}, true)
	d.merge(event.call("oncoming", {"id": 2, "at": 100.0, "remaining": 4.5}), true)
	fx.played.clear()
	var meets := -1.0
	for i in 400:
		var e: Dictionary = d["incidents"]["active"]
		e["remaining"] = maxf(0.0, float(e["remaining"]) - 1.0 / 60.0)
		d["distance"] = float(d["distance"]) + 20.0 / 60.0
		road.step(fx, d, 1.0 / 60.0)
		if not fx.played.is_empty() and meets < 0.0: meets = (float(e["at"]) + float(e["remaining"]) * 10.0 - float(d["distance"])) / 30.0
	check(fx.played == ["scene.passing"] and absf(meets - DriveSounds.NEAREST_SEC) < 0.04, "a car that comes the other way is loudest as it goes by (%.2f s)" % meets)
	d.merge({"distance": 0.0, "speed": 0.0}, true)
	d.merge(event.call("crossing", {"id": 3, "at": 12.0, "crossing": true}), true)
	var walk: Array = ride.call(2.0)
	check(walk.size() == 4 and walk.all(func(id: String) -> bool: return id == "step.road"), "whoever crosses in front is heard through the glass")
	d.merge(same, true)
	ride.call(2.0)
	check(d == same, "none of it changes the drive")
	road.stop(fx)
	# Directions inside belong to the seats, not to the road that is left behind.
	var travels := func(ctx: Dictionary) -> float:
		fx.update(0.1, ctx)
		camera.global_transform = Transform3D.IDENTITY
		fx.play("dread.knock", {"pan": -0.5})
		var voice := _last(fx)
		var seat := camera.to_local(voice.global_position)
		camera.global_transform = Transform3D(Basis(Vector3.UP, 0.4), Vector3(3, 0, -40))
		fx._process(0.0)
		return camera.to_local(voice.global_position).distance_to(seat)
	check(travels.call({"road": 0.5}) < 0.01, "a knock on the rear window comes along with the car")
	check(travels.call({"scene": "teach1"}) > 5.0, "one in the building stays where it was")
	fx.update(0.1, {"road": 0.5})
	camera.global_transform = Transform3D.IDENTITY
	fx.play("scene.passing", {"bearing": PI * 0.5, "metres": 3.0, "passes": 30.0})
	var ahead := _last(fx).global_position.z
	fx._process(0.875)
	var level := _last(fx).global_position.z
	fx._process(0.6)
	check(ahead < -20.0 and absf(level) < 0.5 and _last(fx).global_position.z > 15.0 and is_equal_approx(_last(fx).global_position.x, 3.0), "and a passing car goes from ahead to behind on its own side")
	fx.queue_free()
	camera.queue_free()
	if is_instance_valid(before): before.make_current()
	await _frames(2)


## Everything stops but the one sound the picture is about.
func test_last_sound() -> void:
	var fx := AudioFx.new()
	root.add_child(fx)
	var wrong: Array = []
	for id: String in DeathCueSheet.SOUNDS:
		for i in 201:
			var held := DeathCueSheet.held(id, i / 200.0)
			for name: String in held:
				var value := float(held[name])
				if name == "under" and value >= 0.0 and value <= 1.0: continue
				if not (fx._index["beds"] as Dictionary).has(name) or value < -70.0 or value > -14.0: wrong.append([id, name, value])
		for name: String in DeathCueSheet.HELD.get(id, {}):
			var line: Array = DeathCueSheet.HELD[id][name]
			for i in range(1, line.size()):
				if float(line[i][0]) <= float(line[i - 1][0]): wrong.append([id, name, "out of order"])
	check(wrong.is_empty() and DeathCueSheet.HELD.keys().all(func(id: String) -> bool: return DeathCueSheet.SOUNDS.has(id)), "every sound that is held is a loop at a level that can be heard: %s" % [wrong])
	check(DeathCueSheet.held("drown", 0.3).has("rain") and DeathCueSheet.held("water", 0.3) == DeathCueSheet.held(String(DeathSceneCatalog.PREVIEW_FAMILIES.get("water", "water")), 0.3)
		and DeathCueSheet.held("san", 0.5).is_empty(), "each cause has its own, and some have none")
	# The sound a scene ends on can be heard before the silence, however slowly it rises.
	var late: Array = []
	for id: String in DeathCueSheet.SOUNDS:
		var length := DeathCG.duration(id, 0.0)
		var ends: Array = DeathCueSheet.script_for(id).filter(func(row: Array) -> bool: return row[2].has("last"))
		var left := length - 0.3 - float(ends[0][0]) * length
		var slow: float = {"dread.call": 0.55, "dread.radio": 0.6, "foley.chalk": 0.9, "event.bell": 0.5, "dread.steps": 1.1, "distant.tinnitus": 0.7, "void.gust": 1.1, "void.moan": 1.6, "void.thud": 0.5}.get(ends[0][1], 0.29)
		if ends.size() != 1 or left < slow or DeathCueSheet.last_sound(id)[0] != ends[0][1] or float(DeathCueSheet.last_sound(id)[1]) < slow: late.append([id, ends[0][1], left])
	check(late.is_empty(), "every scene ends on one sound that has time to be heard: %s" % [late])
	# The short version of a death that is known by now has them both: the blow, and time for the end.
	var lost: Array = []
	for id: String in DeathCueSheet.SOUNDS:
		var rows: Array = DeathCueSheet.short_script_for(id).map(func(row: Array) -> Array: return [float(row[0]) * DeathSceneCatalog.SHORT_SECONDS, row[1], row[2]])
		var blow: Array = rows.filter(func(row: Array) -> bool: return row[2].has("theme"))
		var end: Array = rows.filter(func(row: Array) -> bool: return row[2].has("last"))
		if rows[0][0] != 0.0 or blow.size() != 1 or end.size() != 1 or blow[0][0] < 0.59 or blow[0][0] >= end[0][0] or end[0][0] > 1.06 or not is_equal_approx(end[0][0] + float(end[0][2]["lead"]) * DeathSceneCatalog.SHORT_SECONDS, 1.2):
			lost.append([id, rows])
	check(lost.is_empty(), "nor does a short one lose the blow or its end: %s" % [lost])
	for i in 30: fx.update(0.1, {"scene": "teach1", "san": 90.0})
	var air := _loops(fx)
	for i in 10: fx.update(0.1, {"dead": true, "out": true, "held": {"rain": -20.0, "under": 0.0}})
	check(air.size() > 1 and _loops(fx) == ["rain"] and is_equal_approx(fx.bed_gain("rain"), fx.loud(-20.0)) and fx._enclosed == 0.0, "the building falls silent and the rain goes on: %s" % [_loops(fx)])
	for i in 10: fx.update(0.1, {"dead": true, "out": true, "held": {"rain": -30.0, "under": 1.0}})
	check(is_equal_approx(fx.bed_gain("rain"), fx.loud(-30.0)) and fx._enclosed == 1.0, "until the water closes over it")
	for i in 15: fx.update(0.1, {"dead": true, "out": true, "held": {}})
	check(_loops(fx).is_empty() and fx._enclosed == 0.0, "and then there is nothing")
	fx.queue_free()
	# A fatal drive: the picture takes the running engine over and lets it die.
	var app := await _new_game("sound-crash")
	app.garage().start_chase()
	app._apply_garage_events()
	app.garage().chase["speed"] = 24.0
	for i in 5: app._audio_aside(0.1)
	var engine := app.audio._owned(AudioFx.ENGINE)
	var turned := app.audio.engine_pitch()
	app.audio.played.clear()
	var cg := DeathCG.new()
	app.add_child(cg)
	cg.audio = app.audio
	cg.options = app.settings
	cg.begin_live("drive_crash", app.player, app._drive_view, app.ui, 5.4, false, "full", app._drive_view.camera)
	cg.tick(0.02)
	check(engine != null and app.audio._owned(AudioFx.ENGINE) == engine and absf(app.audio.engine_pitch() - turned) < 0.05 and not app.audio.played.has("scene.engine"),
		"the engine turns on into the last picture, without a second start")
	check(cg.held().has("wind"), "with the air around the car")
	for i in 230: cg.tick(0.02)
	check(app.audio.engine_pitch() == 0.0 and app.audio.played.has("death.shatter") and app.audio.played.has("scene.relay"), "after the blow only the hazard lights are left: %s" % [app.audio.played])
	for i in 60: cg.tick(0.02)
	check(cg.held().is_empty() and not (app.audio._pool + app.audio._pool3).any(func(voice: Node) -> bool: return voice.playing and String(voice.get_meta("sound_owner", "")).begins_with("death_")), "and at the end nothing at all")
	cg.finish()
	cg.free()
	# What rang before the last picture stays behind; the sound of that picture does not go with it.
	cg = DeathCG.new()
	app.add_child(cg)
	cg.audio = app.audio
	cg.options = app.settings
	cg.begin_live("patrol", app.player, app._drive_view, app.ui, 5.4, false, "full", app._drive_view.camera)
	while cg.k < 4.84: cg.tick(0.02)
	var theirs := func(whose: DeathCG, end: String) -> Array:
		return (app.audio._pool + app.audio._pool3).filter(func(voice: Node) -> bool: return voice.playing and voice.get_meta("sound_owner", "") == whose._voice_owner + end)
	var answer: Array = theirs.call(cg, "_last")
	check(app.audio.played.back() == "dread.call" and answer.size() == 1 and not cg._parted, "the answer to the roll call begins before the eyes close")
	cg.tick(0.1)
	check(cg._parted and theirs.call(cg, "").all(func(voice: Node) -> bool: return app.audio._voice_fades.has(voice)) and theirs.call(cg, "_last") == answer and not app.audio._voice_fades.has(answer[0]), "and goes on when everything else falls away")
	cg.finish()
	cg.free()
	app._leave_drive()
	# What the last picture shows is what is heard, wherever the thing that did it may be.
	app.travel("garage1", app.campus().default_spawn("garage1"), false)
	var garage: CampusWorld = app._campus_world()
	garage.show_garage_shadow(true, Vector2(app.player.position.x + 30.0, app.player.position.z), 0.0)
	cg = DeathCG.new()
	app.add_child(cg)
	cg.audio = app.audio
	cg.options = app.settings
	cg.begin_live("garage", app.player, garage, app.ui, 5.8, false, "full")
	while cg.k < 5.3: cg.tick(0.02)
	var lamp: Array = theirs.call(cg, "_last")
	check(lamp.size() == 1 and lamp[0].global_position.distance_to(cg.cam.global_position) < 5.0 and float(lamp[0].get_meta("shut", 1.0)) == 0.0,
		"the car whose lamp lights up is the one that clicks: %s" % [lamp.map(func(voice: Node3D) -> float: return voice.global_position.distance_to(cg.cam.global_position))])
	cg.finish()
	cg.free()
	app.return_to_menu()
	app.queue_free()
	await _frames(2)


## The whole app: state on one side, sound on the other.
func _new_game(slot: String) -> GameApp:
	var app: GameApp = APP.instantiate()
	app.saves = SaveStore.new(_test_path.get_base_dir() + "/" + slot + "/slot.json")
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	root.add_child(app)
	await _frames(2)
	app.start_new_game("hard", "none")
	await _until_started(app)
	app.set_process(false)
	app.set_physics_process(false)
	app.player.set_physics_process(false)
	app._stand_up()
	return app


func _loops(audio: AudioFx) -> Array:
	return audio._beds.keys().filter(func(name: String) -> bool: return audio.bed_playing(name) and audio.bed_gain(name) > 0.0004)


## Whoever has the stage, the mix goes on moving, and what is heard belongs to that moment.
func test_stages() -> void:
	var app := await _new_game("sound-stages")
	var run := func(seconds: float) -> Array:
		app.audio.played.clear()
		for i in roundi(seconds * 10.0):
			app.audio._picture = -1  # one step to a picture
			app._physics_process(0.1)
		return app.audio.played.duplicate()
	app.exam_flow.begin()
	var heard: Array = run.call(60.0)
	check(app.get_tree().paused and heard.has("scene.page") and heard.all(func(id: String) -> bool: return id == "scene.page" or id.begins_with("campus."))
		and _loops(app.audio) == ["class"] and app.audio._space == "room", "an ordinary morning goes on around the exam, and nothing of the other side: %s, %s" % [heard, _loops(app.audio)])
	app.exam_flow.cancel()
	# Asleep in the one school, awake in the other.
	var opening := OpeningCut.new()
	app.add_child(opening)
	app._opening_cut = opening
	opening.audio = app.audio
	opening.begin(app._campus_world(), app.campus().room("teach1"), app.player, app.ui, true, app.session.character_id)
	opening.set_process(false)
	app.get_tree().paused = true
	var story := func(kk: float, seconds: float) -> Array:
		opening.k = (kk - OpeningCut.SHORT_FROM) / (1.0 - OpeningCut.SHORT_FROM)
		opening._beats(kk)
		run.call(seconds)
		return _loops(app.audio)
	var writing: Array = story.call(0.62, 1.0)
	var awake := app.audio.bed_gain("class")
	check(writing == ["class"] and app.audio._enclosed == 0.0 and app.audio.played.is_empty(), "the class is still at work as the head goes down: %s" % [writing])
	var drowsy: Array = story.call(0.72, 1.0)
	check(drowsy == ["class"] and app.audio._enclosed == 1.0 and app.audio.bed_gain("class") < awake * 0.9, "then it is far away, behind a sleeve")
	check(story.call(0.76, 0.4) == [], "in the blink between the two there is nothing at all")
	check(story.call(0.9, 6.0) == ["pad_in_calm", "hum"] and app.audio._enclosed == 0.0, "and nobody works in the room it ends in: %s" % [_loops(app.audio)])
	opening.cancel()
	opening.queue_free()
	app._opening_cut = null
	app.pause_game()
	check(app.get_tree().paused and run.call(20.0).is_empty(), "under the pause menu nothing new begins")
	app.resume_game()
	app.travel(GarageModule.ROOM, app.campus().default_spawn(GarageModule.ROOM), false)
	run.call(6.0)
	check(_loops(app.audio).has("pad_garage_calm") and app.audio._space == "garage", "the garage has its own air")
	# Waiting for a lesson to end runs the day at six times its pace.
	app.travel("teach1", app.campus().default_spawn("teach1"), false)
	app._mixed = false
	var from := app.audio._t
	for i in 6: app._audio_step(0.1, app.patrol(), app.school(), app.campus().room("teach1"), app.player.capture_pose()["position"])
	check(is_equal_approx(app.audio._t - from, 0.1), "a day that is hurried along does not hurry the ears")
	app.travel(GarageModule.ROOM, app.campus().default_spawn(GarageModule.ROOM), false)
	run.call(6.0)
	app.garage().start_chase()
	app._apply_garage_events()
	run.call(2.0)
	var still := app.audio.bed_gain("wind")
	var road := _loops(app.audio)
	road.sort()
	check(app.driving() and road == ["rumble", "wind"] and app.audio._space == "out" and app.audio.played.is_empty(), "which stays behind once the car is on the road: %s" % [road])
	app.garage().chase["speed"] = CarChaseRules.MAX_SPEED
	app._audio_aside(2.0)
	check(app.audio.bed_gain("wind") > still * 2.0, "the faster it goes, the louder the air")
	var fast := app.audio.engine_pitch()
	app._leave_drive()
	check(is_equal_approx(fast, AudioFx.revs(1.0)) and app.audio.engine_pitch() == 0.0, "and the higher the engine, until it is left")
	app.garage().chase = null
	app.travel("out", app.campus().default_spawn("out"), false)
	run.call(6.0)
	app.audio.play("dread.knock", {"at": 5.0})
	check(_loops(app.audio).size() > 1, "outdoors there is wind")
	app.audio.played.clear()
	app.kill("test", "reaper", "frost_weather")
	heard = app.audio.played.duplicate()
	heard += run.call(1.5)
	check(_loops(app.audio).is_empty(), "the world falls silent with the heart: %s" % [_loops(app.audio)])
	var chimes := func(ids: Array) -> int: return ids.filter(func(id: String) -> bool: return id.begins_with("ui.achieve")).size()
	check(app._death_phase == "fade" and app.achievements().run_new.has("n.frost_weather") and chimes.call(heard) == 0, "nobody rings for an achievement into that: %s" % [heard])
	heard = run.call(10.0)
	check(_loops(app.audio).is_empty() and not heard.has("dread.knock"), "and nothing of it comes back: %s" % [heard])
	check(app._death_phase == "card" and chimes.call(heard) == 1, "the card that lists it does: %s" % [heard])
	app.return_to_menu()
	app.queue_free()
	await _frames(2)


## What the player wakes into is heard as his own classroom, and the false one until the end gives it away.
func test_real_classroom() -> void:
	var app := await _new_game("sound-class")
	var watch := func(id: String) -> EndingCut:
		var cut := EndingCut.new()
		app.add_child(cut)
		app._ending_cut = cut
		cut.audio = app.audio
		cut.begin(id, app._campus_world(), CampusData.campus(), app.player, app.ui, Callable(), {"character": "lin", "tsec": 46800.0})
		cut.set_process(false)
		return cut
	var at := func(cut: EndingCut, seconds: float, steps: int) -> Array:
		cut._apply(seconds / cut._dur)
		for i in steps:
			app.audio._picture = -1
			app._audio_aside(0.05)
		return _loops(app.audio)
	for i in 100: app._audio_aside(0.05)
	check(_loops(app.audio).size() > 0, "a place is heard before the ending")
	var false_one: EndingCut = watch.call("false_normal")
	check(at.call(false_one, 5.0, 40) == ["class"] and app.audio._space == "room", "the false morning sounds like the real one: %s" % [_loops(app.audio)])
	check(at.call(false_one, 9.55, 8) == [], "until the room stops, all at once: %s" % [_loops(app.audio)])
	false_one.cancel()
	false_one.queue_free()
	var way_out: EndingCut = watch.call("portal")
	var lead := way_out._dur - RealityWake.SECONDS
	check(at.call(way_out, lead - 1.0, 40) == [], "nothing of the school is left on the way out: %s" % [_loops(app.audio)])
	check(at.call(way_out, lead + 1.4, 20) == ["class"] and is_equal_approx(app.audio.bed_gain("class"), app.audio.loud(EndingCut.AWAKE_LUFS)), "at home a class is at work: %s" % [_loops(app.audio)])
	way_out._ambience = false
	check(at.call(way_out, lead + 1.4, 40) == [], "unless the player has switched the background off")
	way_out.cancel()
	way_out.queue_free()
	app._ending_cut = null
	app.audio.played.clear()
	app._reach_ending("portal")
	check(app.ui.ending_panel.visible and app.achievements().run_new.size() > 0 and app.audio.played.filter(func(id: String) -> bool: return id.begins_with("ui.achieve")) == ["ui.achieve.epic"],
		"the card rings once, for the ending and all it unlocks: %s" % [app.audio.played])
	app.return_to_menu()
	app.queue_free()
	await _frames(2)


## The same for one of a group, who also lives in places the others are not in and watches them once dead.
func test_shared_stages() -> void:
	var app := await _new_game("sound-shared")
	var room := CooperativeRoom.new()
	room.difficulty = "hard"
	room.add_member("host", "房主", true)
	room.add_member("guest", "队友")
	for id: String in room.members: room.ready(id, true, "none")
	room.begin("sound")
	for id: String in room.members: room.loaded(id)
	var sim := CooperativeSimulation.new()
	root.add_child(sim)
	sim.setup(room, 47842)
	sim.set_physics_process(false)
	sim.calendar.day = 2
	sim.calendar.tsec = 480.0
	await _frames(2)
	var guest := sim.actor("guest")
	var host := sim.actor("host")
	var lan := app.lan
	lan.set_physics_process(false)
	lan.network.room = room
	lan.network.local_id = "guest"
	lan._epoch = room.epoch
	lan._installed = true
	var run := func(seconds: float) -> Array:
		lan._snapshot(sim.state_for("guest"))
		app.audio.played.clear()
		for i in roundi(seconds * 10.0):
			sim.room.tick += 2
			lan._motion(sim.motion("guest"))
			lan._presented_frame = -1
			app.audio._picture = -1
			lan._physics_process(0.1)
		return app.audio.played.duplicate()
	var clock := func(seconds: float) -> float:
		var from := app.audio._t
		run.call(seconds)
		return app.audio._t - from
	for actor: CooperativeActor in [guest, host]: sim.travel(actor, "teach1", sim.spawn("teach1"))
	check(is_equal_approx(clock.call(2.0), 2.0), "a shared day moves the mix once a step")
	# Read out by somebody else, the long bell is heard by everyone who is at school.
	var radio: BroadcastModule = sim.shared[&"story.broadcast"]
	radio.b.merge({"completed": 4, "book": true, "fuse": true}, true)
	radio._start_bell()
	var ringing := func() -> bool: return app.audio._pool.any(func(voice: AudioStreamPlayer) -> bool:
		return voice.playing and voice.get_meta("sound_owner", "") == "long_bell" and not app.audio._voice_fades.has(voice))
	run.call(0.5)
	check(ringing.call(), "a teammate's long bell rings for everybody")
	sim.travel(guest, OtherworldBranch.LAB, OtherworldBranch.LAB_SPAWN)
	check(is_equal_approx(clock.call(2.0), 2.0) and not ringing.call(), "a place outside the school's time has its own air and not the school's bell")
	sim.travel(guest, "out", sim.spawn("out"))
	sim.travel(host, GarageModule.ROOM, sim.spawn(GarageModule.ROOM))
	run.call(5.0)
	check(ringing.call() and app.audio._space == "out", "back outside it is still ringing")
	room.pause("host", true)
	app.audio._next_settle = 0.0
	app.audio._next_stinger = 0.0
	check(is_equal_approx(clock.call(2.0), 2.0) and app.audio.played.is_empty() and _loops(app.audio).has("wind"), "while the group is paused there is only the air: %s" % [app.audio.played])
	room.pause("host", false)
	sim.gameplay.kill(guest, "test", "reaper", "test")
	guest.fate().wake_pending = false
	app._campus_world().lighting.crackles.append({"k": 1.0, "at": app.player.global_position})
	var heard: Array = run.call(1.5)
	check(app.story().dead and _loops(app.audio).is_empty() and not ringing.call(), "the dead hear nothing: %s" % [_loops(app.audio)])
	check(not heard.has("world.crackle") and app._campus_world().lighting.crackles.is_empty(), "and a lamp that failed meanwhile does not crackle later")
	lan._watch.pressed.emit()
	sim.spectators["guest"] = "host"
	run.call(6.0)
	check(lan.spectating() and app.audio._space == "garage" and _loops(app.audio).has("pad_garage_calm") and ringing.call(), "until they stand beside a teammate: %s %s" % [app.audio._space, _loops(app.audio)])
	app.return_to_menu()
	app.queue_free()
	sim.queue_free()
	await _frames(2)


func test_app() -> void:
	var app: GameApp = await _new_game("sound-field")
	check((app.audio._reader != null) != CampusStream.uses_dummy_renderer(), "the menu reads the sounds ahead, wherever there is a screen")
	var look := func() -> Array:
		app.audio.played.clear()
		app._audio_step(0.1, app.patrol(), app.school(), app.campus().room(app.session.world_id), app.player.capture_pose()["position"])
		return app.audio.played.duplicate()
	look.call()
	if not app.items().has("torch"): app.items().add("torch")
	app.items().torch_on = not app.items().torch_on
	check((look.call() as Array).any(func(id: String) -> bool: return id.begins_with("foley.torch")), "switching the torch is heard")
	app.audio.played.clear()
	app._apply_result({"notice": "", "locked": "lab3:41:15"})
	check(app.audio.played == ["foley.locked"], "a locked door gives a handle that will not turn")
	app.audio.played.clear()
	app.audio.garage_step({"x": 0.0, "y": 0.0}, Vector3.ZERO)
	app.audio.garage_step({"x": 0.0, "y": 0.0, "coin": true}, Vector3.ZERO)
	check(app.audio.played == ["step.garage", "foley.coin"], "a coin on the garage floor is not a footstep")
	app.audio.played.clear()
	app.paper()._emit("steps")
	app._apply_paper_events()
	var feet: Array = app.audio._pool3.filter(func(voice: AudioStreamPlayer3D) -> bool: return voice.playing and voice.stream.resource_path.get_file().begins_with("dread.steps"))
	var stairs: Array = CampusData.rules().stair_doorways(app.session.world_id).map(func(door: Dictionary) -> Vector2: return door["center"])
	var me := Vector2(app.player.position.x, app.player.position.z)
	stairs.sort_custom(func(a: Vector2, b: Vector2) -> bool: return me.distance_to(a) < me.distance_to(b))
	var at := app.audio.coordinate_frame.to_local(feet[0].global_position) if feet.size() == 1 else Vector3.INF
	check(stairs.size() == 2 and stairs[0].distance_to(Vector2(at.x, at.z)) < 0.01, "footsteps by the stairs come from the nearest staircase")
	# The long bell of the broadcast route: the game saves as it starts, and a save knows how long it still has.
	var ringing := func() -> bool:
		look.call()
		return app.audio._pool.any(func(voice: AudioStreamPlayer) -> bool: return voice.playing and voice.get_meta("sound_owner", "") == "long_bell" and not app.audio._voice_fades.has(voice))
	var radio := app.broadcast()
	radio.b.merge({"completed": 4, "book": true, "fuse": true}, true)
	radio._start_bell()
	app._apply_broadcast_events()
	check(ringing.call(), "the long bell rings while everyone may leave")
	app.audio.stop_all()
	app.load_game()
	check(app.broadcast() != radio and app.broadcast().b["phase"] == "bell" and ringing.call(), "a save from inside that minute rings again")
	app.broadcast().tick(BroadcastModule.BELL_SECONDS)
	check(app.broadcast().b["phase"] == "collect" and not ringing.call(), "and falls silent when the minute is over")
	app.return_to_menu()
	app.queue_free()
	await _frames(2)
