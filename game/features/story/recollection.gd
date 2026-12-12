class_name Recollection
extends RefCounted
## Profile-level discoveries are keyed by the interaction, not by an inventory
## slot or the shared cooperative notebook.

const PIECES := {
	"campus:stair_teach_w": ["地点", "楼梯采样"],
	"landing:star": ["地点", "录音标签"],
	"portalDiary": ["实验记录", "研究手记"],
	"dutyBook1987": ["实验记录", "归档纸样"],
	"campus:admin5": ["时间线", "交接单"],
	"whitelistWritten": ["时间线", "同一人的多份照片"],
	"id_sam": ["人物", "SAM"],
	"id_jensen": ["人物", "JENSEN"],
	"dossier:id_sam": ["人物", "SAM 的观察报告"],
	"dossier:id_jensen": ["人物", "JENSEN 的复核报告"],
	"anomaly:campus": ["异常", "目击异象"],
	"ending:jump": ["结局证据", "清场后的放学录音"],
	"ending:boss_true": ["结局证据", "服务器关闭记录"],
	"ending:cyber": ["结局证据", "控制器关闭记录"],
}
const CHAIN := ["campus:stair_teach_w", "dutyBook1987", "campus:admin5"]
const CHAPTER := "采集人员先记录了校园的声音和规章。纸样实验随后证明，模拟中的动作会波及现实。撤场时，一台未移交的校内机柜留下了仍能继续运行的实例。那份混入试卷的样卷，又把答题的人带回点名循环。"
var entries := {}
var links := 0


func discover(id: String, text: String, source: String, day: int, first: int) -> bool:
	if not PIECES.has(id) or entries.has(id): return false
	entries[id] = {"text": text, "source": source, "day": day, "first": first}
	return true


func ready_to_link() -> bool:
	for id: String in CHAIN:
		if not entries.has(id): return false
	return true


func connect_piece(id: String) -> bool:
	if not ready_to_link() or links >= CHAIN.size() or id != CHAIN[links]: return false
	links += 1
	return true


func capture() -> Dictionary:
	return {"entries": entries.duplicate(true), "links": links}


func restore(data: Variant) -> void:
	entries.clear()
	links = 0
	if not data is Dictionary or not data.get("entries") is Dictionary: return
	for id: String in PIECES:
		var row: Variant = data["entries"].get(id)
		if row is Dictionary and row.get("text") is String and row.get("source") is String \
				and SaveSchema.is_integer(row.get("day"), 1, 100000) and SaveSchema.is_integer(row.get("first"), 0, 9007199254740991):
			entries[id] = row.duplicate()
	if ready_to_link() and SaveSchema.is_integer(data.get("links"), 0, CHAIN.size()):
		links = int(data["links"])


func view() -> Dictionary:
	var rows: Array = []
	for id: String in PIECES:
		var info: Array = PIECES[id]
		var row: Dictionary = entries.get(id, {}).duplicate()
		row["label"] = "%s · %s" % [info[0], info[1]] if not row.is_empty() else "%s · 未发现" % info[0]
		rows.append(row)
	var choices: Array = []
	if ready_to_link() and links < CHAIN.size():
		for id: String in ["campus:admin5", "campus:stair_teach_w", "dutyBook1987"]:
			if id not in CHAIN.slice(0, links): choices.append([id, PIECES[id][1]])
	return {"rows": rows, "choices": choices, "links": links, "total": CHAIN.size(),
		"chapter": CHAPTER if links == CHAIN.size() else ""}
