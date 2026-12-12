extends SceneTree
## 30 or 120 minutes of continuous movement at the maximum ordinary sample rate.
## Compute pack and JSON cost separately; no file I/O, frames or renderer involved.
const SAMPLES := 7

func _initialize() -> void:
	for minutes: int in [30, 120]:
		_measure(minutes)
	quit()

func _measure(minutes: int) -> void:
	var replay := RunLog.new()
	replay.begin("checkpoint")
	replay.start = 0
	var pack_us: Array[int] = []
	var json_us: Array[int] = []
	var text := ""
	var valid := true
	for step in minutes * 120 + SAMPLES * 20:
		replay.now_s = (step + 1) * 0.5
		replay.scene = "teach1" if step % 200 < 100 else "out"
		replay.pos = Vector2((step * 7) % 512, (step * 9) % 512)
		replay.ang = (step % 64) * TAU / 64.0
		var checkpoint := replay.tick(.5, {"walk": step % 10 == 9, "room": replay.scene, "x": 103.0, "y": 120.0}, [])
		if not checkpoint or step + 1 < minutes * 120: continue
		var start := Time.get_ticks_usec()
		var packed := replay.pack()
		var encoded := Time.get_ticks_usec()
		text = JSON.stringify(packed)
		var end := Time.get_ticks_usec()
		valid = valid and packed.track == RunTrack.encode(replay.samples)
		if step + 1 == minutes * 120: continue
		pack_us.append(encoded - start)
		json_us.append(end - encoded)
	pack_us.sort()
	json_us.sort()
	print("REPLAY ", JSON.stringify({"minutes": minutes, "samples": replay.samples.size(), "checkpoint_count": pack_us.size(), "pack_us": pack_us, "pack_median_us": pack_us[SAMPLES >> 1], "json_median_us": json_us[SAMPLES >> 1], "valid": valid, "json_sha256": text.sha256_text()}))
