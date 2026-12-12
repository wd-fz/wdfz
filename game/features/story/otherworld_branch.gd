class_name OtherworldBranch
extends FeatureModule

const PATHS := "dream_paths"
const MAZE := "server_maze"
const LAB := "normal_lab"
const WORLDS := [PATHS, MAZE, LAB]
const STAGES := ["campus", "declined", "briefing", "maze", "server", "won", "failed"]
const ABILITY_WINDOW := 20.0
const BLINK_CHANCE := 0.05
const REPLICA_INTERVAL := 25.0
const REPLICA_LIFETIME := 12.0
const REPLICA_LIMIT := 2
const SERVER := Vector3(-20.0, 0.0, 7.8)
const LAB_SPAWN := {"position": [-23.5, .05, 7.8], "yaw": -PI * .5, "pitch": 0.0}
const COMPANY := "安超派智能"

var stage := "campus"
var offered := false
var seed_value := 0
var time := 0.0
var blink_at := ABILITY_WINDOW
var replica_at := REPLICA_INTERVAL
var replicas: Array = []
var pursuer := Vector3.ZERO
var target := Vector2i.ZERO
var heard: Dictionary = {}
var fall_count := 0
var _layout: OtherworldLayout
var _built_seed := -1
var _is_boss := false


func module_id() -> StringName:
	return &"story.otherworld_branch"


func state_version() -> int:
	return 1


func reset() -> void:
	stage = "campus"
	offered = false
	seed_value = 0
	heard.clear()
	fall_count = 0
	_reset_chase()
	_layout = null


func set_seed(value: int) -> void:
	seed_value = value & 0x7fffffff


func _reset_chase() -> void:
	time = 0.0
	blink_at = ABILITY_WINDOW
	replica_at = REPLICA_INTERVAL
	replicas.clear()
	pursuer = Vector3.ZERO
	target = Vector2i.ZERO


static func maze_world(world: String) -> bool:
	return world in [PATHS, MAZE]


func prompt(world: String, at: Vector3) -> String:
	if world == LAB and at.distance_to(SERVER) <= 2.2:
		return "关停游戏内服务器" if stage == "server" else "与达奥里交谈"
	if maze_world(world) and at_exit(at, world == MAZE):
		return "脱离追逐 · 通过出口" if world == MAZE else "穿过写着出口的门"
	return ""


func engaged() -> bool:
	return stage in ["briefing", "maze", "server"]


func layout(boss: bool) -> OtherworldLayout:
	if _layout == null or _built_seed != seed_value or _is_boss != boss:
		_built_seed = seed_value
		_is_boss = boss
		_layout = OtherworldLayout.new(seed_value ^ (0xb055 if boss else 0x9f32), boss)
	return _layout


func enter_maze() -> Dictionary:
	stage = "maze"
	_reset_chase()
	var graph := layout(true)
	var candidates := graph.paths(OtherworldLayout.START).keys()
	target = candidates[mini(candidates.size() - 1, 11)]
	pursuer = OtherworldLayout.centre(target)
	return graph.spawn()


func ordinary_entry() -> Dictionary:
	heard.clear()
	fall_count = 0
	return layout(false).spawn()


func at_exit(at: Vector3, boss: bool) -> bool:
	return at.distance_to(OtherworldLayout.centre(layout(boss).exit_cell)) <= 1.35


func hazard(at: Vector3) -> String:
	var cell := OtherworldLayout.cell(at)
	var kind := String(layout(false).hazards.get(cell, ""))
	if kind == "pit" and at.y < -2.1:
		fall_count += 1
		return "pit"
	var key := "%d:%d" % [cell.x, cell.y]
	if kind == "echo" and not heard.has(key) and at.distance_to(OtherworldLayout.centre(cell)) <= 1.35:
		heard[key] = true
		return "echo"
	return ""


func step(dt: float, player: Vector3) -> bool:
	var graph := layout(true)
	var here := OtherworldLayout.cell(player)
	time += dt
	if time >= blink_at:
		blink_at += ABILITY_WINDOW
		var rng := RandomNumberGenerator.new()
		rng.seed = hash([seed_value, int(blink_at)])
		if rng.randf() < BLINK_CHANCE:
			var candidates := graph.paths(here).keys().filter(func(cell: Vector2i) -> bool:
				var at := OtherworldLayout.centre(cell)
				return at.distance_to(player) > 9.5 and at.distance_to(player) < 23.0 and cell != graph.exit_cell)
			if not candidates.is_empty():
				target = candidates[rng.randi_range(0, candidates.size() - 1)]
				pursuer = OtherworldLayout.centre(target)
	if time >= replica_at:
		replica_at += REPLICA_INTERVAL
		if replicas.size() < REPLICA_LIMIT:
			replicas.append({"position": _pack(pursuer), "until": time + REPLICA_LIFETIME, "target": [target.x, target.y]})
	pursuer = pursuer.move_toward(OtherworldLayout.centre(target), dt * 2.08)
	if pursuer.distance_to(OtherworldLayout.centre(target)) < 0.02:
		target = graph.next_towards(target, here)
	var live: Array = []
	for copy: Dictionary in replicas:
		if time >= float(copy["until"]): continue
		var cell := Vector2i(int(copy["target"][0]), int(copy["target"][1]))
		var at := _read(copy["position"]).move_toward(OtherworldLayout.centre(cell), dt * 1.74)
		if at.distance_to(OtherworldLayout.centre(cell)) < 0.02:
			cell = graph.next_towards(cell, here)
		live.append({"position": _pack(at), "until": copy["until"], "target": [cell.x, cell.y]})
	replicas = live
	return pursuer.distance_to(player) <= .74


func capture() -> Dictionary:
	return {"stage": stage, "offered": offered, "seed": seed_value, "time": time, "blink_at": blink_at,
		"replica_at": replica_at, "pursuer": _pack(pursuer), "target": [target.x, target.y], "replicas": replicas.duplicate(true),
		"heard": heard.duplicate(), "falls": fall_count}


func validate(data: Dictionary) -> String:
	if data.get("stage") not in STAGES or not data.get("offered") is bool or not SaveSchema.is_integer(data.get("seed"), 0, 2147483647):
		return "迷宫分支状态无效"
	for key: String in ["time", "blink_at", "replica_at"]:
		if not SaveSchema.number_in(data.get(key), 0.0, SaveSchema.MAX_SECONDS): return "迷宫分支计时无效"
	if not _valid_point(data.get("pursuer"), 3) or not _valid_point(data.get("target"), 2): return "追逐位置无效"
	var copies: Variant = data.get("replicas")
	if not copies is Array or copies.size() > REPLICA_LIMIT: return "幻象状态无效"
	for copy: Variant in copies:
		if not copy is Dictionary or not _valid_point(copy.get("position"), 3) or not _valid_point(copy.get("target"), 2) or not SaveSchema.number_in(copy.get("until"), 0, SaveSchema.MAX_SECONDS):
			return "幻象位置无效"
	if not data.get("heard") is Dictionary or data["heard"].size() > 36 or not SaveSchema.is_integer(data.get("falls"), 0, 2147483647):
		return "迷宫陷阱记录无效"
	return ""


func restore(data: Dictionary) -> void:
	stage = data["stage"]
	offered = data["offered"]
	set_seed(int(data["seed"]))
	time = float(data["time"])
	blink_at = float(data["blink_at"])
	replica_at = float(data["replica_at"])
	pursuer = _read(data["pursuer"])
	target = Vector2i(int(data["target"][0]), int(data["target"][1]))
	replicas = data["replicas"].duplicate(true)
	heard = data["heard"].duplicate()
	fall_count = int(data["falls"])


static func _valid_point(value: Variant, n: int) -> bool:
	var extent := OtherworldLayout.BOSS_SIZE.x * OtherworldLayout.CELL + 2.0
	return value is Array and value.size() == n and value.all(func(v: Variant) -> bool: return SaveSchema.number_in(v, -1, extent))


static func _pack(at: Vector3) -> Array:
	return [at.x, at.y, at.z]


static func _read(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
