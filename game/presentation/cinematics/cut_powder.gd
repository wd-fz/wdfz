extends RefCounted
## A shower landing on the actual ribbed cuff. Once a flake touches the
## fabric it moves with the forearm bone, even as the hand falls away.
const Hand := preload("res://game/presentation/actors/articulated_hand.gd")
const Flurry := preload("res://game/presentation/cinematics/cut_flurry.gd")
var wrist: Hand
var focus := Node3D.new()
var storm: Flurry
var grains := MultiMeshInstance3D.new()
var sites: Array[Transform3D] = []
var landings: Array[Transform3D] = []
var arrivals := PackedFloat32Array()
var fixed := 0
var fold := 0.
var pitch := 0.
var _arm := -1
var _size := 1.
var _move := 1.
var _low := false


func _init(parent: Node3D, stage: DeathStage) -> void:
	_size = HandsView.SIZE[stage.character]
	_move = stage.shk
	_low = stage.low_detail
	wrist = HandsView.make_world_hand(stage.character,"R") as Hand
	parent.add_child(wrist)
	parent.add_child(focus)
	storm = Flurry.new(parent,stage)
	if wrist.skeleton!=null:
		_arm = wrist.skeleton.find_bone("Forearm")
		_collect(parent)
	sample(0.)


## The fabric is rigidly bound to Forearm. Use the exported hem and
## the first few centimetres of the sleeve for this particular costume.
func _collect(parent: Node3D) -> void:
	var patches: Array[Vector3] = []
	var coat: Array[Vector3] = []
	if _arm<0: return
	for part: MeshInstance3D in wrist.find_children("*","MeshInstance3D",true,false):
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if part.skin==null or part.mesh==null: continue
		for i in part.mesh.get_surface_count():
			var fabric: Material = part.mesh.surface_get_material(i)
			if fabric==null: continue
			var kind := fabric.resource_name.replace("_"," ").to_lower()
			if kind not in ["sewn cuff","school sleeve","v01 poplin"]: continue
			var arrays := part.mesh.surface_get_arrays(i)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var bone: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var count := weights.size()/maxi(1,verts.size())
			if count==0: continue
			for j in verts.size():
				var bind := bone[j*count]
				if weights[j*count]<.998 or part.skin.get_bind_name(bind)!=&"Forearm": continue
				var v := part.skin.get_bind_pose(bind)*verts[j]
				if kind=="sewn cuff": patches.append(v)
				else: coat.append(v)
	if patches.is_empty(): return
	var seam := 0.
	for v in patches: seam = minf(seam,v.y)
	for v in coat:
		if v.y>seam-.107 and v.y<seam+.006: patches.append(v)
	# Choose an evenly spaced set from the upper hemisphere. This
	# avoids concentrating flakes on dense seam and stitch geometry.
	var rest := _pose(2.3)
	var grid := {}
	for v in patches:
		var normal := Vector3(v.x,0,v.z).normalized()
		var out := rest.basis*normal
		if out.y<.15 or out.z>.61: continue
		var index := Vector2i(roundi(v.y/.004),roundi(atan2(v.z,v.x)/.095))
		if not grid.has(index) or (grid[index] as Vector3).length_squared()<v.length_squared():
			grid[index] = v
	var available := grid.values()
	var rng := RandomNumberGenerator.new()
	rng.seed = 91
	var n := mini(available.size(),112 if _low else 259)
	for i in n:
		var j := rng.randi_range(i,available.size()-1)
		var v: Vector3 = available[j]
		available[j] = available[i]
		var normal := Vector3(v.x,0,v.z).normalized()
		var tangents := Basis(Vector3.UP.cross(normal),Vector3.UP,normal)
		var r := rng.randf_range(.0011,.00372) if i%11!=0 else rng.randf_range(.00372,.00522)
		tangents = tangents*Basis(Vector3.BACK,rng.randf()*TAU)*Basis.from_scale(Vector3.ONE*r)
		sites.append(Transform3D(tangents,v+normal*.00026))
		# Store contact in the shot's coordinates. Until this instant
		# the wind carries the flakes independently of the moving arm.
		var at := .337+3.149*clampf((i+rng.randf_range(-.46,.46))/maxi(n-1,1),0.,1.)
		arrivals.append(at)
		landings.append(_pose(at)*sites[-1])
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _crystal()
	mm.instance_count = n
	grains.name = "CuffPowder"
	grains.multimesh = mm
	grains.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	grains.custom_aabb = AABB(Vector3(-1.,-1.,-.3),Vector3(2.,2.,1.3))
	parent.add_child(grains)


func _pose(s: float) -> Transform3D:
	var lift := smoothstep(.0,.996,s)
	var slip := smoothstep(3.26,4.675,s)
	var tremor := (smoothstep(.86,1.41,s)-smoothstep(3.,3.67,s))*_move
	var effort := smoothstep(1.18,1.83,s)-smoothstep(1.99,2.4,s)
	fold = .517*effort+.819*(smoothstep(2.34,2.93,s)-smoothstep(3.,3.69,s))
	var x := -.058+.127*lift-.123*slip
	var y := -.245+.198*lift-.226*slip+.003*sin(s*34.)*tremor
	var z := .397-.084*lift+.034*effort+.029*slip
	var target := Vector3(x,y,z)
	var fingers := Vector3(1.,.24-.42*slip+.08*effort,.211+.29*slip).normalized()
	var back := Vector3(-.14,.83,-.685+.45*fold).slide(fingers).normalized()
	var axes := Basis(fingers.cross(back),fingers,back)*Basis(Vector3.UP,.038*sin(18.*s)*tremor)
	wrist.transform = Transform3D(axes,target)
	wrist.fingers("spread","box",.251+.73*fold+.173*slip)
	var shoulder := Vector3(-.194,-.168,-.066)
	var elbow := Vector3(-.421,-.199,.246)
	wrist.bend_arm(axes.inverse()*(shoulder-target),axes.inverse()*(elbow-target))
	if _arm<0: return wrist.transform
	return wrist.transform*wrist.skeleton.get_bone_global_pose(_arm)


## A small faceted snow aggregate with six uneven arms. The base sits on
## the cloth and the smooth blue sides are visible as the wrist rolls.
static func _crystal() -> ArrayMesh:
	var snow := StandardMaterial3D.new()
	snow.cull_mode = BaseMaterial3D.CULL_DISABLED
	snow.vertex_color_use_as_albedo = true
	snow.roughness = .74
	snow.emission_enabled = true
	snow.emission = Color("b3d2eb")
	snow.emission_energy_multiplier = .257
	var shape := SurfaceTool.new()
	shape.begin(Mesh.PRIMITIVE_TRIANGLES)
	shape.set_material(snow)
	shape.set_color(Color("eff8ff"))
	shape.add_vertex(Vector3(0,0,.638))
	for ring in 2:
		for i in 12:
			var a := TAU*i/12.
			var r := (.443 if ring==0 else (1. if i%2==0 else .774))*(.932+.173*sin(i*4.456))
			shape.set_color(Color("dfeff7") if ring==0 else Color("94b2ce"))
			shape.add_vertex(Vector3(r*cos(a),r*sin(a),.429+.086*sin(i*2.181) if ring==0 else -.085))
			var at := i+1+12*ring
			var next := 1+(i+1)%12+12*ring
			for j in ([0,next,at] if ring==0 else [at-12,next-12,at,at,next-12,next]):
				shape.add_index(j)
	shape.generate_normals()
	return shape.commit()


func sample(s: float) -> void:
	var frame := _pose(s)
	focus.position = frame*Vector3(0,-.071*_size,0)
	var drift := smoothstep(.91,2.7,s)
	pitch = -.16*smoothstep(3.31,4.686,s)
	storm.sample(s,1.+.37*drift,.794+.311*drift,.04+.737*smoothstep(.92,4.57,s),.076*fold)
	if sites.is_empty(): return
	var mm := grains.multimesh
	fixed = arrivals.bsearch(s,false)
	var visible := arrivals.bsearch(s+1.036)
	mm.visible_instance_count = visible
	for i in visible:
		var time := arrivals[i]-s
		if time<=0.:
			mm.set_instance_transform(i,frame*sites[i])
			continue
		var pose := landings[i]
		var phase := i*2.396
		pose.origin += Vector3(-.147*time+.095*(sin(phase+time*3.1)-sin(phase))+.137*time*cos(phase*2.665),
			(.41+.186*fmod(i*.3721,1.))*time+.108*time*time,(.024+.123*sin(phase*1.28))*time)
		pose.basis = Basis(Vector3.RIGHT,time*(3.+sin(phase)))*pose.basis
		mm.set_instance_transform(i,pose)
