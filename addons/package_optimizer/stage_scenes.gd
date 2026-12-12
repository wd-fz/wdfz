extends SceneTree
## Run in a temporary project, so the higher Zstd level never changes imports,
## LAN snapshot compression or any other runtime setting.
const RSCC := preload("rscc.gd")
var _sources := PackedStringArray()
var _failed := PackedByteArray()


func _initialize() -> void:
	call_deferred("_stage")


func _stage() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		quit(1)
		return
	_collect(args[0].path_join("assets"), args[0])
	for name in DirAccess.get_files_at("res://"):
		if name.ends_with(".scn"): _sources.append("res://".path_join(name))
	if _sources.is_empty():
		quit(1)
		return
	_failed.resize(_sources.size())
	# Bound the number of simultaneously expanded native resources.
	var task := WorkerThreadPool.add_group_task(_encode, _sources.size(), 3)
	WorkerThreadPool.wait_for_group_task_completion(task)
	quit(1 if _failed.has(1) else 0)


func _collect(directory: String, root: String) -> void:
	if FileAccess.file_exists(directory.path_join(".gdignore")): return
	for name in DirAccess.get_files_at(directory):
		if not name.ends_with(".glb.import"): continue
		var config := ConfigFile.new()
		if config.load(directory.path_join(name)) != OK: continue
		var imported := String(config.get_value("remap", "path", ""))
		if not imported.begins_with("res://.godot/imported/") or not imported.ends_with(".scn"): continue
		var path := root.path_join(imported.trim_prefix("res://"))
		if FileAccess.file_exists(path): _sources.append(path)
	for name in DirAccess.get_directories_at(directory):
		_collect(directory.path_join(name), root)


func _encode(index: int) -> void:
	var path := _sources[index]
	var original := FileAccess.get_file_as_bytes(path)
	if original.size() < 65536 or original.slice(0, 4) != RSCC.MAGIC: return
	var decoded := RSCC.unpack(original)
	if decoded.has("error"):
		push_error("Cannot decode %s: %s" % [path, decoded.error])
		_failed[index] = 1
		return
	var data := RSCC.pack(decoded.data)
	var file := FileAccess.open("res://".path_join(path.get_file() + ".dense"), FileAccess.WRITE)
	if file == null or data.is_empty() or not file.store_buffer(data):
		push_error("Cannot stage compressed scene: " + path)
		_failed[index] = 1
