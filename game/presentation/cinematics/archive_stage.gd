class_name ArchiveStage
extends Node3D
## Disposable presentation-only stage. No GameSession, profile, achievements or save callbacks.
signal finished
const PLAYER := preload("res://game/presentation/actors/player.tscn")
var router: WorldRouter
var player: PlayerController
var audio: AudioFx
var ui: GameUI
var settings: GameSettings
var cut: Node
var death: DeathCG
var on := false
var covered := false
var drawn := false
var _specializations := 0.0
var elapsed := 0.0
var duration := 0.0
var _lift: ElevatorModule
var _film: CanvasLayer
var _skip: CanvasLayer
var _stop: Button
var _clock := 700.0
var _paper_file: Dictionary = {}
var _reading_paper := false
var _previous_camera: Camera3D
var _road: CarChaseView
var _previous_mode := ""

# Map cells, measured from the room's own origin. The third value is the
# sightline in degrees. Outdoor anchors below follow the active campus layout.
const ROOM_SITES := {
	"misread":Vector3(28.4,4.5,20), "patrol":Vector3(25.5,17.5,90),
	"garage":Vector3(42.5,13.5,90), "car_entry":Vector3(35.9,6.55,0),
	"san":Vector3(13.5,13.5,0), "assimilation":Vector3(15.7,13.5,0),
	"trash":Vector3(5.5,8.4,0),
	"an:rite":Vector3(25.65,11.35,0), "an:twin":Vector3(13.27,15.18,0),
	"campus_fall":Vector3(24.5,3.5,-40), "paper_sender":Vector3(15.5,4.5,0),
	"window_gaze":Vector3(36.5,6.5,0), "mirror":Vector3(59.3,18.4,-90),
	"laugh":Vector3(26.5,17.4,90), "x.rules.knock":Vector3(12.5,4.41,180),
}

static func _outside_pose(id: String) -> Dictionary:
	var campus := CampusData.campus()
	var outside := CampusData.layout("out")
	var fallback: Dictionary = CampusData.archive().outdoor
	var at := CampusGeometry.to_scene(null,Vector2(fallback.x,fallback.y))
	var heading := -PI*.5
	match id:
		"an:exercise":
			at = CampusLandmarks.point(outside,campus,"playground")
			heading = PI
		"snow_weather", "whiteout":
			at = CampusLandmarks.on_plot(outside,"teach",Vector2(.32,0),Vector2(.7,-9.4))
			heading = PI*.61
		"frost_weather":
			at = CampusLandmarks.point(outside,campus,"eastroad")+Vector2(2.33,0.)
			heading = -1.875
		"fog_weather":
			at = CampusLandmarks.point(outside,campus,"terrace_top")+Vector2(0,2.62)
			heading = PI*.462
		"an:rain": at = CampusLandmarks.point(outside,campus,"garden")
		"an:moth": at = CampusLandmarks.on_plot(outside,"plaza",Vector2(.5,.5))
		"an:cup": at = CampusLandmarks.on_plot(outside,"teach",Vector2(.63,1),Vector2(0,1.9))
		"car_chase": at = CampusLandmarks.on_plot(outside,"garage",Vector2(.5,1),Vector2(0,1.7))
		"an:necker":
			at = CampusLandmarks.point(outside,campus,"eastwall")+Vector2(-6.9,2.0)
			heading = 0.
		"trap_out":
			at = CampusLandmarks.point(outside,campus,"northgate")+Vector2(0,12.4)
		"trap_wall":
			at = CampusLandmarks.on_plot(outside,"shed",Vector2(.375,0.),Vector2(0,-2.))
			heading = 0.
		"trap_beg":
			at = CampusLandmarks.point(outside,campus,"westgate")
			heading = PI
		_: heading = float(fallback.ang)
	return {"position":[at.x,CampusGeometry.outdoor_height(outside,at),at.y],"yaw":CampusGeometry.yaw_from_ang(heading),"pitch":0.0}

static func seconds_for(entry: Dictionary) -> float:
	var kind := String(entry.get("cut",""))
	if kind == "opening": return OpeningCut.DUR_FULL
	if kind in ["void_in","void_out"]: return 7.0 if kind=="void_in" else 6.0
	if kind != "":
		return EndingCut.PAPER_SECONDS if entry.get("end")=="facePaper" or kind==EndingCut.PAPER_REVIEW else float(EndingCut.DEFS.get(kind,{}).get("dur",0))
	var effect := String(entry.get("fx",""))
	return DeathCG.duration(DeathCG.resolve(String(entry.get("id","")),effect),0.0)

static func location(entry: Dictionary) -> String:
	return "out" if entry.get("cut")=="face" else String(entry.get("stage",""))


static func view_for(entry: Dictionary) -> CampusWorld.ArchiveView:
	var kind := String(entry.get("cut",""))
	if kind.is_empty():
		var scene := DeathCG.resolve(String(entry.get("id","")),String(entry.get("fx","")))
		if not DeathSceneCatalog.uses_live_world(scene): return CampusWorld.ArchiveView.LIGHT_ONLY
	# Only these cuts own every shot. Dismissal, cyber and the car return
	# to the campus, and portal borrows the laboratory's actual device.
	if kind in ["jump","boss_true","false_normal","inception","knife"] or entry.get("end") == "facePaper":
		return CampusWorld.ArchiveView.LIGHT_ONLY
	return CampusWorld.ArchiveView.SITE


func setup_router(entry: Dictionary, worlds: Array[WorldDefinition], options: GameSettings) -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	router = WorldRouter.new()
	router.worlds = worlds
	var mode := view_for(entry)
	router.world_preparing.connect(func(world: Node3D) -> void:
		if world is CampusWorld:
			world.render_options = options.graphics()
			world.archive_view = mode)
	add_child(router)


func begin(entry: Dictionary, worlds: Array[WorldDefinition], view: GameUI, options: GameSettings, muted: bool = false, character: String = StudentCast.DEFAULT, omen_only: bool = false) -> String:
	var kind := String(entry.get("cut",""))
	# Archive records carry a persistent source ID. Direct previews can use just a world and effect.
	var source := String(entry.get("id",""))
	var scene := DeathCG.resolve(source,String(entry.get("fx",""))) if kind.is_empty() else ""
	var shot_duration := DeathCG.duration(scene,0.0) if kind.is_empty() else seconds_for(entry)
	if shot_duration <= 0: return "未找到档案演出。"
	var stage := location(entry)
	var caller_camera := get_viewport().get_camera_3d()
	if router == null: setup_router(entry,worlds,options)
	var error := router.switch_to(stage)
	if not error.is_empty():
		router.free()
		router = null
		return error
	ui = view
	settings = options
	_paper_file = entry if entry.get("end") == "facePaper" else {}
	_reading_paper = false
	_previous_camera = caller_camera
	_previous_mode = ui._mode
	player = PLAYER.instantiate()
	add_child(player)
	player.enabled = false
	player.view_motion.shake_enabled = settings.get_int("shake") == 1 and settings.get_int("camera_motion") > 0
	player.view_motion.shake_strength = float(settings.get_int("camera_motion")) / 100.0
	player.set_physics_process(false)
	RenderQuality.apply_torch(player.camera.get_node("Torch"),settings.get_int("lighting_detail"),settings.graphics())
	player.camera.make_current()
	audio = AudioFx.new()
	audio.holding_cues = covered
	add_child(audio)
	audio.volume = settings.get_int("vol") / 100.0
	audio.muted = muted
	audio.ambience = false
	_clock = float(entry.get("hour",700.0/60.0))*60.0
	var pose: Dictionary
	# The exported start pose is in the aisle, one row away from the
	# desk. Use the same seated anchor as a fresh run, in replay only.
	var desk: SchoolModule
	if kind in ["opening", "false_normal"] or source == EntranceExam.CAUGHT_SOURCE:
		desk = SchoolModule.new(CampusData.rooms(),{},CampusData.campus())
		pose = desk.start_seated(stage)
		if pose.is_empty(): pose = CampusData.rules().start_pose()
		player.seated = true
	elif stage == "out":
		pose = _outside_pose(source)
	elif stage == MazeModule.ROOM:
		var rng := RandomNumberGenerator.new()
		rng.seed = 97
		pose = CampusData.maze_geometry().spawn(rng)
	elif entry.has("at"):
		var room: Dictionary = CampusData.rules().room(stage)
		var at: Dictionary = entry["at"]
		var p := CampusGeometry.to_scene(room,Vector2(room["ox"]+at["c"]*room["tw"],room["oy"]+at["r"]*room["th"]))
		pose = {"position":[p.x,0,p.y],"yaw":CampusGeometry.yaw_from_ang(at["ang"]),"pitch":0.0}
	elif source=="liftdoor" and not CampusData.lift_geometry().frame(stage).is_empty():
		# Stand just outside the real sill, facing out along its normal.
		var lift := CampusData.lift_geometry()
		var outward: Vector2 = lift.frame(stage).out
		var at := CampusGeometry.to_scene(CampusData.rules().room(stage),lift.world(stage,.961,0))
		pose = {"position":[at.x,0,at.y],"yaw":CampusGeometry.yaw_from_ang(outward.angle()),"pitch":0.}
	elif source in ["window_gaze","paper_sender"]:
		var room: Dictionary = CampusData.rules().room(stage)
		var gaze := WindowGazeModule.new(CampusData.rooms())
		pose = CampusData.rules().default_spawn(stage)
		for window: Dictionary in gaze.windows(stage):
			# The archive uses the same outside-wall window and obstruction rule
			# as the live gaze and paper modules, including the current map origin.
			var position: Vector2 = window.p + Vector2(0,window.nz)*room.th*2.8
			if CampusGeometry.tile_at(room,position) != ".": continue
			gaze.set_context({"x":position.x,"y":position.y})
			if not gaze._clear(stage,window): continue
			var p := CampusGeometry.to_scene(room,position)
			pose = {"position":[p.x,0,p.y],"yaw":0.0 if window.nz==1 else PI,"pitch":0.0}
			if source=="window_gaze":
				var figure := WindowGazeView.new()
				var point := CampusGeometry.to_scene(room,window.p)
				figure.build(float(window.nz))
				router.world_instance().add_child(figure)
				figure.position = Vector3(point.x,0,point.y)
				figure.track(figure.get_parent_node_3d().to_global(Vector3(p.x,CameraMotion.EYE,p.y)))
			break
	elif kind.is_empty() and ROOM_SITES.has(source):
		var cell: Vector3 = ROOM_SITES[source]
		var room: Dictionary = CampusData.rules().room(stage)
		var p := CampusGeometry.to_scene(room,Vector2(room.ox + cell.x*room.tw,room.oy + cell.y*room.th))
		pose = {"position":[p.x,0,p.y],"yaw":deg_to_rad(cell.z),"pitch":0.0}
	else:
		pose = CampusData.rules().default_spawn(stage)
	player.restore_pose(pose)
	if scene in ["snow_weather", "whiteout"]:
		# The archive owns this yard. Only add the existing ground
		# cover here. The cut drives its own snowfall as time is scrubbed.
		var yard := router.world_instance() as CampusWorld
		if yard!=null: yard.display_snow(player.camera.global_position,Vector2(0,.774),settings.get_int("quality"))
	on = true
	ui.set_mode("replay")
	ui.cut_mode(true)
	_light()
	if kind == "opening":
		var classroom := ClassmatesView.new()
		router.world_instance().add_child(classroom)
		var mates := ClassmatesModule.new(CampusData.rooms())
		mates.set_seed("archive")
		classroom.build(CampusData.rules().room(stage),mates.layout(stage)["seats"])
		classroom.show_name_card(desk.name_card_seat(),character,desk.seat_card)
		var opening := OpeningCut.new()
		cut = opening
		add_child(opening)
		opening.audio = audio
		audio.ambience = settings.get_int("amb") != 0
		opening.reduce_flash = settings.get_int("reduce_flash")!=0
		opening.finished.connect(func(_skipped: bool) -> void: _done())
		opening.begin(router.world_instance(),CampusData.rules().room(stage),player,ui,false,character)
	elif kind in ["void_in","void_out"]:
		_lift = ElevatorModule.new(CampusData.rooms())
		_lift.reset()
		var maze := MazeCut.new()
		cut = maze
		add_child(maze)
		var context := MazeCutStage.new()
		context.player = player
		context.ui = ui
		context.audio = audio
		context.settings = settings
		context.geometry = CampusData.maze_geometry()
		context.elevator = _lift
		context.campus = CampusData.rules()
		context.scene = func() -> String: return String(router.current.world_id)
		context.can_stand = _can_stand
		maze.finished.connect(_done)
		var door: Dictionary = context.geometry.cfg["exits"][0] if kind == "void_out" else {}
		maze.begin_stage("in" if kind == "void_in" else "out",context,door,_exit_maze)
		maze._controls.hide()
	elif kind != "":
		var ending := EndingCut.new()
		cut = ending
		add_child(ending)
		ending.audio = audio
		ending.finished.connect(func(_skipped: bool) -> void: _done())
		if kind == "portal": (router.world_instance() as CampusWorld).show_portal(true)
		var opts := {"tsec":_clock, "paper_exit":entry.get("end") == "facePaper", "character":character,
			"ambience":settings.get_int("amb") != 0,
			"reduce_flash":settings.get_int("reduce_flash") == 1}
		if opts["paper_exit"]:
			opts["card_backdrop"] = true
			(router.world_instance() as CampusWorld).show_west_trial(1)
		if kind == "car": opts["switch"] = _car_out
		ending.begin(EndingCut.PAPER_REVIEW if opts.paper_exit else kind,router.world_instance(),CampusData.campus(),player,ui,Callable(),opts)
	else:
		death = DeathCG.new()
		add_child(death)
		death.audio = audio
		death.character = character
		death.options = settings
		duration = shot_duration*float(DeathSceneCatalog.BEATS[scene].omen[1]) if omen_only else shot_duration
		var site := router.world_instance()
		var eye: Camera3D
		if scene=="car_chase" or scene in CarChaseRules.DEATHS:
			site.hide()
			_road = _parked_road(scene)
			site = _road
			eye = _road.camera
			eye.make_current()
		death.begin_live(scene,player,site,ui,shot_duration,settings.get_int("reduce_flash") != 0,"full",eye)
	if is_instance_valid(cut):
		cut.set_process_input(false)
		cut.set_process_unhandled_input(false)
	_film = CanvasLayer.new()
	_film.layer = -1
	add_child(_film)
	var film := ColorRect.new()
	film.mouse_filter = Control.MOUSE_FILTER_IGNORE
	film.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var grain := ShaderMaterial.new()
	grain.shader = preload("res://game/presentation/cinematics/archive_projection.gdshader")
	grain.set_shader_parameter("grain", ReferenceFinishes.material("P09", 0).albedo_texture)
	film.material = grain
	_film.add_child(film)
	_skip = CanvasLayer.new()
	_skip.layer = 20
	add_child(_skip)
	_stop = Button.new()
	_stop.text = "返回档案馆"
	_stop.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_stop.position = Vector2(-194,-74)
	_stop.size = Vector2(170,50)
	_stop.pressed.connect(_done)
	_skip.add_child(_stop)
	if covered:
		# ALWAYS directors run even when their parent is disabled. Hold both,
		# without overwriting the caller's own set_process(false) for captures.
		process_mode = Node.PROCESS_MODE_DISABLED
		if cut != null: cut.process_mode = Node.PROCESS_MODE_DISABLED
		_skip.hide()
		if CampusStream.uses_dummy_renderer(): drawn = true
		else:
			_specializations = Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SPECIALIZATION)
			RenderingServer.frame_post_draw.connect(_first_draw)
	return ""


func _first_draw() -> void:
	# A cold draw can request a specialized pipeline that only runs on the
	# following draw. Cover that swap once, never wait for a global idle GPU.
	if _specializations >= 0. and Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SPECIALIZATION) > _specializations:
		_specializations = -1.
		return
	RenderingServer.frame_post_draw.disconnect(_first_draw)
	drawn = true


func reveal() -> void:
	if not on or not covered or not drawn: return
	covered = false
	process_mode = Node.PROCESS_MODE_ALWAYS
	if cut != null: cut.process_mode = Node.PROCESS_MODE_ALWAYS
	_stop.disabled = true
	_skip.show()
	audio.release_cues()


## Saved records identify a cause, not the road seed or an exact position.
## Stage one stationary frame of the existing road, without starting a chase.
func _parked_road(cause: String) -> CarChaseView:
	var view := CarChaseView.new()
	view.name = "ArchiveRoad"
	view.position = CarChaseView.STAGE_ORIGIN
	add_child(view)
	view.set_process(false)
	view.shake_enabled = false
	var state := CarChaseRules.new_state()
	var fork := float(CarChaseRules.FORKS[0][0])
	match cause:
		"drive_caught":
			state.merge({"distance":89.,"pursuit":CarChaseRules.PURSUIT_LIMIT-2.7},true)
		"drive_return_school":
			state.merge({"distance":fork+CarChaseRules.FORK_CLEAR-.3,"speed":20.,
				"branch":-int(CarChaseRules.FORKS[0][1])},true)
		"drive_crash":
			state.merge({"distance":fork-.1,"speed":24.,"steering":.34},true)
		_:
			var obstacle: Array = CarChaseRules.OBSTACLES[0]
			state.merge({"distance":float(obstacle[0])-7.5,"speed":22.,"x":obstacle[1],
				"pursuit":CarChaseRules.PURSUIT_LIMIT-5.8},true)
	view.update(state)
	view.camera.rotation.y = CarChaseView.heading(state)
	view._process(0.)
	return view


func _light() -> void:
	var world := router.world_instance() as CampusWorld
	if world != null and world.lighting != null:
		world.lighting.update(0,_clock,player.camera)
		ui.scene_post().parameter("exposure",world.lighting.post_exposure)

func _can_stand(w: Vector2, room: Dictionary, height: float) -> bool:
	var p := CampusGeometry.to_scene(room,w)
	var shape := SphereShape3D.new()
	shape.radius = CampusGeometry.PRAD*CampusGeometry.U2M
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = shape
	query.collision_mask = 1
	query.transform = Transform3D(Basis(),Vector3(p.x,height+.9,p.y))
	return get_world_3d().direct_space_state.intersect_shape(query,1).is_empty()

func _exit_maze() -> void:
	var travel: Dictionary = _lift.leave_maze("exit1")["travel"]
	router.switch_to(travel["world"])
	player.restore_pose(travel["pose"])
	_light()

func _car_out() -> Node3D:
	router.switch_to("out")
	_light()
	return router.world_instance()

func _process(dt: float) -> void:
	if not on: return
	elapsed += dt
	if is_instance_valid(_stop): _stop.disabled = elapsed < .4
	audio.update(dt,_mix())
	if death != null:
		death.update(elapsed)
		if elapsed >= duration: _done()

## What there is to hear of the place the scene is played in, and the sounds it holds on to.
func _mix() -> Dictionary:
	if is_instance_valid(cut) and cut is OpeningCut: return (cut as OpeningCut).heard().merged({"scene":String(router.current.world_id)})
	if is_instance_valid(cut) and cut is EndingCut: return (cut as EndingCut).heard().merged({"dead":true})
	if death == null: return {"dead":true}
	if is_instance_valid(_road): return {"dead":true,"held":death.held(),"road":0.0}
	var scene := String(router.current.world_id)
	return {"dead":true,"held":death.held(),"scene":scene,"out":scene=="out","stairwell":CampusData.rules().is_stairwell(scene)}


func _input(event: InputEvent) -> void:
	if not on or _reading_paper: return
	var key: bool = event is InputEventKey and event.pressed and not event.echo and event.physical_keycode in [KEY_SPACE,KEY_ENTER,KEY_ESCAPE]
	var tap: bool = event is InputEventScreenTouch and event.pressed
	var click: bool = event is InputEventMouseButton and event.pressed
	if key or tap or click:
		get_viewport().set_input_as_handled()
		if elapsed >= .4: _done()

func _done() -> void:
	if not on: return
	if not _paper_file.is_empty() and not _reading_paper:
		if cut is EndingCut and (cut as EndingCut).on:
			(cut as EndingCut).end(true)
			return
		_reading_paper = true
		if is_instance_valid(_film): _film.hide()
		if is_instance_valid(_skip): _skip.hide()
		ui.cut_mode(false)
		ui.show_ending(String(_paper_file.get("n","旧版片段")),"旧版片段",[_paper_file.get("d","")],"",PackedStringArray(),"","facePaper",{},_done)
		return
	cancel()
	finished.emit()

func cancel() -> void:
	if not on: return
	if RenderingServer.frame_post_draw.is_connected(_first_draw):
		RenderingServer.frame_post_draw.disconnect(_first_draw)
	if _reading_paper and is_instance_valid(ui): ui.hide_ending()
	_reading_paper = false
	on = false
	if is_instance_valid(cut): cut.cancel()
	if is_instance_valid(death): death.finish()
	if is_instance_valid(audio): audio.stop_all()
	if is_instance_valid(_film): _film.hide()
	if is_instance_valid(_skip): _skip.hide()
	var eye := _road.camera if is_instance_valid(_road) else (player.camera if is_instance_valid(player) else null)
	if is_instance_valid(eye) and eye.current:
		if is_instance_valid(_previous_camera) and _previous_camera.is_inside_tree(): _previous_camera.make_current()
		else: eye.clear_current(false)
	_previous_camera = null
	if is_instance_valid(ui):
		ui.cut_mode(false)
		ui.cut_caption("")
		ui.cut_flash(0)
		ui.cut_fade(0)
		ui.hide_death()
		ui.set_normal_world(0)
		if ui._mode=="replay" and not _previous_mode.is_empty(): ui.set_mode(_previous_mode)
	_previous_mode = ""
