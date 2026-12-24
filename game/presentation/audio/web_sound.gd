class_name WebSound
extends RefCounted
## In a browser every voice is played by the page, where the engine's bus effects and voice filters do
## nothing. tools/web/sound.js has the same ones; this tells it what they are set to. Everywhere else
## `page` is null and nothing is told.

## The page decodes a whole loop before it plays and keeps it. So loops are shorter there, and of
## different lengths, or a place would soon repeat itself.
const LOOP_S := 11.0
const FOLD_S := 2.0

static var page: Object = JavaScriptBridge.get_interface("campusSound") if OS.has_feature("web") else null


## The effects of a bus in the page's words.
static func chain(bus: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for i in AudioServer.get_bus_effect_count(bus):
		var e := AudioServer.get_bus_effect(bus, i)
		if e is AudioEffectLowPassFilter:
			out.append({"kind": "low_pass", "hz": e.cutoff_hz if AudioServer.is_bus_effect_enabled(bus, i) else null, "q_db": linear_to_db(e.resonance)})
		elif e is AudioEffectReverb:
			out.append({"kind": "room", "size": e.room_size, "damp": e.damping, "pre": e.predelay_msec, "hipass": e.hipass, "echo": e.predelay_feedback})
		elif e is AudioEffectChorus:
			out.append({"kind": "ears"})
		elif e is AudioEffectCompressor:
			var press := {"kind": "compress", "threshold": e.threshold, "ratio": e.ratio, "attack": e.attack_us * 1e-6, "release": e.release_ms * 1e-3}
			if e.sidechain != &"": press.merge({"kind": "give_way", "to": AudioServer.get_bus_index(e.sidechain)}, true)
			out.append(press)
		elif e is AudioEffectHardLimiter:
			out.append({"kind": "compress", "threshold": e.ceiling_db - 1.5 - e.pre_gain_db, "ratio": 20.0, "attack": 0.001, "release": 0.1, "after_db": e.pre_gain_db})
		else:
			push_error("sound.js has no %s" % e.get_class())
	return out


static func tell(bus_name: StringName) -> void:
	if page == null: return
	var bus := AudioServer.get_bus_index(bus_name)
	var now := chain(bus)
	if not now.is_empty(): page.effects(bus, JSON.stringify(now))


## The ears of a voice, many times a second while the head turns. They glide there, unless nothing is
## playing yet.
static func turn(bus: int, pair: AudioEffectChorus, at_once: bool) -> void:
	if page == null: return
	page.ears(bus, pair.get_voice_delay_ms(0), pair.get_voice_delay_ms(1), pair.get_voice_cutoff_hz(0), pair.get_voice_cutoff_hz(1), at_once)


## What walls, distance and the back of the head leave of a playing voice.
static func shelf(voice: AudioStreamPlayer3D, db: float, hz: float) -> void:
	if page == null or not voice.playing: return
	var sample := voice.get_stream_playback().get_sample_playback()
	if sample != null: page.shelf(str(sample.get_instance_id()), db, hz)


## The beginning of a loop. The page lays its last FOLD_S over its first.
static func shortened(whole: AudioStreamOggVorbis, name: String) -> AudioStreamOggVorbis:
	var from := whole.packet_sequence
	var seconds := LOOP_S + FOLD_S + hash(name) % 60 * 0.1
	var pages := from.granule_positions.bsearch(int(seconds * from.sampling_rate)) + 1
	if pages >= from.granule_positions.size(): return whole
	var part := OggPacketSequence.new()
	part.sampling_rate = from.sampling_rate
	part.packet_data = from.packet_data.slice(0, pages)
	part.granule_positions = from.granule_positions.slice(0, pages)
	var out := AudioStreamOggVorbis.new()
	out.packet_sequence = part
	out.loop = true
	out.loop_offset = FOLD_S
	return out
