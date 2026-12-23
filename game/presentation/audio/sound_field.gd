class_name SoundField
extends RefCounted
## How a place and a head change a sound. The engine's own 3D voice only pans, and its default distance
## filter took 13 dB off everything above 3 kHz at our levels. Here the far ear hears a sound later and
## without its top, one from behind is duller, distance and walls take the top off, and the room is
## measured by looking around.

## Sound takes this much longer to the far ear from straight to the side.
const EAR_MS := 0.708
## The effect answers after ten samples at the soonest, so both ears wait a little.
const EAR_BASE_MS := 0.3
## The far ear's low-pass from the middle to the side, fitted to the head the scenes are baked with.
const SHADOW_HZ: Array[float] = [16000.0, 3200.0, 2300.0, 1800.0, 1500.0, 1400.0, 1400.0]
## 1.0 is the engine's 6 dB between the ears for a sound at the side.
const PANNING := 1.2
## The voice's shelf removes twice what it is set to (measured on 4.7.2).
const SHELF_SCALE := 0.5
const FAR_M := 30.0

static var _ears: Dictionary = {}       # bus → the voice it belongs to


static func prepare(voice: AudioStreamPlayer3D) -> void:
	voice.panning_strength = PANNING
	voice.area_mask = 0
	voice.attenuation_filter_cutoff_hz = 20500.0


## A bus of its own for a voice, with a pair of ears on it: a chorus that does not waver, one voice per ear.
## They turn while the voice plays. Moving the voice between buses would not do: the engine starts it on the
## new one at full level, a click at every turn of the head.
static func give_ears(voice: AudioStreamPlayer3D, send: StringName) -> void:
	var name: StringName = &""
	for bus: StringName in _ears:
		if not is_instance_valid(_ears[bus]): name = bus
	if name.is_empty():
		name = "Ears%d" % _ears.size()
		AudioServer.bus_count += 1
		AudioServer.set_bus_name(AudioServer.bus_count - 1, name)
		var pair := AudioEffectChorus.new()
		pair.dry = 0.0
		pair.wet = 1.0
		pair.voice_count = 2
		for ear in 2:                                       # 0 is the left one
			pair.set_voice_pan(ear, -1.0 if ear == 0 else 1.0)
			pair.set_voice_level_db(ear, 0.0)
			pair.set_voice_depth_ms(ear, 0.0)
			pair.set_voice_rate_hz(ear, 0.1)
		AudioServer.add_bus_effect(AudioServer.bus_count - 1, pair)
	_ears[name] = voice
	AudioServer.set_bus_send(AudioServer.get_bus_index(name), send)
	voice.set_meta(&"ears", name)
	voice.bus = name
	WebSound.tell(name)
	_turn(voice, 0.0)


## How far to the right it is, −1…1: the other ear hears it that much later, and without its top.
static func _turn(voice: AudioStreamPlayer3D, side: float) -> void:
	if absf(side - float(voice.get_meta(&"side", INF))) < 0.03: return
	voice.set_meta(&"side", side)
	var bus := AudioServer.get_bus_index(voice.get_meta(&"ears"))
	var pair := AudioServer.get_bus_effect(bus, 0) as AudioEffectChorus
	for ear in 2:
		var far := clampf(side if ear == 0 else -side, 0.0, 1.0)
		var at := far * (SHADOW_HZ.size() - 1)
		var shadow := SHADOW_HZ[int(at)] * pow(SHADOW_HZ[ceili(at)] / SHADOW_HZ[int(at)], fposmod(at, 1.0))
		# A low-pass is late by itself, by a radian of its cutoff.
		pair.set_voice_delay_ms(ear, EAR_BASE_MS + (far * EAR_MS - 1000.0 / (TAU * shadow) if far > 0.0 else 0.0))
		pair.set_voice_cutoff_hz(ear, shadow)
	WebSound.turn(bus, pair, not voice.playing)


## Turn a playing voice towards the listener: which ear leads, and how much of the top is left.
## `shut` on the voice is how closed off it is (0 open … 1 behind a wall); `unit` its open unit size.
static func point(voice: AudioStreamPlayer3D, ear: Transform3D, enclosed: float = 0.0) -> void:
	var to := (voice.global_position - ear.origin) * ear.basis.orthonormalized()
	var metres := to.length()
	var side := asin(clampf(to.x / maxf(metres, 0.01), -1.0, 1.0))
	if voice.has_meta(&"ears"): _turn(voice, (side + sin(side)) / (PI * 0.5 + 1.0))
	var shut := clampf(float(voice.get_meta(&"shut", 0.0)) + enclosed, 0.0, 1.0)
	var behind := smoothstep(-0.1, 0.9, to.z / maxf(Vector2(to.x, to.z).length(), 0.01))
	var dull := 6.0 * behind + 0.16 * clampf(metres - 6.0, 0.0, 60.0) + 26.0 * shut
	if voice.has_meta(&"unit"): voice.unit_size = float(voice.get_meta(&"unit")) * db_to_linear(-5.0 * shut)
	# The engine scales the shelf by how far the voice is below full level.
	var level := voice.volume_db
	if voice.attenuation_model == AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE:
		level += minf(linear_to_db(voice.unit_size / maxf(metres, 0.01)), float(voice.get_meta(&"near", 0.0)))
	voice.attenuation_filter_db = -dull * SHELF_SCALE / maxf(0.2, 1.0 - db_to_linear(minf(level, 0.0)))
	voice.attenuation_filter_cutoff_hz = lerpf(3600.0, 850.0, shut)
	WebSound.shelf(voice, -dull, voice.attenuation_filter_cutoff_hz)


## Walls between two points: the straight line and one past each shoulder, so a doorway half opens.
static func walls(world: World3D, from: Vector3, to: Vector3) -> float:
	if world == null: return 0.0
	# Sound goes over a desk; listen for the source at chest height on this floor.
	if absf(to.y - from.y) < 2.2: to.y = maxf(to.y, from.y - 0.4)
	var line := to - from
	if line.length() < 1.2: return 0.0
	to -= line.normalized() * 0.5
	var beside := line.cross(Vector3.UP).normalized() * 0.7
	var hits := 0.0
	for off: Vector3 in [Vector3.ZERO, beside, -beside]:
		if not world.direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from + off * 0.2, to + off, 1)).is_empty():
			hits += 1.0
	return hits / 3.0


## The longest look along the floor, in metres: a corridor answers differently from a classroom.
static func reach(world: World3D, from: Vector3) -> float:
	if world == null: return FAR_M
	var longest := 0.0
	for i in 8:
		var a := TAU * i / 8.0 + 0.2
		var hit := world.direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3(cos(a), 0.0, sin(a)) * FAR_M, 1))
		longest = maxf(longest, FAR_M if hit.is_empty() else from.distance_to(hit["position"]))
	return longest


## A direction from the eyes as a point in the world. Bearing 0 is ahead, positive to the right.
static func toward(ear: Transform3D, bearing: float, metres: float) -> Vector3:
	var right := Vector3(ear.basis.x.x, 0.0, ear.basis.x.z).normalized()
	return ear.origin + (right * sin(bearing) + Vector3.UP.cross(right) * cos(bearing)) * metres
