extends RefCounted
## Individual puffs leave the mouth, curl between the hands and rise
## on the cold air. The final puff outlasts the gesture that made it.
const VAPOUR := preload("res://game/presentation/cinematics/breath_cloud.gdshader")
const Hand := preload("res://game/presentation/actors/articulated_hand.gd")
const Flurry := preload("res://game/presentation/cinematics/cut_flurry.gd")
const EXHALE := DeathCueSheet.BREATHS
var hands: Array[Hand] = []
var frost: Flurry
var cloud := MultiMeshInstance3D.new()
var focus := Node3D.new()
var pitch := 0.
var force := 0.
var still := 0.
var _count := 0
var _size := 1.
var _shake := 1.


func _init(parent: Node3D, stage: DeathStage) -> void:
	_count = 5 if stage.low_detail else 9
	_size = HandsView.SIZE[stage.character]
	_shake = stage.shk
	for side in ["R","L"]:
		var hand := HandsView.make_world_hand(stage.character,side) as Hand
		parent.add_child(hand)
		hands.append(hand)
	parent.add_child(focus)
	frost = Flurry.new(parent,stage,false)
	var volume := SphereMesh.new()
	volume.radius = 1.
	volume.height = 2.
	volume.radial_segments = 16 if stage.low_detail else 24
	volume.rings = volume.radial_segments/2
	var cells := MultiMesh.new()
	cells.transform_format = MultiMesh.TRANSFORM_3D
	cells.mesh = volume
	cells.use_custom_data = true
	cells.instance_count = _count*EXHALE.size()
	var mist := ShaderMaterial.new()
	mist.shader = VAPOUR
	mist.set_shader_parameter("simple",stage.low_detail)
	mist.render_priority = 11
	cloud.name = "ColdBreath"
	cloud.multimesh = cells
	cloud.material_override = mist
	cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cloud.custom_aabb = AABB(Vector3(-1,-.61,0),Vector3(2,1.6,1.8))
	parent.add_child(cloud)
	sample(0.)


func sample(s: float) -> void:
	force = 0.
	for interval: Vector2 in EXHALE:
		var phase := clampf((s-interval.x-DeathCueSheet.BREATH_PEAK)/interval.y+.5,0.,1.)
		force += sin(phase*PI)
	still = smoothstep(2.67,3.54,s)
	pitch = -.121*smoothstep(2.685,4.21,s)-.022*force
	_hand(0,s)
	_hand(1,s-.083)
	_vapour(s)
	focus.position = Vector3(0.,-.097+.192*still,.261+.22*still)
	frost.sample(s,0.,0.,.103+.883*smoothstep(.679,4.261,s),.14*force+.205*still)


func _hand(i: int, seconds: float) -> void:
	var hand := hands[i]
	var side := -1. if i==0 else 1.
	# One palm catches the breath first. The other slips underneath,
	# leaving the warm air a path between the two curled little fingers.
	var up := smoothstep(.07,1.046,seconds)
	var sink := smoothstep(2.473,3.962,seconds)
	var close := smoothstep(.21,1.139,seconds)-smoothstep(2.626,3.543,seconds)
	var shift := -side*close
	var tremor := .0024*_shake*sin(36.*seconds)*(up-sink)
	var slip := smoothstep(1.483,1.953,seconds)-smoothstep(2.09,2.53,seconds)
	var wrist := Vector3(side*(.151-.099*close+.049*sink+.012*slip)*_size-.007*close,
		-.31+.178*up-.22*sink+.011*shift-.002*force-.014*slip+tremor,
		.288-.106*up+.147*sink+.017*shift+.009*slip)
	var aim := Vector3(-side*(.182-.209*close+.047*slip),
		.55+.092*close+.055*shift,1.-.235*close+.115*shift).normalized()
	var back := Vector3(side,-.486-.578*close,.517-.116*close).slide(aim).normalized()
	var axes := Basis(aim.cross(back),aim,back)
	hand.transform = Transform3D(axes,wrist)
	hand.fingers("open","cylinder",.057+.19*close+.081*force-.022*shift-.073*slip)
	var shoulder := Vector3(side*.182,-.224,-.073)
	var elbow := Vector3(side*.223,-.512,.151)
	hand.bend_arm(axes.inverse()*(shoulder-wrist),axes.inverse()*(elbow-wrist))


func _vapour(s: float) -> void:
	var batch := cloud.multimesh
	var active := 0
	for breath in EXHALE.size():
		var timing: Vector2 = EXHALE[breath]
		var last := breath==2
		for j in _count:
			var r := float(j)/(_count-1)
			var wave := sin(PI*r)
			var age := s-timing.x-DeathCueSheet.BREATH_PEAK-(r-.5)*timing.y
			var until := 2.615 if last else 1.578-.145*breath
			# A cue time stored in a Vector2 can differ from the playhead
			# by a fraction of a microsecond. Cull both transparent ends.
			if age<.00001 or age>until-.00001: continue
			var seed := j*2.4+breath*5.113
			var travel := 1.-exp(-age*(1.566 if last else 2.432))
			var spread := (.022+.129*travel+.022*age)*(.733+.283*wave)
			var z := .103+(.736-.138*r-.078*breath)*travel
			var rise := .168*age-.016*age*age
			var y := -.113+.533*rise+.068*travel+.031*sin(4.03*age+seed)*travel
			var x := (.063*sin(seed+age*1.837)+.029*cos(4.6*age))*travel
			x += .068*age+sin(breath*2.731+.175)*.046*age
			var axes := Basis.from_euler(Vector3(age*.337+seed,age*.418,.563*cos(seed+age)))
			axes *= Basis.from_scale(Vector3(1.283,.711+.369*r,1.137)*spread)
			var fade := smoothstep(0.,.164,age)*(1.-smoothstep(until*(.577 if last else .233),until,age))
			var density := (.32 if last else .296)*(.524+.71*wave)*fade*9./_count
			batch.set_instance_transform(active,Transform3D(axes,Vector3(x,y,z)))
			batch.set_instance_custom_data(active,Color(age,density,seed,.11+seed*1.17))
			active += 1
	batch.visible_instance_count = active
