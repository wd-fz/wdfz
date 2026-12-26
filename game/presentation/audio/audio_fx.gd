class_name AudioFx
extends Node
## Sound. What plays when follows the Web version (reference wd-fz.github.io@0bf508a: audio.js and
## modules/sensory); the recordings, models and room tails are baked by tools/audio_bake into
## assets/audio (sources and licences: assets/audio/CREDITS.md). Every play re-picks a take and varies
## it a little. A sound with a place is one dry voice standing in the world plus, separately, what the
## room answers. The rule layer never touches this node: the app feeds it a context each frame and
## calls play() for events. Sound never changes a rule.

signal ambient_caption(text: String)

const INDEX := "res://assets/audio/index.json"
const POOL := 14
const POOL_3D := 16
const TAILS := 12
## The room around the listener for sounds without a baked tail: size, damping, first answer (ms).
const SPACES := {
	"room": {"size": 0.34, "damp": 0.55, "pre": 7.0},
	"hall": {"size": 0.77, "damp": 0.45, "pre": 14.0},
	"stair": {"size": 0.88, "damp": 0.35, "pre": 12.0},
	"garage": {"size": 0.93, "damp": 0.4, "pre": 22.0},
	"bell": {"size": 0.95, "damp": 0.45, "pre": 26.0},
	"out": {"size": 0.3, "damp": 0.3, "pre": 60.0},
	"void": {"size": 0.97, "damp": 0.25, "pre": 40.0},
	"locker": {"size": 0.02, "damp": 0.7, "pre": 1.0}}
## Which other room's tail stands in when a recipe has none for this one.
const ROOMS_LIKE := {"room": ["room", "hall"], "hall": ["hall", "room"], "stair": ["stair", "hall"], "garage": ["garage", "hall"],
	"bell": ["stair", "hall"], "out": ["out"], "void": ["void"], "locker": []}
## Baked tails sit at their true level for a source one step away. An empty place is heard in how it
## answers, so the large ones answer louder than they would.
const ROOM_DB := {"garage": 5.0}
const STEP_ROOM_DB := {"hall": -1.0, "stair": -1.0, "garage": 5.0, "out": 8.0, "void": 6.0}
## A classroom without a tail of its own borrows the corridor's, quietly.
const BORROWED_DB := {"room": -6.0}
const STINGERS := ["dread.knock", "dread.whisper", "dread.steps", "distant.aah",
	"dread.chair", "distant.ball", "dread.door", "dread.run"]
const MEL := [[220.0, 261.6, 293.7, 311.1, 392.0, 440.0, 523.3], [207.7, 246.9, 277.2, 311.1, 370.0, 415.3, 493.9]]
## In this order: a bus can only send to one before it, and the beds listen to Sfx.
const BUSES := ["AtmosWorld", "Beds", "Room", "Sfx", "SfxSoft", "SfxMuffled", "SceneClose", "Ui"]
## The takes are levelled low. Give cues headroom above the continuous layers.
const OUTPUT_GAIN_DB := 16.0
const BED_GAIN_DB := 4.0
const STEP_TRIM_DB := 6.0
## One voice in space spreads its power over two ears; this makes it as loud as a flat one.
const SPACE_DB := 3.0
## Somebody else's feet go on growing from five metres to arm's length, by this much.
const NEAR_DB := 6.0
## The open air is louder than a corridor; what may be somebody still has to come through it.
const OPEN_AIR := 1.6
## Sounds that travel while they last, in metres per second.
const MOVES := {"dread.run": 5.5, "dread.steps": 1.3, "distant.ball": 0.9, "campus.car": 8.0}
## The building by itself: small, far and harmless.
const SETTLING := {"in": ["world.settle", "world.pipe", "world.duct", "world.window", "world.creak"],
	"garage": ["world.pipe", "world.duct", "world.settle"], "out": ["world.flagpole", "world.window"]}
## Quiet loops that stand around the listener at fixed compass points.
const AROUND := {"in": ["far_window", "far_shaft", "far_pipe"], "garage": ["far_shaft", "far_pipe"],
	"out": ["far_trees", "far_wire"], "bell": ["far_wire", "far_shaft"]}
const AROUND_M := 9.0
## The recording of the long bell runs a little over this, so one section covers the start of the next.
const BELL_SECTION_SEC := 12.0
const READ_AGAIN_SEC := 60.0
const ENGINE := "car_engine"    # the voice that belongs to the car
const ENGINE_LUFS := -31.0      # as it idles: under the tyres, the rail, and whatever runs behind the car
## A small sound is levelled for a walk through the building. Alone in the dark it has to carry the picture:
## there every one of them reaches this much (LUFS) when it is asked for at CLOSE_K.
const CLOSE_UP := -32.0
const LAST_UP := -26.0           # and the one it ends on this much
const CLOSE_K := 0.45
const CLASS_LUFS := -33.0       # the real school's classroom, in the test, before sleep and after waking

var volume := 0.7:
	set(value):
		volume = clampf(value, 0.0, 1.0)
		_apply_volume()
var muted := false:
	set(value):
		muted = value
		_apply_volume()
## The old "音乐／环境" switch: beds, melody and ambient events (not the game's warning sounds).
var ambience := true
var enabled := true
var holding_cues := false
var _held_cues: Array[Callable] = []
var played: Array[String] = []   # last plays, for tests

var _index: Dictionary = {}
var _streams: Dictionary = {}
var _reader: Thread             # reads the library ahead and, when done, keeps it in memory
var _halt: Semaphore
var _ahead := false             # a thread does the reading: no loop is read in the middle of a frame
var _read_again := INF          # short of memory: when to try again
var _patience := READ_AGAIN_SEC
var _pool: Array[AudioStreamPlayer] = []
var _pool3: Array[AudioStreamPlayer3D] = []
var _tails: Array[AudioStreamPlayer] = []
var _audition: AudioStreamPlayer
var _audition_rng := RandomNumberGenerator.new()
var _preview_voices: Array[AudioStreamPlayer] = []
var _next := 0
var _next3 := 0
var _next_tail := 0
var _look := 0
var _drive_step_t := 0.0
var _aboard := false            # at the wheel: whatever has a direction comes along with the car
var _beds: Dictionary = {}      # name → {player, gain}
var _stands: Dictionary = {}    # name → {player, gain, at}: loops that stand in the world
var _began := false             # a loop has started in this picture
var _picture := -1
var _delayed: Array = []        # [time, id, opts]
var _voice_fades: Dictionary = {} # pooled voice -> cancellable fade; reuse must revoke it
var _rng := RandomNumberGenerator.new()
var _t := 0.0
var _foot := 0
var _step_t := 0.0
var _beat_t := 0.0
var _breath_t := 0.0
## Seconds since the last heartbeat and breath sound started (the picture follows the same beat, muted or not).
var pulse_t := 9.0
var inhale_t := 9.0
var _patrol_t := 0.0
var _next_mel := 4.0
var _next_cricket := 1.0
var _next_drip := 1.0
var _next_stinger := 30.0
var _next_indoor := 2.0
var _next_menu := 2.5
var _next_settle := 8.0
var _next_reach := 0.0
var _reach := SoundField.FAR_M
var _enclosed := 0.0            # 1 inside a locker
var _scene := ""
var _points: Dictionary = {}    # fixed points of a place
var _tubes: Array[Vector3] = [Vector3.INF, Vector3.INF]
var _duck_until := 0.0
var _hush := INF                # no loop takes longer than this to fall silent
var _bell_next := INF           # the long bell: when its next section starts
var _space := ""
var coordinate_frame: Node3D
var _last_period := ""
var _void_ping := 8.0
var _void_moan := 35.0


func _ready() -> void:
	_rng.randomize()
	var f := FileAccess.open(INDEX, FileAccess.READ)
	if f != null:
		var parsed: Variant = JSON.parse_string(f.get_as_text())
		if parsed is Dictionary:
			_index = parsed
	_make_buses()
	for i in POOL:
		var p := AudioStreamPlayer.new()
		p.name = "Sfx%d" % i
		add_child(p)
		_pool.append(p)
	for i in POOL_3D:
		var p3 := AudioStreamPlayer3D.new()
		p3.name = "Sfx3D%d" % i
		SoundField.prepare(p3)
		SoundField.give_ears(p3, &"Sfx")
		add_child(p3)
		_pool3.append(p3)
	for i in TAILS:
		var tail := AudioStreamPlayer.new()
		tail.name = "Tail%d" % i
		add_child(tail)
		_tails.append(tail)
	_apply_volume()
	add_to_group(&"spare_memory")


# ---- buses: ears → Sfx → AtmosWorld → Master; Room carries only reverb; the beds give way to Sfx ----

func _make_buses() -> void:
	for b: String in BUSES:
		if AudioServer.get_bus_index(b) < 0:
			AudioServer.bus_count += 1        # add_bus() puts it in the wrong place in a browser
			AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
	for pair: Array in [["AtmosWorld", "Master"], ["Beds", "AtmosWorld"], ["Room", "AtmosWorld"], ["Sfx", "AtmosWorld"],
			["SfxSoft", "Sfx"], ["SfxMuffled", "Sfx"], ["SceneClose", "Sfx"], ["Ui", "Master"]]:
		AudioServer.set_bus_send(AudioServer.get_bus_index(pair[0]), pair[1])
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Beds"), BED_GAIN_DB - OUTPUT_GAIN_DB)
	# Muffled: audio.js chain() lowpass 350 + 9000·lp² (lp 0.35–0.55 behind a wall; 0.6–0.7 softer).
	for pair: Array in [["SceneClose", 1100.0], ["SfxMuffled", 1800.0], ["SfxSoft", 3600.0], ["Beds", 900.0], ["AtmosWorld", 1750.0]]:
		_ensure_effect(pair[0], "AudioEffectLowPassFilter", func() -> AudioEffect:
			var lp := AudioEffectLowPassFilter.new()
			lp.cutoff_hz = pair[1]
			return lp)
	AudioServer.set_bus_effect_enabled(AudioServer.get_bus_index("Beds"), 0, _enclosed > 0.05)
	_ensure_effect("Room", "AudioEffectReverb", func() -> AudioEffect:
		var r := AudioEffectReverb.new()
		r.dry = 0.0
		r.wet = 1.0
		r.hipass = 0.12
		r.predelay_feedback = 0.1
		return r)
	# After something happens the place holds its breath, then comes back.
	_ensure_effect("Beds", "AudioEffectCompressor", func() -> AudioEffect:
		var c := AudioEffectCompressor.new()
		c.sidechain = &"Sfx"
		c.threshold = -34.0
		c.ratio = 2.0
		c.attack_us = 20000.0
		c.release_ms = 900.0
		return c)
	ear_pressure(0.0)
	# Master: the old DynamicsCompressor (threshold −18 dB, ratio 4, attack 4 ms, release 250 ms).
	_ensure_effect("Master", "AudioEffectCompressor", func() -> AudioEffect:
		var c := AudioEffectCompressor.new()
		c.threshold = -18.0
		c.ratio = 4.0
		c.attack_us = 4000.0
		c.release_ms = 250.0
		return c)
	_ensure_effect("Master", "AudioEffectHardLimiter", func() -> AudioEffect:
		var limiter := AudioEffectHardLimiter.new()
		limiter.pre_gain_db = OUTPUT_GAIN_DB
		limiter.ceiling_db = -1.0
		return limiter)
	for i in AudioServer.bus_count: WebSound.tell(AudioServer.get_bus_name(i))


func _ensure_effect(bus: String, kind: String, make: Callable) -> void:
	var b := AudioServer.get_bus_index(bus)
	for i in AudioServer.get_bus_effect_count(b):
		if AudioServer.get_bus_effect(b, i).get_class() == kind:
			return
	AudioServer.add_bus_effect(b, make.call())


func _reverb() -> AudioEffectReverb:
	var b := AudioServer.get_bus_index("Room")
	for i in AudioServer.get_bus_effect_count(b):
		var e := AudioServer.get_bus_effect(b, i)
		if e is AudioEffectReverb:
			return e
	return null


func _apply_volume() -> void:
	var bus := AudioServer.get_bus_index("Master")
	if bus >= 0:
		AudioServer.set_bus_mute(bus, muted or volume == 0.0)
		AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(volume, 0.0001)))


# ---- the bank ----

static func _voice_db(take: Dictionary, category: String, gain: float) -> float:
	return float(take["db"]) + (STEP_TRIM_DB if category == "step" else 0.0) + linear_to_db(gain)


func has(id: String) -> bool:
	return (_index.get("sfx", {}) as Dictionary).has(id)


func ids() -> Array:
	return (_index.get("sfx", {}) as Dictionary).keys()


func _stream(rel: String, looped: bool) -> AudioStream:
	var key := rel + ("|loop" if looped else "")
	if _streams.has(key):
		return _streams[key]
	var s := load("res://assets/audio/" + rel) as AudioStream
	if s is AudioStreamOggVorbis and (s as AudioStreamOggVorbis).loop != looped:
		s = s.duplicate()
		(s as AudioStreamOggVorbis).loop = looped
	if looped and WebSound.page != null: s = WebSound.shortened(s, rel)
	_streams[key] = s
	return s


func loop_of(bed: String) -> AudioStream:
	return _stream("beds/" + bed + ".ogg", true)


## Every recording the index names, the loops first: they are the large ones.
func recordings() -> PackedStringArray:
	var out := PackedStringArray()
	for name: String in _index.get("beds", {}): out.append("beds/" + name + ".ogg")
	for d: Dictionary in (_index.get("sfx", {}) as Dictionary).values() + (_index.get("bell_tails", []) as Array):
		for take: Dictionary in d["files"]:
			out.append("sfx/" + String(take["file"]))
			for tail: Dictionary in (take.get("tails", {}) as Dictionary).values(): out.append("sfx/" + String(tail["file"]))
	return out


## Reads the library on a quiet thread while the menu is up. Otherwise a recording is read when it is
## first played, in the middle of a frame, and the first step outdoors starts over a megabyte of loops.
func read_ahead() -> void:
	if _reader != null or OS.has_feature("web"): return
	_halt = Semaphore.new()
	_reader = Thread.new()
	_ahead = _reader.start(_read.bind(recordings(), _halt), Thread.PRIORITY_LOW) == OK
	if not _ahead: _reader = null


## A browser has no thread to spare and decodes a loop when it first plays, which holds up a frame. Behind the
## loading screen nobody sees that: the loops of the corridor and of the yard.
func ready_loops() -> void:
	if WebSound.page == null: return
	for bed: String in ["pad_in_calm", "hum", "lamp", "pad_day_calm", "wind"] + AROUND["in"] + AROUND["out"]:
		if AudioServer.is_stream_registered_as_sample(loop_of(bed)): continue
		AudioServer.register_stream_as_sample(loop_of(bed))
		await get_tree().process_frame


static func _read(files: PackedStringArray, halt: Semaphore) -> Array:
	var kept: Array = []
	for file in files:
		if halt.try_wait(): break
		kept.append(load("res://assets/audio/" + file))
	return kept


## Short of memory: stops reading and lets go of everything that has not been played yet. The library is read
## again after a quiet minute; should that be too much, after two, then four.
func release_ahead() -> void:
	if not _ahead: return
	_read_again = _t + _patience
	if _reader == null: return
	_halt.post()
	_reader.wait_to_finish()
	_reader = null


## True once a loop can start without holding up the picture. A loop is hundreds of kilobytes, and one read
## from a cold disk in the middle of a frame held it for a third of a second: a thread reads what is missing.
func _at_hand(bed: String) -> bool:
	var rel := "beds/" + bed + ".ogg"
	if not _ahead or _streams.has(rel + "|loop"): return true
	var path := "res://assets/audio/" + rel
	match ResourceLoader.load_threaded_get_status(path):
		ResourceLoader.THREAD_LOAD_IN_PROGRESS: return false
		ResourceLoader.THREAD_LOAD_LOADED:
			var read := ResourceLoader.load_threaded_get(path)
			return read != null and _stream(rel, true) != null
	return ResourceLoader.has_cached(path) or ResourceLoader.load_threaded_request(path) != OK


func stream_of(id: String) -> AudioStream:
	var d: Dictionary = (_index.get("sfx", {}) as Dictionary).get(id, {})
	if d.is_empty():
		return null
	return _stream("sfx/" + String((d["files"] as Array)[0]["file"]), false)


## Audition uses its own voice and random stream.
func audition(id: String) -> bool:
	var d: Dictionary = _index.get("sfx",{}).get(id,{})
	if d.is_empty() or not is_inside_tree():
		return false
	if _audition == null:
		_audition_rng.randomize()
		_audition = AudioStreamPlayer.new()
		_audition.process_mode = Node.PROCESS_MODE_ALWAYS
		add_child(_audition)
	var files: Array = d["files"]
	var take: Dictionary = files[_audition_rng.randi()%files.size()]
	var vary: Dictionary = d.get("vary",{})
	_audition.stop()
	_audition.stream = _stream("sfx/"+String(take["file"]),false)
	_audition.bus = "Ui" if d["cat"] == "ui" else "Sfx"
	var gain := 1.0 + _audition_rng.randf_range(-1, 1) * float(vary.get("g", 0))
	_audition.volume_db = _voice_db(take, d.cat, maxf(.001, gain))
	_audition.pitch_scale = maxf(.05,1+_audition_rng.randf_range(-1,1)*float(vary.get("p",0)))
	_audition.play()
	return true


func stop_audition() -> void:
	if is_instance_valid(_audition):
		_audition.stop()


## The archive draws its opening shot before starting the clock. Hold both
## positional cues and director-owned voices on that isolated mixer only.
func hold_cue(cue: Callable) -> void:
	_held_cues.append(cue)


func release_cues() -> void:
	holding_cues = false
	for cue in _held_cues:
		if cue.is_valid(): cue.call()
	_held_cues.clear()


## One recipe. opts (as in sound-player.js): k loudness, pan −1…1, lp muffled (1 = clear), pitch,
## at delay in seconds. Where it comes from, if anywhere: pos (Vector3), a place from DreadModule
## (`place`), or a `bearing` from the gaze in radians. Without one it is at the listener.
func play(id: String, opts: Dictionary = {}) -> bool:
	# Capture the source frame now, including delayed cues across a doorway.
	if opts.get("pos") is Vector3 and not opts.get("world_pos", false) and is_instance_valid(coordinate_frame):
		opts = opts.duplicate()
		opts["pos"] = coordinate_frame.to_global(opts["pos"])
		opts["world_pos"] = true
	if holding_cues:
		hold_cue(play.bind(id,opts.duplicate()))
		return true
	played.append(id)
	if played.size() > 60:
		played.pop_front()
	if not enabled or not is_inside_tree():
		return false
	var d: Dictionary = (_index.get("sfx", {}) as Dictionary).get(id, {})
	if d.is_empty():
		return false
	var at := float(opts.get("at", 0.0))
	if at > 0.0:
		var o := opts.duplicate()
		o.erase("at")
		_delayed.append([_t + at, id, o])
		return true
	var files: Array = d["files"]
	if id=="event.bellEnd" and opts.has("tail"):
		for variant: Dictionary in _index.get("bell_tails",[]):
			if is_equal_approx(variant["tail"],float(opts["tail"])) and is_equal_approx(variant["tailLength"],float(opts.get("tailLength",1))):
				files = variant["files"]
				break
	var pick := _rng.randi() % files.size()
	var take: Dictionary = files[pick]
	var vary: Dictionary = d["vary"]
	var k := maxf(0.0, float(opts.get("k", 1.0))) * (1.0 + (_rng.randf() * 2.0 - 1.0) * float(vary.get("g", 0.0)))
	if k < 0.0005:
		return true
	if _space == "out" and (d["cat"] == "distant" or opts.get("place") is Dictionary): k *= OPEN_AIR
	var db := _voice_db(take, d.cat, k)
	var pitch := maxf(0.05, float(opts.get("pitch", 1.0)) * (1.0 + (_rng.randf() * 2.0 - 1.0) * float(vary.get("p", 0.0))))
	var lp := float(opts.get("lp", 1.0))
	var bus := "Ui" if d["cat"] == "ui" else ("SfxMuffled" if lp < 0.5 else ("SfxSoft" if lp < 0.98 else "Sfx"))
	if opts.get("cinematic_close",false): bus = "SceneClose"
	if id == "distant.tinnitus": bus = "Master"
	var looped := bool(opts.get("loop", false)) or (bool(opts.get("sustain", false)) and id == "distant.tinnitus")
	var stream := _stream("sfx/" + String(take["file"]), looped)
	if looped and id == "scene.engine":     # the recipe starts the car; this one is running
		stream = loop_of("engine")
		db = _engine_db(k)
	var voice: Node = null
	var cam := _ear()
	var from := _from(opts, cam)
	if opts.get("place") is Dictionary: lp = 0.35 if bool(opts["place"].get("muffled", false)) else 1.0
	var far_db := 0.0
	var room_db := 0.0
	if not from.is_empty() and cam != null:
		var metres := cam.global_position.distance_to(from["at"])
		far_db = -maxf(0.0, linear_to_db(maxf(metres, 0.01) / float(from["unit"])))
		# The further off, the more of what arrives is the building: distance takes little from its answer.
		room_db = far_db * 0.2 if from["look"] else clampf(linear_to_db(float(from["far"]) / 2.0) * 0.5, 0.0, 6.0)
	if not from.is_empty() and not bool(d.get("stereo", false)):
		voice = _place_voice(stream, from, db, lp, bus == "SceneClose", MOVES.get(id, 0.0), float(opts.get("passes", 0.0)))
	else:
		# A stereo take is a whole moment around the listener: it keeps its own directions.
		var flat := _pool[_free(_pool, _next)]
		_next = (_pool.find(flat) + 1) % _pool.size()
		_own_voice(flat, "")
		flat.stop()
		flat.stream = stream
		flat.bus = bus
		flat.volume_db = db + far_db
		voice = flat
	_own_voice(voice, String(opts.get("owner","")))
	voice.pitch_scale = pitch
	voice.play()
	if WebSound.page != null and voice is AudioStreamPlayer3D and cam != null: SoundField.point(voice, cam.global_transform, _enclosed * 0.45)
	voice.remove_meta(&"tail")
	if not looped and not bool(d.get("stereo", false)) and bus not in ["Ui", "Master"]:
		var shut := float(voice.get_meta(&"shut", 0.0)) if voice is AudioStreamPlayer3D else 0.0
		var tail := _answer(d, files, pick, k, pitch, room_db, "SfxMuffled" if shut > 0.6 or lp < 0.5 else ("SfxSoft" if shut > 0.2 or lp < 0.98 else "Sfx"))
		if tail != null:
			_own_voice(tail, String(opts.get("owner","")))
			tail.play()
			voice.set_meta(&"tail", tail)
	return true


func _ear() -> Camera3D:
	return get_viewport().get_camera_3d() if is_inside_tree() and get_viewport() != null else null


## How much more of a small sound a scene without any other needs.
func close_up(id: String, reach: float = CLOSE_UP) -> float:
	var d: Dictionary = (_index.get("sfx", {}) as Dictionary).get(id, {})
	if d.is_empty(): return 1.0
	var lufs := float(d["lu"]) + OUTPUT_GAIN_DB + (STEP_TRIM_DB if d["cat"] == "step" else 0.0) + linear_to_db(CLOSE_K)
	return db_to_linear(maxf(0.0, reach - lufs))


## Where a request is heard from, or nothing: the point, its reference distance and, when loudness
## already says it (`look` false), how far off it seems. Directions become points in the world, far
## enough away that a few steps do not pass them; turning the head turns them the other way.
func _from(opts: Dictionary, cam: Camera3D) -> Dictionary:
	if opts.get("pos") is Vector3:
		return {"at": opts["pos"], "unit": float(opts.get("unit", 5.0)), "max": float(opts.get("max_distance", 80.0)), "look": true, "far": 0.0, "near": float(opts.get("near", 0.0))}
	if cam == null: return {}
	var bearing := 0.0
	var metres := float(opts.get("metres", 12.0))
	var far := metres
	if opts.get("place") is Dictionary:
		var spot: Dictionary = opts["place"]
		bearing = asin(clampf(float(spot["pan"]) / 0.9, -1.0, 1.0))
		if bool(spot.get("behind", false)): bearing = PI - bearing
		metres = clampf(float(spot.get("m", metres)), 2.0, 40.0)
		far = metres
	elif opts.has("bearing"):
		bearing = float(opts["bearing"])
	elif absf(float(opts.get("pan", 0.0))) > 0.01:
		bearing = clampf(float(opts["pan"]), -1.0, 1.0) * PI * 0.5
		far = 1.0               # a side, not a distance
	else:
		return {}
	# How loud it is at that distance is already in k.
	return {"at": SoundField.toward(cam.global_transform, bearing, metres), "unit": 200.0, "max": 0.0, "look": false, "far": far}


## The first idle voice from the next one on; a fading voice may be taken, otherwise the oldest goes.
func _free(pool: Array, from: int) -> int:
	for i in pool.size():
		var at := (from + i) % pool.size()
		if not pool[at].playing or _voice_fades.has(pool[at]): return at
	return from


## `speed`: it crosses in front, either way. `passes`: from ahead to behind, level with the ear halfway through.
func _place_voice(stream: AudioStream, from: Dictionary, db: float, lp: float, close: bool, speed: float, passes: float = 0.0) -> AudioStreamPlayer3D:
	var cam := _ear()
	var p3 := _pool3[_free(_pool3, _next3)]
	_next3 = (_pool3.find(p3) + 1) % _pool3.size()
	_own_voice(p3, "")
	p3.stop()
	p3.stream = stream
	p3.global_position = from["at"]
	p3.unit_size = float(from["unit"])
	p3.max_distance = float(from["max"])
	p3.volume_db = db + SPACE_DB
	# Standing close to a source does not amplify it, unless it asks for that (`near`, in dB).
	p3.set_meta(&"near", float(from.get("near", 0.0)))
	p3.max_db = p3.volume_db + float(from.get("near", 0.0))
	p3.bus = &"SceneClose" if close else StringName(p3.get_meta(&"ears"))
	# "Muffled" only says it is out of sight, and round a corner is not behind a closed door.
	var shut := 0.0 if lp >= 0.98 else (0.3 if lp >= 0.5 else 0.5)
	p3.set_meta(&"told", shut)
	p3.set_meta(&"look", bool(from["look"]) and not close)
	p3.set_meta(&"unit", p3.unit_size)
	if bool(from["look"]) and not close and cam != null:
		shut = maxf(shut, 0.9 * SoundField.walls(cam.get_world_3d(), cam.global_position, from["at"]))
	p3.set_meta(&"shut", shut)
	var going := Vector3.ZERO
	if speed > 0.0 and not bool(from["look"]):
		going = (p3.global_position - cam.global_position).cross(Vector3.UP).normalized() * speed * (1.0 if _rng.randf() < 0.5 else -1.0)
	elif passes > 0.0 and cam != null:
		going = cam.global_basis.z.normalized() * passes
	p3.global_position -= going * stream.get_length() * 0.5
	p3.remove_meta(&"seat")
	if _aboard and cam != null and not bool(from["look"]):
		p3.set_meta(&"seat", cam.global_transform.affine_inverse() * p3.global_position)
		going = cam.global_basis.inverse() * going
	p3.set_meta(&"going", going)
	if cam != null: SoundField.point(p3, cam.global_transform, _enclosed * 0.45)
	return p3


## What the building adds: this room's baked tail if the recipe has one, otherwise the recipe itself
## through the reverb. It comes from everywhere.
func _answer(d: Dictionary, files: Array, pick: int, k: float, pitch: float, room_db: float, bus: String) -> AudioStreamPlayer:
	var same: Dictionary = files[pick]
	var tails: Dictionary = files[pick].get("tails", {})
	while tails.is_empty() and pick > 0:            # not every take has its own
		pick -= 1
		tails = files[pick].get("tails", {})
	var tail: Dictionary = tails.get("own", {})
	if tail.is_empty():
		for room: String in ROOMS_LIKE.get(_space, []):
			if not tails.has(room): continue
			tail = tails[room]
			room_db += float((STEP_ROOM_DB if d.cat == "step" else ROOM_DB).get(room, 0.0)) + (0.0 if room == _space else float(BORROWED_DB.get(_space, 0.0)))
			break
	elif room_db > 0.0:
		room_db = 0.0          # baked for its own distance
	var wet := float(d.get("wet", 0.0))
	if tail.is_empty() and wet <= 0.0: return null
	var voice := _tails[_free(_tails, _next_tail)]
	_next_tail = (_tails.find(voice) + 1) % _tails.size()
	_own_voice(voice, "")
	voice.stop()
	voice.pitch_scale = pitch
	if tail.is_empty():
		voice.stream = _stream("sfx/" + String(same["file"]), false)
		voice.bus = &"Room"
		voice.volume_db = _voice_db(same, d.cat, k) + linear_to_db(wet) + room_db - (0.0 if bus == "Sfx" else 5.0)
	else:
		voice.stream = _stream("sfx/" + String(tail["file"]), false)
		voice.bus = bus
		voice.volume_db = _voice_db(tail, d.cat, k) + room_db
	return voice


func _process(delta: float) -> void:
	var cam := _ear()
	if cam == null: return
	var ear := cam.global_transform
	for voice: AudioStreamPlayer3D in _pool3:
		if not voice.playing: continue
		var going := (voice.get_meta(&"going", Vector3.ZERO) as Vector3) * delta
		if voice.has_meta(&"seat"):
			voice.set_meta(&"seat", (voice.get_meta(&"seat") as Vector3) + going)
			voice.global_position = ear * (voice.get_meta(&"seat") as Vector3)
		else:
			voice.global_position += going
		SoundField.point(voice, ear, _enclosed * 0.45)
	# One voice a frame looks again for what stands between.
	_look = (_look + 1) % _pool3.size()
	var one := _pool3[_look]
	if one.playing and bool(one.get_meta(&"look", false)) and one.stream != null and one.stream.get_length() > 0.8:
		var now := maxf(float(one.get_meta(&"told", 0.0)), 0.9 * SoundField.walls(cam.get_world_3d(), ear.origin, one.global_position))
		one.set_meta(&"shut", lerpf(float(one.get_meta(&"shut", 0.0)), now, 0.5))
	for name: String in _stands:
		var stand: Dictionary = _stands[name]
		if (stand["player"] as AudioStreamPlayer3D).playing:
			SoundField.point(stand["player"], ear, _enclosed * 0.6)


func _own_voice(voice: Node, owner_id: String) -> void:
	if _voice_fades.has(voice):
		(_voice_fades[voice] as Tween).kill()
		_voice_fades.erase(voice)
	voice.set_meta("sound_owner",owner_id)


## Original SoundPlayer.fade uses an exponential gain decay with a 0.04-second time constant.
## Stop after eight constants (-69.5 dB); a pool reuse cancels this voice's old fade first.
func fade_owned(owner_id: String) -> void:
	if owner_id.is_empty(): return
	_delayed = _delayed.filter(func(e: Array) -> bool: return String(e[2].get("owner",""))!=owner_id)
	for pool: Array in [_pool,_pool3]:
		for voice: Node in pool:
			if not voice.playing or voice.get_meta("sound_owner","")!=owner_id or _voice_fades.has(voice): continue
			var fade := _fade(voice)
			var tail: AudioStreamPlayer = voice.get_meta(&"tail") if voice.has_meta(&"tail") else null
			if tail != null and tail.playing and tail.get_meta("sound_owner","") == owner_id:
				fade.parallel().tween_property(tail,"volume_db",tail.volume_db-20.0*8.0/log(10),.32)
			fade.tween_callback(func() -> void:
				if tail != null and tail.get_meta("sound_owner","") == owner_id: tail.stop()
				voice.stop()
				voice.set_meta("sound_owner","")
				_voice_fades.erase(voice))


func _fade(voice: Node) -> Tween:
	var fade := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_voice_fades[voice] = fade
	fade.tween_property(voice,"volume_db",float(voice.volume_db)-20.0*8.0/log(10),.32)
	return fade


## Nothing that was still to come arrives any more; what is ringing may ring out.
func cancel_waiting() -> void:
	_delayed.clear()


## Another moment begins, from a save or from the start: what was ringing, or still to come, belonged to the
## last one. The loops cross over by themselves, and the button that was pressed may finish its click.
func change_moment() -> void:
	cancel_waiting()
	_duck_until = 0.0
	_bell_next = INF
	for voice: Node in _pool + _pool3 + _tails:
		if not voice.playing or voice.bus == &"Ui" or _voice_fades.has(voice): continue
		_fade(voice).tween_callback(func() -> void:
			voice.stop()
			_voice_fades.erase(voice))


func _owned(owner_id: String) -> Node:
	for pool: Array in [_pool, _pool3]:
		for voice: Node in pool:
			if voice.playing and not _voice_fades.has(voice) and voice.get_meta("sound_owner", "") == owner_id: return voice
	return null


## The car's engine, from the seats: one voice for as long as it runs, so a scene can take it over without
## a gap. How high it turns, and how much of it is left; the last of it is the end of it.
func engine(pitch: float, k: float = 1.0) -> void:
	var voice := _owned(ENGINE)
	if voice == null: return
	if k < 0.004:
		stop_owned(ENGINE)
		return
	voice.pitch_scale = maxf(0.05, pitch)
	voice.volume_db = _engine_db(k)


## How high it turns for how fast the car goes (0..1), as the rev counter shows it.
static func revs(pace: float) -> float:
	return lerpf(1.0, 2.2, pace)


func engine_pitch() -> float:
	var voice := _owned(ENGINE)
	return voice.pitch_scale if voice != null else 0.0


func _engine_db(k: float) -> float:
	return bed_level("engine", ENGINE_LUFS, false) + linear_to_db(k)


## Stop every one-shot of a category (or all), revoking pending fades and delayed plays.
## Stop just the voices belonging to a completed local cinematic.
func stop_owned(owner_id: String) -> void:
	if owner_id.is_empty(): return
	for voices in [_pool,_pool3,_tails]:
		for voice in voices:
			if voice.get_meta("sound_owner","") == owner_id:
				voice.stop()
				voice.set_meta("sound_owner","")


func stop(cat: String = "") -> void:
	for p: AudioStreamPlayer in _pool + _tails:
		if cat == "" or _cat_of(p.stream) == cat:
			_own_voice(p,"")
			p.stop()
	for p3 in _pool3:
		if cat == "" or _cat_of(p3.stream) == cat:
			_own_voice(p3,"")
			p3.stop()
	_delayed = _delayed.filter(func(e: Array) -> bool: return cat != "" and String((_index["sfx"][e[1]] as Dictionary)["cat"]) != cat)


func _cat_of(s: AudioStream) -> String:
	if s == null:
		return ""
	var file := s.resource_path.get_file()
	var id := file.substr(0, file.rfind(".", file.rfind(".") - 1))
	return String((_index.get("sfx", {}) as Dictionary).get(id, {}).get("cat", ""))


## Ringing bypasses the attenuated world mix; Master still controls every voice.
func ear_pressure(intensity: float) -> void:
	var bus := AudioServer.get_bus_index("AtmosWorld")
	if bus < 0: return
	var level := clampf(intensity, 0.0, 1.0)
	AudioServer.set_bus_volume_db(bus, -9.0 * level)
	if AudioServer.get_bus_effect_count(bus) > 0 and AudioServer.is_bus_effect_enabled(bus, 0) != (level > .025):
		AudioServer.set_bus_effect_enabled(bus, 0, level > .025)
		WebSound.tell(&"AtmosWorld")


func stop_all() -> void:
	_held_cues.clear()
	_duck_until = 0.0
	_bell_next = INF
	ear_pressure(0.0)
	stop()
	stop_audition()
	for name: String in _beds:
		var b: Dictionary = _beds[name]
		(b["player"] as AudioStreamPlayer).stop()
		b["gain"] = 0.0
	for name: String in _stands:
		(_stands[name]["player"] as AudioStreamPlayer3D).stop()
		_stands[name]["gain"] = 0.0


func _exit_tree() -> void:
	# Stop looping playbacks explicitly before the audio server shuts down.
	stop_all()
	for voice in get_children():
		if voice is AudioStreamPlayer or voice is AudioStreamPlayer3D:
			voice.stream = null
	release_ahead()
	_streams.clear()


func playing_ids() -> Array:
	var out: Array = []
	for p in _pool:
		if p.playing and p.stream != null:
			out.append(p.stream.resource_path.get_file())
	for p3 in _pool3:
		if p3.playing and p3.stream != null:
			out.append(p3.stream.resource_path.get_file())
	return out


# ---- the old SFX API ----

## A step on a surface (stepSound): feet alternate in pitch and a little in pan.
func step_on(surface: String, k: float = 1.0, opts: Dictionary = {}) -> void:
	_foot = 1 - _foot
	var o := {"k": k, "pitch": 0.97 if _foot == 1 else 1.0, "pan": clampf(float(opts.get("pan", 0.0)) + (0.05 if _foot == 1 else -0.05), -1.0, 1.0)}
	for key: String in ["lp", "pos", "at", "max_distance", "world_pos", "bearing"]:
		if opts.has(key):
			o[key] = opts[key]
	if opts.has("bearing") or opts.has("pos"): o.erase("pan")
	if opts.has("pos"): o["near"] = NEAR_DB
	o["pitch"] = float(o["pitch"]) * float(opts.get("pitch", 1.0))
	play("step." + surface if has("step." + surface) else "step.tile", o)
	if surface == "court" and _rng.randf() < 0.12:
		var squeak := o.duplicate()
		squeak["at"] = float(opts.get("at", 0.0)) + 0.02
		play("step.squeak", squeak)
	if bool(opts.get("wet", false)):
		play("step.wet", o)


## GarageModule's "step": whatever walks down there, or the coin that was thrown to draw it away.
func garage_step(e: Dictionary, at: Vector3) -> void:
	if bool(e.get("coin", false)): play("foley.coin", {"pos": at, "unit": 6.0, "at": 0.5})
	else: step_on("garage", 1.5, {"pos": at})


func drive_pursuit(delta: float, near: float, intensity: float) -> void:
	if near <= .08 or intensity <= 0.0:
		if _drive_step_t > 0.0: stop_owned("car_pursuit")
		_drive_step_t = 0.0
		return
	_drive_step_t -= delta
	if _drive_step_t > 0.0: return
	_drive_step_t = lerpf(.9, .28, near)
	play("step.road", {"owner": "car_pursuit", "bearing": PI + _rng.randf_range(-.6, .6),
		"lp": lerpf(.45, .75, near), "pitch": lerpf(.84, .98, near),
		"k": intensity * lerpf(.7, 2.2, near)})


## tune: AtmosModule.bell_tune (A5) — only the last note sinks / lengthens as the days pass.
func school_bell(kind: String, outdoor: bool, tune: Dictionary = {}) -> void:
	var v := 0.45 if outdoor else 1.0
	var opts := {"k": v, "lp": 0.6 if v < 0.7 else 1.0}
	if not tune.is_empty():
		opts["tail"] = float(tune.get("tail",1))
		opts["tailLength"] = float(tune.get("tailLength",1))
	play("event.bellStart" if kind == "start" else "event.bellEnd", opts)


func anomaly_start(id: String) -> void:
	play("anomaly.base")
	play("anomaly." + id)
	if id == "cola":
		play("foley.colaRattle", {"pan": _rng.randf_range(-0.6, 0.6)})


func death(fx: String) -> void:
	play("death.base")
	if not play("death." + fx):
		play("death.generic")


func thunder(delay: float, strength: float, muffled: bool) -> void:
	var s := clampf(strength, 0.2, 1.0)
	play("event.thunder" if s > 0.7 else "event.thunderFar", {"at": delay, "k": s, "lp": 0.45 if muffled else 1.0})


func achieve(tier: String) -> void:
	play("ui.achieve." + ({"n": "normal", "e": "elite", "p": "epic", "h": "hidden"} as Dictionary).get(tier, "normal"))


## The long bell that lets everyone out: one section after another for as long as it is asked for.
func long_bell(on: bool) -> void:
	if on == (_bell_next < INF): return
	_bell_next = _t if on else INF
	if not on: fade_owned("long_bell")


## 骤静: the beds drop almost to nothing for a few seconds. At once, where a change of place takes its time;
## what makes the hair stand up is the air stopping. It creeps back as slowly as it always comes. A short one
## does not end a longer one; nought does.
func duck(sec: float) -> void:
	_duck_until = maxf(_duck_until, _t + maxf(0.5, sec)) if sec > 0.0 else 0.0


func ducking() -> bool:
	return _t < _duck_until


# ---- beds (audio.js buildLayers / tick) ----

## Loops start one to a frame: a new place needs half a dozen, each takes a moment to find its random
## place in the recording, and they fade in too slowly for anyone to hear which was first.
func _bed(name: String, target: float, tc: float, dt: float) -> void:
	if _began and target > 0.0001 and not bed_playing(name): return
	var b: Dictionary = _beds.get(name, {})
	if b.is_empty():
		if target <= 0.0001:
			return
		var info: Dictionary = (_index.get("beds", {}) as Dictionary).get(name, {})
		if info.is_empty() or not _at_hand(name):
			return
		var p := AudioStreamPlayer.new()
		p.name = "Bed_" + name
		p.bus = "Beds"
		p.stream = loop_of(name)
		add_child(p)
		b = {"player": p, "gain": 0.0, "db": float(info["db"])}
		_beds[name] = b
	var g := float(b["gain"])
	g = _toward(g, target, tc, dt)
	b["gain"] = g
	var pl: AudioStreamPlayer = b["player"]
	if g < 0.0003 and target <= 0.0001:
		if pl.playing:
			pl.stop()
		return
	pl.volume_db = float(b["db"]) + linear_to_db(maxf(g, 0.00001))
	if not pl.playing and enabled:
		_began = true
		pl.play(_rng.randf() * maxf(0.0, pl.stream.get_length() - 0.1))


func _toward(gain: float, target: float, tc: float, dt: float) -> float:
	return target + (gain - target) * exp(-dt / maxf(0.01, minf(tc, _hush) if target < gain else tc))


func bed_gain(name: String) -> float:
	return float((_beds.get(name, {}) as Dictionary).get("gain", 0.0))


func bed_playing(name: String) -> bool:
	return _beds.has(name) and ((_beds[name] as Dictionary)["player"] as AudioStreamPlayer).playing


## A loop that stands at a point in the world instead of around the head.
func _stand(name: String, file: String, target: float, tc: float, dt: float, at: Vector3, unit: float = 200.0) -> void:
	var s: Dictionary = _stands.get(name, {})
	if _began and target > 0.0001 and (s.is_empty() or not (s["player"] as AudioStreamPlayer3D).playing): return
	if s.is_empty():
		var info: Dictionary = (_index.get("beds", {}) as Dictionary).get(file, {})
		if target <= 0.0001 or info.is_empty() or not _at_hand(file): return
		var made := AudioStreamPlayer3D.new()
		made.name = "Stand_" + name
		SoundField.prepare(made)
		SoundField.give_ears(made, &"Sfx")
		made.stream = loop_of(file)
		made.max_distance = 0.0
		add_child(made)
		s = {"player": made, "gain": 0.0, "db": float(info["db"])}
		_stands[name] = s
	var g := _toward(float(s["gain"]), target, tc, dt)
	s["gain"] = g
	var p: AudioStreamPlayer3D = s["player"]
	if g < 0.0002 and target <= 0.0001:
		if p.playing: p.stop()
		return
	p.global_position = at
	p.unit_size = unit
	p.volume_db = float(s["db"]) + linear_to_db(maxf(g, 0.00001)) + BED_GAIN_DB - OUTPUT_GAIN_DB + SPACE_DB
	p.max_db = p.volume_db
	if not p.playing and enabled:
		_began = true
		p.play(_rng.randf() * maxf(0.0, p.stream.get_length() - 0.1))


## A layer's gain for how loud it should come out (LUFS at full volume): `db` in the index brings
## every loop to 0, and its bus and the master add 4 dB.
static func loud(lufs: float) -> float:
	return db_to_linear(lufs - BED_GAIN_DB)


## The volume that makes a loop come out at `lufs`, for a cutscene's own player on Beds or on Sfx.
func bed_level(name: String, lufs: float, on_beds: bool = true) -> float:
	return float((_index.get("beds", {}) as Dictionary).get(name, {}).get("db", 0.0)) + lufs - (BED_GAIN_DB if on_beds else OUTPUT_GAIN_DB)


## The same for one take of a recipe, as play() would set it.
func take_level(id: String, take: int = 0, k: float = 1.0) -> float:
	var d: Dictionary = (_index.get("sfx", {}) as Dictionary).get(id, {})
	return _voice_db(d["files"][take], d["cat"], k) if not d.is_empty() else -80.0


## Window, stairwell, pipes; trees and wires: fixed compass points of this place.
func _around(dt: float, kind: String, gain: float) -> void:
	var cam := _ear()
	if cam == null: return
	var here: Array = AROUND.get(kind, [])
	for name: String in ["far_window", "far_shaft", "far_pipe", "far_trees", "far_wire"]:
		var i := here.find(name)
		if i < 0 and not _stands.has(name): continue
		var heading := deg_to_rad(hash(_scene) % 360) + TAU * maxi(i, 0) / maxf(here.size(), 1.0)
		_stand(name, name, gain if i >= 0 else 0.0, 1.6, dt, cam.global_position + Vector3(sin(heading), 0.0, cos(heading)) * AROUND_M)


## The two nearest tubes ({at, k}, nearest first) buzz where they hang and drop out as they flicker.
func _buzz(dt: float, tubes: Array, duck_k: float) -> void:
	for i in _tubes.size():
		var mine: Dictionary = {}
		for t: Dictionary in tubes:
			if (t["at"] as Vector3).distance_to(_tubes[i]) < 0.1: mine = t
		var name := "tube%d" % i
		if mine.is_empty():
			_stand(name, "lamp", 0.0, 0.08, dt, _tubes[i], 1.6)
			if float((_stands.get(name, {}) as Dictionary).get("gain", 0.0)) > 0.0005: continue
			for t: Dictionary in tubes:
				if (t["at"] as Vector3).distance_to(_tubes[1 - i]) >= 0.1:
					_tubes[i] = t["at"]
					break
			continue
		_stand(name, "lamp", loud(-41.0) * float(mine["k"]) * duck_k, 0.05, dt, _tubes[i], 1.6)


## The room for the reverb and for picking a baked tail.
func _set_space(kind: String) -> void:
	var r := _reverb()
	if r == null or kind == _space:
		return
	_space = kind
	var s: Dictionary = SPACES.get(kind, SPACES["room"])
	r.room_size = float(s["size"])
	r.damping = float(s["damp"])
	r.predelay_msec = float(s["pre"])
	WebSound.tell(&"Room")


## One floor is a corridor and its classrooms: how far one can look tells them apart.
func _place_kind(dt: float, ctx: Dictionary, scene: String, out: bool) -> String:
	if ctx.has("space"): return ctx["space"]
	if bool(ctx.get("hiding", false)): return "locker"
	if out or scene == "teach6": return "out"
	if scene == "garage1": return "garage"
	if scene == "bell1": return "bell"
	if bool(ctx.get("stairwell", false)): return "stair"
	var cam := _ear()
	_next_reach -= dt
	if cam != null and _next_reach <= 0.0:
		_next_reach = 0.4
		_reach = SoundField.reach(cam.get_world_3d(), cam.global_position)
	return "hall" if (_reach > 13.0 if cam != null and _reach < SoundField.FAR_M else bool(ctx.get("big", false))) else "room"


## Inside a locker the world is behind a steel door.
func _enclose(dt: float, amount: float) -> void:
	var was := _enclosed
	_enclosed = move_toward(_enclosed, amount, dt / 0.35)
	var beds := AudioServer.get_bus_index("Beds")
	AudioServer.set_bus_effect_enabled(beds, 0, _enclosed > 0.05)
	(AudioServer.get_bus_effect(beds, 0) as AudioEffectLowPassFilter).cutoff_hz = lerpf(9000.0, 700.0, _enclosed)
	if _enclosed != was: WebSound.tell(&"Beds")


## Per frame. ctx: menu, dead, scene, out, night (0..1), surface, san, viol, anomaly (id or ""),
## shelter (indoors while it rains), moving, running, hiding, body (sensory 0..1), bpm, chase,
## threat, patrol_pos (Vector3 or null), big (a large floor), stairwell, lift (riding one),
## tubes (the lamps nearby), blackout, period, picture (the number of the frame being drawn),
## exam (the real school, a class at work; `class` 0..1 how much of it), road (0..1, at the wheel outside
## the school: how fast), staged (a scene with sounds of its own: only the air of the place),
## held (with dead: the loops a scene holds on to), under (0..1, how far something has closed over it all),
## space (the kind of room, where a scene has built its own).
func update(delta: float, ctx: Dictionary) -> void:
	_t += delta
	# After a slow picture the game catches up with several steps in the next one: they share one start.
	if _picture < 0 or int(ctx.get("picture", -1)) != _picture: _began = false
	_picture = int(ctx.get("picture", -1))
	for e: Array in _delayed.duplicate():
		if _t >= float(e[0]):
			_delayed.erase(e)
			play(String(e[1]), e[2])
	if not enabled:
		return
	if _t >= _read_again:
		_read_again = INF
		_patience *= 2.0
		read_ahead()
	# A section that ran out while the game was paused is followed at once.
	if _bell_next < INF and (_t >= _bell_next or not _pool.any(func(voice: Node) -> bool: return voice.playing and voice.get_meta("sound_owner", "") == "long_bell")):
		_bell_next = _t + BELL_SECTION_SEC
		play("event.dismissal", {"owner": "long_bell"})
	var dead := bool(ctx.get("dead", false))
	var duck_k := 0.05 if ducking() else 1.0
	_hush = 0.08 if ducking() else (0.2 if dead else INF)
	var held: Dictionary = ctx.get("held", {}) if dead else {}
	_aboard = ctx.has("road")
	_enclose(delta, maxf(1.0 if bool(ctx.get("hiding", false)) else 0.0, maxf(float(held.get("under", 0.0)), float(ctx.get("under", 0.0)))))
	if bool(ctx.get("menu", false)):
		_menu(delta, duck_k)
		return
	if dead:
		_last_sound(delta, ctx, held)
		return
	if ctx.has("road"):
		_road(delta, float(ctx["road"]), duck_k)
		return
	if bool(ctx.get("exam", false)):
		_scene = String(ctx.get("scene", ""))
		_ordinary(delta, ctx, duck_k)
		return
	var on := ambience
	var scene := String(ctx.get("scene", ""))
	_scene = scene
	if scene == "lift_dream":
		_maze_audio(delta, ctx, on, duck_k)
		return
	_bed("void", 0.0, 0.5, delta)
	_bed("class", 0.0, 0.3, delta)
	var out := bool(ctx.get("out", false))
	var night := float(ctx.get("night", 0.0))
	var an := String(ctx.get("anomaly", ""))
	var san := clampf(float(ctx.get("san", 100.0)), 0.0, 100.0)
	var tension := clampf((0.55 if an != "" else 0.0) + (100.0 - san) / 160.0 + float(ctx.get("viol", 0.0)) / 220.0, 0.0, 1.0)
	var garage := scene == "garage1"
	var roof := scene == "teach6"
	_set_space(_place_kind(delta, ctx, scene, out))
	var level := duck_k if on else 0.0
	# The air of the place, close to silence when nothing is wrong; tension lets metal and voices into it.
	var root := "garage" if garage else ("night" if out and night > 0.5 else ("day" if out else "in"))
	var mix := clampf((tension - 0.15) / 0.7, 0.0, 1.0)
	for r: String in ["in", "day", "night", "garage"]:
		_bed("pad_%s_calm" % r, loud(-40.0 if r == "in" else -38.0) * level * (1.0 - mix) if r == root else 0.0, 1.5, delta)
		_bed("pad_%s_tense" % r, loud(-32.0) * level * mix if r == root else 0.0, 1.5, delta)
	_bed("pad_menu", 0.0, 0.6, delta)
	_bed("lift", loud(-27.0) * level if bool(ctx.get("lift", false)) else 0.0, 0.25, delta)
	_bed("tension", loud(-33.0) * clampf((tension - 0.45) / 0.55, 0.0, 1.0) * level, 0.8, delta)
	var rain_on := on and an in ["rain", "raindots"]
	var cover := rain_on and not out
	var under := rain_on and out and bool(ctx.get("brolly", false))
	_bed("wind", (loud(lerpf(-38.0, -34.0, night)) if out else (loud(-31.0) if roof else 0.0)) * (1.7 if rain_on else 1.0) * level, 1.0, delta)
	_bed("rain", loud(-26.0 if under else -23.5) if rain_on and out else 0.0, 0.6, delta)
	_bed("rain2", loud(-35.0 if under else -29.0) if rain_on and out else 0.0, 0.6, delta)
	_bed("rain_in", loud(-31.0) if cover else 0.0, 0.9, delta)
	_bed("brolly", loud(-26.5) if under else 0.0, 0.25, delta)
	var lit := on and not out and not garage and scene != "bell1" and not roof and not bool(ctx.get("blackout", false))
	_bed("hum", loud(-48.0) * (0.8 + 0.2 * sin(_t * 0.7)) * duck_k if lit else 0.0, 0.25, delta)
	_buzz(delta, ctx.get("tubes", []) if lit else [], duck_k)
	_bed("rumble", (loud(-37.0) if on and garage else (loud(-29.0) if on and an == "shifting" else 0.0)) * duck_k, 0.8, delta)
	# The field goes quiet before anything else does.
	var hush := bool(ctx.get("threat", false)) or bool(ctx.get("chase", false)) or an != ""
	_bed("insects", loud(-37.0) * level if out and night > 0.6 and not hush else 0.0, 0.35 if hush else 4.0, delta)
	_around(delta, "garage" if garage else ("bell" if scene == "bell1" else ("out" if out or roof else "in")), loud(-43.0 + 4.0 * tension) * level)
	_body(delta, ctx)
	_steps(delta, ctx)
	_patrol(delta, ctx)
	if not on or ducking() or bool(ctx.get("staged", false)):
		return
	_ambient(delta, ctx, out, night, garage, an, tension, rain_on, cover)


## Everything falls silent except the one thing the scene holds on to: the rain, a lamp, the wind. `held` names
## it with its loudness; its `under` closes over it, as water does.
func _last_sound(dt: float, ctx: Dictionary, held: Dictionary) -> void:
	var scene := String(ctx.get("scene", ""))
	_scene = scene
	_set_space("void" if scene == "lift_dream" else ("out" if ctx.has("road") else _place_kind(dt, ctx, scene, bool(ctx.get("out", false)))))
	for name: String in _beds:
		if not held.has(name): _bed(name, 0.0, 0.2, dt)
	for name: String in held:
		if name != "under": _bed(name, loud(float(held[name])), 0.05, dt)
	_leave_stands(dt)
	_body(dt, ctx)
	_steps(dt, ctx)
	_patrol(dt, ctx)


## The real school on an ordinary day: a class at work, and the day going on outside the window. It is all that
## the other side has not got, so none of that side is under it.
func _ordinary(dt: float, ctx: Dictionary, duck_k: float) -> void:
	for name: String in _beds:
		if name != "class": _bed(name, 0.0, 0.3, dt)
	_leave_stands(dt)
	_bed("class", loud(CLASS_LUFS) * float(ctx.get("class", 1.0)) * duck_k if ambience else 0.0, 0.2, dt)
	_set_space("room")
	if not ambience or ducking() or bool(ctx.get("staged", false)): return
	_next_settle -= dt
	if _next_settle > 0.0: return
	_next_settle = _rng.randf_range(3.0, 10.0)
	var what := _rng.randf()
	if what < 0.12:
		play("campus.cough", {"bearing": _rng.randf_range(PI * 0.55, PI * 1.45), "metres": _rng.randf_range(3.0, 7.0), "k": _rng.randf_range(0.18, 0.3)})
	elif what < 0.7:
		play("scene.page", {"bearing": _rng.randf_range(-PI, PI), "metres": _rng.randf_range(2.0, 6.0), "k": _rng.randf_range(0.1, 0.22), "pitch": _rng.randf_range(0.9, 1.1)})
	else:
		play(["campus.bird", "campus.whistle", "campus.car"][_rng.randi() % 3], _fixed("window", 14.0).merged({"k": 0.5, "lp": 0.5}))


## At the wheel, outside the school: the air rushing past, the road under the floor, and nothing of the place that
## was left behind.
func _road(dt: float, speed: float, duck_k: float) -> void:
	for name: String in _beds:
		if name not in ["wind", "rumble"]: _bed(name, 0.0, 0.5, dt)
	_leave_stands(dt)
	_bed("wind", loud(lerpf(-46.0, -33.0, speed)) * duck_k if ambience else 0.0, 0.5, dt)
	_bed("rumble", loud(lerpf(-52.0, -35.0, speed)) * duck_k if ambience else 0.0, 0.5, dt)
	_set_space("out")


func _maze_audio(dt: float, ctx: Dictionary, on: bool, duck_k: float) -> void:
	for name: String in _beds.keys():
		if name != "void":
			_bed(name, 0.0, 0.4, dt)
	_leave_stands(dt)
	_bed("void", loud(-31.0) * duck_k if on else 0.0, 0.5, dt)
	_set_space("void")
	_body(dt, ctx)
	var local := ctx.duplicate()
	local["surface"] = "void"
	_steps(dt, local)
	if not on or ducking():
		return
	_void_ping -= dt
	_void_moan -= dt
	if _void_ping <= 0.0:
		_void_ping = _rng.randf_range(9.0, 24.0)
		play("void.ping", {"bearing": _rng.randf_range(-PI, PI), "metres": 30.0, "pitch": _rng.randf_range(0.65, 1.45)})
	if _void_moan <= 0.0:
		_void_moan = _rng.randf_range(40.0, 90.0)
		play("void.moan", {"bearing": _rng.randf_range(-PI, PI), "metres": 30.0})


func _leave_stands(dt: float) -> void:
	for name: String in _stands:
		_stand(name, "", 0.0, 0.5, dt, (_stands[name]["player"] as AudioStreamPlayer3D).global_position)


func _menu(delta: float, duck_k: float) -> void:
	for name: String in _beds:
		if name != "pad_menu":
			_bed(name, 0.0, 0.8, delta)
	_leave_stands(delta)
	_bed("pad_menu", loud(-28.0) * duck_k if ambience else 0.0, 2.4, delta)
	_set_space("hall")
	if not ambience:
		return
	_next_menu -= delta
	if _next_menu <= 0.0:
		_next_menu = _rng.randf_range(9.0, 18.0)
		_tune(MEL[0], 2 + _rng.randi() % 3, 0.45, 0.9, {})


## A few notes of a music box, somewhere.
func _tune(scale: Array, notes: int, soon: float, late: float, where: Dictionary) -> void:
	for j in notes:
		var f := float(scale[_rng.randi() % scale.size()]) * (2.0 if _rng.randf() < 0.28 else 1.0)
		play("music.box", where.merged({"pitch": f / 440.0, "at": j * _rng.randf_range(soon, late)}))


## Heart and breath (modules/sensory): the heart at the sensory rate, breath when shaken.
func _body(delta: float, ctx: Dictionary) -> void:
	var body := float(ctx.get("body", 0.0))
	var bpm := float(ctx.get("bpm", 0.0))
	var intensity := float(ctx.get("horror_audio", 1.0))
	pulse_t += delta
	inhale_t += delta
	if bpm > 0.0:
		_beat_t -= delta
		if _beat_t <= 0.0:
			_beat_t = 60.0 / bpm
			pulse_t = 0.0
			play("threat.heartPat" if bool(ctx.get("chase", false)) else "threat.heartLow", {"k": (0.35 + body * 0.35) * intensity})
	else:
		_beat_t = 0.0
	_breath_t -= delta
	if body > 0.08 and _breath_t <= 0.0:
		_breath_t = 6.0 - body * 2.0
		inhale_t = 0.0
		play("threat.breath", {"k": (0.25 if bool(ctx.get("threat", false)) else 0.45 + body * 0.25) * intensity})


func _steps(delta: float, ctx: Dictionary) -> void:
	if bool(ctx.get("moving", false)) and bool(ctx.get("running", false)) and not bool(ctx.get("hiding", false)):
		_step_t -= delta
		if _step_t <= 0.0:
			_step_t = 0.33
			var wet := bool(ctx.get("out", false)) and String(ctx.get("anomaly", "")) in ["rain", "raindots"]
			step_on(String(ctx.get("surface", "tile")), 1.35, {"wet": wet})
			# A revisit's echo: the same step again, quiet, behind and late (dread.js DREAD.echo).
			if bool(ctx.get("echo", false)):
				step_on(String(ctx.get("surface", "tile")), 0.32, {"bearing": 2.8, "lp": 0.55, "at": 0.19})
	else:
		_step_t = 0.0


## The patroller's steps in space (patStep): heavier than the player's, louder when it has locked on.
func _patrol(delta: float, ctx: Dictionary) -> void:
	var pp: Variant = ctx.get("patrol_pos")
	if pp is Vector3:
		_patrol_t -= delta
		if _patrol_t <= 0.0:
			var locked := bool(ctx.get("chase", false))
			var ability := String(ctx.get("patrol_ability", ""))
			_patrol_t = (0.4 if locked else 0.62) / (1.25 if ability == "haste" else 1.0)
			step_on(String(ctx.get("surface", "tile")), 2.0 if locked else 1.5, {"pos": pp, "pitch": 0.89, "max_distance": 40.0 if ability == "quiet" else 80.0})
			if ability == "haste":
				play("dread.chair", {"pos": pp, "k": 0.17, "lp": 0.5, "at": 0.12})
	else:
		_patrol_t = 0.0


## A point that stays where it is while the player is in this place, the same on every visit.
func _fixed(name: String, metres: float) -> Dictionary:
	var cam := _ear()
	if cam == null: return {}
	if not _points.has(_scene + name):
		var heading := deg_to_rad(hash(_scene + name) % 360)
		_points[_scene + name] = cam.global_position + Vector3(sin(heading), 0.4, cos(heading)) * metres
	var at: Vector3 = _points[_scene + name]
	if cam.global_position.distance_to(at) > metres * 2.5: _points.erase(_scene + name)
	return {"pos": at, "world_pos": true, "unit": 6.0}


func _ambient(delta: float, ctx: Dictionary, out: bool, night: float, garage: bool, an: String, tension: float, rain_on: bool, cover: bool) -> void:
	var hunted := bool(ctx.get("chase", false)) or bool(ctx.get("threat", false))
	_next_mel -= delta
	if _next_mel <= 0.0:
		_next_mel = _rng.randf_range(45.0, 100.0) * (1.0 - tension * 0.4)
		if not hunted: _tune(MEL[1 if tension > 0.5 else 0], 1 + _rng.randi() % 3, 0.5, 1.1, _fixed("music", 17.0))
	if out and night > 0.6 and not rain_on and not hunted:
		_next_cricket -= delta
		if _next_cricket <= 0.0:
			_next_cricket = _rng.randf_range(1.5, 6.0)
			play("world.cricket", _fixed("cricket%d" % (_rng.randi() % 3), 9.0).merged({"pitch": _rng.randf_range(0.95, 1.05)}))
	if garage or an == "leak":
		_next_drip -= delta
		if _next_drip <= 0.0:
			_next_drip = _rng.randf_range(0.8, 3.0) if garage else _rng.randf_range(0.3, 0.8)
			if play("world.drip", _fixed("drip%d" % (_rng.randi() % 3), 7.0) if garage else {"k": 1.3, "pan": _rng.randf_range(-0.4, 0.4)}):
				ambient_caption.emit("滴水声" if garage else "天花板滴水")
	elif rain_on and not cover and bool(ctx.get("brolly", false)):
		# The canopy itself is a loop; these are the drops that hit right above.
		if _rng.randf() < delta * 3.0:
			play("world.patter", {"pan": _rng.randf_range(-0.6, 0.6)})
	elif rain_on and not cover and bool(ctx.get("shelter", false)):
		_next_drip -= delta
		if _next_drip <= 0.0:
			_next_drip = _rng.randf_range(0.15, 0.6)
			play("world.drip", {"k": 0.7, "pitch": 1.2, "pan": _rng.randf_range(-0.6, 0.6)})
	if an == "chalk" and _rng.randf() < delta * 2.2:
		play("world.chalkScratch", _fixed("board", 6.0))
	if an == "lamps" and _rng.randf() < delta * 1.2:
		var tubes: Array = ctx.get("tubes", [])
		play("world.lampFlicker", {"pan": _rng.randf_range(-0.8, 0.8)} if tubes.is_empty() else {"pos": tubes[_rng.randi() % tubes.size()]["at"], "world_pos": true, "unit": 3.0})
	if an == "rite" and _rng.randf() < delta * 0.4:
		play("world.chant")
	if an == "moth":
		var mk := clampf(float(ctx.get("moth_near", 0.0)), 0.0, 1.0)
		if _rng.randf() < delta * (2.0 + mk * 7.0):
			play("world.moth", {"k": 0.2 + mk, "bearing": _rng.randf_range(-PI, PI), "metres": 2.0})
		if mk > 0.6 and _rng.randf() < delta * 3.0:
			play("world.mothThump", {"k": 0.4 + mk * 0.6})
	# The building settles: something small, far off, every now and then.
	_next_settle -= delta
	if _next_settle <= 0.0:
		_next_settle = _rng.randf_range(9.0, 26.0)
		var small: Array = SETTLING["garage" if garage else ("out" if out else "in")]
		play(small[_rng.randi() % small.size()], {"bearing": _rng.randf_range(-PI, PI), "metres": _rng.randf_range(8.0, 24.0), "k": _rng.randf_range(0.45, 0.9)})
	# False threats: a random kind and side, rare enough to be believed; none while the real one hunts.
	_next_stinger -= delta * (1.0 + tension * 1.5)
	if _next_stinger <= 0.0:
		_next_stinger = _rng.randf_range(26.0, 64.0)
		if not hunted:
			var id: String = STINGERS[_rng.randi() % STINGERS.size()]
			# The patroller's own warning is dread.steps: a chance one stays as faint as a real one that far off.
			play(id, {"bearing": _rng.randf_range(-PI, PI), "metres": _rng.randf_range(8.0, 20.0), "k": _rng.randf_range(0.75, 1.0) * (0.55 if id == "dread.steps" else 1.0), "lp": 0.4 if _rng.randf() < 0.4 else 1.0})
	if not out and not garage and night > 0.5:
		_next_indoor -= delta
		if _next_indoor <= 0.0:
			_next_indoor = _rng.randf_range(3.5, 11.0)
			play("world.drip", _fixed("tap", 14.0).merged({"k": 0.5, "pitch": 1.15}))


## Footing (stepSurface): garage concrete, roof gravel, spiral stairs, tile indoors; outdoors the
## court, the track, grass on fields and gardens, otherwise the road.
static func surface(scene: String, on_spiral: bool, w: Vector2, out_objects: Array, sc: float) -> String:
	if scene != "out":
		if scene == "garage1":
			return "garage"
		if scene == "teach6":
			return "roof"
		return "stair" if on_spiral else "tile"
	var m := w / maxf(sc, 0.0001)
	var hit := "road"
	for o: Dictionary in out_objects:
		if not (m.x > float(o["x"]) and m.x < float(o["x"]) + float(o["w"]) and m.y > float(o["y"]) and m.y < float(o["y"]) + float(o["h"])):
			continue
		if o["k"] == "court":
			return "court"
		if o["k"] == "track":
			hit = "track"
		elif o["k"] == "field" and o.get("id") == "field":
			# The exported athletics field has four running lanes around rounded corners.
			var half := Vector2(o["w"], o["h"]) * 0.5
			var local := ((m - Vector2(o["x"], o["y"]) - half).abs() - half) * (sc * CampusGeometry.U2M)
			var corner := local + Vector2(6.0, 6.0)
			var edge := corner.max(Vector2.ZERO).length() + minf(maxf(corner.x, corner.y), 0.0) - 6.0
			if edge <= 0.0: hit = "track" if edge >= -4.1 else "grass"
		elif o["k"] in ["field", "garden", "lawn"] and hit == "road":
			hit = "grass"
	return hit


# ---- interim: the first stage's cue names, mapped onto the bank until every call site is wired ----

const LEGACY := {"step": "step.tile", "step_heavy": "step.tile", "heart": "threat.heartLow", "thud": "foley.cupHit",
	"bell": "event.bell", "ding": "music.piano", "drip": "world.drip", "creak": "world.creak", "static": "dread.radio",
	"sting": "threat.sting", "scare": "threat.smileJump", "chime": "ui.achieve.epic", "engine": "scene.engine", "dismissal": "event.dismissal"}


func cue(id: String, db: float = 0.0, pitch: float = 1.0) -> void:
	play(String(LEGACY.get(id, id)), {"k": db_to_linear(db) * 3.0, "pitch": pitch})


func cue_at(id: String, pos: Vector3, db: float = 0.0) -> void:
	play(String(LEGACY.get(id, id)), {"pos": pos, "k": db_to_linear(db) * 3.0})


## Separate disposable voices for developer previews; no gameplay RNG or bed interruption.
func preview_play(id: String, opts: Dictionary = {}) -> bool:
	if not has(id) or not is_inside_tree(): return false
	var d: Dictionary=_index.sfx[id]
	var files: Array=d.files
	if files.is_empty(): return false
	var take: Dictionary=files[_audition_rng.randi()%files.size()]
	var vary: Dictionary=d.get("vary",{})
	var voice:=AudioStreamPlayer.new()
	voice.stream=_stream("sfx/"+String(take.file),false)
	voice.bus="Ui" if d.cat=="ui" else "Sfx"
	var gain := float(opts.get("k", 1)) * (1.0 + _audition_rng.randf_range(-1, 1) * float(vary.get("g", 0)))
	voice.volume_db = _voice_db(take, d.cat, maxf(.001, gain))
	voice.pitch_scale=maxf(.05,float(opts.get("pitch",1))*(1+_audition_rng.randf_range(-1,1)*float(vary.get("p",0))))
	voice.process_mode=Node.PROCESS_MODE_ALWAYS
	add_child(voice)
	_preview_voices.append(voice)
	voice.finished.connect(func() -> void:
		_preview_voices.erase(voice)
		voice.queue_free())
	voice.play()
	return true

func stop_preview() -> void:
	for voice in _preview_voices:
		if is_instance_valid(voice):
			voice.stop()
			voice.queue_free()
	_preview_voices.clear()
