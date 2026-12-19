extends SceneTree
## Whole-cast turnaround review: every playable/NPC actor and every rebuilt otherworld figure, seen from
## both sides at 15°, 30°, 45°, 60°, 75°, in profile (90°), from the front (0°) and from behind (180°),
## as full body and as head close-up, plus each animation clip sampled at four phases from a three-quarter view.
## Uses the imported GLBs, the game's character palette and fixed orthographic cameras.
##   godot --path . --script res://tools/remodel/approved/turnaround.gd -- <output folder> [id ...]
## Writes <id>-body.jpg, <id>-head.jpg, <id>-motion.jpg and turnaround.json (sizes, clips, heights).
const ActorMaterials = preload("res://game/presentation/world/render_materials.gd")
const ACTORS := {
	"lin": "res://assets/characters/approved/lin.glb",
	"shen": "res://assets/characters/approved/shen.glb",
	"qiao": "res://assets/characters/approved/qiao.glb",
	"xu": "res://assets/characters/approved/xu.glb",
	"class_boy": "res://assets/characters/approved/class_boy.glb",
	"class_girl": "res://assets/characters/approved/class_girl.glb",
	"teacher": "res://assets/characters/approved/teacher.glb",
	"x01_patroller": "res://assets/campus/figures/otherworld/approved/patroller.glb",
	"x02_roam": "res://assets/campus/figures/otherworld/approved/roam.glb",
	"x03_corridor": "res://assets/campus/figures/otherworld/approved/corridor.glb",
	"x04_teacher": "res://assets/campus/figures/otherworld/approved/teacher.glb",
	"x05_person": "res://assets/campus/figures/otherworld/approved/person.glb",
	"x06_perimeter": "res://assets/campus/figures/otherworld/approved/perimeter.glb",
	"x07": "res://assets/campus/figures/otherworld/approved/x07.glb",
	"x07b": "res://assets/campus/figures/otherworld/approved/x07b.glb",
}
## Viewer-side yaw, 0 = facing the camera (the GLBs face -Z); negative turns the actor's right side towards the camera.
const ANGLES := [-90, -75, -60, -45, -30, -15, 0, 15, 30, 45, 60, 75, 90, 180]
const CELL := Vector2i(150, 330)
const HEAD := Vector2i(150, 180)
const MOTION := Vector2i(150, 300)
const PHASES := [0.0, 0.25, 0.5, 0.75]
var stage := Node3D.new()
var camera := Camera3D.new()
var report := {}


func _initialize() -> void:
	call_deferred("_run")


func _light() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("2b2d31")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = .62
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	camera.environment = env
	for spec: Array in [[Vector3(-35, 150, 0), .78], [Vector3(-12, -125, 0), .30], [Vector3(-30, 20, 0), .55]]:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = spec[0]
		sun.light_energy = spec[1]
		stage.add_child(sun)


func _actor(path: String) -> Node3D:
	var actor := (load(path) as PackedScene).instantiate() as Node3D
	for mesh: MeshInstance3D in actor.find_children("*", "MeshInstance3D", true, false):
		ActorMaterials.apply_character_palette(mesh.mesh)
	return actor


func _bounds(actor: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for mesh: MeshInstance3D in actor.find_children("*", "MeshInstance3D", true, false):
		if not mesh.is_visible_in_tree() or mesh.mesh == null:
			continue
		var b := mesh.global_transform * mesh.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box


func _grab(size: Vector2i) -> Image:
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var frame := root.get_texture().get_image()
	frame.convert(Image.FORMAT_RGB8)
	return frame


func _row(path: String, count: int, cell: Vector2i, frame_height: float, centre_y: float,
		place: Callable) -> Image:
	# One actor per frame: neighbours never overlap, cast shadows or show through alpha-blended hair.
	root.size = cell
	camera.size = frame_height
	camera.look_at_from_position(Vector3(0, centre_y, 4), Vector3(0, centre_y, 0))
	var strip := Image.create_empty(cell.x * count, cell.y, false, Image.FORMAT_RGB8)
	for i in count:
		var actor := _actor(path)
		stage.add_child(actor)
		place.call(actor, i)
		var image: Image = await _grab(cell)
		strip.blit_rect(image, Rect2i(Vector2i.ZERO, cell), Vector2i(i * cell.x, 0))
		stage.remove_child(actor)
		actor.free()
	return strip


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0]
	var only := args.slice(1)
	DirAccess.make_dir_recursive_absolute(out)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.add_child(stage)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	stage.add_child(camera)
	camera.current = true
	_light()
	for id: String in ACTORS:
		if not only.is_empty() and not only.has(id):
			continue
		var path: String = ACTORS[id]
		var probe := _actor(path)
		stage.add_child(probe)
		await process_frame
		var box := _bounds(probe)
		var player := probe.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var clips: Array = []
		if player:
			for clip in player.get_animation_list():
				if clip != "RESET":
					clips.append(clip)
		stage.remove_child(probe)
		probe.free()
		var height := box.end.y
		var face_y := height - .13
		report[id] = {"height_m": snappedf(height, .001), "width_m": snappedf(box.size.x, .001),
			"depth_m": snappedf(box.size.z, .001), "clips": clips}
		# WDFZ_TURN_QUICK=1: front, both profiles, one oblique and the back, no motion.
		var quick := OS.get_environment("WDFZ_TURN_QUICK") == "1"
		var angles: Array = [0, -45, -90, 90, 180] if quick else ANGLES
		var turn := func(actor: Node3D, i: int) -> void:
			actor.rotation_degrees.y = 180 + angles[i]
			# The quick sheet stands the actor in its idle clip instead of the bind pose.
			var idle := actor.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if quick and idle and idle.has_animation("idle_loop"):
				idle.play("idle_loop")
				idle.seek(0., true)
				idle.pause()
		var body: Image = await _row(path, angles.size(), CELL, height * 1.08, height * .5, turn)
		body.save_jpg(out.path_join(id + "-body.jpg"), .92)
		var head: Image = await _row(path, angles.size(), HEAD, .42, face_y, turn)
		head.save_jpg(out.path_join(id + "-head.jpg"), .92)
		if clips.is_empty() or quick:
			continue
		var sheet := Image.create_empty(MOTION.x * PHASES.size() * 2, MOTION.y * int(ceil(clips.size() / 2.0)),
			false, Image.FORMAT_RGB8)
		sheet.fill(Color("2b2d31"))
		for c in clips.size():
			var clip: String = clips[c]
			var pose := func(actor: Node3D, i: int) -> void:
				actor.rotation_degrees.y = 180 - 35
				var p := actor.find_child("AnimationPlayer", true, false) as AnimationPlayer
				p.play(clip)
				p.seek(p.get_animation(clip).length * PHASES[i], true)
				p.pause()
			var strip: Image = await _row(path, PHASES.size(), MOTION, height * 1.25, height * .5, pose)
			sheet.blit_rect(strip, Rect2i(Vector2i.ZERO, strip.get_size()),
				Vector2i((c % 2) * MOTION.x * PHASES.size(), (c / 2) * MOTION.y))
		sheet.save_jpg(out.path_join(id + "-motion.jpg"), .9)
		print(id, " ", report[id])
	var f := FileAccess.open(out.path_join("turnaround.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(report, " "))
	f.close()
	quit()
