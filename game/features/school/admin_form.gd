class_name AdminForm
extends ExamPaper

const QUESTIONS := 5
const PASS := 4
var day := 0
var attempts := 0
var subject := 0


func module_id() -> StringName:
	return &"school.admin_form"


func state_version() -> int:
	return 1


func reset() -> void:
	super.reset()
	day = 0
	attempts = 0
	subject = 0


func subject_for(_index: int) -> int:
	return subject


func begin(today: int, seed_value: String) -> bool:
	if day != today:
		reset()
		day = today
	if phase == "writing": return true
	if attempts >= 2: return false
	attempts += 1
	subject = posmod(hash([seed_value, today, attempts]), 3)
	super.reset()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, "admin", today, attempts])
	draw_subject(subject, rng)
	phase = "writing"
	deadline = 1.0
	return true


func current_index() -> int:
	return answers.find(-1)


func select(option: int) -> String:
	var index := current_index()
	if index < 0 or not answer(index, option, 0.0): return "pending"
	if current_index() >= 0: return "pending"
	submit()
	return "passed" if score >= PASS else "failed"


func card() -> Dictionary:
	var index := current_index()
	if phase != "writing" or index < 0: return {}
	var row := question(index)
	return {"text": "录入核验 · 第 %d / %d 题\n%s" % [index + 1, QUESTIONS, row["text"]],
		"labels": Array(row["choices"])}


func capture() -> Dictionary:
	var data := super.capture()
	data.merge({"day": day, "attempts": attempts, "subject": subject})
	return data


func validate(data: Dictionary) -> String:
	if data.get("phase") not in ["done", "writing", "graded"]: return "录入阶段无效"
	if not SaveSchema.is_integer(data.get("score"), -1, QUESTIONS): return "录入成绩无效"
	if (data.phase == "graded") != (int(data.score) >= 0): return "录入成绩与阶段不符"
	if not SaveSchema.is_integer(data.get("day"), 0, 100000) or not SaveSchema.is_integer(data.get("attempts"), 0, 2) or not SaveSchema.is_integer(data.get("subject"), 0, 2):
		return "行政楼录入状态无效"
	return validate_paper(data, QUESTIONS, 1.0, int(data["subject"]))


func restore(data: Dictionary) -> void:
	super.restore(data)
	day = int(data["day"])
	attempts = int(data["attempts"])
	subject = int(data["subject"])
