extends "res://game/presentation/cinematics/scene_warmup.gd"
## Keep the next classroom's imported scenes alive only for this showing.
## Load at most one file at a time. Instantiation, palette changes and
## the existing source-file recovery path stay on the main thread.
const LEAD := 5.


static func neighbour(character: String) -> String:
	return StudentCast.IDS[(StudentCast.IDS.find(character)+1)%StudentCast.IDS.size()]


static func sources(route: String, character: String) -> PackedStringArray:
	var paths := PackedStringArray()
	if route == "beast":
		paths.append(CampusData.scene_path("out"))
		return paths
	# Request the earlier cuts before the classroom at the end.
	if route == "dismissal": paths.append(CampusData.scene_path("stair_teach_w"))
	if route == "portal": paths.append(CampusData.actor_key("figure/sit"))
	paths.append(CampusData.scene_path("teach1"))
	paths.append(CampusData.actor_key("cast/class_boy"))
	paths.append(CampusData.actor_key("cast/class_girl"))
	if route == "portal": paths.append(CampusData.actor_key("cast/"+neighbour(character)))
	if route == "international": paths.append(CampusData.actor_key("cast/teacher"))
	return paths


func prepare(route: String, character: String) -> void:
	for path in sources(route,character):
		# The cyclist dresses immediately. Keep his scene for the class too.
		if route=="face" and path==CampusData.actor_key("cast/class_boy"):
			_held.append(CampusData.actor_scene("cast/class_boy"))
		else:
			enqueue(path)
	# Single-threaded builds read before starting the clock. Archive
	# playback already holds these sources from its loading phase.
	if OS.has_feature("web") or CampusStream.uses_dummy_renderer():
		while not advance(): pass
