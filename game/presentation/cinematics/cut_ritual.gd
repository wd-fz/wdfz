extends RefCounted
## One mark used for the drawing, the surrounding students, and the final
## overhead view. The outline is fitted to the costume worn in this run.
const Drill := preload("res://game/presentation/cinematics/cut_drill.gd")
const Wick := preload("res://game/presentation/cinematics/cut_wick.gd")
const MARK := preload("res://game/presentation/cinematics/ritual_chalk.gdshader")
const FIRST := 2.086
const LAST := 1.174
# The middle student steps to one side, leaving the chalk face clear.
const SIDES := [-2.435,-1.158,.402,1.415,2.29]
const EYE := 2.057
const FEET := -.391
const LAYER := CampusLighting.CUT_LAYER
var field := Node3D.new()
var focus := Node3D.new()
var mark := ShaderMaterial.new()
var pin := Node3D.new()
var pupils: Array[Drill.Pupil] = []
var sixth: Drill.Pupil
var candles: Array[Wick] = []
var chalk := Node3D.new()
var end: MeshInstance3D
var crumbs: MultiMesh
var placement := {}
var push := Vector3.ZERO
var stroke := 0.
var glow := 0.
var duration := 6.
var contact := 1.55
var rubbing := 2.32
var accent := 3.416
var snap := 5.4
var physical := false
var _azimuth := 0.
var _routes: Array[Vector2] = []
var _quiet := false
var _heading := 0.
var _pitch := 0.
var _opening := -1.369
var turn := 0.
var _eye := Vector3.ZERO
var _advance := Vector3.ZERO
var _outside := false
var _show_feet := false
var _meshes: Array[GeometryInstance3D] = []


func build(parent: Node3D, stage: DeathStage, original: AnomalyProps = null, standalone := false) -> void:
	duration = float(DeathSceneCatalog.SCENES.ring[2])
	for event: Array in DeathCueSheet.script_for("ring"):
		var age := float(event[0])*duration
		match event[1]:
			"step.tile": contact = age
			"foley.chalk":
				if age<3.: rubbing = age
			"death.ring": accent = age+.403
			"world.chalkScratch":
				if age>4.: snap = age
	_heading = stage.cam.global_rotation.y
	_pitch = stage.cam.global_rotation.x
	_eye = stage.cam.global_position
	_quiet = stage.reduced_flash
	field.name = "ChalkCircle"
	(parent if standalone else stage.F).add_child(field)
	parent.add_child(pin)
	field.add_child(focus)
	focus.position = Vector3(0,1.22,1.11)
	mark.shader = MARK
	var floor_ink := Drill._plane(field,Vector2.ONE*4.68,.012)
	floor_ink.material_override = mark
	floor_ink.name = "NewChalk"
	var kit := Wick.models()
	for i in 4:
		candles.append(Wick.new(field,Vector3.ZERO,i,kit))
	_make_chalk(stage.low_detail)
	for i in 5:
		var pupil := OtherworldFigure.make("person",null,i)
		pupil.name = "Reader%d"%(i+1)
		field.add_child(pupil)
		pupil.scale = Vector3.ONE*(.951+.017*((i*3)%6))
		var actor := Drill.Pupil.new(pupil,pupil.animation)
		actor.shade = Drill.contact(pupil)
		pupils.append(actor)
	var body := DeathDouble.make(stage.character)
	field.add_child(body)
	body.rotation.y = PI
	body.position.z = FEET
	sixth = Drill.Pupil.new(body,body.animation)
	sixth.shade = Drill.contact(body)
	body.hide()
	if sixth.rig!=null:
		var head := sixth.rig.get_bone_global_rest(sixth.rig.find_bone("Head")).origin
		var ankle := sixth.rig.get_bone_global_rest(sixth.left[2]).origin
		var scale := sixth.rig.global_basis.y.length()/field.global_basis.y.length()
		var size := scale*head.y/1.505
		mark.set_shader_parameter("stature",size)
		mark.set_shader_parameter("toe",Vector2(absf(ankle.x)*scale/size,FEET))
	for part: GeometryInstance3D in field.find_children("*","GeometryInstance3D",true,false):
		if not standalone: part.layers = LAYER
		_meshes.append(part)
	if standalone:
		pin.position = Vector3(0,-1.559,2.628)
		_set_marks(0.)
		_advance = parent.global_basis.z*pin.position.z*stage.shk
		_azimuth = PI if stage.shk<.64 else 0.
		_pitch = 0.
		physical = true
	else: measure(stage,original,true)
	mark.set_shader_parameter("azimuth",_azimuth)
	sample(0.,stage)


func measure(stage: DeathStage, original: AnomalyProps, opening := false) -> void:
	placement = {}
	physical = false
	turn = 0.
	_opening = -1.369
	_advance = Vector3.ZERO
	_azimuth = PI if stage.shk<.64 else 0.
	mark.set_shader_parameter("azimuth",_azimuth)
	_set_marks(0.)
	# Tight or seated views use the bounded cone of the original shot.
	pin.transform = Transform3D(Basis.from_scale(Vector3.ONE*.464),Vector3(0,-.75,1.116))
	if not stage._world is CampusWorld: return
	var world := stage._world as CampusWorld
	var space := stage._player.get_world_3d().direct_space_state
	var exclude: Array[RID] = [stage._player.get_rid()]
	var basis := Basis(Vector3.UP,_heading+PI)
	var location := _eye+basis.z*EYE
	var bearing := 0.
	if is_instance_valid(original) and not original.items.is_empty():
		# Mark zero is on the east side of the warning's 2.1 m circle.
		var centre := original.items[0].global_position-original.global_basis.x*2.1
		var toward := (centre-_eye).slide(Vector3.UP)
		# The viewer can walk, turn, or stop inside the warning.
		# Change the opening view only as much as the motion setting
		# permits, without creating a second circle in another aisle.
		if toward.length()>.3:
			var angle := basis.z.signed_angle_to(toward.normalized(),Vector3.UP)
			basis = Basis(Vector3.UP,angle*stage.shk)*basis
			if toward.normalized().dot(basis.z)<.65: return
		location = _eye+toward
		var north := basis.inverse()*-original.global_basis.z
		bearing = atan2(north.x,north.z)
	var ray := PhysicsRayQueryParameters3D.create(location,location+Vector3.DOWN*3.3,1,exclude)
	var hit := space.intersect_ray(ray)
	if hit.is_empty() and opening and world.archive_view==CampusWorld.ArchiveView.SITE:
		# The lab mesh is visible a tick before it joins the physics
		# space. Keep the opening still at its real size. Only a later
		# successful measurement can allow a push or overhead cut.
		var floor_point := world.to_local(location)
		floor_point.y = world.visual_ground.height(floor_point.x,floor_point.z)
		pin.global_transform = Transform3D(basis,world.to_global(floor_point)+Vector3.UP*.004)
		return
	if hit.is_empty() or Vector3(hit.normal).y<.965: return
	location.y = float(hit.position.y)
	if absf(location.y-stage._player.global_position.y)>.155: return
	var local := world.to_local(location)
	local.y = maxf(local.y,world.visual_ground.height(local.x,local.z))
	if absf(world.to_global(local).y-location.y)>.124: return
	location = world.to_global(local)+Vector3.UP*.004
	var clearing := CylinderShape3D.new()
	clearing.radius = 2.29
	clearing.height = 1.882
	var probe := PhysicsShapeQueryParameters3D.new()
	probe.shape = clearing
	probe.collision_mask = 1
	probe.exclude = exclude
	probe.transform = Transform3D(basis,location+Vector3.UP*.997)
	if not space.intersect_shape(probe,1).is_empty(): return
	if absf(_pitch)>.536 and stage.shk<.75: return
	pin.global_transform = Transform3D(basis,location)
	turn = Basis(Vector3.UP,_heading+PI).z.signed_angle_to(basis.z,Vector3.UP)
	var depth := (location-_eye).dot(basis.z)
	if depth<1.742 or stage.shk<.64:
		# With the near seam behind the eye, follow the far arc instead.
		_azimuth = PI
		_opening = -atan2(_eye.y-location.y,depth+2.1)
		mark.set_shader_parameter("azimuth",_azimuth)
	if not is_zero_approx(bearing): _set_marks(bearing)
	physical = true
	var eye_volume := SphereShape3D.new()
	eye_volume.radius = .158
	probe.shape = eye_volume
	probe.transform = Transform3D(Basis(),_eye)
	probe.motion = (location-_eye).slide(Vector3.UP)*stage.shk
	if space.intersect_shape(probe,1).is_empty():
		var sweep := space.cast_motion(probe)
		if not sweep.is_empty(): _advance = probe.motion*sweep[0]
	var angles: Array[Vector3] = []
	# Stay on the near side of the vertical. Looking past that point
	# gives the fixed lens an unintended half turn when roll is disabled.
	for y: float in [2.796,2.695,2.591,2.333,2.06]:
		for offset: Vector2 in [Vector2(0.,-.013),Vector2(-.033,-.174),Vector2(.042,-.193)]:
			angles.append(basis*Vector3(offset.x,y,offset.y))
	placement = DeathAftermath.choose(_eye,location+Vector3.UP*.142,angles,space,exclude)


func _set_marks(bearing: float) -> void:
	# The warning already put four candles down at the quarter turns.
	# Preserve their compass direction when turning to look at the circle.
	var lamps := PackedVector2Array()
	for i in candles.size():
		var a := i*6.283/4.+.6-bearing
		var point := -Vector3(cos(a),0.,sin(a))*1.6
		candles[i].holder.position = point
		lamps.append(Vector2(point.x,point.z))
	mark.set_shader_parameter("lamps",lamps)
	mark.set_shader_parameter("bearing",bearing)
	_routes.clear()
	for i in pupils.size(): _routes.append(_route(i,lamps))


func _route(i: int, lamps: PackedVector2Array) -> Vector2:
	var pose := Vector2((i-2)*.708,SIDES[i])
	var result := pose
	var best := -INF
	for shift: float in [0.,-.111,.111,-.223,.223,-.31,.31]:
		var a := pose.x+shift
		var first := Vector2(sin(a),cos(a))*1.728
		for spread: float in [0.,-.141,.141,-.247,.247]:
			var b := pose.y+spread
			if i==2 and b<.35: continue
			var last := Vector2(sin(b),cos(b))*LAST
			var clearance := .316
			var sight := .367
			for point in lamps:
				var foot := Geometry2D.get_closest_point_to_segment(point,first,last)
				clearance = minf(clearance,foot.distance_to(point))
				# Avoid hiding the flame below a shoulder in the top view.
				sight = minf(sight,(last*(1.6/LAST)).distance_to(point))
			var score := clearance+.4*sight-.41*absf(shift)-.35*absf(spread)
			if score>best:
				best = score
				result = Vector2(a,b)
	return result


func _make_chalk(low: bool) -> void:
	field.add_child(chalk)
	chalk.name = "ChalkTip"
	var stick := CylinderMesh.new()
	stick.radial_segments = 11
	stick.height = .071
	stick.top_radius = .015
	stick.bottom_radius = .014
	var mat := StandardMaterial3D.new()
	mat.roughness = 1.
	mat.albedo_color = Color("efe5cd")
	mat.emission_enabled = true
	mat.emission = Color("cebca4")
	mat.emission_energy_multiplier = .544
	for i in 2:
		var stub := MeshInstance3D.new()
		stub.mesh = stick
		stub.material_override = mat
		stub.rotation.x = PI*.5
		stub.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		chalk.add_child(stub)
		stub.position.z = .0355
		if i==1:
			end = stub
			# The paper band makes the moving tip readable against the
			# new stroke. It stays on the rear half when the stick snaps.
			var wrap := MeshInstance3D.new()
			var paper := CylinderMesh.new()
			paper.height = .03
			paper.top_radius = .0155
			paper.bottom_radius = .0155
			paper.radial_segments = 11
			wrap.mesh = paper
			var dye := mat.duplicate() as StandardMaterial3D
			dye.albedo_color = Color("617f77")
			dye.emission = Color("56786e")
			wrap.material_override = dye
			wrap.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			stub.add_child(wrap)
	var chips := MultiMeshInstance3D.new()
	chips.name = "ChalkDust"
	chips.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	crumbs = MultiMesh.new()
	crumbs.transform_format = MultiMesh.TRANSFORM_3D
	crumbs.instance_count = 18 if low else 56
	crumbs.mesh = BoxMesh.new()
	chips.multimesh = crumbs
	chips.material_override = mat
	field.add_child(chips)


func _scratch(seconds: float) -> void:
	# The first take of the scratch is just under half a second long.
	# The tip stops briefly, then reaches the seam at the single step.
	stroke = .69*smoothstep(.011,.493,seconds)+.31*smoothstep(contact-.421,contact,seconds)
	var angle := _azimuth+lerpf(-.489,.489,stroke)
	var slope := .812*(1.-smoothstep(contact,contact+.38,seconds))
	var radius := 2.1+.006*sin(angle*13.)+.004*sin(angle*29.+1.66)+.002*sin(angle*46.)
	var at := Vector3(sin(angle),0.,-cos(angle))*radius
	chalk.position = at+Vector3.UP*.023
	chalk.basis = Basis(Vector3.UP,-angle-PI*.5)*Basis(Vector3.RIGHT,-slope)
	var age := maxf(0.,seconds-snap)
	var split := smoothstep(0.,.208,age)
	var arc := maxf(0.,1.12*age-4.905*age*age)
	end.position = Vector3(.094*split,arc,.106+.043*split)
	end.rotation = Vector3(PI*.5+.373*arc,1.735*split,0.)
	var count := 0
	for i in crumbs.instance_count:
		var u := (i+.5)/crumbs.instance_count
		if u>stroke: break
		var a := _azimuth+lerpf(-.489,.489,u)
		var r := 2.1+sin(i*7.36)*.056+sin(i*23.676)*.035
		var p := Vector3(sin(a)*r,.021, -cos(a)*r)
		var size := .004+.009*absf(sin(i*15.66))
		var shape := Basis.from_euler(Vector3(.23,i*1.146,.28))
		var drift := clampf((stroke-u)*16.,0.,1.)
		p.y += sin(drift*PI)*.037
		if i%3==0 and age>0.:
			p = at+Vector3(.124*sin(i*13.48)*split,.022+arc*(.4+u),cos(i*18.76)*.156*split)
		crumbs.set_instance_transform(i,Transform3D(shape.scaled(Vector3(size,size*.43,size*1.42)),p))
		count += 1
	crumbs.visible_instance_count = count


func _student(i: int, seconds: float) -> void:
	var reader := pupils[i]
	var az := _routes[i].x
	var finish := _routes[i].y
	var radius := Vector3(sin(az),0.,cos(az))
	var start := radius*FIRST
	var first := radius*1.728
	var last := Vector3(sin(finish),0.,cos(finish))*LAST
	var path := last-first
	var bearing := atan2(-path.x,-path.z)
	var walk := clampf((seconds-2.572)/1.592,0.,1.)
	var step := clampf((seconds-contact+.337)/.674,0.,1.)
	var swivel := smoothstep(1.986,2.536,seconds)
	var settle := smoothstep(4.17,4.728,seconds)
	var gaze := smoothstep(1.43+.044*i,2.008+.044*i,seconds)*(1.-smoothstep(4.24,4.991,seconds))
	var yaw := lerp_angle(az,bearing,swivel)
	yaw = lerp_angle(yaw,finish,settle)
	reader.body.rotation.y = yaw
	reader.drill(0.,Vector2.ZERO,0.,.12*gaze)
	if seconds<2.572:
		reader.body.position = start-radius*reader.approach(step,FIRST-1.728,2)
	else:
		reader.body.position = first+path.normalized()*reader.approach(walk,path.length(),4)
	reader.bow((.756+.272*settle)*(1.-gaze))
	var look := field.to_local(_eye+push)-reader.body.position
	var head := wrapf(atan2(-look.x,-look.z)-yaw,-PI,PI)
	reader.twist("Neck",Vector3(0.,clampf(head,-.92,.92)*gaze*.36,0.))
	reader.twist("Head",Vector3(.023*gaze,clampf(head,-1.12,1.12)*gaze*.64,.047*gaze*sin(i*2.13)))
	reader.drape()


func sample(t: float, stage: DeathStage) -> void:
	var seconds := t*duration
	field.global_transform = pin.global_transform
	push = _advance*smoothstep(2.576,4.176,seconds)
	_scratch(seconds)
	glow = smoothstep(rubbing,accent,seconds)*(1.-.683*smoothstep(4.148,snap,seconds))
	mark.set_shader_parameter("stroke",stroke)
	mark.set_shader_parameter("light",glow)
	mark.set_shader_parameter("outline",smoothstep(rubbing+.027,accent+.047,seconds))
	for i in pupils.size(): _student(i,seconds)
	var chosen := sixth.body as DeathDouble
	chosen.sample("idle",seconds)
	sixth.plant(Vector2.ZERO)
	sixth.bow(.408*smoothstep(4.271,4.853,seconds))
	var pull := smoothstep(.456,contact,seconds)*(1.-smoothstep(4.89,5.534,seconds))
	var view := field.global_basis.orthonormalized().inverse()*stage.cam.global_basis.orthonormalized()
	for candle in candles:
		candle.sample(seconds,field.to_local(_eye+push),pull,_quiet,view)
	var distance := field.to_local(_eye+push).slide(Vector3.UP).length()
	_show_feet = physical and distance<.121 and seconds>4.267 and stage.shk>.846
	sixth.body.visible = _show_feet


func pitch(t: float) -> float:
	var seconds := t*duration
	var look := lerpf(_opening,-.261,DeathStage.pan(seconds,.6,1.545))
	look += .132*smoothstep(1.557,2.296,seconds)
	look -= 1.179*DeathStage.pan(seconds,4.026,5.021)
	return look-_pitch if physical else look


func outside(active: bool, camera: Camera3D) -> void:
	if _outside!=active:
		_outside = active
		for part in _meshes: part.layers = LAYER|1 if active else LAYER
	sixth.body.visible = active or _show_feet
	if active:
		var view := field.global_basis.orthonormalized().inverse()*camera.global_basis.orthonormalized()
		for candle in candles: candle.glow.basis = view
