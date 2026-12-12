class_name OtherworldLayout
extends RefCounted
## Connected rooms from a seeded spanning tree. Extra boss passages give a
## player who meets the pursuer more than one way around the same junction.

const CELL := 4
const BOSS_SIZE := Vector2i(20, 14)
const ORDINARY_SIZE := Vector2i(6, 6)
const START := Vector2i(0, 0)
const STEPS := [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]
var links: Dictionary = {}
var hazards: Dictionary = {}
var exit_cell: Vector2i
var size: Vector2i
var geometry: MazeGeometry


func _init(seed_value: int, boss: bool) -> void:
	size = BOSS_SIZE if boss else ORDINARY_SIZE
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var stack: Array[Vector2i] = [START]
	links[START] = []
	while not stack.is_empty():
		var here := stack.back() as Vector2i
		var options: Array[Vector2i] = []
		for step: Vector2i in STEPS:
			var at := here + step
			if Rect2i(Vector2i.ZERO, size).has_point(at) and not links.has(at):
				options.append(at)
		if options.is_empty():
			stack.pop_back()
			continue
		var next := options[rng.randi_range(0, options.size() - 1)]
		links[next] = [here]
		links[here].append(next)
		stack.append(next)
	if boss:
		for cell: Vector2i in links:
			if rng.randf() > 0.24: continue
			var next := cell + STEPS[rng.randi_range(0, STEPS.size() - 1)] as Vector2i
			if links.has(next) and next not in links[cell]:
				links[cell].append(next)
				links[next].append(cell)
	var tree := paths(START)
	exit_cell = tree.keys().back()
	if not boss:
		var leaf: Array = links.keys().filter(func(at: Vector2i) -> bool:
			return at != START and at != exit_cell and links[at].size() == 1)
		for i in mini(leaf.size(), 7):
			var best := rng.randi_range(0, leaf.size() - 1)
			hazards[leaf.pop_at(best)] = "pit" if i % 2 == 0 else "echo"
	geometry = MazeGeometry.new(_voxel_plan())


func paths(from: Vector2i) -> Dictionary:
	if not links.has(from): return {}
	var parent := {from: from}
	var queue: Array[Vector2i] = [from]
	var index := 0
	while index < queue.size():
		var at := queue[index]
		index += 1
		for next: Vector2i in links[at]:
			if parent.has(next): continue
			parent[next] = at
			queue.append(next)
	return parent


func next_towards(from: Vector2i, to: Vector2i) -> Vector2i:
	return paths(to).get(from, from)


static func centre(cell: Vector2i) -> Vector3:
	return Vector3(cell.x * CELL + 2.5, 0, cell.y * CELL + 2.5)


static func cell(at: Vector3) -> Vector2i:
	return Vector2i(floori((at.x - 0.5) / CELL), floori((at.z - 0.5) / CELL))


func spawn() -> Dictionary:
	var at := centre(START)
	var dir: Vector3 = centre(links[START][0]) - at
	return {"position": [at.x, 0.05, at.z], "yaw": atan2(-dir.x, -dir.z), "pitch": 0.0}


func _voxel_plan() -> Dictionary:
	var cfg := {"cols": size.x * CELL + 2, "rows": size.y * CELL + 2, "ny": 9,
		"x0": 0, "y0": -5, "z0": 0, "step": .42, "head": 1.75}
	var open: Array[Dictionary] = []
	for at: Vector2i in links:
		var x := at.x * CELL + 1
		var z := at.y * CELL + 1
		open.append({"b": [x, x + 3, 0, 3, z, z + 3]})
		if (at + Vector2i.RIGHT) in links[at]: open.append({"b": [x + 3, x + 4, 0, 3, z, z + 3]})
		if (at + Vector2i.DOWN) in links[at]: open.append({"b": [x, x + 3, 0, 3, z + 3, z + 4]})
		if hazards.get(at) == "pit": open.append({"b": [x + 1, x + 3, -4, 0, z + 1, z + 3]})
	return {"cfg": cfg, "walk": [], "air": open, "solid": []}
