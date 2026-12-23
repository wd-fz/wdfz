extends RefCounted
## The outdoor beds are local to this shot; ArchiveStage intentionally
## keeps ordinary gameplay ambience off. Use its actual ambience option.
const Street := preload("res://game/presentation/cinematics/west_street.gd")
const PASSING := preload("res://assets/audio/sfx/scene.carPass.0.ogg")
const DISTANT := preload("res://assets/audio/sfx/scene.carPass.1.ogg")
const BELL := preload("res://assets/audio/sfx/scene.bikeBell.0.ogg")
const CREST := 1.225
const RING := 3.391
const TURN := 4.5
const STILL := 9.5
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
	hum = _bed(street,mixer.loop_of("hum"))
	hum.pitch_scale = .842
	wind = _bed(street,mixer.loop_of("wind"))
	near_car = _source(street.near_car(),PASSING,Vector3(0,.386,0),5.49)
	far_car = _source(street.far_car(),DISTANT,Vector3(0,.386,0),8.06)
	bell = _source(street.bike,BELL,GRIP+Vector3(.142,.037,0),12.65)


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
	player.stream = stream
	player.unit_size = reference
	player.position = point
	player.max_distance = 62.
	SoundField.prepare(player)
	SoundField.give_ears(player, &"Sfx")
	host.add_child(player)
	return player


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
	_take(hum,t,.0,2.203,_mixer.bed_level("hum",-40.0),campus)
	_take(far_car,t,Street.FAR_AT-CREST,TURN,_mixer.take_level("scene.carPass",1),city)
	_take(near_car,t,Street.NEAR_AT-CREST,TURN,_mixer.take_level("scene.carPass",0),city)
	_take(bell,t,RING,RING+1.,_mixer.take_level("scene.bikeBell",0),city)
	_take(wind,t,4.227,STILL,_mixer.bed_level("wind",-31.0),air)
	_last = t


func _take(voice: Node, t: float, start: float, end: float, level: float, gain: float) -> void:
	if t>=end:
		if voice.playing: voice.stop()
		return
	if t<start: return
	voice.volume_db = level+linear_to_db(maxf(.00001,gain))
	if voice is AudioStreamPlayer3D: SoundField.point(voice,voice.get_viewport().get_camera_3d().global_transform)
	if _last<start:
		voice.play((t-start)*voice.pitch_scale)


func stop() -> void:
	for voice: Node in [hum,near_car,far_car,bell,wind]:
		if is_instance_valid(voice): voice.stop()
