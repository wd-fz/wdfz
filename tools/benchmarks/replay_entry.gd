extends SceneTree
## Time an archive click through the actual loading cover, director and renderer.
## Use a fresh user/cache directory for each cold run. Repeat an ID to measure reuse.
const APP := preload("res://game/app/app.tscn")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("Replay entry needs a window and frame_post_draw.")
		quit(1)
		return
	var args := OS.get_cmdline_user_args()
	var ids := (args[0] if not args.is_empty() else "end:face,end:face,end:car,patrol").split(",",false)
	var app: GameApp = APP.instantiate()
	var dir := "user://bench-replay-%d/" % Time.get_ticks_usec()
	app.saves = SaveStore.new(dir+"slot.json")
	app.settings = GameSettings.new(dir+"settings.json")
	root.add_child(app)
	if args.size()>1: app._setting_changed("quality",int(args[1]))
	root.size = Vector2i(960,540)
	print("REPLAY SETUP ",app.settings.get_int("quality")," ",RenderingServer.get_video_adapter_name())
	await process_frame
	var flow := app.archive_flow
	for id in ids:
		var entry: Dictionary = flow.rules.entries.get(id,{})
		if entry.is_empty() or entry.get("secret",false):
			push_error("Expected a public archive ID")
			quit(1)
			return
		flow.rules.grant([id])
		flow.open("演出" if entry.has("cut") else "死亡")
		for i in 3: await RenderingServer.frame_post_draw
		await process_frame
		var start := Time.get_ticks_usec()
		if not flow.play(id):
			push_error("Unable to start replay")
			quit(1)
			return
		var last := start
		var hidden := 0
		var longest := 0
		var visible := 0
		var frames: Array[float] = []
		while frames.size()<5:
			await RenderingServer.frame_post_draw
			var now := Time.get_ticks_usec()
			if not flow.active() or now-start>600000000:
				push_error("Replay failed or timed out")
				quit(1)
				return
			if flow.preparing() or app.ui.loading():
				longest = maxi(longest,now-last)
				if flow.stage.on: hidden += now-last
			else:
				if visible==0: visible = now-start
				frames.append((now-last)*.001)
			last = now
		print("REPLAY ",JSON.stringify({"id":id,"click_to_visible_ms":visible*.001,
			"preparing_peak_ms":longest*.001,"covered_draw_ms":hidden*.001,"visible_frames_ms":frames}))
		flow.stop()
		await process_frame
	app.queue_free()
	await process_frame
	quit()
