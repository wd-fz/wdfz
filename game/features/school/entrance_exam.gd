class_name EntranceExam
extends ExamPaper
## Personal classroom paper. The host owns the clock and the answer sheet in co-op.
const COUNT := 30
const LEGACY_KID_PASS := 27
const SECONDS := 600

var _talents_awarded := false
var _kid: WudaKidModule


func question_count() -> int:
	return COUNT


func _init(kid: WudaKidModule = null) -> void:
	_kid = kid


func qualifies_for_talents() -> bool:
	return _talents_awarded


func time_limit() -> float:
	return SECONDS * _kid.factor(.10) if _kid != null else float(SECONDS)


func module_id() -> StringName:
	return &"school.entrance_exam"


func reset() -> void:
	super.reset()
	_talents_awarded = false


## Read the loading-screen hint before the rest of a save is validated.
static func pending_in(snapshot: Dictionary) -> bool:
	var modules: Variant = snapshot.get("modules")
	if not modules is Dictionary: return false
	var wrapper: Variant = modules.get("school.entrance_exam")
	if not wrapper is Dictionary: return false
	var data: Variant = wrapper.get("data")
	return data is Dictionary and data.get("phase") in ["waiting", "writing", "graded"]


func prepare() -> void:
	reset()
	phase = "waiting"


func start(now: float, rng: RandomNumberGenerator) -> void:
	if phase != "waiting": return
	for subject in EntranceExamBank.SUBJECTS.size():
		draw_subject(subject, rng)
	if deadline == 0.0: deadline = now + time_limit()
	phase = "writing"


func submit() -> bool:
	if not super.submit(): return false
	var threshold := roundi(COUNT * _kid.factor(-.10)) if _kid != null else COUNT
	_talents_awarded = score >= threshold
	return true


func wake() -> void:
	if phase == "graded":
		phase = "done"
		deadline = 0.0


func capture() -> Dictionary:
	var state := super.capture()
	if score >= 0: state["talents_awarded"] = _talents_awarded
	return state


func validate(data: Dictionary) -> String:
	if data.get("phase") not in ["done", "graded", "writing", "waiting"] or not SaveSchema.is_integer(data.get("score"), -1, COUNT):
		return "考试状态无效"
	if data.phase == "graded" and int(data.score) < 0: return "考试成绩无效"
	if data.phase in ["writing", "waiting"] and int(data.score) != -1: return "试卷尚未评分"
	if data.has("talents_awarded"):
		if not data.talents_awarded is bool or int(data.score) < 0: return "考试奖励状态无效"
		if (data.talents_awarded and int(data.score) < LEGACY_KID_PASS) or (not data.talents_awarded and int(data.score) == COUNT):
			return "考试奖励与成绩不符"
	return validate_paper(data, COUNT, float(data["deadline"]) if SaveSchema.number_in(data.get("deadline"), 1, 1e12) else 0.0)


func validate_snapshot(modules: Dictionary) -> String:
	var grade: Dictionary = modules.get("school.entrance_exam", {}).get("data", {})
	if grade.get("talents_awarded", false) and int(grade.score) < COUNT and not modules.get("story.wuda_kid", {}).get("data", {}).get("on", false):
		return "考试奖励与学生状态不符"
	if not grade.get("peeked", []).is_empty():
		if modules.get("story.talent", {}).get("data", {}).get("id") != "tech":
			return "答卷偷看记录与天赋不符"
		if not modules.get("items.bag", {}).get("data", {}).get("bag", []).has("phone"):
			return "答卷缺少使用过的手机"
	return ""


func restore(data: Dictionary) -> void:
	super.restore(data)
	# Previous settled papers used one threshold for both difficulties. Preserve that
	# verdict when upgrading a save. Papers still being written are graded at submit().
	var old_threshold := LEGACY_KID_PASS if _kid != null and _kid.on else COUNT
	_talents_awarded = bool(data.get("talents_awarded", score >= old_threshold))
