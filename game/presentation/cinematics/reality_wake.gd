class_name RealityWake
extends "res://game/presentation/cinematics/ending_classroom.gd"
## Shared three-second ending shot from the seated player’s eyes.
const SECONDS := 3.0
const ROUTES := ["face", "car_tail", "portal", "cyber", "dismissal", "international"]
const CHAIR := 1.27
const NEXT_PAGE := 1.864
const CALL := Group.Speaker.CALL
const TICK := 1.356
const STILL := 2.47
const PHOTO := 2.50
const FADE := 2.548
const CLOCK_CUT := 1.296
const CALLER_CUT := Group.Speaker.CLOSE_UP
var reduced := false
var steady := false
var ambience := true
var _heard := -1.
var _post: ScenePost
var _photo: SubViewport


static func lift(seconds: float) -> float:
	return smoothstep(0.0, .8, seconds)


static func seated_eye(at: Vector3, rise: float, yaw: float = PI / 2) -> Vector3:
	return at + Vector3(-sin(yaw), 0, -cos(yaw)) * (.26 * (1.0 - rise)) + Vector3.UP * lerpf(.88, 1.35, rise)


func apply(t: float, camera: Camera3D, ui: GameUI) -> void:
	camera.environment = env
	ui.set_normal_world(1)
	ui.cut_flash(0)
	_post = ui.scene_post()
	_post.daylight_insert(true)
	var rise := lift(t-.3)
	desk.sample(t,rise)
	_watch(t)
	group.sample(t)
	_look(t,rise,camera)
	ui.cut_caption(_caption(t) if ui.subtitle_mode>0 else "")
	ui.cut_fade(_shade(t))
	_sound_at(t)


func _shade(t: float) -> float:
	var fade := maxf(1.-smoothstep(.3,.817,t),smoothstep(FADE,SECONDS,t))
	if not reduced: return fade
	# Ease both sides of the cut to the bright wall or the doorway.
	var at := 0.
	match _detail:
		"dismissal": at = CLOCK_CUT
		"international","portal": at = CALLER_CUT
		_: return fade
	return maxf(fade,.113*(1.-smoothstep(.043,.312,absf(t-at))))


# A skip can create and pose the whole classroom in one call. Send
# its final transforms and skin poses before the off-screen draw.
func prepare_still() -> void:
	for part: VisualInstance3D in find_children("*","VisualInstance3D",true,false):
		part.force_update_transform()
	for skeleton: Skeleton3D in find_children("*","Skeleton3D",true,false):
		skeleton.force_update_transform()
		skeleton.notification(Skeleton3D.NOTIFICATION_UPDATE_SKELETON)


# Photograph the actual posed classroom, with its daylight grade, without
# reading the window's previous frame or any menus above the film. This
# shares the existing room and only renders once at card resolution.
func request_photo(eye: Camera3D, warmup: bool) -> void:
	if is_instance_valid(_photo): return
	var size := Vector2i(eye.get_viewport().get_texture().get_size())
	if size.x<=0 or size.y<=0: return
	if size.x>960: size = Vector2i(960,maxi(1,roundi(960.*size.y/size.x)))
	_photo = SubViewport.new()
	_photo.name = "ClassroomPhoto"
	_photo.size = size
	_photo.world_3d = eye.get_world_3d()
	_photo.gui_disable_input = true
	_photo.handle_input_locally = false
	_photo.render_target_update_mode = SubViewport.UPDATE_DISABLED if warmup else SubViewport.UPDATE_ONCE
	add_child(_photo)
	var lens := Camera3D.new()
	lens.environment = env
	lens.cull_mask = CampusLighting.CUT_LAYER
	lens.keep_aspect = eye.keep_aspect
	lens.set_perspective(eye.fov,eye.near,eye.far)
	_photo.add_child(lens)
	lens.global_transform = eye.global_transform
	lens.make_current()
	lens.force_update_transform()
	var grade := ColorRect.new()
	grade.material = _post.material
	grade.color = _post.color
	grade.size = size
	_photo.add_child(grade)


func expose_photo() -> void:
	if is_instance_valid(_photo): _photo.render_target_update_mode = SubViewport.UPDATE_ONCE


func photo_texture() -> ViewportTexture:
	return _photo.get_texture() if is_instance_valid(_photo) else null


func release() -> void:
	if is_instance_valid(_photo):
		_photo.render_target_update_mode = SubViewport.UPDATE_DISABLED
		_photo.queue_free()
		_photo = null
	if is_instance_valid(_post): _post.daylight_insert(false)
	_post = null


func _exit_tree() -> void:
	release()


func _look(t: float, rise: float, camera: Camera3D) -> void:
	var eye := seated_eye(seat,rise)
	var gaze := Vector3(-1.,lerpf(-1.55,.039,rise),0.).normalized()
	var target := book.transform*Primer.LABEL
	var offset := Vector3(.104,.151,.012)
	var turn := smoothstep(1.069,2.198,t)
	var lean := smoothstep(1.211,2.306,t)
	match _detail:
		"face":
			target += Vector3(.022,0,.036)
		"car_tail":
			target = desk.transform*desk.focus+Vector3(-.013,-.002,.02)
			offset = Vector3(.143,.186,.041)
		"cyber":
			target = desk.transform*desk.focus+Vector3(-.038,0,.006)
			offset = Vector3(.138,.172,-.028)
		"dismissal":
			target = clock.get_parent_node_3d().position
			offset = Vector3(.659,-.117,.149)
			turn = smoothstep(.789,1.291,t)
			lean = float(t>=CLOCK_CUT)
		"international","portal":
			target = reader.position+Vector3.UP*(1.456 if _detail=="international" else 1.388)
			offset = (eye-target).normalized()*(1.112 if _detail=="international" else 1.031)
			turn = smoothstep(.9,1.596,t)
			lean = float(t>=CALLER_CUT)
	var view := gaze.slerp(-offset.normalized(),turn)
	if _detail=="dismissal" and lean==0.: view = gaze.slerp((target-eye).normalized(),turn)
	eye = eye.lerp(target+offset,lean)
	if not steady:
		eye += Vector3(.0021*sin(t*4.),.0035*sin(t*3.2),.003*sin(t*2.4))*sin(PI*turn)
	camera.look_at_from_position(to_global(eye),to_global(eye+view),Vector3.UP)


func _caption(t: float) -> String:
	if t<1.2 or t>=STILL-.027: return ""
	match _detail:
		"international","portal":
			if _detail=="portal" and t>=1.879: return "到。"
			if t>=CALL: return "「%s。」"%_name
		"cyber":
			if t>=CHAIR and t<2.238: return "［隔壁传来拖椅声］"
		"dismissal":
			if t>=TICK: return "［秒针走动］"
	return ""


func _watch(t: float) -> void:
	var seconds := 41.
	for start in [TICK,TICK+1.]:
		var elapsed: float = t-start
		var motion := smoothstep(0.,.067,elapsed)
		# A quartz hand travels one division, then settles at the detent.
		if elapsed<.19: motion += .079*sin(PI*clampf((elapsed-.067)/.123,0.,1.))
		seconds += motion
	clock.rotation.z = -TAU*seconds/60.


func _sound_at(t: float) -> void:
	# A seek only plays the latest due sound. Rolling back cannot
	# replay either tick or add a second chair on the same showing.
	if t<=_heard: return
	var last := _heard
	_heard = t
	if t>=2.63 or not _sound.is_valid(): return
	if _detail=="dismissal" and t>=TICK:
		var at := TICK+floorf(t-TICK)
		if at>last: _emit("scene.tick",clock.global_position,.71,.667)
	elif _detail=="cyber" and t>=CHAIR:
		if CHAIR>last: _emit("dread.chair",to_global(seat+Vector3(-.77,.34,5.109)),.59,4.85)
	elif _detail in ["international","portal"] and t>=CALL:
		if CALL>last: _emit("dread.call",reader.to_global(Vector3(0,1.55,-.11)),.308,1.17)
	elif _detail=="face" and ambience and t>=NEXT_PAGE:
		if last<NEXT_PAGE and students.size()>1:
			_emit("scene.page",students[1].to_global(Vector3(.127,.81,-.387)),.281,.918)
	elif ambience:
		if t>=.466:
			if last<.466: _emit("scene.page",book.global_position,.36,.23)
		elif t>=.3 and last<.3:
			_emit("campus.bird",to_global(seat+Vector3(-2.6,2.17,-4.7)),.39,4.8)


func _emit(sound_id: String, at: Vector3, gain: float, distance: float) -> void:
	_sound.call(sound_id,{"k":gain,"pos":at,"world_pos":true,"unit":distance})
