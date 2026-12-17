extends RefCounted
## The student stops on the viewer's original mark. Move only the
## camera, and only through space measured clear in the live yard.
const FOG := preload("res://game/presentation/cinematics/cold_mist.gdshader")
const GROUND := preload("res://game/presentation/cinematics/mist_steps.gdshader")
const Drill := preload("res://game/presentation/cinematics/cut_drill.gd")
const STEPS := DeathCueSheet.FOG_STEPS
const EYE := CampusGeometry.STANDING_EYE
const TRACK := 1.266
const BACK := 1.274
var field := Node3D.new()
var focus := Node3D.new()
var prints := MeshInstance3D.new()
var student: DeathDouble
var actor: Drill.Pupil
var physical := false
var stopped := false
var seconds := 0.
var retreat := 0.
var stop := 0.
var _stance := 0.
var _mist: Array[MeshInstance3D] = []
var _eye := Transform3D.IDENTITY
var _height := EYE
var _push := 0.
var _pitch := 0.
var _revealed := 0.
var _scale := 1.


func _init(parent: Node3D, stage: DeathStage) -> void:
	_eye = stage.cam.global_transform
	parent.add_child(field)
	field.name = "RememberedSteps"
	field.add_child(focus)
	student = DeathDouble.make(stage.character)
	field.add_child(student)
	student.advance("idle",0.)
	actor = Drill.Pupil.new(student,student.animation)
	if actor.rig!=null:
		_scale = student.to_local(actor.rig.to_global(Vector3.UP)).distance_to(student.to_local(actor.rig.global_position))
	_ground(stage.low_detail)
	for i in (3 if stage.low_detail else 5):
		var sheet := MeshInstance3D.new()
		var bank := QuadMesh.new()
		bank.size = Vector2(17.,9.)
		var fog := ShaderMaterial.new()
		fog.shader = FOG
		fog.set_shader_parameter("low",stage.low_detail)
		fog.set_shader_parameter("seed",6.125+i*9.791)
		fog.render_priority = 5+i
		bank.material = fog
		sheet.mesh = bank
		sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_mist.append(sheet)
		field.add_child(sheet)
	measure(stage)


func _shoe(leg: PackedInt32Array, sign_x: float) -> Vector2:
	if actor.rig==null or leg.has(-1): return Vector2(.096*sign_x,-.085)
	var ankle := actor.rig.get_bone_global_rest(leg[2]).origin
	var toe := actor.rig.get_bone_global_rest(leg[3]).origin
	return Vector2(ankle.x*1.09,lerpf(ankle.z,toe.z,.695))*_scale


func _ground(low: bool) -> void:
	var patch := PlaneMesh.new()
	patch.size = Vector2(.865,TRACK+.98)
	prints.mesh = patch
	prints.name = "WetSoles"
	prints.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	field.add_child(prints)
	actor.shade = ShaderMaterial.new()
	actor.shade.shader = GROUND
	var left := _shoe(actor.left,1.)
	var right := _shoe(actor.right,-1.)
	actor.shade.set_shader_parameter("soles",Vector4(left.x,left.y,right.x,right.y))
	actor.shade.set_shader_parameter("extent",TRACK)
	actor.shade.set_shader_parameter("costume_scale",_scale)
	actor.shade.set_shader_parameter("low",low)
	prints.material_override = actor.shade


func measure(stage: DeathStage) -> void:
	physical = false
	_height = EYE
	_pitch = 0.
	_push = 0.
	stop = BACK
	# At a wall, on a stair or looking steeply down, keep the depth
	# layers and the entire approach inside the measured gaze cone.
	field.transform = Transform3D(Basis.from_scale(Vector3.ONE*.737),Vector3.DOWN*EYE*.737)
	if not stage.live_scene:
		_push = BACK*stage.shk
		stop = BACK-_push
		field.transform = Transform3D(Basis(),Vector3.DOWN*EYE)
		return
	if not stage._world is CampusWorld: return
	var pitch := _eye.basis.get_euler().x
	if absf(pitch)>lerpf(.244,.738,stage.shk): return
	# With a fixed view the walker needs extra room ahead instead
	# of pulling the camera back. Never move the player capsule.
	var back := BACK*stage.shk
	var ahead := TRACK+BACK-back
	var space := stage._player.get_world_3d().direct_space_state
	var exclude: Array[RID] = [stage._player.get_rid()]
	var axis := Basis(Vector3.UP,_eye.basis.get_euler().y+PI)
	var ground := _eye.origin
	for distance: float in [0.,-back*.5,-back,ahead*.25,ahead*.5,ahead*.75,ahead]:
		var top := _eye.origin+axis.z*distance
		var ray := PhysicsRayQueryParameters3D.create(top,top+Vector3.DOWN*2.12,1,exclude)
		var hit := space.intersect_ray(ray)
		if hit.is_empty() or Vector3(hit.normal).y<.976: return
		if distance==0.: ground.y = hit.position.y
		if absf(ground.y-hit.position.y)>.042: return
	var height := _eye.origin.y-ground.y
	if height<1.37 or height>1.89: return
	var shape := CylinderShape3D.new()
	shape.height = 1.854
	shape.radius = .328
	var probe := PhysicsShapeQueryParameters3D.new()
	probe.shape = shape
	probe.collision_mask = 1
	probe.exclude = exclude
	probe.transform = Transform3D(axis,ground+Vector3.UP*1.015)
	if not space.intersect_shape(probe,1).is_empty(): return
	for distance: float in [-back-.041,ahead+.041]:
		probe.motion = axis.z*distance
		var path := space.cast_motion(probe)
		if path.is_empty() or path[0]<.999: return
	physical = true
	ground.y += .003
	field.global_transform = Transform3D(axis,ground)
	_pitch = pitch
	_height = height-.003
	_push = back
	stop = BACK-back


func _progress() -> float:
	for i in range(1,STEPS.size()):
		if seconds>STEPS[i]: continue
		return (i-1.+inverse_lerp(STEPS[i-1],STEPS[i],seconds))/(STEPS.size()-1.)
	return 1.


func sample(s: float, stage: DeathStage) -> void:
	seconds = s
	var stride := _progress()
	stopped = stride>=1.
	var move := smoothstep(.0,.124,stride)-smoothstep(.846,1.,stride)
	var rise := smoothstep(2.293,3.077,s)
	var fade := smoothstep(3.481,4.886,s)
	_revealed = smoothstep(.154,1.795,s)-fade
	var glance := .216*(1.-rise)-.063*fade
	var bow := -.198+.265*rise-.107*fade
	if actor.rig!=null: actor.rig.reset_bone_poses()
	student.step(1.012+minf(s,3.76),stride*2.5,.361*move,Vector3(bow,glance,.061*rise))
	actor.plant(Vector2.ZERO)
	var walked := actor.approach(stride,TRACK/_scale,STEPS.size()-1)*_scale
	student.position = Vector3(0,0,stop+TRACK-walked)
	prints.visible = physical or not stage.live_scene
	prints.position = Vector3(0.,.005,stop+TRACK*.5)
	actor.shade.set_shader_parameter("walked",walked)
	actor.shade.set_shader_parameter("contacts",stride*(STEPS.size()-1))
	actor.twist("Chest",Vector3(-.132*(1.-rise),.077*move,0.))
	focus.position = student.position+Vector3.UP*1.373
	retreat = smoothstep(.154,2.491,s)*_push
	_stance = smoothstep(.0,1.107,s)
	_fog(s,fade)
	_view(s,stage)


func _fog(s: float, fade: float) -> void:
	for i in _mist.size():
		var sheet := _mist[i]
		var material: ShaderMaterial = sheet.mesh.material
		var u := float(i)/(_mist.size()-1)
		sheet.position = Vector3(0.,_height,lerpf(3.126,-retreat+.237,u))
		# Hide a sheet as it intersects the student's face or torso.
		# The bank in the foreground keeps its own depth and timing.
		var thickness := lerpf(.22,.876,1.-_revealed)
		if i==0: thickness = .72
		elif i==_mist.size()-1: thickness = .096+.737*maxf(1.-smoothstep(.17,1.06,s),fade)
		else: thickness *= smoothstep(.176,.49,absf(sheet.position.z-student.position.z))
		material.set_shader_parameter("seconds",s)
		material.set_shader_parameter("eye_height",_height)
		material.set_shader_parameter("density",thickness)


func _view(s: float, stage: DeathStage) -> void:
	if stage.shk==0.: return
	var track := smoothstep(.587,2.26,s)-smoothstep(2.433,3.479,s)
	var pitch := -.159*_stance-.339*track+.051*smoothstep(3.731,4.941,s)
	var eye := Vector3(0.,_height,-retreat)
	var basis := field.global_basis.orthonormalized()*Basis(Vector3.UP,PI)
	basis *= Basis(Vector3.RIGHT,lerpf(_pitch,pitch,_stance*stage.shk))
	stage.cam.global_transform = Transform3D(basis,field.to_global(eye))
	if stage.distortion>=2: stage.cam.fov = stage._camera_fov-6.*smoothstep(2.646,3.769,s)*stage.shk


func light(key: SpotLight3D, edge: OmniLight3D) -> void:
	var scale := field.global_basis.x.length()
	var at := focus.position
	var lamp := at+Vector3(.754,.523,-.861)
	key.global_transform = Transform3D(Basis(),field.to_global(lamp)).looking_at(field.to_global(at),field.global_basis.y)
	key.light_energy = (.185+1.486*_revealed)*pow(scale,key.spot_attenuation)
	key.spot_range = 3.27*scale
	key.light_color = Color("c5d1cf")
	if edge!=null:
		edge.global_position = field.to_global(at+Vector3(-.547,.209,.433))
		edge.light_energy = (.489+.691*_revealed)*pow(scale,edge.omni_attenuation)
		edge.omni_range = 2.47*scale


func sound_position(cue: String) -> Vector3:
	if cue=="step.road": return student.global_position
	return focus.global_position
