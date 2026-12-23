class_name SoundField
extends RefCounted
## How a place and a head change a sound. The engine's own 3D voice only pans, and its default distance
## filter took 13 dB off everything above 3 kHz at our levels. Here the far ear hears a sound later and
## without its top, one from behind is duller, distance and walls take the top off, and the room is
## measured by looking around.

## Thirteen buses, one per direction: 0–5 left, 6 ahead or behind, 7–12 right. The ones to the side hold
## a chorus that does not waver: one voice per ear, the far one late and in the shadow of the head.
const EARS: Array[StringName] = [&"Ear0", &"Ear1", &"Ear2", &"Ear3", &"Ear4", &"Ear5", &"Ear6", &"Ear7", &"Ear8", &"Ear9", &"Ear10", &"Ear11", &"Ear12"]
const AHEAD := 6
const EAR_STEP_MS := 0.118
## The effect answers after ten samples at the soonest, so both ears wait a little.
const EAR_BASE_MS := 0.3
## The far ear's low-pass, one to six steps to the side, fitted to the head the scenes are baked with.
const SHADOW_HZ: Array[float] = [3200.0, 2300.0, 1800.0, 1500.0, 1400.0, 1400.0]
## 1.0 is the engine's 6 dB between the ears for a sound at the side.
const PANNING := 1.2
## The voice's shelf removes twice what it is set to (measured on 4.7.2).
const SHELF_SCALE := 0.5
const FAR_M := 30.0


static func make_buses(send: StringName) -> void:
	for i in EARS.size():
		if AudioServer.get_bus_index(EARS[i]) >= 0: continue
		AudioServer.add_bus()
		var bus := AudioServer.bus_count - 1
		AudioServer.set_bus_name(bus, EARS[i])
		AudioServer.set_bus_send(bus, send)
		if i == AHEAD: continue                             # both ears alike
		var ears := AudioEffectChorus.new()
		ears.dry = 0.0
		ears.wet = 1.0
		ears.voice_count = 2
		for ear in 2:                                       # 0 is the left one
			var steps := (i - AHEAD) * (1 if ear == 0 else -1)
			var shadow := SHADOW_HZ[steps - 1] if steps > 0 else 0.0
			ears.set_voice_pan(ear, -1.0 if ear == 0 else 1.0)
			ears.set_voice_level_db(ear, 0.0)
			ears.set_voice_depth_ms(ear, 0.0)
			ears.set_voice_rate_hz(ear, 0.1)
			# A low-pass is late by itself, by a radian of its cutoff.
			ears.set_voice_delay_ms(ear, EAR_BASE_MS + (steps * EAR_STEP_MS - 1000.0 / (TAU * shadow) if steps > 0 else 0.0))
			ears.set_voice_cutoff_hz(ear, shadow if steps > 0 else 16000.0)
		AudioServer.add_bus_effect(bus, ears)


static func prepare(voice: AudioStreamPlayer3D) -> void:
	voice.panning_strength = PANNING
	voice.area_mask = 0
	voice.attenuation_filter_cutoff_hz = 20500.0


## Turn a playing voice towards the listener: which ear leads, and how much of the top is left.
## `shut` on the voice is how closed off it is (0 open … 1 behind a wall); `unit` its open unit size.
static func point(voice: AudioStreamPlayer3D, ear: Transform3D, enclosed: float = 0.0) -> void:
	var to := (voice.global_position - ear.origin) * ear.basis.orthonormalized()
	var metres := to.length()
	var side := asin(clampf(to.x / maxf(metres, 0.01), -1.0, 1.0))
	if not voice.has_meta(&"bus"):
		# Stay on a bus until well past its edge: a nodding head must not switch it back and forth.
		var late := AHEAD + (side + sin(side)) / (PI * 0.5 + 1.0) * AHEAD
		var bus := EARS.find(voice.bus)
		if bus < 0 or absf(late - bus) > 0.6: voice.bus = EARS[roundi(late)]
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
