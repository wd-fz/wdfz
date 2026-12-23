extends RefCounted
## The engine sample is the starter catching. The same car running is a loop,
## carried through the cut on a separate local voice. Neither the loop nor
## the footfalls own the player's live chase sound.
const Driver := preload("res://game/presentation/cinematics/north_driver.gd")
const RUN := preload("res://assets/audio/sfx/dread.run.0.ogg")
const WIND := preload("res://assets/audio/beds/wind.ogg")
const ENGINE := preload("res://assets/audio/beds/engine.ogg")
const BIRD := 2.922
const RETURN := (Driver.WASH_START+Driver.WASH_END)*.5
const SILENCE := 5.702
## The loop idles at pitch 1; the cut counts in turns of the old one.
const REVS := 1.9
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
	var running := ENGINE.duplicate() as AudioStreamOggVorbis
	running.loop = true
	motor = _voice(host,running,"Sfx")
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
	_take(motor,t,1.334,9.895,_mixer.bed_level("engine",-25.0,false),idle+.437*change,pitch*REVS)
	_one(t,.552,"scene.relay",.946,1.043)
	_one(t,1.033,"scene.relay",.715,.927)


func _tail(t: float) -> void:
	var running := 1.-smoothstep(4.121,SILENCE,t)
	var distant := 1.-smoothstep(.051,1.768,t)
	var pitch := 1.042-.26*smoothstep(2.644,SILENCE,t)
	_take(motor,t,.0,SILENCE,_mixer.bed_level("engine",-24.5,false),running,pitch*REVS)
	_take(footsteps,t,.0,1.768,-29.9,distant,.983)
	_one(t,Driver.WASH_START,"scene.wiper",.632,1.)
	_one(t,RETURN,"scene.wiper",.523,.948)
	if windows==null: return
	var gust := smoothstep(.001,.482,t)*(1.-smoothstep(3.434,5.246,t))
	_take(windows,t,.0,5.246,_mixer.bed_level("wind",-34.0),gust,1.043)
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
