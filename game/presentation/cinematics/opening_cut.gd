class_name OpeningCut
extends Node
## The exam hands off to the short sequence in the player's own seat. The student falls
## asleep in the ordinary classroom and first sees the simulation upon waking.
## The archive can replay the full sequence, including the ordinary classroom beforehand.
## Both sequences return the camera to the same seated first-person pose.

signal finished(skipped: bool)

const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
var _chalk_box: Node3D
const Signature := preload("res://game/presentation/cinematics/cut_signature.gd")
const Slumber := preload("res://game/presentation/cinematics/cut_slumber.gd")
const DUR_FULL := 26.0
const DUR_SHORT := 11.0
const SHORT_FROM := 0.58
const C0 := 45.0
const R0 := 7.0
const MID := 11.0
const AISLE_N := 9.5
const CAPTION_TIMES := [[0.03, 0.21], [0.24, 0.41], [0.42, 0.58], [0.59, 0.76], [0.78, 0.925], [0.93, 1.01]]

var on := false
var show_waking := false
var reduce_flash := false
var short := false
var audio: AudioFx  ## set by the caller; the opening's beat sounds (crackle, blink, wake)
var _sounded := {}
var k := 0.0
var cam: Camera3D
var _ui: GameUI
var _lighting: CampusLighting
var _normal_before := 0.0
var _room: Dictionary = {}
var _player: PlayerController
var _root: Node3D
var _other_teacher: OtherworldFigure
var _teacher: StudentAvatar
var _me: DeathDouble
var _pose: Slumber
var _signature: Signature
var _sun: DirectionalLight3D
var _edge: OmniLight3D
var _front: OmniLight3D
var _seat_pose := Transform3D.IDENTITY
var _original_fov := 72.
var _teacher_seen := true
var _mates_normal := false
var _steady := false
var _dust: MultiMeshInstance3D
var _dust_data: Array = []
var _flow := 0.0
var _seat_eye := Vector3.ZERO
var _seat_yaw := 0.0
var _board := Vector3.ZERO
var _dust3 := Vector3.ZERO
var _cams: Array = []
var _caption := ""
var _lines: PackedStringArray
var _classroom: ClassmatesView
var _mates: Array = []          # {node, base_y, kind, amp, f, ph}


static func duration(is_short: bool) -> float:
	return DUR_SHORT if is_short else DUR_FULL


## The caption line at the storyboard time K (0..1 of the full version), "" between lines.
static func line_at(kk: float, lines: PackedStringArray) -> String:
	for i in CAPTION_TIMES.size():
		var interval: Array = CAPTION_TIMES[i]
		if kk >= float(interval[0]) and kk < float(interval[1]): return lines[i]
	return ""


static func ease_k(x: float) -> float:
	var c := clampf(x, 0.0, 1.0)
	return c * c * (3.0 - 2.0 * c)


static func phase(kk: float, a: float, b: float) -> float:
	return ease_k((kk - a) / (b - a))


## Storyboard time of the version: short plays from SHORT_FROM to the end.
static func story_time(progress: float, is_short: bool) -> float:
	return SHORT_FROM + (1.0 - SHORT_FROM) * progress if is_short else progress


func _cell(gx: float, gy: float, y: float) -> Vector3:
	var w := Vector2(float(_room["ox"]) + gx * float(_room["tw"]), float(_room["oy"]) + gy * float(_room["th"]))
	var s := CampusGeometry.to_scene(_room, w)
	return Vector3(s.x, y, s.y)


func begin(world: Node3D, room: Dictionary, player: PlayerController, ui: GameUI, is_short: bool, character: String = StudentCast.DEFAULT) -> void:
	_room = room
	_player = player
	_ui = ui
	reduce_flash = reduce_flash or ui.reduce_motion
	_lighting = world.lighting if world is CampusWorld else null
	_normal_before = ui.scene_post().world_normal
	short = is_short
	_lines = OpeningStory.captions(character, is_short)
	ui.cut_mode(true)
	k = 0.0
	on = true
	process_mode = Node.PROCESS_MODE_ALWAYS
	_root = Node3D.new()
	_root.name = "OpeningProps"
	world.add_child(_root)
	cam = Camera3D.new()
	cam.name = "OpeningCamera"
	_original_fov = player.camera.fov
	_steady = not player.view_motion.shake_enabled
	cam.fov = _original_fov
	cam.near = player.camera.near
	cam.far = player.camera.far
	_root.add_child(cam)
	cam.current = true
	# The final view = where the player is looking at the start.
	_seat_pose = world.global_transform.affine_inverse()*player.camera.global_transform
	_seat_eye = _seat_pose.origin
	_seat_yaw = _seat_pose.basis.get_euler().y
	_board = _cell(C0 + 0.05, MID, 1.45)
	_tray()
	_dust3 = _cell(C0 + 5.5, R0 + 0.7, 1.75)
	_cams = [[_cell(C0+9.94,AISLE_N,1.49),_cell(C0+6.69,AISLE_N,1.37)],
		[_cell(C0+2.65,MID-1.48,1.49),_cell(C0+2.12,MID-1.18,1.405)]]
	# The teacher beside the board (facing the class, east), and "you" in your own chair (facing the board, west).
	_teacher = StudentAvatar.new()
	_teacher.name = "ClassTeacher"
	_root.add_child(_teacher)
	_teacher.dress_teacher()
	_teacher.advance("read",0.)
	_teacher.position = _cell(C0 + 0.62, MID, 0.0)
	_teacher.rotation.y = -PI / 2.0
	_other_teacher = OtherworldFigure.make("teacher")
	_root.add_child(_other_teacher)
	_other_teacher.transform = _teacher.transform
	_other_teacher.hide()
	_me = DeathDouble.make(character)
	_me.name = "SeatedProtagonist"
	_root.add_child(_me)
	_me.position = Vector3(_seat_eye.x,0,_seat_eye.z)
	_me.rotation.y = PI/2.
	_pose = Slumber.new(_me)
	if world is CampusWorld and is_instance_valid(world.ground_items):
		var corner := _me.position+Vector3(-.34,CampusGeometry.CLASSROOM_DESK_TOP,.32)
		var pack: Transform3D = world.ground_items.unit_pose(InventoryModule.STANDARD_PACK,corner,"")
		_pose.has_pack = pack.origin.is_finite()
	if not short:
		_signature = Signature.new(_root,_pose)
		if is_instance_valid(audio) and audio.enabled: _signature.prepare_sound(DUR_FULL)
	_daylight()
	_build_dust()
	# The classmates' small movements: some write (nodding forward again and again), some turn a page (a little turn), some stay.
	_classroom = world.get_node_or_null("Classmates") as ClassmatesView
	if _classroom != null:
		_mates_normal = _classroom.normal
		if is_instance_valid(_classroom.teacher):
			_teacher_seen = _classroom.teacher.visible
			_classroom.teacher.hide()
		var mr := RandomNumberGenerator.new()
		mr.seed = 4141
		var classroom := "%s:%d" % [_room.id, ClassmatesModule.OWN["class"]]
		for figure: Dictionary in _classroom.figures:
			if figure.teacher: continue
			var node: Node3D = figure.node
			var r := mr.randf()
			var kind := "write" if r < 0.5 else ("turn" if r < 0.78 else "still")
			var to_seat := node.position - _seat_eye
			var actor: OtherworldFigure = figure.actor
			_mates.append({"node": node, "base_y": node.rotation.y, "kind": kind, "amp": 0.0 if kind == "still" else (0.05 if kind == "write" else 0.06) + 0.05 * mr.randf(), "f": 0.35 + 0.55 * mr.randf(), "ph": mr.randf() * TAU,
				"turn_on_wake": node.get_meta("cls", "") == classroom, "seat_yaw": atan2(to_seat.x,to_seat.z),
				"rest": node.transform, "face": actor.face, "look": actor.face.transform})
	_ui.cut_fade(0.0)
	_apply(story_time(0.0, short))


func _daylight() -> void:
	_sun = DirectionalLight3D.new()
	_sun.light_color = Color("ffe2b6")
	_sun.rotation_degrees = Vector3(-32,145,0)
	_sun.light_cull_mask = CampusLighting.WORLD_LIGHT_MASK
	_root.add_child(_sun)
	_edge = _fill(_me.position+Vector3(-.67,1.69,-1.13),2.8,Color("ffe4c3"))
	_front = _fill(_teacher.position+Vector3(1.36,2.21,-.94),3.75,Color("fbe3c6"))


func _fill(at: Vector3, reach: float, tint: Color) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.omni_range = reach
	light.light_cull_mask = CampusLighting.WORLD_LIGHT_MASK
	light.light_color = tint
	light.position = at
	_root.add_child(light)
	return light


func _build_dust() -> void:
	var n := 160
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var quad := QuadMesh.new()
	quad.size = Vector2(.019,.019)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(1.,.95,.8,.48)
	var grad := GradientTexture2D.new()
	grad.fill = GradientTexture2D.FILL_RADIAL
	grad.fill_from = Vector2(0.5, 0.5)
	grad.fill_to = Vector2(1.0, 0.5)
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	grad.gradient = g
	mat.albedo_texture = grad
	quad.material = mat
	mm.mesh = quad
	mm.instance_count = n
	var boxes := [[C0 + 0.9, C0 + 2.9, R0 + 0.35, R0 + 1.6, 1.05, 2.35], [C0 + 4.5, C0 + 6.5, R0 + 0.35, R0 + 1.6, 1.05, 2.35],
		[C0 + 8.1, C0 + 10.1, R0 + 0.35, R0 + 1.6, 1.05, 2.35], [C0 + 0.35, C0 + 1.0, MID - 1.6, MID + 1.6, 1.3, 2.2]]
	var rng := RandomNumberGenerator.new()
	rng.seed = 26
	for i in n:
		var m := i % 10
		var bx: Array = boxes[0 if m < 3 else (1 if m < 6 else (2 if m < 8 else 3))]
		var p := _cell(lerpf(float(bx[0]), float(bx[1]), rng.randf()), lerpf(float(bx[2]), float(bx[3]), rng.randf()), lerpf(float(bx[4]), float(bx[5]), rng.randf()))
		_dust_data.append({"p": p, "ph": rng.randf() * TAU, "sp": .25+rng.randf()*.5, "size": .43+fmod(i*1.618,1.)})
	_dust = MultiMeshInstance3D.new()
	_dust.multimesh = mm
	_dust.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_root.add_child(_dust)


func _look(from: Vector3, to: Vector3) -> void:
	cam.position = from
	if from.distance_to(to) > 0.01:
		cam.look_at(_root.to_global(to), Vector3.UP)


## The mates at storyboard time K: still after 0.70 (they sit up straight again), frozen with the dust from 0.455.
static func mate_pose(kind: String, amp: float, f: float, ph: float, kk: float) -> Vector2:
	var t := minf(kk, 0.455) * DUR_FULL
	if kk >= 0.70 or amp == 0.0:
		return Vector2.ZERO
	var w := sin(t * f * TAU + ph)
	if kind == "write":
		return Vector2(amp * (0.55 + 0.45 * w), 0.0)          # (lean forward, turn)
	return Vector2(0.02, amp * w)


static func wake_stare(kk: float) -> float:
	return phase(kk, .824, .847) * (1.0 - phase(kk, .902, .920))


## Integral of the drift rate. The last .52 seconds slow to a stop.
static func chalk_time(kk: float) -> float:
	var brake := clampf(kk-.435,0.,.02)
	return DUR_FULL*(minf(kk,.435)+brake*(1.-brake/.04))


func _seconds(after: float, kk: float) -> float:
	return (kk-after)*(DUR_SHORT/(1.-SHORT_FROM) if short else DUR_FULL)


func _beats(kk: float) -> void:
	if audio == null or not is_instance_valid(audio):
		return
	if not short:
		# Paper changes hands across the room before it reaches us.
		if kk>=.061 and not _sounded.has("row"):
			_sounded.row = true
			if kk<.10: audio.play("scene.page",{"k":.48,"pitch":.94,"pan":-.37})
		if kk>=.165 and not _sounded.has("aisle"):
			_sounded.aisle = true
			if kk<.20: audio.play("scene.page",{"k":.58,"pitch":1.063,"pan":.42})
		if kk>=.243 and not _sounded.has("whistle"):
			_sounded.whistle = true
			# A little nearer than the one the school grounds play.
			if kk<.28: audio.play("campus.whistle",{"k":1.4,"pan":.61})
		if kk>=.415 and not _sounded.has("page"):
			_sounded.page = true
			if kk<.449: audio.play("scene.page",{"k":.847,"pan":-.15})
		if _signature!=null and is_instance_valid(_signature.nib):
			var pen := _signature.nib
			if kk<Signature.FIRST or kk>=Signature.LAST or not audio.enabled:
				if pen.playing: pen.stop()
			elif not _sounded.has("pen"):
				_sounded.pen = true
				pen.play((kk-Signature.FIRST)*DUR_FULL)
		if kk>=.574 and not _sounded.has("collected"):
			_sounded.collected = true
			if kk<.617: audio.play("scene.page",{"k":.45,"pitch":.88})
	if kk >= .76 and not _sounded.has("quiet"):
		_sounded["quiet"] = true
		audio.stop("world")
		audio.duck(.4)
	if _seconds(.76,kk) >= .4 and not _sounded.has("hum"):
		_sounded["hum"] = true
		audio.play("world.crackle", {"k": 0.6, "pan": 0.5})
	if kk >= 0.72 and not _sounded.has("flip"):
		_sounded["flip"] = true
		audio.play("ui.blink")
	if _seconds(.76,kk) >= .4 and not _sounded.has("wake"):
		_sounded["wake"] = true
		audio.play("foley.wake")
	if kk >= .847 and not _sounded.has("class_turn"):
		_sounded["class_turn"] = true
		audio.play("dread.chair", {"k": 0.6})


## For the mixer: the pupil's own class, until sleep has closed over it; then the air of the room he wakes in.
func heard() -> Dictionary:
	var kk := story_time(k,short)
	if kk>=.76: return {"staged":true}
	return {"exam":true,"staged":true,"class":1.-phase(kk,.70,.757),"under":phase(kk,.63,.70)}


func _reader(kk: float) -> void:
	_teacher.visible = kk<.72
	_other_teacher.visible = not _teacher.visible
	_other_teacher.face.rotation = Vector3(-.18,.31*phase(kk,.72,.79),-.11)
	if not _teacher.visible: return
	# The teacher holds a line, looks up and stops with the chalk.
	var hold := minf(kk,.455)
	var time := (minf(hold,.34)+maxf(0.,hold-.36))*DUR_FULL
	var book := _teacher.animation
	if book!=null and book.is_playing() and book.current_animation_length>0.:
		var rig := _teacher.skeleton
		rig.reset_bone_poses()
		book.seek(fposmod(time,book.current_animation_length),true)
		var head := rig.find_bone("Head")
		if head>=0:
			var glance := phase(hold,.294,.346)*(1.-phase(hold,.364,.433))
			var delta := Vector3(.237*glance+.021*sin(time*2.1),.2*glance,.035*glance)
			rig.set_bone_pose_rotation(head,rig.get_bone_pose_rotation(head)*Quaternion.from_euler(delta))


func _class(kk: float) -> void:
	if not is_instance_valid(_classroom): return
	_classroom.set_normal(kk<.72)
	var stare := wake_stare(kk)
	for m: Dictionary in _mates:
		var node: Node3D = m.node
		if not is_instance_valid(node): continue
		var seated: Transform3D = m.rest
		var p := mate_pose(m.kind,m.amp,m.f,m.ph,kk)
		# Tip from the chair, not from the floor.
		var pivot := Vector3.UP*.51
		var lean := Basis.from_euler(Vector3(-p.x,p.y,0))
		node.transform = seated*Transform3D(lean,pivot-lean*pivot)
		var face: MeshInstance3D = m.face
		if not is_instance_valid(face): continue
		face.transform = m.look
		if stare>0. and m.turn_on_wake:
			# A single simultaneous look. The bodies and chairs stay put.
			var turn := angle_difference(m.base_y,m.seat_yaw)*stare
			face.rotate_y(turn)
			face.rotate_object_local(Vector3.RIGHT,.045*stare)


func _tray() -> void:
	var kit := Detail.Parts.new()
	kit.part(Vector3(.097,-.537,0),Vector3(.166,.018,3.86),Color("574a3a"))
	kit.part(Vector3(.175,-.53,0),Vector3(.014,.033,3.86),Detail.STEEL)
	for side: float in [-1.,1.]:
		kit.part(Vector3(.084,-.571,1.79*side),Vector3(.082,.058,.031),Detail.INK)
	for i in 13:
		var start := Vector3(.067+.048*absf(cos(i)), -.519, -.49-i*.071)
		kit.spindle(start,start+Vector3(.037*sin(i),0,.058),.008,.007,[Detail.IVORY,Color("a2cec1"),Color("ebbc89")][i%3],9)
	for i in 37:
		kit.part(Vector3(.083+.053*cos(i*1.8),-.526,sin(i*1.7)*1.52),Vector3(.007,.005,.009),Detail.IVORY)
	kit.part(Vector3(.098,-.512,1.19),Vector3(.076,.038,.168),Detail.INK)
	kit.part(Vector3(.098,-.487,1.19),Vector3(.077,.013,.171),Color("a78455"))
	# A perforated cardboard chalk box with an open lid.
	kit.part(Vector3(.084,-.471,-1.612),Vector3(.097,.115,.077),Detail.JADE)
	kit.part(Vector3(.134,-.466,-1.612),Vector3(.003,.039,.065),Detail.IVORY)
	kit.part(Vector3(.048,-.381,-1.612),Vector3(.007,.073,.072),Detail.IVORY,Vector3(0,0,.31))
	for i in 4:
		var tip := Vector3(.087,-.421,-1.634+i*.014)
		kit.spindle(tip,tip+Vector3(.004*i,.024+i*.009,0),.006,.006,Detail.IVORY)
	_chalk_box = Detail.mount(_root,kit,"ChalkTray",false,.19)
	_chalk_box.position = _board


func _chalk(kk: float) -> void:
	_flow = chalk_time(kk)
	_dust.visible = kk<.74
	for i in _dust_data.size():
		var d: Dictionary = _dust_data[i]
		var p: Vector3 = d.p
		var t := _flow*float(d.sp)
		var ph := float(d.ph)
		var drift := Vector3(sin(t+ph)*.12,sin(t*.7+ph*2.)*.08-t*.02,cos(t*.8+ph)*.1)
		_dust.multimesh.set_instance_transform(i,Transform3D(Basis.from_scale(Vector3.ONE*float(d.size)),p+drift))


func _apply(kk: float) -> void:
	var norm := 1.-phase(kk,.72,.76)
	_ui.set_normal_world(norm)
	_beats(kk)
	_reader(kk)
	_class(kk)
	_chalk(kk)
	var writing := _signature!=null and kk>=Signature.BEGIN and kk<Signature.END
	if _signature!=null: _signature.desk.visible = writing
	_me.visible = kk<.73 and not writing
	if _me.visible: _pose.sample(kk,kk*DUR_FULL)
	_sun.light_energy = .41*norm
	_edge.light_energy = .83*norm
	_front.light_energy = .99*norm
	var line := line_at(kk,_lines)
	if line!=_caption:
		_caption = line
		_ui.cut_caption(line)
	_ui.cut_fade(0.)
	_pose.brace(kk)
	if writing:
		_signature.sample(kk,cam,_steady)
		_ui.cut_fade(Signature.shade(kk,reduce_flash))
	else:
		_view(kk)
	if is_instance_valid(_lighting):
		_lighting.world_normal = norm
		_lighting.update(0,700.,cam)
		if writing and is_instance_valid(_lighting.cam_light): _lighting.cam_light.light_energy *= .092


func _view(kk: float) -> void:
	var th := _teacher.position+Vector3(.12,1.46,0)
	cam.near = minf(.036,_player.camera.near)
	if kk<.24:
		var t := .55 if _steady else phase(kk,0.,.24)
		cam.fov = 54.
		var a: Vector3 = _cams[0][0]
		_look(a.lerp(_cams[0][1],t),_board.lerp(th,t))
		_ui.cut_fade(1.-phase(kk,0.,.03))
	elif kk<.42:
		var t := .6 if _steady else phase(kk,.24,.42)
		cam.fov = 36.
		var a: Vector3 = _cams[1][0]
		_look(a.lerp(_cams[1][1],t),th)
	elif kk<.58:
		var t := .52 if _steady else phase(kk,.42,Signature.BEGIN)
		cam.fov = 46.
		var eye := _me.position+Vector3(1.45+.125*t,1.43,-1.82)
		_look(eye,_dust3-Vector3(0,.36*t,0))
	elif kk<.76:
		_sleep(kk)
	else:
		_wake(kk)


func _sleep(kk: float) -> void:
	var t := phase(kk,.58,.662)
	var up := 1.-RealityWake.lift(_seconds(.662,kk))
	var side := Vector3(lerpf(-1.03,-.506,t),0.,lerpf(-1.19,-.66,t))
	cam.fov = 45.
	var from := RealityWake.seated_eye(_me.position,up,PI/2.)+side
	# Follow the drop of the head on the same curve as the camera.
	# A fixed target tilts up too sharply and crops the crown mid-shot.
	var target := _me.position+Vector3(-.18-.205*t,1.048+(.126*up-.094)*t,-.047)
	if _steady:
		# Keep the folded sleeve above the caption without moving the
		# camera during the nod, even on a short landscape viewport.
		cam.fov = 47.5
		from = _me.position+Vector3(-.825,1.156,-.947)
		target = _me.position+Vector3(-.296,.912,-.04)
	_look(from,target)
	var fade := phase(kk,.703,.73)
	if short: fade = maxf(fade,1.-phase(kk,SHORT_FROM,story_time(.04,true)))
	_ui.cut_fade(fade)


func _wake(kk: float) -> void:
	var t := phase(kk,.795,.86)
	if _steady: t = float(kk>=.824)
	var eye := _seat_eye+Vector3(-.17,-.147,0)*(1.-t)
	cam.position = eye
	cam.basis = Basis.from_euler(Vector3(-.857,_seat_yaw,0)).slerp(_seat_pose.basis,t)
	cam.fov = lerpf(57.,_original_fov,t)
	if t>=1.:
		cam.transform = _seat_pose
		cam.fov = _original_fov
		cam.near = _player.camera.near
	var fade := 1.-phase(kk,.76,.799)
	if _steady:
		# No camera swing in the steady cut. Briefly shade the lit
		# desktop before switching to the darker board at eye level.
		fade = maxf(fade,.38*phase(kk,.807,.824)*(1.-phase(kk,.824,.839)))
	_ui.cut_fade(fade)


func _process(delta: float) -> void:
	tick(delta)


static func is_skip_input(event: InputEvent) -> bool:
	return (event is InputEventKey and event.pressed and not event.echo) or (event is InputEventMouseButton and event.pressed) or (event is InputEventScreenTouch and event.pressed)


func _unhandled_input(event: InputEvent) -> void:
	if on and is_skip_input(event):
		end(true)
		get_viewport().set_input_as_handled()


## Real seconds (the game is paused; the app calls this from a process that always runs).
func tick(delta: float) -> void:
	if not on:
		return
	if not is_instance_valid(_root) or not _root.is_inside_tree() or not is_instance_valid(_dust) or not is_instance_valid(cam) or not cam.is_inside_tree():
		cancel()
		return
	k += delta / duration(short)
	if k >= 1.0:
		end(false)
		return
	_apply(story_time(k, short))


func end(skipped: bool) -> void:
	if skipped and show_waking and story_time(k, short) < .88:
		k = maxf(k, (.72 - SHORT_FROM) / (1.0 - SHORT_FROM))
		return
	_finish(skipped, true)


func cancel() -> void:
	_finish(true, false)


func _finish(skipped: bool, notify: bool) -> void:
	if not on:
		return
	on = false
	if _signature!=null and is_instance_valid(_signature.nib): _signature.nib.stop()
	if is_instance_valid(_ui):
		_ui.set_normal_world(_normal_before)
	if is_instance_valid(_lighting) and _lighting.is_inside_tree():
		_lighting.world_normal=_normal_before
		_lighting.update(0,700.0,_player.camera if is_instance_valid(_player) else null)
	if is_instance_valid(_ui):
		_ui.cut_mode(false)
		_ui.cut_fade(0.0)
		_ui.cut_caption("")
	if is_instance_valid(_classroom):
		_classroom.set_normal(_mates_normal)
		if is_instance_valid(_classroom.teacher): _classroom.teacher.visible = _teacher_seen
	for m: Dictionary in _mates:
		if is_instance_valid(m.node): (m.node as Node3D).transform = m.rest
		if is_instance_valid(m.face): (m.face as MeshInstance3D).transform = m.look
	_mates = []
	_classroom = null
	if is_instance_valid(_player) and is_instance_valid(_player.camera):
		_player.camera.current = true
	if is_instance_valid(_root):
		_root.hide()
		_root.queue_free()
	if notify:
		finished.emit(skipped)
