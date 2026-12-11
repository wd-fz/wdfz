class_name CampusExtensionFlow
extends RefCounted
## Local installation and selection. Each new solo run receives its own manifest.

var app: GameApp


func _store() -> SaveStore:
	return SaveStore.new(app.saves.side_path("campus_extension.json"))


func _profile() -> Dictionary:
	var store := _store()
	if not store.exists(): return {}
	return store.read().get("data", {})


func _module(session: GameSession) -> CampusExtensionModule:
	return session.modules.get_module(CampusExtensionModule.MODULE_ID) as CampusExtensionModule


func install(text: String) -> String:
	if text.to_utf8_buffer().size() > CampusExtensionModule.MAX_MANIFEST_BYTES:
		return "校园扩展文件超过 64 KiB"
	var parsed := JSON.new()
	if parsed.parse(text) != OK:
		return "剪贴板里没有有效的校园扩展 JSON"
	var candidate := SessionFactory.create()
	var module := _module(candidate)
	var why := module.check_manifest(parsed.data)
	if why.is_empty(): why = module.check_dependencies(parsed.data, candidate.modules)
	if not why.is_empty(): return why
	return _store().write({"enabled": false, "manifest": parsed.data})


func start(session: GameSession) -> String:
	if not app.speedrun.run.is_empty() or (is_instance_valid(app.lan) and app.lan.active()):
		return ""
	var profile := _profile()
	if profile.get("enabled") != true: return ""
	var pack: Variant = profile.get("manifest")
	var module := _module(session)
	var why := module.check_manifest(pack)
	if why.is_empty(): why = module.check_dependencies(pack, session.modules)
	if not why.is_empty(): return why
	module.manifest = pack.duplicate(true)
	var score := session.modules.get_module(&"progress.score") as RunScoreModule
	score.trusted = false
	return ""


func enter(world: String) -> void:
	if app.session == null or app.player.network_driven: return
	var text := _module(app.session).enter(world)
	if not text.is_empty(): app.ui.show_notice(text)


func menu(message: String = "") -> void:
	var profile := _profile()
	var pack: Variant = profile.get("manifest")
	var labels := ["从剪贴板导入 JSON"]
	var actions: Array[Callable] = [func() -> void:
		var why := install(DisplayServer.clipboard_get())
		menu("已导入。可启用供下次新建单人游戏使用。" if why.is_empty() else why)]
	var current := "当前未安装。"
	if pack is Dictionary:
		var armed: bool = profile.get("enabled") == true
		current = "%s · %s · %s" % [pack.get("name", ""), pack.get("version", ""), "已启用" if armed else "已关闭"]
		labels.append("关闭扩展" if armed else "启用扩展")
		actions.append(func() -> void:
			profile.enabled = not armed
			menu(_store().write(profile)))
		labels.append("移除扩展")
		actions.append(func() -> void: menu(_store().write({})))
	labels.append("返回")
	actions.append(app.rules_dlc_flow.menu)
	app._choice_count += 1
	var generation := app._choice_count
	app._choice_handler = func(index: int) -> void:
		if generation == app._choice_count and index >= 0 and index < actions.size():
			actions[index].call()
	var hint := "变更用于之后的新单人局。扩展局使用本机练习记录。"
	app.ui.show_choice("校园扩展\n%s\n%s%s" % [current, hint, "\n" + message if not message.is_empty() else ""], labels)
