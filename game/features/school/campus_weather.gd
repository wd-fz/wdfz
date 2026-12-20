class_name CampusWeather
extends FeatureModule
## Weather shares a seeded calendar. Exposure and protection belong to each student.
const PROBABILITY := {"snow": 0.10, "frost": 0.15, "fog": 0.02}
const COLD_SECONDS := 45.0
const FROST_SECONDS := 30.0
const FIRST_SNOW := 720.0
const HEAVY := .75
const FOG_START := 900.0
const FOG_END := 1020.0
var snowman := SnowmanEvent.new()
var schedule: Dictionary = {}
var finished: Array = []
var active := ""
var exposed := false
var exposure := 0.0
var drift := 0.0
var warning := ""
var _roofs: Array[Rect2] = []
var _bounds := Rect2()


func _init(outdoor: Dictionary = {}) -> void:
	if outdoor.is_empty(): return
	var b: Dictionary = outdoor.bound
	_bounds = Rect2(b.x0, b.z0, b.x1 - b.x0, b.z1 - b.z0)
	for o: Dictionary in outdoor.objects:
		var cover := CampusGeometry.snow_cover_rect(o)
		if cover.has_area(): _roofs.append(Rect2(cover.position * float(outdoor.SC), cover.size * float(outdoor.SC)))


func open_sky(point: Vector2) -> bool:
	if _bounds.has_area() and not _bounds.has_point(point * CampusGeometry.U2M): return false
	for roof: Rect2 in _roofs:
		if roof.has_point(point): return false
	return true


func module_id() -> StringName:
	return &"school.weather"


func reset() -> void:
	snowman = SnowmanEvent.new()
	schedule.clear()
	finished.clear()
	active = ""
	exposed = false
	exposure = 0.0
	drift = 0.0
	warning = ""


func set_seed(seed_value: int) -> void:
	reset()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value ^ 0x57454154
	snowman.state.seed = seed_value & 0x7fffffff
	var days := [1, 2, 3]
	for kind: String in PROBABILITY:
		if rng.randf() < float(PROBABILITY[kind]):
			schedule[kind] = days.pop_at(rng.randi_range(0, days.size() - 1))


## The day counter advances ten minutes after lights out, while the
## clock still reads the previous night until DAY_END.
static func _calendar_day(day: int, tsec: float) -> int:
	return day - 1 if day > 1 and tsec >= SchoolClock.LIGHTS_OUT + 10.0 else day


static func _start(kind: String, day: int) -> float:
	if kind == "fog": return FOG_START
	if day > 1: return SchoolClock.DAY_START
	return FIRST_SNOW if kind == "snow" else SchoolModule.START_TSEC


func _phase(day: int, tsec: float) -> String:
	var today := _calendar_day(day, tsec)
	for kind: String in schedule:
		if today != int(schedule[kind]): continue
		if tsec >= (FOG_END if kind == "fog" else SchoolClock.LIGHTS_OUT):
			if not finished.has(kind): finished.append(kind)
			if kind == "snow": return "thaw"
		elif not finished.has(kind) and tsec >= _start(kind, today):
			return kind
	return ""


func step(school: SchoolModule, dt: float, outdoors: bool, coat: bool, umbrella: bool = false) -> String:
	warning = ""
	var next := _phase(school.day, school.tsec)
	if active != next:
		if not (active == "snow" and next == "thaw"): exposure = 0.0
		active = next
	exposed = outdoors and not active.is_empty()
	if not exposed or active != "snow" or umbrella: drift = 0.0
	if not exposed or coat: exposure = 0.0
	if not exposed or dt <= 0: return ""
	if active == "fog":
		school.change_san(-0.24 * dt, 0.0)
		return "fog_weather" if school.san <= 0.0 else ""
	var before := exposure
	var limit := FROST_SECONDS if active == "frost" else COLD_SECONDS
	if not coat: exposure = minf(limit, exposure + dt)
	# The wind comes in waves shorter than the warning window. Only count
	# heavy seconds. A roof or opening the umbrella clears the accumulation.
	var previous := drift
	if active == "snow" and not umbrella and snow_level(school.day, school.tsec).x >= HEAVY:
		drift = minf(COLD_SECONDS, drift + dt)
	if drift >= COLD_SECONDS or exposure >= limit:
		var cause := "whiteout" if drift >= COLD_SECONDS else ("frost_weather" if active == "frost" else "snow_weather")
		drift = 0.0
		exposure = 0.0
		return cause
	if _warn_at(before, exposure, limit) or _warn_at(previous, drift, COLD_SECONDS):
		var cold := "雪在化，手却越来越冷。" if active == "thaw" else "手指冻麻了。"
		var urgent := exposure >= limit - 10.0 or drift >= COLD_SECONDS - 10.0
		var action := "穿上外套" if exposure > 0 else ""
		if drift > 0: action += ("、" if not action.is_empty() else "") + "撑开伞"
		warning = "我：" + ("再不避寒就要死了！" if urgent else (cold if exposure > 0 else "雪太大了，睁不开眼。")) + "快" + action + "，或者进屋！"
	return ""


static func _warn_at(before: float, now: float, limit: float) -> bool:
	return (before == 0 and now > 0) or (before < limit * .5 and now >= limit * .5) or (before < limit - 10.0 and now >= limit - 10.0)


func chill() -> float:
	return maxf(exposure / (FROST_SECONDS if active == "frost" else COLD_SECONDS), drift / COLD_SECONDS)


func encounter(school: SchoolModule, dt: float, scene: String, feet: Vector2, angle: float, hiding: bool, stand: Callable, los: Callable) -> String:
	if active != "snow" and snowman.state.scene.is_empty() and snowman.state.entrance.is_empty(): return ""
	var safe := func(p: Vector2) -> bool: return open_sky(p) and stand.call(p)
	var event := snowman.step(dt, active == "snow", scene, feet, angle, school, safe, los, exposed and not hiding)
	match event:
		"noticed": warning = SnowmanEvent.WARNING
		"reminder":
			if warning.is_empty(): warning = SnowmanEvent.REMINDER
		"danger": warning = SnowmanEvent.DANGER
		"kill": return "snowman"
	return ""


## Instantaneous intensity and accumulated snow. Integrating the same wave
## from the shared school clock keeps a late join, sleep and a reload identical.
func snow_level(day: int, tsec: float) -> Vector2:
	var today := _calendar_day(day, tsec)
	if int(schedule.get("snow", -1)) != today: return Vector2.ZERO
	var start := _start("snow", today)
	if tsec < start: return Vector2.ZERO
	if tsec >= SchoolClock.LIGHTS_OUT:
		return Vector2(0.0, 1.0 - smoothstep(SchoolClock.LIGHTS_OUT, SchoolClock.DAY_END, tsec))
	if finished.has("snow"): return Vector2.ZERO
	var t := tsec - start
	var strength := .61 - .27 * cos(t*.082) - .10 * cos(t*.23)
	var total := .61*t - .27/.082*sin(t*.082) - .10/.23*sin(t*.23)
	return Vector2(strength,clampf(total/65.0,0.0,1.0))


func speed() -> float:
	if not exposed or active == "fog": return 1.0
	return 0.85 if active == "snow" else 0.9


func traction() -> float:
	return 0.4 if exposed and active == "snow" else 1.0


static func death_line(source: String) -> String:
	match source:
		"snowman": return SnowmanEvent.DEATH
		"whiteout": return "伞骨在风里合拢。最后一片能看清的天空，也被雪填满了。"
		"snow_weather": return "雪还在落。我已经感觉不到手指。"
		"frost_weather": return "呼出去的那口气，没有再回来。"
		_: return "雾里有一个人。走近以后，我认不出他，也认不出自己。"


func capture() -> Dictionary:
	return {"snowman": snowman.state.duplicate(true), "drift": drift, "schedule": schedule.duplicate(), "finished": finished.duplicate(), "active": active, "exposed": exposed, "exposure": exposure}


func validate(data: Dictionary) -> String:
	if data.has("snowman") and not SnowmanEvent.valid(data.snowman): return "雪人状态无效"
	if not SaveSchema.number_in(data.get("drift", 0.0), 0, COLD_SECONDS): return "积雪状态无效"
	var saved: Variant = data.get("schedule")
	if not saved is Dictionary or not data.get("finished") is Array or not data.get("exposed") is bool or not SaveSchema.number_in(data.get("exposure"), 0, COLD_SECONDS):
		return "天气状态无效"
	var days := {}
	for kind: String in saved:
		if not PROBABILITY.has(kind) or not SaveSchema.is_integer(saved[kind], 1, 3) or days.has(int(saved[kind])):
			return "天气日程无效"
		days[int(saved[kind])] = true
	var checked := {}
	for kind: Variant in data["finished"]:
		if not kind is String or not saved.has(kind) or checked.has(kind): return "天气结算无效"
		checked[kind] = true
	var selected: Variant = data.get("active")
	if not selected is String: return "当前天气无效"
	if selected == "thaw":
		if not checked.has("snow"): return "雪化日程无效"
	elif selected != "" and (not saved.has(selected) or checked.has(selected)): return "当前天气无效"
	if selected != "snow" and float(data.get("drift", 0.0)) > 0.0: return "积雪时段无效"
	return ""


func restore(data: Dictionary) -> void:
	snowman = SnowmanEvent.new()
	if data.has("snowman"): snowman.restore(data.snowman)
	drift = float(data.get("drift", 0.0))
	warning = ""
	schedule = data["schedule"].duplicate()
	finished = data["finished"].duplicate()
	active = data["active"]
	exposed = data["exposed"]
	exposure = float(data["exposure"])
