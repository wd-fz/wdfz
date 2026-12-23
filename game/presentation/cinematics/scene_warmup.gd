extends RefCounted
## One batch belongs to one showing. Only the sources the director will
## instantiate are retained. Scene tree and material work stay on main.
var _queue := PackedStringArray()
var _reading := PackedStringArray()
var _held: Array[PackedScene] = []


func enqueue(path: String) -> void:
	if not _queue.has(path) and ResourceLoader.exists(path,"PackedScene"):
		_queue.append(path)


func advance(parallel: int = 1) -> bool:
	for i in range(_reading.size()-1,-1,-1):
		var path := _reading[i]
		if ResourceLoader.load_threaded_get_status(path)==ResourceLoader.THREAD_LOAD_IN_PROGRESS: continue
		var scene := ResourceLoader.load_threaded_get(path) as PackedScene
		if scene != null: _held.append(scene)
		_reading.remove_at(i)
	while not _queue.is_empty() and _reading.size()<parallel:
		var path := _queue[0]
		_queue.remove_at(0)
		if OS.has_feature("web") or CampusStream.uses_dummy_renderer():
			var scene := ResourceLoader.load(path,"PackedScene") as PackedScene
			if scene != null: _held.append(scene)
			return false
		if ResourceLoader.load_threaded_request(path,"PackedScene")==OK:
			_reading.append(path)
	return _reading.is_empty() and _queue.is_empty()


func release() -> void:
	for path in _reading: _discard(path)
	_reading.clear()
	_held.clear()
	_queue.clear()


# Balance a cancelled request without blocking the menu or keeping a stage
# alive. This continuation holds only the immutable resource path.
static func _discard(path: String) -> void:
	while ResourceLoader.load_threaded_get_status(path)==ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		await (Engine.get_main_loop() as SceneTree).process_frame
	ResourceLoader.load_threaded_get(path)
