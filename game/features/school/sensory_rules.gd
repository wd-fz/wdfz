class_name SensoryRules
extends RefCounted
## Six SAN bands select effects, with continuous strength across the boundaries.
const BANDS := [85.0, 70.0, 60.0, 40.0, 20.0]


static func band(san: float) -> int:
	for index in BANDS.size():
		if san >= BANDS[index]: return index
	return 5


static func target(san: float) -> float:
	return clampf((85.0 - san) / 85.0, 0.0, 1.0)


## Ease into unease and take slightly longer to recover.
static func step(previous: float, san: float, dt: float) -> float:
	var t := target(san)
	if previous < 0.0:
		return t
	return previous + (t - previous) * (1.0 - exp(-maxf(0.0, dt) / (0.85 if t > previous else 1.5)))


## opts: distortion (0 off, 1 reduced, 2 full), takeover, threat, time, reduce_flash, chase.
static func view(body: float, opts: Dictionary = {}) -> Dictionary:
	var d := int(opts.get("distortion", 2))
	var k := 0.0 if d == 0 else (0.35 if d == 1 else 1.0)
	var safe := 0.0 if bool(opts.get("takeover", false)) else (0.35 if bool(opts.get("threat", false)) else 1.0)
	safe *= float(opts.get("visual", 1.0))
	var shade := smoothstep(0.0, 0.25, body)
	var blur := body * smoothstep(0.17, 0.28, body)
	var phantom := smoothstep(0.17, 0.72, body) * float(opts.get("hallucination", 1.0))
	var flicker := smoothstep(0.52, 0.85, body) * (0.0 if bool(opts.get("reduce_flash", false)) else 0.30)
	var t := float(opts.get("time", 0.0))
	var hunt := 0.5 + 0.5 * sin(t * 0.83 + 1.7 * sin(t * 0.29))
	return {"warp": pow(body, 1.5) * shade * k * safe, "tunnel": pow(body, 1.25) * safe, "blur": blur * safe, "focus": body * blur * k * hunt * safe,
		"drain": minf(1.0, blur * 1.15) * safe, "halo": blur * safe, "pulse": k * safe * shade,
		"ghost": phantom * k * safe, "flicker": flicker * safe, "flicker_gap": lerpf(16.0, 5.5, body),
		"bpm": maxf(124.0 if bool(opts.get("chase", false)) else 0.0, 70.0 + body * 65.0 if body > 0.35 else 0.0), "breath": body}


## One black-out: [start, fully black until, recovery] segments; rnd is a presentation random.
static func blink_plan(body: float, rnd: RandomNumberGenerator) -> Array:
	if body >= 0.75 and rnd.randf() < 0.3:
		return [[0.0, 0.35 + 0.25 * rnd.randf(), 0.4]]
	var out: Array = []
	var at := 0.0
	var n := 2 if body >= 0.6 and rnd.randf() < 0.5 else 1
	for _i in n:
		var length := 0.07 + 0.07 * rnd.randf()
		out.append([at, at + length, 0.06])
		at += length + 0.1 + 0.06 * rnd.randf()
	return out


static func blink_at(plan: Array, t: float) -> float:
	var v := 0.0
	for seg: Array in plan:
		if t >= float(seg[0]) and t < float(seg[1]):
			v = 1.0
		elif t >= float(seg[1]) and t < float(seg[1]) + float(seg[2]):
			v = maxf(v, 1.0 - (t - float(seg[1])) / float(seg[2]))
	return v


static func blink_end(plan: Array) -> float:
	var m := 0.0
	for seg: Array in plan:
		m = maxf(m, float(seg[1]) + float(seg[2]))
	return m
