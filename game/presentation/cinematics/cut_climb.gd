extends RefCounted
## Repeated pull-ups in the player's field of view. Each hand and its
## sleeve travel with the capstone while weight is on that wrist.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Glass := preload("res://game/presentation/cinematics/cut_glass.gd")
const BEATS := [0.,.183,.348,.478,.594,.705]
const GAP := [1.76,1.313,.948,.719,.516]
const FRONT := .381
const HEIGHT := -.146
const DEPTH := .148
var ledges: Array[Node3D] = []
var sides: Array[Node3D] = []
var hands: Array[Node3D] = []
var fingers: Array[Dictionary] = []
var shadows: Array[MeshInstance3D] = []
var pass_index := -1
var pitch := 0.
var roll := 0.
var weight := 0.
var closing := 0.
var pulling := false


func _init(parent: Node3D, low: bool, brick: Material, concrete: Material) -> void:
	var seam := StandardMaterial3D.new()
	seam.albedo_color = Color("45423a")
	for i in GAP.size():
		var wall := Node3D.new()
		wall.name = "Ledge%d" % i
		parent.add_child(wall)
		ledges.append(wall)
		_slab(wall,Vector3(5.8,2.12,.097),Vector3(0,-1.129,.075),brick)
		_slab(wall,Vector3(5.816,.066,DEPTH),Vector3(0,-.033,DEPTH*.5),concrete)
		_slab(wall,Vector3(5.801,.012,.119),Vector3(0,-.072,.072),seam)
	var joints := Parts.new()
	for i in 11:
		joints.part(Vector3((i-5)*.533+.062,-.033,.074),Vector3(.006,.067,.149),Color("514d45"))
	# Scattered mortar crumbs remember the same place on every pass.
	for i in 18:
		var r := .002+.0025*absf(cos(i*7.71))
		joints.part(Vector3(.656*sin(35.3*i),r*.43,.059+.054*cos(.91*i)),Vector3(r*1.7,r,r*2.3),
			Color("817561").darkened(.183*sin(.731*i)+.214),Vector3(.2,2.93*i,0))
	var grain := joints.finish()
	var matte := Parts.material()
	for ledge in ledges: _put(ledge,grain,matte)
	var flesh := HorrorKit.skin(Color("9e8171"),.045).duplicate() as ShaderMaterial
	flesh.set_shader_parameter("fissure_amount",0.)
	flesh.set_shader_parameter("vein_amount",.247)
	flesh.set_shader_parameter("mottle",.21)
	var shade := _shadow()
	for side in [-1.,1.]:
		var cheek := Node3D.new()
		cheek.name = "Return"
		parent.add_child(cheek)
		cheek.rotation.y = side*.058
		_slab(cheek,Vector3(2.14,3.,1.3),Vector3(side*1.07,0,.65),brick)
		_slab(cheek,Vector3(.058,3.,.113),Vector3(side*.032,0,.032),concrete)
		sides.append(cheek)
		var hand := HorrorKit.hand({"side":side,"arm":.372,"tone":Color("bf9c7d"),"glow":.052,
			"quality":0 if low else mini(3,CampusData.tier),"long":1.,"extra":true,"jointed_wrist":true})
		parent.add_child(hand)
		for surface: MeshInstance3D in hand.find_children("*","MeshInstance3D",true,false):
			if surface.name!=&"Nail": surface.material_override = flesh
		hands.append(hand)
		var shadow := PlaneMesh.new()
		shadow.size = Vector2(.177,.147)
		shadows.append(_put(parent,shadow,shade.duplicate()))
		_sleeve(hand,low)
		_register_fingers(hand)
	sample(0.,1.)


static func _put(parent: Node3D, mesh: Mesh, material: Material) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.mesh = mesh
	part.material_override = material
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(part)
	return part


static func _slab(parent: Node3D, size: Vector3, at: Vector3, stock: Material) -> void:
	var shape := BoxMesh.new()
	shape.size = size
	_put(parent,shape,stock).position = at


static func _shadow() -> StandardMaterial3D:
	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.,.469,1.])
	gradient.colors = PackedColorArray([Color.BLACK,Color(0,0,0,.694),Color(0,0,0,0)])
	var stock := GradientTexture2D.new()
	stock.gradient = gradient
	stock.fill = GradientTexture2D.FILL_RADIAL
	stock.fill_from = Vector2(.5,.5)
	stock.fill_to = Vector2(1.,.5)
	stock.width = 64
	stock.height = 64
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = stock
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return mat


static func _sleeve(hand: Node3D, low: bool) -> void:
	for item in [[.041,.063,.357,.251,"202d39"],[.043,.045,.045,.071,"344653"],[.044,.044,.004,.055,"acaca1"]]:
		var shape := CylinderMesh.new()
		shape.top_radius = item[0]
		shape.bottom_radius = item[1]
		shape.height = item[2]
		shape.radial_segments = 10 if low else 20
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(item[4])
		mat.roughness = .97
		var sleeve := _put(hand,shape,mat)
		sleeve.rotation.x = -PI*.5
		sleeve.position.z = item[3]


func _register_fingers(hand: Node3D) -> void:
	var chains := HorrorKit.hand_joints(hand)
	for f in range(1,chains.size()):
		var chain: Array = chains[f]
		for j in chain.size()-1:
			var next := chain[j+1] as Node3D
			fingers.append({"bone":chain[j].get_node("Bone"),"next":next,
				"length":next.position.z,"index":f,"joint":j})


## Drive the bone and the next joint together. Scaling a parent joint
## would also lengthen its children and deform the nail on every bend.
func _extend(step: int) -> void:
	for segment in fingers:
		var amount := 1.+step*(.172+.061*sin(segment.index*2.4))
		if segment.joint==2: amount = [.001,.059,.72,1.39,2.08][step]
		segment.bone.scale.z = amount
		segment.next.position.z = segment.length*amount
	pass_index = step


## Constrain flexion in the plane of each finger. A segment over the
## cap must leave space for its pad. The part past the far edge is free to
## hook down. All distances are in ledge space, including in a cramped room.
static func _grip(hand: Node3D, top: Vector3) -> void:
	var control: Dictionary = hand.get_meta("horror_hand")
	var wrist: Transform3D = hand.transform*control.wrist.transform
	wrist.origin -= top
	for chain: Array in control.fingers:
		var frame := wrist*(chain[0].get_parent() as Node3D).transform
		for j in chain.size():
			var joint: Node3D = chain[j]
			var start := frame*joint.position
			if start.z>DEPTH+.012: break
			var segment := .022 if j==chain.size()-1 else -float(chain[j+1].position.z)
			var zero := frame.basis*Basis(Vector3.UP,joint.rotation.y)
			var level := atan2(-zero.z.y,zero.y.y)
			var slope := Vector2(zero.z.y,zero.y.y).length()
			var height := (.009-start.y)/maxf(.00001,segment*slope)
			var limit := level-asin(clampf(height,-1.,1.))
			joint.rotation.x = maxf(joint.rotation.x,-clampf(limit,-.36,1.28))
			frame = frame*joint.transform


func sample(t: float, motion: float) -> void:
	var step := 0
	while step<GAP.size()-1 and t>=BEATS[step+1]: step += 1
	if pass_index!=step: _extend(step)
	var u := clampf(inverse_lerp(BEATS[step],BEATS[step+1],t),0.,1.)
	var heave := smoothstep(.274,.806,u)
	pulling = heave>.29
	var move := smoothstep(.188,1.,u)
	var over := sin(PI*heave)
	var land := smoothstep(.683,1.,u)
	var last := step==GAP.size()-1
	var tightening := smoothstep(.701,.853,t)
	var tremor := .009*sin(83.*t)*motion
	closing = tightening
	var study := smoothstep(.217,.624,t)*(1.-smoothstep(.634,.708,t))*minf(1.,motion)
	pitch = (-.219-.138*over-.034*heave+.034*land-.352*study)*(1.-tightening)
	roll = (.024 if step%2 else -.024)*over
	var front := FRONT-.018*step
	for i in ledges.size():
		var ledge := ledges[i]
		ledge.visible = i>=step and i<=step+2
		if not ledge.visible:
			ledge.position = Vector3.ZERO
			continue
		if i==step:
			ledge.position = Vector3(0,HEIGHT-.501*heave-.142*study*(1.-heave),front-.249*move)
		elif i>step:
			var next := FRONT-.018*(step+1)
			var distance := lerpf(GAP[step],next,move)
			var height := lerpf(.222,HEIGHT-.142*study,move)-.272*over
			if i>step+1:
				distance += lerpf(.948,float(GAP[step+1])-next,move)
				height = .222
			ledge.position = Vector3(0,height,distance)
	weight = (1.-smoothstep(.428,.719,u))*smoothstep(.026,.215,u)
	for i in 2:
		var side := float(i*2-1)
		var hand := hands[i]
		var v := u-.047*i
		var raise := smoothstep(-.037,.106,v) if step>0 else 1.
		var reach := smoothstep(.056,.204,v) if step>0 else 1.
		var release := smoothstep(.445,.86,v)
		var lift := sin(release*PI)
		var force := reach*(1.-release)
		hand.visible = v<.869 and not (last and t>.695)
		var at := ledges[step].position
		var x := side*(.159+.008*step+.033*(1.-reach)+.056*release)
		var y := .019-.449*(1.-raise)+.067*sin(reach*PI)+.135*lift-.267*release
		var z := -.053-.21*(1.-reach)+.074*release+.008*i
		hand.position = at+Vector3(x,y,z)
		shadows[i].position = at+Vector3(x-side*.024,.0007,.074)
		shadows[i].visible = hand.visible and force>.01
		var ink := shadows[i].material_override as StandardMaterial3D
		ink.albedo_color.a = .63*force
		hand.basis = Basis.looking_at(Vector3(-side*.207,.65+.053*sin(PI*force),.814),Vector3.UP)
		var flex := .155+.017*step
		var joint := [flex*force,.045+.133*force,(.096+.099*step)*force,.24*force]
		# The thumb braces the near face while the fingers cross the top.
		var thumb := hand.get_node("Wrist/Thumb") as Node3D
		thumb.rotation.y = -side*(1.235-.019*step+.113*i)
		var curls := [[.392,.611,.47],joint,joint,joint,joint]
		HorrorKit.pose_hand(hand,.087,.417+.101*step,curls,Vector2(.484+.085*force,-.204))
		if force>.01 and y>=.018: _grip(hand,at)
		var half_gap := lerpf(2.33-1.63*smoothstep(.153,.679,t),.047+tremor,tightening)
		sides[i].position = Vector3(side*half_gap,0,.986-.612*tightening)
		sides[i].visible = t>.194


func subject() -> Node3D:
	if closing>.021: return sides[0]
	var current := ledges[pass_index]
	if pulling and pass_index<ledges.size()-1: return ledges[pass_index+1]
	return current


func target() -> Vector3:
	if closing>.021 or (pass_index==ledges.size()-1 and pulling):
		return Vector3(0,0,.52)
	return subject().position+Vector3(0,.028,0)


## A full wall perpendicular to the tested coda sightline. The right
## and left prints alternate, with an increasingly long drag above each palm.
static func aftermath(parent: Node3D, brick: Material, concrete: Material) -> void:
	_slab(parent,Vector3(8.72,4.82,.28),Vector3(0,1.84,-.14),brick)
	_slab(parent,Vector3(8.74,.243,.327),Vector3(0,.12,-.126),concrete)
	for i in 5:
		var side := -1. if i%2==0 else 1.
		var at := Vector3(side*(.161+.032*sin(i*1.6))+.036*(i-2),1.018+i*.181,.003)
		var print_pane := Glass.trace(Vector2(.72,.72),at,parent,1.)
		print_pane.rotation.z = -.138*side+.128*sin(1.77*i)
		var dust := print_pane.material_override as ShaderMaterial
		dust.set_shader_parameter("charcoal",true)
		dust.set_shader_parameter("flip_hand",side<0.)
		dust.set_shader_parameter("palm_uv",Vector2(.5,.573))
		dust.set_shader_parameter("palm_size",.385+.016*i)
		dust.set_shader_parameter("stretch",1.+.51*i)
