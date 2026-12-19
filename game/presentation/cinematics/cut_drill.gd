extends RefCounted
## Six uniforms and one unoccupied mark. The people, their timing and
## their patches of ground are the same on both sides of the final cut.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Limb := preload("res://game/presentation/cinematics/cut_limb.gd")
const MARK := preload("res://game/presentation/cinematics/drill_mark.gdshader")
const SPACING := 1.588
const NEAR := 1.129
const ROW := 1.062
const STAND := 2.687
const PERIOD := 3.4
const STEP := .5
const BOW_ORDER := [5,3,2,0,4,1]
const PUSH := 1.075
const FRONT := Vector3(.5*SPACING,0.,3.85)
const END := Vector3(.115,0.,2.035)
const DrillHand := preload("res://game/presentation/actors/articulated_hand.gd")
const LAYER := CampusLighting.CUT_LAYER


class Pupil:
	var body: Node3D
	var rig: Skeleton3D
	var clip: AnimationPlayer
	var left: PackedInt32Array
	var right: PackedInt32Array
	var shade: ShaderMaterial
	var joints: Dictionary[String, int] = {}
	var _settled := Basis.IDENTITY


	func _init(node: Node3D, animation: AnimationPlayer) -> void:
		body = node
		clip = animation
		rig = body.find_child("Skeleton3D",true,false) as Skeleton3D
		if body is StudentAvatar: rig = (body as StudentAvatar).skeleton
		if rig==null: return
		left = Limb.leg(rig,"L")
		right = Limb.leg(rig,"R")
		for bone: String in ["Hips","Spine","Chest","Neck","Head","ArmL","ElbowL","HandL",
				"ArmR","ElbowR","HandR","ClavicleL","ClavicleR"]:
			var id := rig.find_bone(bone)
			if id>=0: joints[bone] = id


	func drill(seconds: float, steps: Vector2, turn: float, watch: float) -> void:
		if rig==null: return
		for index: int in joints.values(): rig.reset_bone_pose(index)
		FigureGait.sample_clip(clip,"drill",seconds)
		plant(steps)
		settle()
		# The nearest student first glances over a shoulder. The body
		# follows in stages, so the collar always carries the neck.
		twist("Spine",Vector3(0.,turn*.128,0.))
		twist("Chest",Vector3(.083*watch,turn*.238,.019*turn))
		twist("Neck",Vector3(.057*watch,turn*.183,0.))
		twist("Head",Vector3(-.155*watch,turn*.451,.144*watch))
		drape()


	# The low ponytail hangs from the visage, which follows the Head bone.
	# Record the clip's neck and head before any extra turn, then hand the
	# added turn to the same drape the classroom uses for its face turns.
	func settle() -> void:
		_settled = _neck_head()


	func drape() -> void:
		if rig==null or not body is OtherworldFigure: return
		(body as OtherworldFigure).drape_hair((_settled.inverse()*_neck_head()).get_euler())


	func _neck_head() -> Basis:
		var b := Basis.IDENTITY
		for bone: String in ["Neck","Head"]:
			if joints.has(bone): b = b*Basis(rig.get_bone_pose_rotation(joints[bone]))
		return b


	func bow(amount: float) -> void:
		if amount<.0001: return
		twist("Spine",Vector3(-.428*amount,0,0))
		twist("Chest",Vector3(-.324*amount,0,0))
		twist("Neck",Vector3(-.126*amount,0,0))
		twist("Head",Vector3(-.133*amount,0,0))


	func twist(bone: String, angles: Vector3) -> void:
		if not joints.has(bone): return
		var idx := joints[bone]
		var pose := rig.get_bone_pose_rotation(idx)
		rig.set_bone_pose_rotation(idx,pose*Quaternion.from_euler(angles))


	func match_leader(leader: Pupil, seconds: float, steps: Vector2) -> void:
		if rig==null or leader.rig==null: return
		(body as DeathDouble).sample("idle",seconds)
		for bone: String in joints:
			if not leader.joints.has(bone): continue
			if bone in ["Hips","Neck","Head"]: continue
			var source := leader.joints[bone]
			var turn := leader.rig.get_bone_rest(source).basis.inverse()*leader.rig.get_bone_pose(source).basis
			var basis := rig.get_bone_rest(joints[bone]).basis*turn
			rig.set_bone_pose_rotation(joints[bone],basis.orthonormalized().get_rotation_quaternion())
		plant(steps)


	func plant(steps: Vector2) -> void:
		if joints.has("Hips"): rig.reset_bone_pose(joints.Hips)
		Limb.tread(rig,left,steps.x)
		Limb.tread(rig,right,steps.y)
		if shade!=null: shade.set_shader_parameter("step_height",steps)


	# In the stage version one student walks out. A planted shoe stays
	# still in ground space until its own interval starts. The first
	# and last half-strides bring both feet together at the endpoints.
	func approach(u: float, length: float, contacts := 5) -> float:
		if rig==null or not joints.has("Hips"): return length*u
		var step := u*contacts
		var offsets := Vector2.ZERO
		var raised := Vector2.ZERO
		for i in contacts:
			var progress := clampf(step-i,0.,1.)
			offsets[i%2] += smoothstep(0.,1.,progress)*(.5 if i==0 or i==contacts-1 else 1.)
			raised[i%2] += sin(progress*PI)
		var centre := (offsets.x+offsets.y)/(contacts-1.)
		var travel := (offsets*(2./(contacts-1.))-Vector2.ONE*centre)*length/body.scale.y
		var hip := joints.Hips
		var hips := rig.get_bone_rest(hip).origin
		rig.set_bone_pose_position(hip,hips-Vector3.UP*travel.x*travel.x*.81)
		for i in 2:
			var leg := left if i==0 else right
			if leg.has(-1): continue
			var shoe := rig.get_bone_global_rest(leg[2])
			var target := shoe.origin+Vector3(0.,raised[i]*.098,-travel[i])
			Limb.reach(rig,leg[0],leg[1],leg[2],target,Vector3.FORWARD,shoe.basis)
		var sway := travel.x*1.33
		twist("ArmL",Vector3(-sway,0,0))
		twist("ArmR",Vector3(sway,0,0))
		twist("Chest",Vector3(0,sway*.23,0))
		if shade!=null:
			shade.set_shader_parameter("step_height",raised)
			shade.set_shader_parameter("stride",travel)
		return centre*length


var team: Array[Pupil] = []
var seventh: Pupil
var hands: Array[DrillHand] = []
var field := Node3D.new()
var focus := Node3D.new()
var start: Node3D
var chalk := ShaderMaterial.new()
var bounce: OmniLight3D
var shadow := ShaderMaterial.new()
var wrists: Node3D
var push := Vector3.ZERO
var _advance := Vector3.ZERO
var beats := PackedFloat32Array()
var together := 3.216
var coda := 5.6
var duration := 6.4
var lift := Vector2.ZERO
var _marks := Node3D.new()
var _arm_size := 1.
var _heading := 0.
var _pitch := 0.
var _world_floor := false
var _outside := false
var _meshes: Array[GeometryInstance3D] = []


func _init() -> void:
	duration = float(DeathSceneCatalog.SCENES.follow[2])
	for event: Array in DeathCueSheet.script_for("follow"):
		var age := float(event[0])*duration
		if event[1]=="step.track": beats.append(age)
		if event[1]=="death.follow": together = age
	coda = beats[-1]
	beats.remove_at(beats.size()-1)
	# The two takes of the impact recording both contain a footfall
	# every half second. Its first transient is at the very beginning.
	for i in 5: beats.append(together+STEP*i)
	beats.append(coda)
	beats.append(together+STEP*6.)


func build(parent: Node3D, stage: DeathStage) -> void:
	field.name = "DrillSquad"
	stage.F.add_child(field)
	start = Node3D.new()
	parent.add_child(start)
	parent.add_child(focus)
	focus.position = Vector3(0,-.214,1.63)
	_empty_mark()
	var reaching := _plane(field,Vector2(3.986,3.26),.005)
	reaching.position.z = -.627
	shadow.shader = MARK
	shadow.set_shader_parameter("reaching",true)
	shadow.render_priority = -1
	reaching.material_override = shadow
	_heading = stage.cam.global_rotation.y
	_pitch = stage.cam.global_rotation.x
	var band := _band()
	for i in 6:
		var model := OtherworldFigure.make("person",null,i)
		model.name = "Pupil%d"%(i+1)
		field.add_child(model)
		model.rotation.y = PI
		var scale: float = [.981,1.032,.973,1.013,1.016,.991][i]
		model.scale = Vector3.ONE*scale
		model.position = Vector3((i-1.5)*SPACING,0.,ROW) if i<4 else Vector3((i*2-9)*NEAR,0.,0.)
		var actor := Pupil.new(model,model.animation)
		tag(actor,band)
		actor.shade = contact(model)
		team.append(actor)
	var player := DeathDouble.make(stage.character)
	field.add_child(player)
	player.rotation.y = PI
	seventh = Pupil.new(player,player.animation)
	seventh.shade = contact(player)
	player.hide()
	for part: GeometryInstance3D in field.find_children("*","GeometryInstance3D",true,false):
		part.layers = LAYER
		_meshes.append(part)
	wrists = Node3D.new()
	wrists.name = "CountingArms"
	wrists.rotation.y = PI
	parent.add_child(wrists)
	for side in ["L","R"]:
		var hand := HandsView.make_world_hand(stage.character,side) as DrillHand
		wrists.add_child(hand)
		hands.append(hand)
	_arm_size = HandsView.SIZE.get(player.character,1.)
	measure(stage)
	sample(0.)


func _empty_mark() -> void:
	field.add_child(_marks)
	_marks.name = "EmptyPosition"
	var sign_on_ground := _plane(_marks,Vector2(.786,.78),.012)
	chalk.shader = MARK
	chalk.set_shader_parameter("vacant",true)
	sign_on_ground.material_override = chalk


func measure(stage: DeathStage) -> void:
	# A seated or obstructed view can always use the original, measured
	# close-up cone. On the track put the shoes on the real surface.
	_world_floor = false
	_advance = Vector3.ZERO
	for actor in team: actor.body.position.y = 0.
	start.transform = Transform3D(Basis().scaled(Vector3.ONE*.566),Vector3(0,-.93,1.466))
	if not stage._world is CampusWorld or (stage._world as CampusWorld).scene_id!="out": return
	var basis := Basis(Vector3.UP,_heading+PI)
	var location := start.get_parent_node_3d().global_position+basis.z*STAND
	var space := stage._player.get_world_3d().direct_space_state
	var exclude: Array[RID] = [stage._player.get_rid()]
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(location,location+Vector3.DOWN*3.3,1,exclude))
	if hit.is_empty() or Vector3(hit.normal).y<.945: return
	var world := stage._world as CampusWorld
	location.y = float(hit.position.y)
	var floor_point := location
	# The painted courts on the field are slightly above the shared
	# collision slab. Measure the model once per position, including
	# the row which can stand across the edge of a different surface.
	location.y = _surface(world,floor_point)
	var room := BoxShape3D.new()
	room.size = Vector3(6.1,1.94,2.11)
	var probe := PhysicsShapeQueryParameters3D.new()
	probe.shape = room
	probe.collision_mask = 1
	probe.exclude = exclude
	probe.transform = Transform3D(basis,location+basis*Vector3(0,1.032,.62))
	if not space.intersect_shape(probe,1).is_empty(): return
	if absf(_pitch)>.55 and stage.shk<.55: return
	start.global_transform = Transform3D(basis,location)
	for actor in team:
		var point := floor_point+basis*actor.body.position
		actor.body.position.y = _surface(world,point)-location.y
	_world_floor = true
	if stage.shk<=0.: return
	# The audience moves, never the world or the player controller.
	# A swept eye volume limits the push in any approach direction.
	var eye := SphereShape3D.new()
	eye.radius = .19
	probe.shape = eye
	probe.transform = Transform3D(Basis(),start.get_parent_node_3d().global_position)
	if not space.intersect_shape(probe,1).is_empty(): return
	probe.motion = basis.z*PUSH*stage.shk
	var result := space.cast_motion(probe)
	if not result.is_empty(): _advance = probe.motion*result[0]


static func _surface(world: CampusWorld, point: Vector3) -> float:
	var at := world.to_local(point)
	var visible := world.visual_ground.height(at.x,at.z)
	if absf(visible-at.y)<.174: at.y = maxf(at.y,visible)
	return world.to_global(at).y+.003


static func _plane(parent: Node3D, size: Vector2, height: float) -> MeshInstance3D:
	var plane := PlaneMesh.new()
	plane.size = size
	var node := MeshInstance3D.new()
	node.mesh = plane
	node.name = "GroundMark"
	parent.add_child(node)
	node.position.y = height
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


static func contact(parent: Node3D) -> ShaderMaterial:
	var patch := _plane(parent,Vector2(.657,.649),.009)
	patch.position.z = -.048
	var shade := ShaderMaterial.new()
	shade.shader = MARK
	patch.material_override = shade
	return shade


static func _band() -> ArrayMesh:
	# Build a cloth loop around the seam, leaving the ends open.
	var curve := SurfaceTool.new()
	curve.begin(Mesh.PRIMITIVE_TRIANGLES)
	var edges := [-.052,-.05,-.045,-.038,.022,.028,.03]
	var red := Color("ac4235")
	for i in edges.size():
		var y: float = edges[i]
		# The sleeve is an oval offset from the bone, with a seam
		# that slopes towards the elbow. Roll the two hems inward.
		var hem := .951 if i==0 or i==edges.size()-1 else 1.
		var rz := .063+y*.048
		for k in 17:
			var phi := k*TAU/16
			var normal := Vector3(cos(phi)/.048,1.46,sin(phi)/rz).normalized()
			curve.set_normal(normal)
			curve.set_color(Color("c38d58") if i==2 else red)
			curve.add_vertex(Vector3(.048*cos(phi)*hem-.116*y,y,rz*sin(phi)*hem-.035*y))
			if i>0 and k>0:
				var j := i*17+k
				for n in [j-18,j-17,j,j-18,j,j-1]: curve.add_index(n)
	return curve.commit()


static func tag(student: Pupil, band: Mesh) -> void:
	if student.rig==null or not student.joints.has("ArmL"): return
	var mount := BoneAttachment3D.new()
	mount.name = "LeftSleeve"
	mount.bone_name = "ArmL"
	student.rig.add_child(mount)
	var wrap := MeshInstance3D.new()
	wrap.mesh = band
	var cloth := Parts.material()
	cloth.cull_mode = BaseMaterial3D.CULL_DISABLED
	wrap.material_override = cloth
	wrap.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mount.add_child(wrap)
	wrap.position = Vector3(.004,-.107,-.003)


func steps(seconds: float) -> Vector2:
	var feet := Vector2.ZERO
	for i in beats.size():
		var left := beats[i]-seconds
		var length := .42 if i==0 else minf(.437,beats[i]-beats[i-1]-.036)
		if left<=0. or left>=length: continue
		var u := 1.-left/length
		feet[i%2] = smoothstep(0.,.57,u)*(1.-smoothstep(.6,1.,u))
		break
	return feet


func sample(t: float) -> void:
	var seconds := t*duration
	lift = steps(seconds)
	var late := .225*(1.-smoothstep(1.69,together-.24,seconds))
	var forward := smoothstep(2.792,4.383,seconds)
	push = _advance*forward
	wrists.global_position = wrists.get_parent_node_3d().global_position+push
	var still := seconds>=together+STEP*2. and seconds<coda-.0001
	var watch := smoothstep(4.219,4.68,seconds) if still else 0.
	for i in team.size():
		var clock := maxf(0.,seconds-(late if i==4 else 0.))
		if still: clock = together+STEP*2.
		var at := team[i].body.position
		var turn := atan2(-at.x,-(at.z+STAND-push.length()))*watch
		team[i].drill(clock,steps(clock) if i==4 or still else lift,turn,watch)
		var wave: float = seconds-BOW_ORDER[i]*.102
		team[i].bow(smoothstep(.028,.285,wave)*(1.-smoothstep(.322,.582,wave)))
	seventh.match_leader(team[2],seconds,lift)
	for i in hands.size(): _count(hands[i],i*2.-1.,seconds-late*.85)
	chalk.set_shader_parameter("strength",.95-.227*smoothstep(1.68,together,seconds))
	shadow.set_shader_parameter("strength",smoothstep(2.553,3.227,seconds)*(1.-smoothstep(4.31,4.568,seconds)))
	shadow.set_shader_parameter("stride",Vector2(forward,smoothstep(2.817,3.862,seconds)))
	if not _outside: field.global_transform = start.global_transform


func _count(hand: DrillHand, side: float, clock: float) -> void:
	var phase := fposmod(clock,PERIOD)
	var raise := smoothstep(.68,1.7,phase)
	var forward := smoothstep(1.94,2.58,phase)
	var lower := smoothstep(2.821,3.37,phase)
	var lift_arm := raise-lower
	var rest := Vector3(.222,-.582,-.138)
	var wrist := rest.lerp(Vector3(.219,.018,-.341),raise)
	wrist.x += .137*raise*(1.-raise)*4.
	wrist = wrist.lerp(Vector3(.195,-.137,-.423),forward)
	wrist = wrist.lerp(rest,lower)
	# On the last count the hands stay apart, framing the faces.
	wrist += Vector3(.166,-.067,-.019)*smoothstep(4.335,4.917,clock)
	wrist.x *= side
	var shoulder := Vector3(side*.178,-.218,.04)
	var pole := Vector3(side*.406,-.384,-.148)
	var bend := .04+.26*lift_arm-.98*forward+.98*lower
	var basis := Basis.from_euler(Vector3(bend,-side*.172*lift_arm,side*(.07+.172*lift_arm)))
	hand.transform = Transform3D(basis,wrist*_arm_size)
	hand.bend_arm(basis.inverse()*((shoulder-wrist)*_arm_size),basis.inverse()*((pole-wrist)*_arm_size))
	hand.fingers("relax","open",lift_arm)
	hand.visible = lift_arm>.012


func pitch(t: float) -> float:
	var seconds := t*duration
	var look := -.308+.044*smoothstep(.21,1.13,seconds)
	look += .203*smoothstep(1.3,1.98,seconds)
	look -= .414*smoothstep(2.247,together+.15,seconds)
	look += .353*smoothstep(together+.382,together+1.158,seconds)
	if _world_floor: look -= _pitch*smoothstep(0.,.43,seconds)
	return look


func lineup(active: bool, still: Node3D) -> void:
	if active!=_outside:
		_outside = active
		seventh.body.visible = active
		for part: GeometryInstance3D in _meshes:
			part.layers = (LAYER|1) if active else LAYER
	field.global_transform = still.global_transform if active else start.global_transform



# In the independent rehearsal the front left student turns and
# leaves the older four-by-four square. The empty mark never moves.
func build_square(parent: Node3D) -> void:
	parent.add_child(field)
	field.position.y = -1.548
	field.add_child(focus)
	focus.position = FRONT+Vector3.UP*1.481
	_empty_mark()
	_marks.position = Vector3(-FRONT.x,0.,FRONT.z)
	var band := _band()
	for i in 16:
		if i==1:
			team.append(null)
			continue
		var model := OtherworldFigure.make("person",null,i)
		field.add_child(model)
		model.position = Vector3((i%4-1.5)*SPACING,0.,FRONT.z+floori(i*.25)*1.83)
		model.scale = Vector3.ONE*(.96+.013*((i*5)%6))
		var actor := Pupil.new(model,model.animation)
		tag(actor,band)
		actor.shade = contact(model)
		team.append(actor)


func square(t: float) -> float:
	var seconds := t*duration
	var forward := 0.
	for i in 3:
		forward += .44*smoothstep(beats[i]-.318,beats[i],seconds)
	for i in team.size():
		if i==1: continue
		var actor := team[i]
		var turn_at := 2.815+(3-floori(i*.25))*.165
		var watch := smoothstep(turn_at,turn_at+.784,seconds)
		var bearing := 0.
		var local_time := seconds
		var turn := signf(-actor.body.position.x)*2.122*watch
		var feet := steps(seconds)
		if i==2:
			var path := END-FRONT
			var u := clampf((seconds-4.048)/1.641,0.,1.)
			local_time = minf(seconds,3.64)
			watch = smoothstep(2.968,3.69,seconds)
			bearing = atan2(path.x,path.z)*smoothstep(3.464,4.048,seconds)
			turn = -2.614*watch-bearing-.127*smoothstep(3.775,4.08,seconds)
			feet *= 1.-smoothstep(3.522,3.981,seconds)
			actor.drill(local_time,feet,turn,watch)
			actor.body.position = FRONT
			if seconds>=4.048:
				actor.body.position += path.normalized()*actor.approach(u,path.length())
			else: actor.shade.set_shader_parameter("stride",Vector2.ZERO)
			focus.position = actor.body.position+Vector3.UP*1.481
		else:
			actor.drill(local_time,feet,turn,watch)
		actor.body.rotation.y = PI+bearing
	return forward
