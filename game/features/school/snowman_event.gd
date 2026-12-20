class_name SnowmanEvent
extends RefCounted
## Personal encounter, in campus units. The first outdoor position is the
## entrance for this visit, including doorways reached by continuous travel.
const WARNING := "我：雪地里好像有人跟着我。是刚才那个雪人吗？得找到它，打碎它。"
const REMINDER := "我：明明只有一行脚印……那个雪人还在看我。"
const DANGER := "我：它的脸越来越清楚了。快打碎雪人，或者躲进屋里！"
const DEATH := "背后没有脚步声。雪团贴住我的脸，黑色的眼窝里多了一张脸。"
const SAN_LOSS := .4
const ENTRY_SECONDS := 12.0
const ENTRY_RADIUS := 108.0
const NOTICE_RADIUS := 40.5
const REACH := 27.0
const FOLLOW_SECONDS := 4.0
var state: Dictionary = {"scene": "", "x": 0.0, "y": 0.0, "following": false, "timer": 0.0,
	"wait": ENTRY_SECONDS, "attempt": 0, "seed": 0, "entrance": [], "outside": 0.0, "danger": 0.0, "reminder": 0.0}


func near(scene: String, feet: Vector2, los: Callable = Callable()) -> bool:
	var point := Vector2(state.x, state.y)
	return scene == "out" and state.scene == "out" and feet.distance_to(point) <= REACH and (not los.is_valid() or los.call(feet, point))


func destroy(scene: String, feet: Vector2, los: Callable = Callable()) -> bool:
	if not near(scene, feet, los): return false
	_clear(45.0)
	return true


func _clear(wait: float) -> void:
	state.scene = ""
	state.following = false
	state.timer = 0.0
	state.danger = 0.0
	state.reminder = 0.0
	state.wait = wait


func _at_entrance(point: Vector2) -> bool:
	return point.distance_to(Vector2(state.entrance[0], state.entrance[1])) < ENTRY_RADIUS


func step(dt: float, snowing: bool, scene: String, feet: Vector2, angle: float, school: SchoolModule,
		stand: Callable, los: Callable, available: bool = true) -> String:
	if dt <= 0.0: return ""
	if not snowing or scene != "out":
		# Never move a follower indoors. Returning outside starts a new search.
		if not state.entrance.is_empty() or not state.scene.is_empty():
			state.entrance = []
			state.outside = 0.0
			_clear(maxf(ENTRY_SECONDS, state.wait))
		return ""
	if state.entrance.is_empty():
		state.entrance = [feet.x, feet.y]
	if not available or school.seated:
		state.danger = 0.0
		return ""
	state.outside = minf(ENTRY_SECONDS, state.outside + dt)
	if state.scene.is_empty():
		state.wait = maxf(0.0, float(state.wait) - dt)
		if state.wait > 0.0 or state.outside < ENTRY_SECONDS or _at_entrance(feet): return ""
		state.attempt += 1
		state.wait = 25.0
		var rng := RandomNumberGenerator.new()
		rng.seed = int(state.seed) ^ (int(state.attempt) * 7919)
		if rng.randf() < .35 and _place(feet, angle + rng.randf_range(-.6, .6), 90.0, stand, los):
			return "spawn"
		return ""
	var figure := Vector2(state.x, state.y)
	var distance := feet.distance_to(figure)
	if not state.following:
		if distance > 360.0:
			_clear(ENTRY_SECONDS)
		elif distance <= NOTICE_RADIUS and not _at_entrance(feet) and los.call(feet, figure):
			state.following = true
			state.reminder = 10.0
			return "noticed"
		return ""
	# Do not make a teleport the fatal frame. The player can turn around,
	# seek the figure or get to shelter before the low-SAN countdown ends.
	state.timer += dt
	state.reminder = maxf(0.0, state.reminder - dt)
	if state.timer >= FOLLOW_SECONDS:
		state.timer = 0.0
		if distance > 108.0 or not los.call(feet, figure):
			if not _place(feet, angle + PI, 63.0, stand, los):
				_clear(ENTRY_SECONDS)
				return ""
			state.danger = 0.0
			return "follow"
	if distance > 108.0: return ""
	school.change_san(-SAN_LOSS * dt, 0.0)
	if school.san < 15.0:
		if state.danger <= 0.0:
			state.danger = FOLLOW_SECONDS
			return "danger"
		state.danger = maxf(0.0, state.danger - dt)
		if state.danger <= 0.0 and los.call(feet, figure):
			_clear(45.0)
			return "kill"
	else:
		state.danger = 0.0
	if state.reminder <= 0.0:
		state.reminder = 10.0
		return "reminder"
	return ""


func _place(feet: Vector2, angle: float, radius: float, stand: Callable, los: Callable) -> bool:
	for offset: float in [0.0, .5, -.5, 1.0, -1.0, PI]:
		var p := feet + Vector2.from_angle(angle + offset) * radius
		if not _at_entrance(p) and stand.call(p) and los.call(feet, p):
			state.scene = "out"
			state.x = p.x
			state.y = p.y
			state.timer = 0.0
			return true
	return false


func restore(saved: Dictionary) -> void:
	state.merge(saved.duplicate(true), true)
	# Pre-change followers had no entrance, and may even be inside a room.
	if not saved.has("entrance") or state.scene not in ["", "out"]:
		_clear(ENTRY_SECONDS)


static func valid(data: Variant) -> bool:
	if not data is Dictionary: return false
	if not data.get("scene") is String or not data.get("following") is bool: return false
	if data.scene.length() > 64: return false
	for key: String in ["x", "y"]:
		if not SaveSchema.number_in(data.get(key), -1e7, 1e7): return false
	if data.has("entrance"):
		if not data.entrance is Array or data.entrance.size() not in [0, 2]: return false
		for v: Variant in data.entrance:
			if not SaveSchema.number_in(v, -1e7, 1e7): return false
		if not SaveSchema.number_in(data.get("outside"), 0, ENTRY_SECONDS) or not SaveSchema.number_in(data.get("danger"), 0, FOLLOW_SECONDS): return false
		if not SaveSchema.number_in(data.get("reminder"), 0.0, 10.0): return false
	return SaveSchema.number_in(data.get("timer"), 0, 1e9) and SaveSchema.number_in(data.get("wait"), 0, 45) and SaveSchema.is_integer(data.get("attempt"), 0, 1e9) and SaveSchema.is_integer(data.get("seed"), 0, 2147483647)
