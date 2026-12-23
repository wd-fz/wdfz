extends "res://tests/support/test_suite.gd"
## Replays share a clock with live presentation. Never depend on accumulated render frames.

func test_marks() -> void:
	var stamps := GradeScreen.new()
	root.add_child(stamps)
	var sounds: Array[String] = []
	stamps.sound.connect(func(band: String) -> void: sounds.append(band))
	var pictures := {}
	# The fixed crop fits the design width even with a small headless viewport.
	var can_read := DisplayServer.get_name()!="headless" and root.size.x>=640 and root.size.y>=220
	stamps.size = Vector2(640,220)
	for item: Dictionary in ScoreRules.GRADES:
		var letter := String(item.g)
		sounds.clear()
		stamps.show_grade(letter,true,false)
		stamps.set_process(false)
		stamps._process(.34*GradeScreen.DURATION)
		check(sounds.is_empty() and stamps.k>0.,letter+" writes before its sound")
		var first := ""
		if can_read: first = await _print_hash(stamps)
		stamps._process(.02*GradeScreen.DURATION)
		stamps._process(GradeScreen.DURATION)
		check(sounds==[ScoreRules.band(letter)] and stamps.k==1.,letter+" finishes and sounds once")
		var completed := ""
		if can_read:
			completed = await _print_hash(stamps)
			check(first!=completed and not pictures.has(completed),letter+" has motion and a distinct finish")
			pictures[completed] = true
		stamps.show_grade(letter,true,false,true)
		check(not stamps.is_processing() and stamps.k==1.,letter+" reduced picture is already final")
		if can_read:
			check(await _print_hash(stamps)==completed,letter+" reduced picture preserves the final ink")
		stamps.show_grade(letter)
		stamps.cancel()
		stamps._process(2.)
		check(sounds.size()==1 and not stamps.is_processing(),letter+" cancelled reveal stays silent")
	stamps.free()


func _print_hash(grade: GradeScreen) -> String:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := grade.get_viewport().get_texture().get_image()
	var area := Rect2i(Vector2i.ZERO,Vector2i(grade.size))
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(image.get_region(area).get_data())
	return ctx.finish().hex_encode()
