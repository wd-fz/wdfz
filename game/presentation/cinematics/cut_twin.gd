extends RefCounted
## Both sides of a cut across joined hands share the same floor marks.
## Move only the presentation eye. Reuse one costume on either side.
const Drill := preload("res://game/presentation/cinematics/cut_drill.gd")
const Door := preload("res://game/presentation/cinematics/cut_stair_door.gd")
const Palms := preload("res://game/presentation/cinematics/cut_palms.gd")
const LAYER := CampusLighting.CUT_LAYER
const NEAR := .6
const STRIDE := .343
const OPEN := 3.624
const SWAP := 4.
const LAST := 5.2
const EYE := CampusGeometry.STANDING_EYE
const FOOTFALL := [0.,.42,1.,1.392,1.77,2.164,2.557]

var field := Node3D.new()
var pin := Node3D.new()
var focus := Node3D.new()
var cast: DeathDouble
var actor: Drill.Pupil
var hands: Palms
var door: Door
var glow: OmniLight3D
var key: SpotLight3D
var edge: OmniLight3D
var placement := {}
var length := float(DeathSceneCatalog.SCENES.twin[2])
var pulse := 3.443
var reverse := false
var physical := false
var warmth := 0.
var seconds := 0.
var _eye := Transform3D.IDENTITY
var _standalone := false
var _turn := 0.
var _head := 1.58
var _height := EYE
var _push := STRIDE
var _first := 3.73
var _stop := Vector3.ZERO
var _exit := Vector3(0,0,-1.404)
var _landing: Array[GeometryInstance3D] = []
var _outside := false
var _defer_door := false


func build(parent: Node3D, stage: DeathStage, original: AnomalyProps = null, standalone := false) -> void:
	_standalone = standalone
	_eye = stage.cam.global_transform
	pin.name = "InitialGaze"
	parent.add_child(pin)
	field.name = "SameFootsteps"
	stage.F.add_child(field)
	field.add_child(focus)
	cast = DeathDouble.make(stage.character)
	field.add_child(cast)
	actor = Drill.Pupil.new(cast,cast.animation)
	actor.shade = Drill.contact(cast)
	if actor.rig!=null and actor.joints.has("Head"):
		_head = cast.to_local(actor.rig.to_global(actor.rig.get_bone_global_rest(actor.joints.Head).origin)).y
	hands = Palms.new(field,actor,cast.character)
	for part: GeometryInstance3D in field.find_children("*","GeometryInstance3D",true,false):
		part.layers = LAYER
	glow = stage.motive_light(Vector3.ZERO,Color("fa9459"),0.,.68,field)
	glow.light_cull_mask = LAYER
	glow.light_specular = .065
	door = Door.new(stage.F)
	for part: GeometryInstance3D in door.sill.find_children("*","GeometryInstance3D",true,false):
		part.layers = LAYER
		_landing.append(part)
	for row: Array in DeathCueSheet.script_for("twin"):
		var time := float(row[0])*length
		if row[1]=="death.twin": pulse = time+.595
		if row[1]=="foley.door" and time>=LAST-.01: door.strike = time+.67
	if standalone:
		pin.position.y = -EYE
		_push = STRIDE*stage.shk
		door.sill.global_transform = pin.global_transform*Transform3D(Basis(Vector3.UP,PI),Vector3(Door.LANE,0,-.883))
		key = stage.key_light(Vector3.UP,Vector3.FORWARD,Color.WHITE,1.,5.,65.,stage.F)
		key.light_specular = .14
		edge = stage.motive_light(Vector3.UP,Color.WHITE,1.,3.2,stage.F)
		edge.light_specular = .12
		physical = true
	else:
		measure(stage,original,true)


func measure(stage: DeathStage, original: AnomalyProps, opening := false) -> void:
	placement = {}
	physical = false
	_turn = 0.
	_height = EYE
	_first = 3.73
	_push = STRIDE*stage.shk
	_exit = Vector3(.914,0,.017)
	# A wall or steep, locked sight line leaves only the original
	# effect cone. It contains the actor and both sides of the cut.
	pin.transform = Transform3D(Basis.from_scale(Vector3.ONE*.503),Vector3.DOWN*EYE*.503)
	var station := Door.station(stage._world)
	door.sill.visible = station!=Transform3D.IDENTITY
	if not door.sill.visible: return
	door.sill.global_transform = station
	_defer_door = _crosses_sill()
	var space := stage._player.get_world_3d().direct_space_state
	var exclude: Array[RID] = [stage._player.get_rid()]
	_frame_landing(station,space,exclude,stage.distortion<2)
	var world := stage._world as CampusWorld
	var pitch := _eye.basis.get_euler().x
	if absf(pitch)>.43 and stage.shk<.7: return
	var basis := Basis(Vector3.UP,_eye.basis.get_euler().y+PI)
	var turn := 0.
	if is_instance_valid(original) and not original.items.is_empty():
		var direction := (original.items[0].global_position-_eye.origin).slide(Vector3.UP)
		if direction.length()>.29:
			turn = basis.z.signed_angle_to(direction.normalized(),Vector3.UP)
			turn = clampf(turn,-.316,.316)*stage.shk
			basis = Basis(Vector3.UP,turn)*basis
	var origin := _eye.origin
	var ray := PhysicsRayQueryParameters3D.create(origin,origin+Vector3.DOWN*2.86,1,exclude)
	var hit := space.intersect_ray(ray)
	var pending := hit.is_empty() and opening and world.archive_view==CampusWorld.ArchiveView.SITE
	if not pending:
		if hit.is_empty() or Vector3(hit.normal).y<.96: return
		origin.y = float(hit.position.y)
		if absf(origin.y-stage._player.global_position.y)>.136: return
	var local := world.to_local(origin)
	var roof := world.visual_ground.height(local.x,local.z)
	if not pending and absf(local.y-roof)>.142: return
	local.y = roof if pending else maxf(local.y,roof)
	origin = world.to_global(local)+Vector3.UP*.003
	var height := _eye.origin.y-origin.y
	if height<1.39 or height>1.91: return
	var probe := PhysicsShapeQueryParameters3D.new()
	var body := CylinderShape3D.new()
	body.height = 1.87
	body.radius = .305
	probe.shape = body
	probe.exclude = exclude
	probe.collision_mask = 1
	probe.transform = Transform3D(basis,origin+Vector3.UP*.976)
	if not space.intersect_shape(probe,1).is_empty(): return
	var path := _free(space,probe,basis.z*_first)
	if path<_push+NEAR+.23: return
	var lens := SphereShape3D.new()
	lens.radius = .158
	probe.shape = lens
	probe.transform = Transform3D(Basis(),_eye.origin)
	if not space.intersect_shape(probe,1).is_empty(): return
	if _free(space,probe,basis.z*(_push+NEAR+.16))<_push+NEAR: return
	_first = path
	_turn = turn
	_height = height
	pin.global_transform = Transform3D(basis,origin)
	physical = true
	_defer_door = _crosses_sill()
	# Aim for the clear part of the opening. On a different part
	# of the roof the walk can run out of film before reaching it.
	var start := Vector3(0.,0.,_push)
	var goal := pin.to_local(station*Vector3(Door.LANE,0.,.521))
	var delta := (goal-start).slide(Vector3.UP).limit_length(1.835)
	probe.shape = body
	probe.transform = Transform3D(basis,pin.to_global(start)+Vector3.UP*.976)
	# The player can meet the other student while facing the stairs.
	# In that case it is the new camera that stands in the direct path.
	# Pass beside its shoulder, choosing the other side if it is blocked.
	if delta.z>.37*absf(delta.x):
		var side := 1. if delta.x>=0. else -1.
		delta = Vector3(side,0.,.255).normalized()*clampf(delta.length(),.797,1.534)
		if _free(space,probe,basis*delta)<.71:
			var alternative := Vector3(-delta.x,0.,delta.z)
			if _free(space,probe,basis*alternative)>_free(space,probe,basis*delta): delta = alternative
	_exit = start+delta.normalized()*_free(space,probe,basis*delta)


func _crosses_sill() -> bool:
	# The landing normally stays behind the opening lens. If the camera
	# or the incoming student must pass through it, keep the real portal
	# clear until the camera cuts to the opposite side of the threshold.
	var box := AABB(Vector3(-Door.HALF,-.15,-.053),Vector3(Door.HALF*2.,Door.CLEAR+.35,.118)).grow(.24)
	var from := door.sill.to_local(_eye.origin)
	var to := door.sill.to_local(pin.to_global(Vector3(0.,_height-.126,_first)))
	return box.has_point(from) or box.intersects_segment(from,to)!=null


static func _free(space: PhysicsDirectSpaceState3D, probe: PhysicsShapeQueryParameters3D, motion: Vector3) -> float:
	if motion.length()<.001: return 0.
	probe.motion = motion
	var path := space.cast_motion(probe)
	probe.motion = Vector3.ZERO
	if path.is_empty(): return 0.
	return motion.length()*path[0]


func _frame_landing(station: Transform3D, space: PhysicsDirectSpaceState3D, exclude: Array[RID], fixed: bool) -> void:
	var centre := station*Vector3(.062,1.141,-.098)
	var angles: Array[Vector3] = []
	if fixed:
		for side: float in [-.921,1.26]:
			angles.append(station.basis*Vector3(side,.037,-1.988))
	for back: float in [3.135,2.57,3.72,1.92]:
		for side: float in [-.46,.73]:
			angles.append(station.basis*Vector3(side,.214,-back))
	var toward := (centre-_eye.origin).slide(Vector3.UP).normalized()
	for travel: float in [3.7,2.18]:
		var at := _eye.origin+toward*travel
		if (at-centre).dot(station.basis.z)<-.95: angles.append(at-centre)
	placement = DeathAftermath.choose(_eye.origin,centre,angles,space,exclude)


func _progress() -> float:
	for i in range(1,FOOTFALL.size()):
		if seconds<=FOOTFALL[i]:
			var u := inverse_lerp(FOOTFALL[i-1],FOOTFALL[i],seconds)
			return (i-1.+u)/(FOOTFALL.size()-1.)
	return 1.


func _body() -> void:
	hands.reset()
	# Carry the last step through the cut. The trailing foot has
	# not caught up with the leading foot at the threshold.
	var leave := clampf((seconds-DeathCueSheet.TWIN_DEPART)/(4.*DeathCueSheet.TWIN_STEP),0.,1.)
	var stride := leave if reverse else _progress()
	var move := smoothstep(0.,.061,stride)*(1.-smoothstep(.918,1.,stride))
	var look := smoothstep(2.58,2.927,seconds)-smoothstep(3.217,3.749,seconds)
	var tip := .046*(smoothstep(.346,.859,seconds)-smoothstep(1.262,1.933,seconds))
	var depart := DeathStage.pan(seconds,4.074,4.549)
	var path := _exit-_stop
	var turn := wrapf(atan2(-path.x,-path.z)-PI,-PI,PI)
	var delay := DeathStage.pan(seconds,4.158,4.633)
	var lead := turn*(depart-delay)
	var nod := .049*look
	if actor.rig!=null: actor.rig.reset_bone_poses()
	cast.step(1.25+seconds*.5,stride*(2. if reverse else 3.),move*.23,Vector3(-.193*look,.218*look+.62*lead,nod-.6*tip))
	actor.plant(Vector2.ZERO)
	var scale := 1.
	if actor.rig!=null: scale = cast.to_local(actor.rig.to_global(Vector3.UP)).distance_to(cast.to_local(actor.rig.global_position))
	if not reverse:
		var distance := _first-NEAR-_push
		var covered := actor.approach(stride,distance/scale,FOOTFALL.size()-1)*scale
		cast.position = Vector3(0.,0.,_first-covered)
		cast.rotation.y = 0.
	else:
		# Keep one sole on its turn mark until the new stride begins.
		var pivot := Vector3.ZERO
		var support := actor.left if turn<0. else actor.right
		if actor.rig!=null and not support.has(-1):
			pivot = actor.rig.get_bone_global_rest(support[2]).origin.slide(Vector3.UP)*scale
		var planted := _stop+Basis(Vector3.UP,PI)*pivot
		var towards := planted-_exit
		var final := atan2(towards.x,towards.z)
		var angle := lerp_angle(PI,final,delay)
		var start := planted-Basis(Vector3.UP,angle)*pivot
		var walk := _exit-start
		var covered := actor.approach(stride,walk.length()/scale,4)*scale
		cast.position = start+walk.normalized()*covered
		cast.rotation.y = angle
		actor.twist("Chest",Vector3(-.046*move,lead*.38,0.))
	actor.twist("Chest",Vector3(-.041*look,0,0))
	focus.position = cast.position+Vector3.UP*(_head-.065)


func sample(t: float, stage: DeathStage) -> void:
	field.global_transform = pin.global_transform
	seconds = t*length
	reverse = seconds>=SWAP
	_stop = Vector3(0.,0.,_push)
	_body()
	var wrist := lerpf(1.443,_head-.128,.65)
	# There is no compensating tilt on a locked lens. Shorter
	# students lift their hands a little higher, clear of the caption.
	wrist = lerpf(maxf(wrist,1.482),wrist,stage.shk)
	var point := _stop+Vector3(0.,wrist,NEAR*.5)
	var pressing := smoothstep(3.095,3.397,seconds)-smoothstep(4.045,4.382,seconds)
	var beat := smoothstep(3.461,3.988,seconds)
	hands.sample(seconds,point,reverse,beat)
	if pressing>0.:
		var centre := hands.joining*Vector3(0.,.099,0.)
		focus.position = focus.position.lerp(centre,pressing*.755)
	door.sample(seconds)
	# Warmth comes from the narrow space at the thumbs, not from a
	# full-screen white flash. Only the two hands and uniform receive it.
	var broad := smoothstep(pulse-.484,pulse+.016,seconds)-smoothstep(pulse+.407,pulse+1.045,seconds)
	var first := smoothstep(pulse-.176,pulse,seconds)-smoothstep(pulse+.035,pulse+.385,seconds)
	var second := smoothstep(pulse+.347,pulse+.5,seconds)-smoothstep(pulse+.5,pulse+.953,seconds)
	warmth = .743*broad if stage.reduced_flash else .34*broad+.66*first+.409*second
	var scale := field.global_basis.x.length()
	glow.position = hands.joining*Vector3(.151,.066,.026)
	glow.omni_range = scale*.696
	glow.light_energy = .112*warmth*pow(scale,glow.omni_attenuation)
	_camera(stage)
	if _standalone:
		light(key,edge)
		outside(seconds>=LAST)
		if _outside:
			var at := door.sill.to_global(Vector3(.062,1.141,-.098))
			var eye := door.sill.to_global(Vector3(-.398,1.355,-3.233))
			stage.cam.global_transform = Transform3D(Basis(),eye).looking_at(at,Vector3.UP)
			stage.cam.fov = landing_fov(stage)
			key.global_transform = Transform3D(Basis(),eye+Vector3.UP*.457).looking_at(at,Vector3.UP)
			key.light_energy = 6.12
			edge.light_energy = 0.


func _camera(stage: DeathStage) -> void:
	var cam := stage.cam
	var walk := smoothstep(1.286,1.778,seconds)
	var bow := smoothstep(2.363,3.316,seconds)
	var press := smoothstep(3.448,3.968,seconds)
	var sweep := smoothstep(0.,1.732,seconds)
	var view := Vector3(0.,_height,_push*walk)
	var basis := field.global_basis.orthonormalized()
	var motion := stage.shk
	var look := 0.
	var zoom := 0.
	if not reverse:
		var weight := 1.-sweep
		var match_look := physical or _standalone
		var initial := _eye.basis.get_euler().x if match_look else 0.
		var dip := .015*sin(PI*walk)
		view.y -= motion*(dip+.044*bow+.018*press)
		var lean := -.044*(smoothstep(.062,.612,seconds)-smoothstep(.92,1.377,seconds))
		look = initial*(1.-sweep*motion)+motion*(lean-.134*bow-.084*press)
		basis = Basis(Vector3.UP,-_turn*weight-.116*press*motion)*basis*Basis(Vector3.UP,PI)
		zoom = -motion*(2.96*bow+4.84*press)
	else:
		var away := smoothstep(4.141,5.124,seconds)
		view.z = _push+NEAR
		view.y = _head+.032
		look = -.111-.195*away*motion
		zoom = -motion*(4.656-2.876*away)
	cam.global_transform = Transform3D(basis*Basis(Vector3.RIGHT,look),field.to_global(view))
	cam.fov = stage._camera_fov+(zoom if stage.distortion>=2 else 0.)


func light(main: SpotLight3D, rim: OmniLight3D) -> void:
	var units := field.global_basis.x.length()
	var side := -1. if reverse else 1.
	var at := cast.position+Vector3.UP*(_head-.263)
	var source := at+Vector3(-.823,.751,-.97*side)
	main.global_transform = Transform3D(Basis(),field.to_global(source)).looking_at(field.to_global(at),field.global_basis.y)
	var reveal := smoothstep(.766,1.864,seconds)
	main.light_energy = (.019+2.348*reveal+.359*warmth)*pow(units,main.spot_attenuation)
	main.light_color = Color("ccdae0").lerp(Color("ffc288"),warmth*.642)
	main.spot_range = 4.55*units
	if rim!=null:
		rim.global_position = field.to_global(at+Vector3(.645,.466,.877*side))
		rim.omni_range = 3.386*units
		rim.light_energy = (1.253+.505*reveal+.464*warmth)*pow(units,rim.omni_attenuation)
		rim.light_color = Color("94b9cf").lerp(Color("ffc695"),.46*warmth)


func sound_position(cue: String) -> Vector3:
	if (cue=="foley.door" or (cue.is_empty() and seconds>=OPEN-.01)) and (door.sill.visible or _defer_door):
		return door.latch.global_position
	if cue=="dread.whisper": return field.to_global(cast.position+Vector3.UP*_head)
	if cue=="step.roof" or cue=="dread.steps":
		# Odd impacts plant the left shoe. The first sound at zero
		# belongs to the right shoe that already supports the body.
		var beat := (seconds-DeathCueSheet.TWIN_DEPART)/DeathCueSheet.TWIN_STEP if reverse else _progress()*(FOOTFALL.size()-1)
		var leg := actor.left if roundi(beat)%2 else actor.right
		if actor.rig!=null and not leg.has(-1):
			return actor.rig.to_global(actor.rig.get_bone_global_pose(leg[2]).origin)
		return cast.global_position+Vector3.UP*.049
	return field.to_global(hands.joining.origin) if seconds>2.6 else cast.global_position


func blink() -> float:
	return smoothstep(3.818,3.968,seconds)-smoothstep(4.035,4.185,seconds)


func outside(active: bool) -> void:
	field.visible = not active
	if _defer_door: door.sill.visible = active
	if active==_outside: return
	_outside = active
	for part in _landing: part.layers = (LAYER|1) if active else LAYER


func landing_fov(stage: DeathStage) -> float:
	if stage.distortion<2: return stage._camera_fov
	var distance := stage.cam.global_position.distance_to(door.sill.to_global(Vector3(.062,1.141,-.098)))
	return minf(stage._camera_fov,maxf(27.,rad_to_deg(2.*atan2(1.421,distance))))
