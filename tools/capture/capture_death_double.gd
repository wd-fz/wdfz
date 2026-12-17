extends SceneTree
## Isolated face studies and both sides of the hand contact. The first
## five shots control the expression clock independently of the stage.
const PLAYER := preload("res://game/presentation/actors/player.tscn")
const VIEWS := [Vector2(2.9,0),Vector2(3.164,0),Vector2(3.25,0),Vector2(3.25,.616),Vector2(3.162,.616)]
var output := "res://build/previews/death-double"


func _initialize() -> void:
	call_deferred("_run")


func _save(label: String) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	var frame := root.get_texture().get_image()
	var path := output.path_join(label+".jpg")
	if frame==null or frame.is_empty() or frame.save_jpg(path,.96)!=OK:
		push_error("Cannot capture "+path)
		return false
	return true


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="): output = arg.trim_prefix("--out=")
	if output.is_empty() or DirAccess.make_dir_recursive_absolute(output)!=OK:
		push_error("Cannot prepare "+output)
		quit(1)
		return
	root.size = Vector2i(672,378)
	root.content_scale_size = root.size
	var stage := Node3D.new()
	root.add_child(stage)
	var world := Node3D.new()
	stage.add_child(world)
	var player: PlayerController = PLAYER.instantiate()
	stage.add_child(player)
	player.enabled = false
	player.set_physics_process(false)
	player.camera.position = Vector3.UP*CampusGeometry.STANDING_EYE
	player.camera.current = true
	var cg := DeathCG.new()
	stage.add_child(cg)
	await process_frame
	var ok := true
	for id: String in StudentCast.IDS:
		cg.character = id
		cg.begin("twin",player,world,null,DeathCG.duration("twin",0.))
		var actor := cg.shots.twin.cast
		var rig := actor.skeleton
		if rig==null or rig.find_bone("Head")<0:
			push_error("No head joint on "+id)
			ok = false
		else:
			for i in VIEWS.size():
				cg.update(2.35)
				actor.sample("idle",VIEWS[i].x,VIEWS[i].y)
				var head := rig.to_global(rig.get_bone_global_pose(rig.find_bone("Head")).origin)
				var target := head+Vector3.UP*.037
				if VIEWS[i].y!=0.: target -= actor.global_basis.x*.035
				cg.cam.global_position = target-actor.global_basis.z*.458
				cg.cam.look_at(target,Vector3.UP)
				cg.cam.fov = 21.
				if not await _save("%s-%d"%[id,i]): ok = false
			for t: float in [3.533,4.156]:
				cg.update(t)
				if not await _save("%s-contact-%.3f"%[id,t]): ok = false
		cg.finish()
		await process_frame
		if not ok: break
		print("DOUBLE CAPTURED: "+id)
	stage.queue_free()
	await process_frame
	CampusData.clear_caches()
	quit(0 if ok else 1)
