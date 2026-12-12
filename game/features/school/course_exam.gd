class_name CourseExam
extends ExamPaper
## Personal short paper keyed to a school day and lesson, independent of attendance grading.

var exam_day := 0
var slot := -1


func module_id() -> StringName:
	return &"school.course_exam"


func reset() -> void:
	super.reset()
	exam_day = 0
	slot = -1


func question_count() -> int:
	return PER_SUBJECT


func subject_for(_index: int) -> int:
	return posmod(slot, EntranceExamBank.SUBJECTS.size())


func current(school: SchoolModule) -> bool:
	return school.exam_now() and exam_day == school.day and slot == SchoolClock.SCHED.find(SchoolClock.period_at(school.tsec))


func open(school: SchoolModule, run_seed: String) -> bool:
	if not school.exam_now(): return false
	if current(school): return phase != "done"
	reset()
	exam_day = school.day
	var period := SchoolClock.period_at(school.tsec)
	slot = SchoolClock.SCHED.find(period)
	deadline = SchoolClock.continuous(exam_day, float(period[1]))
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([run_seed, school.seat_id, exam_day, slot])
	draw_subject(subject_for(0), rng)
	phase = "writing"
	return true


func can_use(school: SchoolModule, world: String, point: Vector2) -> bool:
	return school.exam_now() and school.seated and school.at_my_seat(world, point)


func confiscate() -> void:
	# Keep the lesson key so a wake in this period cannot reopen a seized paper.
	super.reset()


func capture() -> Dictionary:
	var state := super.capture()
	state["day"] = exam_day
	state["slot"] = slot
	return state


func validate(data: Dictionary) -> String:
	if data.get("phase") not in ["writing", "graded", "done"] or not SaveSchema.is_integer(data.get("score"), -1, PER_SUBJECT):
		return "课堂试卷状态无效"
	if not SaveSchema.is_integer(data.get("day"), 0, 100000) or not SaveSchema.is_integer(data.get("slot"), -1, SchoolClock.SCHED.size() - 1):
		return "课堂考试日期无效"
	var lesson := int(data["slot"])
	if int(data["day"]) == 0:
		if lesson != -1 or data["phase"] != "done": return "课堂试卷缺少课节"
	elif lesson < 0 or SchoolClock.SCHED[lesson][3] != "教室":
		return "课堂试卷课节无效"
	if data["phase"] == "writing":
		if not SaveSchema.number_in(data.get("deadline"), 1, 1e12): return "课堂考试截止时间无效"
		if float(data["deadline"]) != SchoolClock.continuous(int(data["day"]), float(SchoolClock.SCHED[lesson][1])): return "课堂考试截止时间无效"
	if (data["phase"] == "graded") != (int(data["score"]) >= 0): return "课堂成绩状态无效"
	return validate_paper(data, PER_SUBJECT, 1e12, posmod(lesson, EntranceExamBank.SUBJECTS.size()))


func restore(data: Dictionary) -> void:
	super.restore(data)
	exam_day = int(data["day"])
	slot = int(data["slot"])
