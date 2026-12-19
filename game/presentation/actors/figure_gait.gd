class_name FigureGait
extends RefCounted
## Sample locomotion by distance, so stopping or teleporting never runs a walk cycle.


const PatrolFooting := preload("res://game/presentation/actors/patrol_footing.gd")


static func fit_shoes(animation: AnimationPlayer, model: Node3D, rig: Skeleton3D) -> void:
	# The lit figure and its silhouette wrapper advance the same player.
	# Keep the correction on that player, so either route applies it once.
	animation.set_meta(&"gait_footing", PatrolFooting.new(model, rig))


static func attach(root: Node3D) -> void:
	var animation := root.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if animation == null: return
	animation.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	root.set_meta(&"gait_player", animation)


static func step(root: Node3D, distance: float, dt: float) -> void:
	if not root.has_meta(&"gait_player"): return
	var animation: AnimationPlayer = root.get_meta(&"gait_player")
	var moving := distance > .0001 and distance < 1.5
	if moving:
		if animation.current_animation != "walk":
			animation.play("walk", .14)
		animation.advance(distance / 1.25)
	elif animation.current_animation == "walk":
		animation.play("idle", .16)
		animation.advance(dt)
	elif animation.current_animation == "idle" and animation.current_animation_position < .20:
		animation.advance(dt)
	if animation.has_meta(&"gait_footing"):
		var footing: PatrolFooting = animation.get_meta(&"gait_footing")
		footing.place(animation)


## Sample a scripted pose from the shot's clock so replays can seek directly.
static func sample_clip(animation: AnimationPlayer, clip: String, seconds: float) -> void:
	if animation == null or not animation.has_animation(clip): return
	if animation.has_meta(&"gait_footing"):
		var footing: PatrolFooting = animation.get_meta(&"gait_footing")
		footing.reset()
	var take := animation.get_animation(clip)
	if animation.current_animation != clip: animation.play(clip, 0.0)
	var position := clampf(seconds, 0.0, take.length) if take.loop_mode == Animation.LOOP_NONE else fposmod(seconds, take.length)
	animation.seek(position, true)
