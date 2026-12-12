extends "../capture_rebuild.gd"
## The teacher's book is a second mesh, visible only in read_loop.

func _shot(name: String) -> void:
	var book := model.find_child("ReadingBook", true, false) as Node3D
	assert(book != null)
	book.visible = name.begins_with("read")
	var env := (camera.get_parent().get_child(0) as WorldEnvironment).environment
	env.background_color = Color("393e43")
	root.msaa_3d = Viewport.MSAA_4X
	if name.begins_with("read") or name.begins_with("speak"):
		var player := model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
		var clip := "read_loop" if book.visible else "speak_loop"
		assert(player.has_animation(clip))
		player.play(clip)
		player.seek(player.current_animation_length * float(name.get_slice("_", 1)) / 100.0, true)
		player.pause()
	await super._shot(name)
