extends RefCounted
## The outdoor beds are local to this shot; ArchiveStage intentionally
## keeps ordinary gameplay ambience off. Use its actual ambience option.
const Street := preload("res://game/presentation/cinematics/west_street.gd")
const HUM := preload("res://assets/audio/beds/hum.ogg")
const WIND := preload("res://assets/audio/beds/wind.ogg")
const PASSING := preload("res://assets/audio/sfx/campus.car.0.ogg")
const DISTANT := preload("res://assets/audio/sfx/campus.car.1.ogg")
const CREST := 1.225
const RING := 3.391
const TURN := 4.5
const STILL := 9.5
const RATE := 24000
const GRIP := Street.Cycle.GRIP
var hum: AudioStreamPlayer
var wind: AudioStreamPlayer
var near_car: AudioStreamPlayer3D
var far_car: AudioStreamPlayer3D
var bell: AudioStreamPlayer3D
var _mixer: AudioFx
var _last := -.1


func setup(street: Street, mixer: AudioFx) -> void:
	_mixer = mixer
	hum = _bed(street,HUM)
	hum.pitch_scale = .842
	wind = _bed(street,WIND)
	near_car = _source(street.near_car(),PASSING,Vector3(0,.386,0),5.49)
	far_car = _source(street.far_car(),DISTANT,Vector3(0,.386,0),8.06)
	bell = _source(street.bike,_ring(),GRIP+Vector3(.142,.037,0),12.65)


func _bed(host: Node3D, stream: AudioStream) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.process_mode = Node.PROCESS_MODE_ALWAYS
	player.bus = "Beds"
	player.stream = stream
	host.add_child(player)
	return player


func _source(host: Node3D, stream: AudioStream, point: Vector3, reference: float) -> AudioStreamPlayer3D:
	var player := AudioStreamPlayer3D.new()
	player.process_mode = Node.PROCESS_MODE_ALWAYS
	player.bus = "Sfx"
	player.stream = stream
	player.unit_size = reference
	player.position = point
	player.max_distance = 62.
	host.add_child(player)
	return player


## Two strikes on a sprung bell. The two close modes beat against
## one another after the hammer and the higher rim partial have died away.
static func _ring() -> AudioStreamWAV:
	var samples := PackedByteArray()
	samples.resize(RATE*2)
	for i in RATE:
		var value := .0
		for tap in 2:
			var t := float(i)/RATE-tap*.166
			if t<0.: continue
			var phase := TAU*t
			var decay := exp(-5.83*t)
			var tone := (.378*sin(1324.*phase)+.182*sin(1331.3*phase))*decay
			tone += .172*sin(2763.6*phase)*exp(-10.32*t)+.098*sin(3861.5*phase)*exp(-14.28*t)
			tone += .078*sin(539.2*phase)*exp(-117.*t)
			value += tone*smoothstep(.0,.00172,t)*(.847 if tap==1 else 1.)
		value *= 1.-smoothstep(.87,1.,float(i)/RATE)
		samples.encode_s16(i*2,roundi(clampf(value,-1.,1.)*32767.))
	var strike := AudioStreamWAV.new()
	strike.format = AudioStreamWAV.FORMAT_16_BITS
	strike.mix_rate = RATE
	strike.data = samples
	return strike


func sample(t: float) -> void:
	if is_instance_valid(_mixer) and _mixer.holding_cues:
		_mixer.hold_cue(sample.bind(t))
		return
	if _last>=STILL: return
	if not is_instance_valid(_mixer) or not _mixer.enabled or _mixer.muted or t<_last or t>=STILL:
		stop()
		_last = maxf(_last,t)
		return
	if t==_last: return
	var city := smoothstep(2.091,2.523,t)*(1.-smoothstep(4.085,TURN,t))
	var campus := smoothstep(.0,.094,t)*(1.-smoothstep(2.103,2.203,t))
	var air := smoothstep(4.227,4.783,t)*(1.-smoothstep(9.286,STILL,t))
	_take(hum,t,.0,2.203,-37.1,campus)
	_take(far_car,t,Street.FAR_AT-CREST,TURN,-37.8,city)
	_take(near_car,t,Street.NEAR_AT-CREST,TURN,-36.1,city)
	_take(bell,t,RING,RING+1.,-30.4,city)
	_take(wind,t,4.227,STILL,-29.3,air)
	_last = t


func _take(voice: Node, t: float, start: float, end: float, level: float, gain: float) -> void:
	if t>=end:
		if voice.playing: voice.stop()
		return
	if t<start: return
	voice.volume_db = level+linear_to_db(maxf(.00001,gain))
	if _last<start:
		voice.play((t-start)*voice.pitch_scale)


func stop() -> void:
	for voice: Node in [hum,near_car,far_car,bell,wind]:
		if is_instance_valid(voice): voice.stop()
