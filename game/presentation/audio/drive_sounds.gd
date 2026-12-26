class_name DriveSounds
extends RefCounted
## What the tyres and the body of the car say on the road. It reads the state of the drive and never changes it, so
## whoever sits inside hears the same: at the wheel or beside it, alone or in a shared game.

const ROAD := "car_road"
const RAIL := "car_rail"
const NEAREST_SEC := 0.85       # a recording of a car going by: it is level with the ear after this long
const ONCOMING := 10.0          # m/s, as DrivingIncidents moves it
const LANE := 1.85

var _hp := 0                    # 0: nothing has been looked at yet
var _speed := 0.0
var _slowing := 0.0             # m/s², over a quarter of a second
var _turning := 0.0             # the engine's pitch: a crash may stop the car at once, but not its flywheel
var _rail := false
var _next_rub := 0.0
var _next_squeal := 0.0
var _under := ""                # what the wheels are rolling over
var _met := -1                  # the oncoming car that has been heard
var _next_step := 0.0


func step(audio: AudioFx, d: Dictionary, dt: float) -> void:
	if dt <= 0.0: return
	var speed := float(d["speed"])
	var hp := int(d["hp"])
	var rail := bool(d.get("scraping", false))
	var first := _hp == 0
	var hit := not first and hp < _hp
	if first: _speed = speed
	_slowing = lerpf(_slowing, 0.0 if hit else (_speed - speed) / dt, 1.0 - exp(-dt / 0.25))
	var revs := AudioFx.revs(speed / CarChaseRules.MAX_SPEED)
	_turning = revs if first else lerpf(revs, _turning, exp(-dt / 0.12))
	audio.engine(_turning, lerpf(1.12, 0.8, smoothstep(-3.0, 1.0, _slowing)))
	_against_rail(audio, d, rail and not first, hit, dt)
	if hit and (_rail or not rail):
		audio.play("scene.crash", {"k": clampf(_speed / 22.0, 0.45, 1.0)})
		_next_squeal = maxf(_next_squeal, 1.5)
	_tyres(audio, d, dt)
	_others(audio, d, dt)
	_hp = hp
	_speed = speed
	_rail = rail


## The car is left, or the road starts over somewhere else.
func stop(audio: AudioFx) -> void:
	audio.fade_owned(ROAD)
	audio.fade_owned(RAIL)


## Along the rail: one long scrape as it touches, then the posts again for as long as it is held there.
func _against_rail(audio: AudioFx, d: Dictionary, rail: bool, hit: bool, dt: float) -> void:
	_next_rub -= dt
	var speed := float(d["speed"])
	var side := signf(float(d["x"])) * 0.75
	if rail and not _rail and speed > 2.0:
		audio.play("scene.scrape", {"k": clampf(speed / 20.0, 0.3, 1.0) if hit else 0.4 * clampf(speed / 20.0, 0.3, 1.0), "pan": side, "owner": RAIL})
		if hit: audio.play("scene.hump", {"k": 0.7, "pan": side})
		_next_rub = 1.3
	elif rail and _next_rub <= 0.0 and speed > 5.0 and is_zero_approx(float(d["lateralSpeed"])):
		audio.play("scene.scrape", {"k": 0.32 * clampf(speed / 20.0, 0.3, 1.0), "pan": side, "owner": RAIL, "pitch": randf_range(0.92, 1.06)})
		_next_rub = randf_range(0.9, 1.4)
	elif _rail and not rail:
		audio.fade_owned(RAIL)


## What they roll over, and when they lose their grip.
func _tyres(audio: AudioFx, d: Dictionary, dt: float) -> void:
	var pace := float(d["speed"]) / CarChaseRules.MAX_SPEED
	var incident := String(_incident(d).get("kind", ""))
	var under := incident if incident in ["skid", "rough"] and pace > 0.06 else ""
	if under != _under:
		audio.fade_owned(ROAD)
		if under != "":
			audio.play("scene.spray" if under == "skid" else "scene.rumble", {"k": lerpf(0.4, 1.0, pace), "pitch": lerpf(0.86, 1.08, pace), "owner": ROAD})
		_under = under
	_next_squeal -= dt
	if _next_squeal > 0.0: return
	# They slip sideways by what the wheel asks for and the car does not yet do.
	var slip := absf(float(d.get("steering", 0.0)) * 4.4 - float(d["lateralSpeed"]))
	var sliding := pace > 0.4 and slip > (1.5 if under == "skid" else 2.7)
	if sliding or (pace > 0.45 and _slowing > 9.0):
		audio.play("scene.skid", {"k": lerpf(0.5, 1.0, pace), "pan": signf(float(d.get("steering", 0.0))) * 0.4 if sliding else 0.0})
		_next_squeal = randf_range(2.6, 4.5)


## Whoever else is on the road: the car that comes the other way, the one who walks across in front.
func _others(audio: AudioFx, d: Dictionary, dt: float) -> void:
	var e := _incident(d)
	var ahead := float(e.get("at", 0.0)) - float(d["distance"])
	var side := int(e.get("blocked", 0)) * LANE - float(d["x"])
	match String(e.get("kind", "")):
		"oncoming":
			var left := float(e["remaining"])
			var closing := float(d["speed"]) + (ONCOMING if left > 0.0 else 0.0)
			if _met != int(e["id"]) and closing > 2.0 and ahead + left * ONCOMING <= closing * NEAREST_SEC:
				_met = int(e["id"])
				audio.play("scene.passing", {"k": 0.4, "bearing": PI * 0.5 * signf(side), "metres": maxf(1.8, absf(side)), "passes": closing})
		"crossing":
			_next_step -= dt
			if bool(e.get("crossing", false)) and _next_step <= 0.0:
				_next_step = 0.52
				var across := lerpf(-5.0, 5.0, 1.0 - float(e["remaining"]) / float(e["duration"])) - float(d["x"])
				audio.play("step.road", {"k": 1.6, "lp": 0.45, "bearing": atan2(across, maxf(ahead, 1.0)), "metres": Vector2(across, ahead).length()})


func _incident(d: Dictionary) -> Dictionary:
	return (d.get("incidents", {}) as Dictionary).get("active", {})
