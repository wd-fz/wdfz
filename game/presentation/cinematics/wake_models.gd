extends RefCounted
## Keep the next classroom's imported scenes alive only for this showing.
## Load at most one file at a time. Instantiation, palette changes and
## the existing source-file recovery path stay on the main thread.
const LEAD := 5.
var _queue := PackedStringArray()
var _reading := ""
var _held: Array[PackedScene] = []


static func neighbour(character: String) -> String:
	return StudentCast.IDS[(StudentCast.IDS.find(character)+1)%StudentCast.IDS.size()]


func prepare(route: String, character: String) -> void:
	if route=="face":
		# The cyclist dresses immediately. Keep his scene for the class too.
		_held.append(CampusData.actor_scene("cast/class_boy"))
	else:
		_queue.append(CampusData.actor_key("cast/class_boy"))
	_queue.append(CampusData.actor_key("cast/class_girl"))
	_queue.append(CampusData.scene_path("teach1"))
	if route=="portal": _queue.append(CampusData.actor_key("cast/"+neighbour(character)))
	if route=="international": _queue.append(CampusData.actor_key("cast/teacher"))
	if OS.has_feature("web") or CampusStream.uses_dummy_renderer(): _queue.clear()


func advance() -> void:
	if not _reading.is_empty():
		if ResourceLoader.load_threaded_get_status(_reading)==ResourceLoader.THREAD_LOAD_IN_PROGRESS: return
		collect()
	if _queue.is_empty(): return
	var path := _queue[0]
	_queue.remove_at(0)
	if ResourceLoader.exists(path,"PackedScene") and ResourceLoader.load_threaded_request(path,"PackedScene")==OK:
		_reading = path


## Balance each accepted request exactly once, even on a first-frame
## skip, a move to the menu, or a cut removed with its parent.
func collect() -> void:
	if _reading.is_empty(): return
	var scene := ResourceLoader.load_threaded_get(_reading) as PackedScene
	if scene!=null: _held.append(scene)
	_reading = ""


func release() -> void:
	collect()
	_held.clear()
	_queue.clear()
