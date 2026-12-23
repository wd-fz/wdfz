extends SceneTree
## Sample the same timeline positions on every run. Report CPU steps,
## preparation and the first draw separately. Never infer FPS from a
## headless or fixed-step run. Arguments: sample count, IDs, JSON path.
const DEFAULT := "cut:opening,patrol,snow_weather,end:false_normal,end:dismissal,end:face,end:portal,end:beast,end:cyber,end:international,end:inception,end:car"
const Warmup := preload("res://game/presentation/cinematics/archive_warmup.gd")
var options := GameSettings.new("user://cinematic-profile/settings.json")
var ui: GameUI
var maps: Array[WorldDefinition] = []
var visual := DisplayServer.get_name()!="headless"
var samples := 180


func _initialize() -> void:
	call_deferred("_run")


func _stats(values: Array[float]) -> Dictionary:
	if values.is_empty(): return {}
	var ordered := values.duplicate()
	ordered.sort()
	return {"p50":ordered[ordered.size()/2],"p95":ordered[ceili(ordered.size()*.95)-1],
		"max":ordered.back(),"over16":ordered.filter(func(x: float) -> bool: return x>1000./60.).size()}


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()>0: samples = int(args[0])
	var ids := (args[1] if args.size()>1 else DEFAULT).split(",",false)
	if samples<2 or ids.is_empty():
		push_error("Expected at least two samples and one archive ID")
		quit(1)
		return
	root.size = Vector2i(960,540)
	options.set_value("quality",0)
	CampusData.tier = 0
	CampusData.selected_model_detail = 0
	ui = preload("res://game/presentation/ui/game_ui.tscn").instantiate()
	root.add_child(ui)
	var rules := ArchiveRules.new(CampusData.archive())
	var sites := PackedStringArray(["out"])
	for id in ids:
		if not rules.entries.has(id) or rules.entries[id].get("cut") in ["void_in","void_out"]:
			push_error("Unknown ID or interactive clip: "+id)
			quit(1)
			return
		var site := ArchiveStage.location(rules.entries[id])
		if not sites.has(site): sites.append(site)
	for site in sites:
		maps.append(load("res://content/worlds/campus/%s.tres"%site))
	await process_frame
	await process_frame
	var results := []
	for id in ids:
		var result := await _sample(rules.entries[id])
		if result.is_empty():
			quit(1)
			return
		results.append(result)
		print("SCENE ", JSON.stringify(result))
		await process_frame
	ui.queue_free()
	await process_frame
	if args.size()>2:
		var file := FileAccess.open(args[2],FileAccess.WRITE)
		if file==null:
			push_error(error_string(FileAccess.get_open_error()))
			quit(1)
			return
		file.store_string(JSON.stringify(results,"  "))
	quit()


func _sample(entry: Dictionary) -> Dictionary:
	var stage := ArchiveStage.new()
	root.add_child(stage)
	var start := Time.get_ticks_usec()
	var at := start
	var pulses: Array[float] = []
	var assets := Warmup.new()
	assets.plan(entry,StudentCast.DEFAULT)
	stage.setup_router(entry,maps,options)
	while not assets.step(stage.router):
		pulses.append((Time.get_ticks_usec()-at)*.001)
		await process_frame
		at = Time.get_ticks_usec()
	var error := stage.begin(entry,maps,ui,options,true)
	assets.release()
	if not error.is_empty():
		push_error(error)
		stage.free()
		return {}
	var setup := (Time.get_ticks_usec()-start)*.001
	pulses.append((Time.get_ticks_usec()-at)*.001)
	stage.set_process(false)
	if stage.cut!=null: stage.cut.set_process(false)
	var duration := ArchiveStage.seconds_for(entry)
	var dt := duration/samples
	var steps: Array[float] = []
	var frames: Array[float] = []
	var first := 0.
	for i in samples:
		at = Time.get_ticks_usec()
		if stage.cut!=null: stage.cut.tick(dt)
		else: stage.death.update(i*dt)
		steps.append((Time.get_ticks_usec()-at)*.001)
		if visual: await RenderingServer.frame_post_draw
		else: await process_frame
		var wall := (Time.get_ticks_usec()-at)*.001
		if i==0: first = wall
		else: frames.append(wall)
		if not stage.on: break
	var report := {"id":entry.id,"renderer":DisplayServer.get_name(),"samples":steps.size(),
		"begin":setup,"loading":_stats(pulses),"first":first,"script":_stats(steps),
		"peak_index":steps.find(steps.max()),"frame":_stats(frames)}
	stage.cancel()
	stage.queue_free()
	await process_frame
	return report
