class_name EntranceExamFlow
extends Node
## Presents the normal classroom, personal exam and wake-up before starting the campus clock.
var app: GameApp
var panel: EntranceExamPanel
var course_panel: EntranceExamPanel
var _cut := false
var _waiting_for_team := false
var _wake_sent := false


func paper() -> EntranceExam:
	return app.session.modules.feature(&"school.entrance_exam") as EntranceExam


func course() -> CourseExam:
	return app.session.modules.feature(&"school.course_exam") as CourseExam


func course_visible() -> bool:
	return is_instance_valid(course_panel) and course_panel.visible


func open_course(from_host: bool = false) -> bool:
	if not _can_use_course(): return false
	if not from_host and not course().open(app.school(), app.phone().run_seed): return false
	if not is_instance_valid(course_panel):
		course_panel = EntranceExamPanel.new()
		app.ui.get_node("Root").add_child(course_panel)
		course_panel.action.connect(_course_action)
	course_panel.index = 0
	course_panel.move_to_front()
	course_panel.show()
	app._lock_document()
	update_course()
	if not from_host: app.save_game(true)
	return true


func close_course(restore_input: bool = true) -> void:
	if not course_visible(): return
	course_panel.hide()
	course_panel.queue_free()
	course_panel = null
	if restore_input: app._close_document()


func _can_use_course() -> bool:
	if app.session == null or app.story().over(): return false
	var world := app.session.world_id
	var point := CampusGeometry.to_world(app.campus().room(world), app.player.position.x, app.player.position.z)
	return course().can_use(app.school(), world, point)


func update_course(host_now: float = -1.0, repaint: bool = true) -> void:
	var exam := course()
	var school := app.school()
	var current := exam.current(school)
	if not current and exam.phase == "writing" and not app.lan.playing():
		exam.submit()
		app.save_game(true)
	if not course_visible(): return
	if not current or not _can_use_course() or exam.phase == "done":
		close_course()
		return
	if not repaint: return
	var remaining := SchoolClock.real_seconds_between(school.tsec, float(SchoolClock.period_at(school.tsec)[1]))
	var now := host_now if host_now >= 0.0 else Time.get_unix_time_from_system()
	course_panel.present(exam, OpeningStory.student_name(app.session.character_id), remaining if exam.phase == "writing" else -1.0,
		_assistance(app.talent().has("tech")), now)


func _course_action(operation: String, index: int, option: int) -> void:
	if operation in ["course_close", "exam_wake"]:
		close_course()
		return
	var exam := course()
	if not course_visible() or not _can_use_course() or not exam.current(app.school()) or exam.phase != "writing": return
	if app.lan.playing():
		app.lan.send("course_" + operation.trim_prefix("exam_"), {"index": index, "option": option, "day": exam.exam_day, "slot": exam.slot})
		return
	var clock := app.school().game_clock()
	var now := Time.get_unix_time_from_system()
	match operation:
		"exam_answer":
			if exam.answer(index, option, now, clock): app.save_game(true)
		"exam_submit":
			if exam.submit(): app.save_game(true)
		"exam_peek":
			if not app.talent().has("tech") or not app.items().has("phone"): return
			app.phone().set_context(app._phone_context())
			if not _settle_peek(exam.peek(index, now, app.phone(), app.story().diff, clock)):
				update_course()
			return
	update_course()


func active() -> bool:
	return panel_visible() or _cut or _waiting_for_team


func panel_visible() -> bool:
	return is_instance_valid(panel) and panel.visible


func normal_classroom() -> bool:
	return panel_visible() and not _waiting_for_team


func begin() -> void:
	paper().prepare()
	app.save_game(true)
	resume_paper()


func resume_paper() -> bool:
	var exam := paper()
	if exam.phase == "done": return false
	if exam.phase == "writing" and exam.deadline <= Time.get_unix_time_from_system():
		_submit()
	get_tree().paused = true
	_present(exam.deadline - Time.get_unix_time_from_system() if exam.phase == "writing" else -1.0)
	return true


func _lighting(normal: bool) -> void:
	var level := 1.0 if normal else 0.0
	app.ui.set_normal_world(level)
	var world := app._campus_world()
	if world != null and world.lighting != null:
		world.lighting.world_normal = level
		world.lighting.update(0, app.school().tsec, app.player.camera)
	if is_instance_valid(app._mates_nodes): app._mates_nodes.set_normal(normal)


func _present(seconds_left: float) -> void:
	var fresh := not is_instance_valid(panel)
	if fresh:
		panel = EntranceExamPanel.new()
		app.ui.get_node("Root").add_child(panel)
		panel.action.connect(_action)
		panel.expired.connect(_expired)
	if fresh or not panel.visible:
		panel.show()
		panel.move_to_front()
		app.player.clear_input()
		app.player.enabled = false
		app.ui.cut_mode(true)
		if not _waiting_for_team and app.session.world_id == "teach1":
			var room: Dictionary = app.campus().room("teach1")
			app._show_classmates(app.classmates(), room, CampusGeometry.to_world(room, app.player.position.x, app.player.position.z), 0)
			_lighting(true)
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	panel.present(paper(), OpeningStory.student_name(app.session.character_id), seconds_left, _assistance(app.talent().id == "tech"))


func _assistance(allowed: bool) -> Dictionary:
	if not allowed or not app.items().has("phone"): return {}
	var device := app.phone().device
	return {"battery": device["battery"], "powered": device["powered"], "cost": ExamPaper.peek_cost(app.story().diff)}


func _action(operation: String, index: int, option: int) -> void:
	if operation == "exam_wake":
		_cut = true
		panel.hide()
		_lighting(false)
		app._play_opening(true)
		return
	if app.lan.playing():
		app.lan.send(operation, {"index": index, "option": option})
		return
	var exam := paper()
	var now := Time.get_unix_time_from_system()
	if operation == "exam_start" and exam.phase == "waiting":
		exam.start(now, RandomNumberGenerator.new())
		app.save_game(true)
		_present(exam.deadline - now)
		return
	if exam.phase != "writing": return
	if operation == "exam_submit" or now >= exam.deadline:
		_submit()
	elif operation == "exam_peek":
		if _peek(index, now): return
	elif operation == "exam_answer" and exam.answer(index, option, now):
		app.save_game(true)
	_present(exam.deadline - now if exam.phase == "writing" else -1.0)


func _peek(index: int, now: float) -> bool:
	if app.talent().id != "tech" or not app.items().has("phone"): return false
	var phone := app.phone()
	phone.set_context(app._phone_context())
	return _settle_peek(paper().peek(index, now, phone, app.story().diff))


func _settle_peek(result: ExamPaper.PeekResult) -> bool:
	if result == EntranceExam.PeekResult.REVEALED:
		app.save_game(true)
	if result != EntranceExam.PeekResult.CAUGHT: return false
	cancel()
	app.resume_game()
	app.kill(EntranceExam.CAUGHT_LINE, EntranceExam.CAUGHT_SOURCE, EntranceExam.CAUGHT_SOURCE)
	if not app.story().over(): app.save_game(true)
	return true


func _expired() -> void:
	if not app.lan.playing() and paper().phase == "writing":
		_submit()
		_present(-1.0)


func _submit() -> void:
	if not paper().submit(): return
	_record_perfect()
	if app.talent().all_active() and not app.items().has("phone"):
		app.items().add("phone")
		app.items().take_notices()
	app.save_game(true)


func _record_perfect() -> void:
	if paper().score != EntranceExam.COUNT: return
	_record_fact({"kind": "entrance_exam", "score": paper().score})


func record_death_in_coop(source: String) -> void:
	_record_fact({"kind": "death", "source": source})


func _record_fact(fact: Dictionary) -> void:
	var trusted := not app.lan.network.room.debug_run if app.lan.playing() else app.runscore().trusted
	var ach := app.achievements()
	if not ach.fact(fact, trusted).is_empty():
		ach.take_events()
		app._save_profile(ach)


func cut_finished() -> bool:
	if not _cut: return false
	_cut = false
	if app.lan.playing():
		_waiting_for_team = true
		_wake_sent = true
		if paper().phase == "graded": app.lan.send("exam_wake")
		return true
	paper().wake()
	app.save_game(true)
	cancel()
	return false


## Host snapshots drive the paper and the waiting screen; the network keeps polling throughout.
func team_state(pending: bool, remaining: float) -> void:
	if _cut: return
	_record_perfect()
	if not pending:
		if active() or _wake_sent:
			cancel()
			app.lan.resume()
			app.ui.show_notice(OpeningStory.handover(app.session.character_id))
		return
	if _wake_sent and paper().phase != "done": return
	_waiting_for_team = paper().phase == "done"
	_present(remaining)


func cancel() -> void:
	close_course(false)
	if is_instance_valid(panel):
		panel.hide()
		panel.queue_free()
		panel = null
		if app.ui.is_inside_tree():
			if app.session != null: _lighting(false)
			app.ui.cut_mode(false)
	_cut = false
	_wake_sent = false
	_waiting_for_team = false
