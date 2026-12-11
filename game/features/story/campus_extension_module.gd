class_name CampusExtensionModule
extends FeatureModule
## A versioned campus notice pack. The running session owns its manifest and read state.

const MODULE_ID := &"campus.extension"
const FORMAT := "wdfz-campus-extension"
const API := 1
const MAX_NOTICE_LENGTH := 280
const MAX_MANIFEST_BYTES := 65536

var manifest: Dictionary = {}
var _seen: Dictionary = {}
var _rooms: Dictionary


func _init(rooms: Dictionary) -> void:
	_rooms = rooms


func module_id() -> StringName:
	return MODULE_ID


func reset() -> void:
	manifest.clear()
	_seen.clear()


func capture() -> Dictionary:
	return {"manifest": manifest.duplicate(true), "seen": _seen.duplicate()}


func restore(data: Dictionary) -> void:
	manifest = data.manifest.duplicate(true)
	_seen = data.seen.duplicate()


func check_manifest(raw: Variant) -> String:
	if not raw is Dictionary or raw.get("format") != FORMAT or not SaveSchema.is_integer(raw.get("api"), API, API):
		return "校园扩展格式或接口版本不受支持"
	if JSON.stringify(raw).to_utf8_buffer().size() > MAX_MANIFEST_BYTES:
		return "校园扩展文件超过 64 KiB"
	var id: Variant = raw.get("id")
	if not id is String or not id.is_valid_identifier() or id.length() > 48:
		return "校园扩展 ID 需要使用字母、数字或下划线"
	for field: String in ["name", "version"]:
		var value: Variant = raw.get(field)
		if not value is String or value.strip_edges().is_empty() or value.length() > 64:
			return "校园扩展名称或版本无效"
	var notices: Variant = raw.get("on_enter")
	if not notices is Dictionary or notices.is_empty():
		return "校园扩展至少需要一条入场消息"
	for world: Variant in notices:
		if not world is String or (world != "out" and (not _rooms.has(world) or world in CampusSpace.SEPARATE)):
			return "校园扩展引用了未知的普通校园区域"
		var entry: Variant = notices[world]
		if not entry is Dictionary or not entry.get("text") is String or not entry.get("once", true) is bool:
			return "校园扩展入场消息格式错误"
		var message: String = entry.text
		if message.strip_edges().is_empty() or message.length() > MAX_NOTICE_LENGTH:
			return "校园扩展入场消息为空或过长"
	var requirements: Variant = raw.get("requires", [])
	if not requirements is Array:
		return "校园扩展依赖格式错误"
	for dependency: Variant in requirements:
		if not dependency is String or dependency.is_empty() or dependency == String(MODULE_ID):
			return "校园扩展依赖名称无效"
	return ""


func check_dependencies(pack: Dictionary, host: ModuleHost) -> String:
	for dependency: String in pack.get("requires", []):
		if host.get_module(StringName(dependency)) == null:
			return "校园扩展缺少模块：%s" % dependency
	return ""


func validate(data: Dictionary) -> String:
	if not data.get("manifest") is Dictionary or not data.get("seen") is Dictionary:
		return "校园扩展存档格式错误"
	var pack: Dictionary = data.manifest
	if not pack.is_empty():
		var why := check_manifest(pack)
		if not why.is_empty(): return why
	var notices: Dictionary = pack.get("on_enter", {})
	for world: Variant in data.seen:
		if not world is String or not notices.has(world) or not notices[world].get("once", true) or data.seen[world] != true:
			return "校园扩展的入场记录无效"
	return ""


func validate_snapshot(snapshots: Dictionary) -> String:
	var own: Dictionary = snapshots.get(String(MODULE_ID), {}).get("data", {})
	var pack: Dictionary = own.get("manifest", {})
	if pack.is_empty(): return ""
	for dependency: String in pack.get("requires", []):
		if not snapshots.has(dependency):
			return "校园扩展存档缺少模块：%s" % dependency
	if snapshots.get("progress.score", {}).get("data", {}).get("trusted", true):
		return "校园扩展存档的评分标记无效"
	return ""


func enter(world: String) -> String:
	if manifest.is_empty(): return ""
	var entry: Dictionary = manifest.on_enter.get(world, {})
	if entry.is_empty() or _seen.has(world): return ""
	if entry.get("once", true): _seen[world] = true
	return entry.text
