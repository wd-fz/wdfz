class_name ExchangeExamAssistance
extends ExamPaper
## The existing language qualification still owns its grades and both attempts.
## This personal record carries the phone, attention and the currently open question.

var language := ""
var attempt := 0
var correct: Array = []
var cursor := 0
var right := 0


func module_id() -> StringName:
	return &"school.exchange_assistance"


func state_version() -> int:
	return 1


func reset() -> void:
	super.reset()
	language = ""
	attempt = 0
	correct.clear()
	cursor = 0
	right = 0


func open(lang: String, number: int, positions: Array, seed_value: String) -> void:
	if phase == "writing" and language == lang and attempt == number: return
	reset()
	language = lang
	attempt = number
	correct = positions.duplicate()
	var id := posmod(hash([seed_value, lang, number]), 1_000_000)
	for index in correct.size():
		paper.append(id + index)
		answers.append(-1)
	deadline = 1.0
	phase = "writing"


func option_order(index: int) -> Array:
	var options := [1, 2]
	options.insert(int(correct[index]), 0)
	return options


func capture() -> Dictionary:
	var data := super.capture()
	data.merge({"language": language, "attempt": attempt, "correct": correct.duplicate(), "cursor": cursor, "right": right})
	return data


func validate(data: Dictionary) -> String:
	if data.get("phase") not in ["done", "writing", "graded"] or data.get("language") not in ["", "de", "fr"]:
		return "交流考核状态无效"
	if not SaveSchema.is_integer(data.get("attempt"), 0, 2) or not SaveSchema.is_integer(data.get("cursor"), 0, ExchangeModule.QUESTIONS) \
			or not SaveSchema.is_integer(data.get("right"), 0, int(data["cursor"])):
		return "交流考核进度无效"
	if data["phase"] != "writing": return ""
	for key: String in ["correct", "paper", "answers"]:
		if not data.get(key) is Array or data[key].size() != ExchangeModule.QUESTIONS: return "交流考核答卷无效"
	for index in ExchangeModule.QUESTIONS:
		if not SaveSchema.is_integer(data["correct"][index], 0, 2) or not SaveSchema.is_integer(data["answers"][index], -1, 2) \
			or not SaveSchema.is_integer(data["paper"][index], 0, 1_000_004): return "交流考核选项无效"
	if not data.get("peeked", []) is Array or data.get("peeked", []).size() > ExchangeModule.QUESTIONS: return "交流考核查询无效"
	for index: Variant in data.get("peeked", []):
		if not SaveSchema.is_integer(index, 0, ExchangeModule.QUESTIONS - 1): return "交流考核查询无效"
	if not SaveSchema.number_in(data.get("attention", 0), 0, 100) or not SaveSchema.number_in(data.get("attention_at", 0), 0, 1e12):
		return "交流考核注意值无效"
	return ""


func restore(data: Dictionary) -> void:
	super.restore(data)
	language = data["language"]
	attempt = int(data["attempt"])
	correct = data["correct"].duplicate()
	cursor = int(data["cursor"])
	right = int(data["right"])
