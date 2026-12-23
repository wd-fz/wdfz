extends RefCounted
## The original engine sample contains the starter, a pause and a single
## rev. Carry the idle through the cut on a separate local voice. Neither
## the loop nor the footfalls own the player's live chase sound.
const Driver := preload("res://game/presentation/cinematics/north_driver.gd")
const RUN := preload("res://assets/audio/sfx/dread.run.0.ogg")
const WIND := preload("res://assets/audio/beds/wind.ogg")
const RATE := 24000
const BIRD := 2.922
const RETURN := (Driver.WASH_START+Driver.WASH_END)*.5
const SILENCE := 5.702
var motor: AudioStreamPlayer
var footsteps: AudioStreamPlayer
var windows: AudioStreamPlayer
var _mixer: AudioFx
var _last := -.1
var _epilogue := false
var _sound: Callable


func setup(host: Node3D, mixer: AudioFx, ambience: bool, end: bool, sound: Callable) -> void:
	_mixer = mixer
	_epilogue = end
	_sound = sound
	motor = _voice(host,_idle(),"Sfx")
	if end:
		footsteps = _voice(host,RUN,"SfxSoft")
		if ambience: windows = _voice(host,WIND,"Beds")


func _voice(host: Node3D, source: AudioStream, bus: String) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.stream = source
	player.process_mode = Node.PROCESS_MODE_ALWAYS
	player.bus = bus
	host.add_child(player)
	return player


## A four-cylinder four-stroke engine. A whole number of turns per
## second lets the exhaust pulses and the crank return in phase.
static func _idle() -> AudioStreamWAV:
	var pcm := PackedByteArray()
	pcm.resize(RATE*2)
	for i in RATE:
		var s := TAU*float(i)/RATE
		var spin := 32.*s+.118*sin(3.*s)+.067*sin(7.*s)
		var low := .128*sin(spin)+.266*sin(2.*spin+.376)
		var air := .188*sin(4.*spin)+.093*sin(6.*spin+1.485)
		air += .059*sin(9.*spin)+.044*sin(12.*spin+.89)+.033*sin(16.*spin)
		var body := low+air*(.776+.114*sin(s)+.11*cos(spin))
		pcm.encode_s16(i*2,roundi(body*32767.))
	var stream := AudioStreamWAV.new()
	stream.format = AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate = RATE
	stream.data = pcm
	stream.loop_end = RATE
	stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	return stream


func sample(t: float) -> void:
	if is_instance_valid(_mixer) and _mixer.holding_cues:
		_mixer.hold_cue(sample.bind(t))
		return
	if not is_instance_valid(_mixer) or not _mixer.enabled or _mixer.muted or t<_last:
		stop()
		_last = maxf(_last,t)
		return
	if t==_last: return
	if _epilogue: _tail(t)
	else: _ignition(t)
	_last = t


func _ignition(t: float) -> void:
	var idle := smoothstep(1.334,2.257,t)*(1.-smoothstep(2.769,3.515,t))
	var change := smoothstep(3.514,4.33,t)*(1.-smoothstep(7.731,9.895,t))
	var pitch := .55+.181*smoothstep(1.85,3.16,t)+.398*smoothstep(3.737,7.932,t)
	_take(motor,t,1.334,9.895,-31.42,idle+.437*change,pitch)
	_one(t,.552,"scene.relay",.946,1.043)
	_one(t,1.033,"scene.relay",.715,.927)


func _tail(t: float) -> void:
	var running := 1.-smoothstep(4.121,SILENCE,t)
	var distant := 1.-smoothstep(.051,1.768,t)
	var pitch := 1.042-.26*smoothstep(2.644,SILENCE,t)
	_take(motor,t,.0,SILENCE,-30.685,running,pitch)
	_take(footsteps,t,.0,1.768,-22.572,distant,.983)
	_one(t,Driver.WASH_START,"scene.wiper",.632,1.)
	_one(t,RETURN,"scene.wiper",.523,.948)
	if windows==null: return
	var gust := smoothstep(.001,.482,t)*(1.-smoothstep(3.434,5.246,t))
	_take(windows,t,.0,5.246,-35.964,gust,1.043)
	_one(t,BIRD,"campus.bird",1.611,1.01)


func _one(t: float, at: float, id: String, gain: float, pitch: float) -> void:
	if _last<at and t>=at and t-at<.385 and _sound.is_valid():
		_sound.call(id,{"k":gain,"pitch":pitch})


func _take(voice: AudioStreamPlayer, t: float, start: float, end: float, level: float, gain: float, pitch: float) -> void:
	if t>=end:
		if voice.playing: voice.stop()
		return
	if t<start: return
	voice.volume_db = level+linear_to_db(maxf(.00001,gain))
	voice.pitch_scale = pitch
	if _last<start: voice.play((t-start)*pitch)


func stop() -> void:
	for bus: AudioStreamPlayer in [motor,footsteps,windows]:
		if is_instance_valid(bus): bus.stop()
