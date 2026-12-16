extends RefCounted
## One pollarded street tree, instanced along both curbs. All leaf
## positions come from a private seed. Wind samples the film clock.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const FOLIAGE := preload("res://game/presentation/cinematics/west_leaves.gdshader")
const BARK := Color("695748")
const CHALK := Color("cfc9b4")
const COLOUR := [Color("596737"),Color("818840"),Color("948d47"),Color("627039"),Color("8f7935")]
var _rng := RandomNumberGenerator.new()
var _wood := Parts.new()
var _crown := SurfaceTool.new()
var leaves := ShaderMaterial.new()
var _low := false


func plant(parent: Node3D, low: bool, sites: Array[Transform3D] = []) -> void:
	_low = low
	_rng.seed = 7801542
	_crown.begin(Mesh.PRIMITIVE_TRIANGLES)
	var waist := Vector3(.031,1.234,-.05)
	var fork := Vector3(-.066,2.433,.083)
	_wood.spindle(Vector3.ZERO,waist,.239,.152,CHALK,10)
	_wood.spindle(waist,fork,.152,.136,BARK,10)
	for i in 6:
		var forward := Vector3.BACK.rotated(Vector3.UP,i*2.431)
		var a := fork-Vector3.UP*float(i%2)*.25
		var b := fork+forward*(.61+.137*(i%3))+Vector3.UP*(1.06+.367*(i%4))
		_wood.spindle(a,b,.107,.071,BARK,8)
		for j in 3:
			var turn := forward.rotated(Vector3.UP,(j-1)*1.071)
			var tip := b+turn*_rng.randf_range(.69,1.23)+Vector3.UP*_rng.randf_range(.2,1.39)
			_wood.spindle(b,tip,.064,.025,BARK,7)
			for end: float in [-1.,1.]:
				var out := turn.rotated(Vector3.UP,end*.829)
				var c := tip+out*.535+Vector3.UP*_rng.randf_range(-.296,.568)
				_wood.spindle(tip,c,.028,.006,BARK,5)
				_spray(c)
	var poses: Array[Transform3D] = []
	for side: float in [-1.,1.]:
		for i in range(-5,6):
			if (abs(i)>3 and low) or (side>0. and i==0): continue
			var x := 4.46 if side>0. else -4.746
			var z := i*8.+(.89 if side>0. else -3.18)
			var basis := Basis(Vector3.UP,i*1.993+side*.722).scaled(Vector3.ONE*_rng.randf_range(.859,1.093))
			poses.append(Transform3D(basis,Vector3(x,-.013,z)))
	if not sites.is_empty(): poses = sites
	leaves.shader = FOLIAGE
	_instances(parent,"PaintedTrunks",_wood.finish(),Parts.material(),poses)
	_instances(parent,"Leaves",_crown.commit(),leaves,poses)
	_wood = null
	_crown = null


func _instances(parent: Node3D, title: String, mesh: Mesh, mat: Material, poses: Array[Transform3D]) -> void:
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.instance_count = poses.size()
	for i in poses.size(): batch.set_instance_transform(i,poses[i])
	var group := MultiMeshInstance3D.new()
	group.name = title
	group.multimesh = batch
	RenderMaterials.set_override(group,mat)
	group.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(group)


func _spray(c: Vector3) -> void:
	var count := 24 if _low else 63
	for i in count:
		var angle := _rng.randf_range(.0,TAU)
		var pitch := _rng.randf_range(-1.34,1.34)
		var arm := Vector3.BACK.rotated(Vector3.RIGHT,pitch).rotated(Vector3.UP,angle)
		var p := c+arm*_rng.randf_range(.07,.68)
		var a := arm*_rng.randf_range(.086,.205)*(1.48 if _low else 1.)
		var b := a.rotated(Vector3.UP,1.57).rotated(Vector3.FORWARD,angle)*.578
		var normal := a.cross(b).normalized()
		if normal.is_zero_approx(): continue
		_crown.set_color(COLOUR[_rng.randi_range(0,COLOUR.size()-1)])
		_crown.set_normal(normal)
		var tip := p+a-Vector3.UP*.058
		for v: Vector3 in [p-a,p-b,tip,p-a,tip,p+b]:
			_crown.add_vertex(v)
