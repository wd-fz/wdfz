class_name CampusEntryLog
extends RefCounted
## Android owns the process exit record. Checkpoints relate it to the work that
## was in progress, including a failure before Godot can draw or log a frame.
static var _asset_measurements: Dictionary = {}
static var _asset_measurements_lock := Mutex.new()
static var _measure_on_desktop := OS.get_cmdline_user_args().has("--model-load-report")

static func available() -> bool:
	return Engine.has_singleton("WdfzEntryDiagnostics")


static func mark(stage: String) -> void:
	if not available(): return
	var plugin := Engine.get_singleton("WdfzEntryDiagnostics")
	plugin.stage(stage)
	if (stage.begins_with("activate ") or stage == "playable") and plugin.has_method("assetMeasurements"):
		plugin.assetMeasurements(_asset_summary())


static func resource_issue(detail: String) -> void:
	if available(): Engine.get_singleton("WdfzEntryDiagnostics").assetIssue(detail)
	push_warning(detail)


static func begin_asset_measurement() -> int:
	return Time.get_ticks_usec() if _measure_on_desktop or available() else -1


static func finish_asset_measurement(stage: String, started: int, ok: bool, bytes: int = 0) -> void:
	if started < 0: return
	var duration := Time.get_ticks_usec() - started
	_asset_measurements_lock.lock()
	var row: Dictionary = _asset_measurements.get(stage, {"attempts": 0, "successes": 0, "total_us": 0, "peak_us": 0, "bytes": 0})
	row.attempts += 1
	row.successes += int(ok)
	row.total_us += duration
	row.peak_us = maxi(row.peak_us, duration)
	row.bytes += bytes
	_asset_measurements[stage] = row
	_asset_measurements_lock.unlock()


static func _asset_summary() -> String:
	_asset_measurements_lock.lock()
	var measurements := _asset_measurements.duplicate(true)
	_asset_measurements_lock.unlock()
	if measurements.is_empty(): return ""
	var stages := measurements.keys()
	stages.sort()
	var lines := PackedStringArray()
	for stage: String in stages:
		var row: Dictionary = measurements[stage]
		var average := float(row.total_us) / (1000.0 * int(row.attempts))
		var line := "%s  成功 %d/%d  平均 %.1f ms  最长 %.1f ms" % [
			stage, row.successes, row.attempts, average, float(row.peak_us) / 1000.0,
		]
		if row.bytes > 0: line += "  原始资源 %d B" % row.bytes
		lines.append(line)
	return "\n".join(lines)


static func report() -> String:
	var device := String(Engine.get_singleton("WdfzEntryDiagnostics").report()) if available() else OS.get_name()
	var summary := "%s · Godot %s · %s · %s\n%s" % [ProjectSettings.get_setting("application/config/version"), Engine.get_version_info().string,
			RenderingServer.get_current_rendering_driver_name(), RenderingServer.get_video_adapter_name(), device]
	var assets := _asset_summary()
	if not assets.is_empty(): summary += "\n本进程模型加载\n" + assets
	return summary
