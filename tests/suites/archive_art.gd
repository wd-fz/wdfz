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


func inspect_cut(cut: Node) -> void:
	if cut is OpeningCut:
		check(cut._chalk_box.is_visible_in_tree() and cut._signature!=null,
			"full playback owns its tray and writing surface")
		return
	if cut is MazeCut:
		var trim = cut._trim
		if cut.kind=="in":
			check(trim.trim.size()==3 and trim.trim[0].get_parent()==cut.doors[0] and trim.trim[1].get_parent()==cut.doors[1],
				"the two rubber edges retract with their own leaves")
		else:
			check(trim.slit.get_parent()==cut.cabin,"the door light belongs to the exit shot")
		return
	var film := cut as EndingCut
	if film==null: check(false,"unhandled cut"); return
	match film.kind:
		"international":
			var visit := film._visit
			visit.sample(6.74)
			var rig := visit.guard.skeleton
			var head := rig.find_bone("Head")
			var first := rig.get_bone_pose_rotation(head)
			visit.sample(7.91)
			visit.sample(6.74)
			check(first.is_equal_approx(rig.get_bone_pose_rotation(head)),"the second nod returns to the exact pose")
			visit.sample(10.32)
			check(visit.giver.visible and not visit.hand.visible,"the clerk holds the card before delivery")
			visit.sample(11.81)
			check(visit.giver.visible and visit.hand.visible,"two grips overlap during delivery")
			visit.sample(13.2)
			check(not visit.giver.visible and visit.hand.visible,"only the student's hand remains")
		"dismissal":
			var bell := film._bell
			var actor: OtherworldFigure = film._line[6]
			bell.descend(actor,6,.0)
			var place := actor.position
			var longest := 0.
			for i in range(1,81):
				bell.descend(actor,6,i*.05)
				longest = maxf(longest,place.distance_to(actor.position))
				place = actor.position
			check(longest<.065 and bell.height>0.,"no discontinuity at the return landing")
			check(film._windows[0].material_override!=film._windows[1].material_override,"floors go out separately")
		"cyber":
			var rack := film._shutdown
			rack.sample(1.,0,1.)
			var angle := rack.spindles[0].rotation.z
			rack.sample(2.2,0,1.)
			var stopped := rack.spindles[0].rotation.z
			rack.sample(2.9,0,1.)
			check(is_equal_approx(stopped,rack.spindles[0].rotation.z) and not is_equal_approx(angle,stopped),"coasting fans settle before leaving the aisle")
			rack.sample(1.,0,1.)
			check(is_equal_approx(angle,rack.spindles[0].rotation.z),"seeking into the deceleration restores the blade angle")
		"portal":
			check(film._coil!=null and film._coil.flux.instance_count>0,"the lab uses a physical charge gauge and particles")
			film._apply(.28)
			var mask := film.cam.cull_mask
			var passage := film._transit
			film._apply(9.615/14.)
			check(passage.stage.visible and not passage.exit_rim.visible and is_zero_approx(passage.shell.get_blend_shape_value(0))
				and is_zero_approx(passage.guides.albedo_color.a),"the field is still closed when the camera layer switches")
			film._apply(9.73/14.)
			var opening := passage.shell.get_blend_shape_value(0)
			check(opening>.2 and opening<.8 and is_equal_approx(passage.exit_rim.scale.x,opening)
				and passage.guides.albedo_color.a>0. and passage.guides.albedo_color.a<1.,"the room and rails emerge gradually beyond the lip")
			film._apply(10./14.)
			check(is_equal_approx(passage.shell.get_blend_shape_value(0),1.)
				and passage.exit_rim.visible and passage.exit_rim.scale.is_equal_approx(Vector3.ONE),"the end of the passage is fully open")
			var entry := film.cam.global_transform
			var leaf := film._transit.pages[0].global_transform
			check(film._transit.stage.visible and film.cam.cull_mask!=mask,"the passage has its own draw layer")
			film._apply(.9)
			check(not film._transit.stage.visible and film.cam.cull_mask==mask,"waking leaves the passage layer")
			film._apply(9.73/14.)
			check(is_equal_approx(passage.shell.get_blend_shape_value(0),opening),"a reverse seek restores the opening")
			film._apply(.28)
			check(not film._transit.stage.visible and film.cam.cull_mask==mask,"rewinding restores the lab")
			film._apply(10./14.)
			check(film.cam.global_transform.is_equal_approx(entry) and film._transit.pages[0].global_transform.is_equal_approx(leaf),
				"the lens and the page return to their original positions after seeking through the exit")
		"face":
			check(film._west.reader.optics!=null,"a tracking lens is mounted on the gate")
		"car":
			check(film._ignition.driver.cord!=null,"the cord is part of the interior mirror")
		"beast":
			check(is_instance_valid(film._beast.pool),"the doorway owns its reflected light")
		"knife":
			film._apply(.52)
			check(film._knife.details.imprint.visible,"the mark remains on the page after contact")
			film._apply(.47)
			check(not film._knife.details.imprint.visible,"the blank form can be revisited")
		"inception":
			film._apply(.85)
			var angle := film._inception.top_d.rotation.y
			film._apply(.94)
			film._apply(.85)
			check(is_equal_approx(angle,film._inception.top_d.rotation.y),"the spin integrates from cut time, independent of frame count")
		"false_normal":
			film._apply(.62)
			var rig := film._replacement.skeleton
			check(rig.get_bone_global_pose(rig.find_bone("Hips")).origin.y<.68,
				"the player remains seated during the answer")
		"jump","boss_true":
			check(film._branch_scene._footing!=null or film._branch_scene._rotor!=null,"the corridor owns only its selected shot")
		EndingCut.PAPER_REVIEW:
			check(film._paper_room.has_node("Pockets"),"clips and matching windows are in the file room")
		_: check(false,"unhandled ending")


func inspect_death(cg: DeathCG) -> void:
	var batches: Array[MeshInstance3D] = []
	if cg.shots:
		var prop := cg.shots.insert
		check(prop!=null and prop.cause==cg.fx and prop.onsite==(cg.shots is DeathInPlace),
			"each cause resolves its own insert and placement")
		if prop==null: return
		batches = prop.batches
	elif cg.d.has("trim"):
		batches.append(cg.d.trim)
	var valid := not batches.is_empty()
	for batch in batches:
		valid = valid and is_instance_valid(batch) and batch.is_inside_tree() and batch.mesh!=null \
			and batch.mesh.get_surface_count()>0 and batch.mesh.get_aabb().size.length()>.0001 \
			and batch.find_children("*","CollisionObject3D",true,false).is_empty()
	check(valid,"each playback includes physical detail without adding a collider")
