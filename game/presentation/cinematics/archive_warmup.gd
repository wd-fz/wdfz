extends "res://game/presentation/cinematics/scene_warmup.gd"
## Prepare only the sites the replay actually visits. The router takes
## ownership of completed geometry, just like an ordinary buffered crossing.
var _sites := PackedStringArray()
var _world: CampusWorld
var _model: Node3D
var _phase := 0
var _surfaces: SceneMaterials.MaterialPass
var _total := 0


# A settled selection may start one immutable site read while the player
# is still reading its description. Never build a scene or run a director here.
func prime(entry: Dictionary) -> void:
	if ArchiveStage.view_for(entry) == CampusWorld.ArchiveView.LIGHT_ONLY: return
	enqueue(_site_path(ArchiveStage.location(entry)))
	advance(1)


func _site_path(site: String) -> String:
	if site == "out" and _has_exterior(): return CampusWorld.BakedExterior.PATH % CampusData.tier
	return CampusData.scene_path(site)


func plan(entry: Dictionary, character: String) -> void:
	var kind := String(entry.get("cut",""))
	if ArchiveStage.view_for(entry) != CampusWorld.ArchiveView.LIGHT_ONLY:
		_sites.append(ArchiveStage.location(entry))
		if kind == "car" and not _sites.has("out"): _sites.append("out")
		for site in _sites:
			var source := _site_path(site)
			if not _reading.has(source): enqueue(source)
			if site=="out" and _has_exterior(): enqueue(CampusData.scene_path("link2_1"))
			for neighbour in CampusWorld.visual_ids(site):
				if neighbour != "out": enqueue(CampusData.scene_path(neighbour))
	var actors := []
	match kind:
		"opening": actors = ["cast/teacher","cast/"+character,"figure/teacher","figure/sit","cast/classmates"]
		"false_normal":
			enqueue(CampusData.scene_path("teach1"))
			actors = ["cast/teacher","cast/class_boy","cast/class_girl","cast/"+character]
		"dismissal","international":
			actors = ["figure/patroller"]
			if kind == "dismissal":
				# These sets are onscreen well before the final classroom.
				for id in ["admin2","teach1","stair_teach_w"]: enqueue(CampusData.scene_path(id))
				actors.append("figure/person")
			else:
				actors.append("cast/teacher")
			for pupil: String in StudentCast.IDS:
				if pupil != character: actors.append("cast/"+pupil)
		"portal": actors = ["figure/sit"]
		"face": actors = ["cast/class_boy","figure/person"]
		"":
			var scene := DeathCG.resolve(String(entry.get("id","")),String(entry.get("fx","")))
			if scene in ["abyss","assimilation"] or DeathSceneCatalog.BEATS.get(scene,{}).get("aftermath")=="seat":
				actors.append("cast/"+character)
			if DeathSceneCatalog.layout(scene)=="rollcall": actors.append("figure/patroller")
	for actor: String in actors: enqueue(CampusData.actor_key(actor))
	if (OS.has_feature("web") or CampusStream.uses_dummy_renderer()) and (kind in RealityWake.ROUTES or kind=="beast") and entry.get("end")!="facePaper":
		for path in EndingClassroom.Models.sources(kind,character): enqueue(path)
	_total = work_left()


func work_left() -> int:
	return _queue.size()+_reading.size()+_sites.size()*(CampusWorld.VISUAL_PHASES.size()+2)-_phase


func progress() -> float:
	return 1.-float(work_left()+1)/(_total+1)


func _has_exterior() -> bool:
	return CampusBatches.enabled and ResourceLoader.exists(CampusWorld.BakedExterior.PATH % CampusData.tier,"PackedScene")


func _source(id: String) -> Node3D:
	if id=="out" and _has_exterior():
		var model := CampusWorld.BakedExterior.instantiate(CampusData.tier)
		if model != null:
			var space := CampusSpace.new(CampusData.rooms(),_world.layout,CampusData.campus())
			CampusArchitecture.add_bridges(model,space,_world.material_quality(),true)
			return model
	return CampusData.instantiate_model(id)


func step(router: WorldRouter) -> bool:
	if not advance(2): return false
	if _sites.is_empty(): return true
	if _world == null:
		var id := _sites[0]
		_world = router.detached_region(id)
		if _world != null:
			_world.layout = CampusData.layout(id)
			_model = _source(id)
		if _model == null:
			# Keep the normal router's error reporting for unknown sites.
			if _world != null: _world.free()
			_world = null
			_sites.remove_at(0)
		return false
	var until := Time.get_ticks_usec()+CampusResident.VISUAL_BUDGET_USEC
	while _phase < CampusWorld.VISUAL_PHASES.size():
		var phase: String = CampusWorld.VISUAL_PHASES[_phase]
		if phase == "materials":
			if _surfaces == null: _surfaces = SceneMaterials.collect(_model)
			if not SceneMaterials.advance(_surfaces,_world.material_quality(),until): return false
			_surfaces = null
		_model = _world.advance_visual(_model,CampusData.tier,phase,phase=="materials")
		_phase += 1
		if Time.get_ticks_usec() >= until: return false
	_world._install_model(_model,CampusData.tier)
	_model = null
	_world.prepare_geometry()
	router.stream.keep(_world)
	_world = null
	_phase = 0
	_sites.remove_at(0)
	return false


func release() -> void:
	if is_instance_valid(_model): _model.free()
	if is_instance_valid(_world): _world.free()
	_surfaces = null
	_sites.clear()
	super.release()
