class_name SnowmanEvent
extends RefCounted
## One personal anomaly; positions are campus units, never scene nodes.
const WARNING := "我：雪人眼窝是黑的，胸口也有黑斑。经过时要按交互键打碎它，别把它留在身后。"
const DEATH := "背后没有脚步声。雪团贴住我的脸，黑色的眼窝里多了一张脸。"
var state: Dictionary = {"scene": "", "x": 0.0, "y": 0.0, "following": false, "timer": 0.0, "wait": 12.0, "attempt": 0, "seed": 0}


func near(scene: String, feet: Vector2) -> bool:
	return not state.scene.is_empty() and state.scene == scene and feet.distance_to(Vector2(state.x, state.y)) <= 27.0


func destroy(scene: String, feet: Vector2) -> bool:
	if not near(scene, feet): return false
	state.scene = ""
	state.following = false
	state.wait = 45.0
	return true


func step(dt: float, snowing: bool, scene: String, feet: Vector2, angle: float, san: float, stand: Callable, los: Callable) -> String:
	if dt <= 0.0: return ""
	if not state.scene.is_empty():
		if not state.following:
			if scene == state.scene and feet.distance_to(Vector2(state.x, state.y)) < 40.5:
				state.following = true
				state.timer = 0.0
				return "noticed"
		else:
			state.timer += dt
			if state.timer < 4.0 or scene in CampusSpace.SEPARATE or scene in OtherworldBranch.WORLDS: return ""
			if scene != state.scene or feet.distance_to(Vector2(state.x, state.y)) > 32.0:
				var target := _place(feet, angle + PI, 23.4, stand, los)
				if target.is_empty(): return ""
				state.scene = scene
				state.x = target[0]
				state.y = target[1]
			state.timer = 0.0
			if san < 15.0 and near(scene, feet):
				state.scene = ""
				state.following = false
				state.wait = 45.0
				return "kill"
			return "follow"
		return ""
	if not snowing or scene != "out": return ""
	state.wait = maxf(0.0, float(state.wait) - dt)
	if state.wait > 0.0: return ""
	state.attempt += 1
	state.wait = 25.0
	var rng := RandomNumberGenerator.new()
	rng.seed = int(state.seed) ^ (int(state.attempt) * 7919)
	if rng.randf() >= .35: return ""
	var target := _place(feet, angle + rng.randf_range(-.6,.6), 54.0, stand, los)
	if target.is_empty(): return ""
	state.scene = scene
	state.x = target[0]
	state.y = target[1]
	state.timer = 0.0
	return "spawn"


func _place(feet: Vector2, angle: float, radius: float, stand: Callable, los: Callable) -> Array:
	for offset: float in [0.0, .5, -.5, 1.0, -1.0, PI]:
		var p := feet + Vector2(cos(angle + offset), sin(angle + offset)) * radius
		if stand.call(p) and los.call(feet, p): return [p.x, p.y]
	return []


static func valid(data: Variant) -> bool:
	if not data is Dictionary: return false
	if not data.get("scene") is String or not data.get("following") is bool: return false
	if data.scene.length() > 64: return false
	for key: String in ["x", "y"]:
		if not SaveSchema.number_in(data.get(key), -1e7, 1e7): return false
	return SaveSchema.number_in(data.get("timer"), 0, 1e9) and SaveSchema.number_in(data.get("wait"), 0, 45) and SaveSchema.is_integer(data.get("attempt"), 0, 1e9) and SaveSchema.is_integer(data.get("seed"), 0, 2147483647)
