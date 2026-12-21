extends DeathDouble
## A two-syllable name on the caller's own face. The second shape
## turns the jaw below the ear and parts the two rims of the mouth.
const CAVITY := preload("res://game/presentation/cinematics/wake_recess.gdshader")
const CALL := 1.31
const CLOSE_UP := 1.592
# Head-space landmarks in mm: lip centre, half-width, mouth depth.
const MOUTH := {
	"lin":Vector4(-5.1,-13.8,20.8,78.),
	"qiao":Vector4(-2.2,-23.1,21.4,72.8),
	"shen":Vector4(-7.8,-6.49,20.6,73.4),
	"xu":Vector4(-.4,-23.72,20.8,81.3),
	"teacher":Vector4(-.4,-6.84,22.,70.4)
}
const VOWELS := {"lin":Vector2(.46,.78),"qiao":Vector2(.88,.67),
	"shen":Vector2(.68,.74),"xu":Vector2(.435,.96)}
var addressed := ""
var _face: MeshInstance3D
var _recess: MeshInstance3D


func _ready() -> void:
	if MOUTH.has(character): _fit_lids_to_rig(_call_pose)
	if _eyelids.is_empty():
		super._ready()
		return
	_face = _eyelids.keys()[0]
	_cavity(MOUTH[character])


func pronounce(t: float) -> void:
	if _face==null: return
	# The initial bounds of a newly skinned mesh differ slightly from a
	# settled one. Keep lip and eyelid detail across the cut, including a
	# one-draw skip, without raising the detail of the classroom or extras.
	var detail := 32. if t>=CLOSE_UP else 1.
	if _face.lod_bias!=detail: _face.lod_bias = detail
	var syllables: Vector2 = VOWELS.get(addressed,Vector2(.54,.72))
	var delay := t-CALL
	var first := 1.-smoothstep(.0,.156,absf(delay-.119))
	var last := 1.-smoothstep(.0,.188,absf(delay-.377))
	var opening := syllables.dot(Vector2(first,last))
	_face.set_blend_shape_value(1,opening)
	_recess.visible = opening>.003


# The lip rims overlap at rest, especially on Qiao. Follow connected
# triangles from the chin side, across duplicate UV seam vertices but
# short of both corners, where the two surfaces join.
func _lower_lip(core: Dictionary, seeds: Array[Vector3], points: PackedVector3Array,
		indices: PackedInt32Array) -> Dictionary:
	if core.is_empty() or seeds.is_empty(): return {}
	for i in range(0,indices.size(),3):
		var a := points[indices[i]]
		if not core.has(a): continue
		var b := points[indices[i+1]]
		var c := points[indices[i+2]]
		if core.has(b):
			core[a].append(b)
			core[b].append(a)
		if core.has(c):
			core[a].append(c)
			core[c].append(a)
	var jaw := {}
	while not seeds.is_empty():
		var p: Vector3 = seeds.pop_back()
		if jaw.has(p): continue
		jaw[p] = true
		for other: Vector3 in core[p]:
			if not jaw.has(other): seeds.append(other)
	return jaw


func _call_pose(surface: Array, to_head: Transform3D) -> PackedVector3Array:
	var points: PackedVector3Array = surface[Mesh.ARRAY_VERTEX].duplicate()
	var centre: Vector4 = MOUTH[character]
	# Lin's refitted inner rims join 10 mm from centre on the right.
	# Stop the chin flood before that bridge and feather the same edge.
	var rim := 9.7 if character == "lin" else 16.3
	var inner := minf(9., rim * .65)
	var back := to_head.basis.inverse()
	var core := {}
	var seeds: Array[Vector3] = []
	var vertices := PackedInt32Array()
	for i in points.size():
		var v := (to_head*points[i])*1000.
		if v.y< -67. or v.y>centre.y+17. or v.z> -28.: continue
		vertices.append(i)
		var d := v.y-centre.y
		if absf(v.x-centre.x)<rim and d> -15. and d<12. and v.z< -44.:
			core[points[i]] = []
			if d< -6.: seeds.append(points[i])
	var jaw := _lower_lip(core,seeds,points,surface[Mesh.ARRAY_INDEX])
	for i in vertices:
		var v := (to_head*points[i])*1000.
		var x := (v.x-centre.x)/centre.z
		var d := v.y-centre.y+1.63*x*x
		var weight := smoothstep(28.,58.,-v.z)*smoothstep(-67.,-44.,v.y)*(1.-smoothstep(1.07,2.24,absf(x)))
		if weight<=0.: continue
		var lower := 1.-smoothstep(-10.,9.,d)
		var lip := (1.-smoothstep(inner,rim,absf(v.x-centre.x)))*(1.-smoothstep(5.,11.,absf(d)))
		if core.has(points[i]) and not jaw.is_empty():
			lower = lerpf(lower,float(jaw.has(points[i])),lip)
		var pivot := Vector3(0.,32.,0.)
		var correction := lip if character=="qiao" else 0.
		var drop := lower*(.082+correction*.031)
		var delta := (v-pivot).rotated(Vector3.RIGHT,-drop)+pivot-v
		var lift := (1.-lower)*(1.-smoothstep(.1,1.,absf(x)))*(1.-smoothstep(2.1,13.,absf(d)))
		delta += Vector3(-x*.76,1.82+2.1*correction,-.57)*lift
		delta.z += correction*(2.6-6.4*lower)
		points[i] += back*delta*weight*.001
	return points


# Behind the parted lips, close the open back of the scanned skin.
func _cavity(at: Vector4) -> void:
	var head := BoneAttachment3D.new()
	skeleton.add_child(head)
	head.bone_name = "Head"
	var part := MeshInstance3D.new()
	_recess = part
	part.hide()
	head.add_child(part)
	var shell := SphereMesh.new()
	shell.radial_segments = 32
	shell.rings = 14
	shell.radius = .001
	shell.height = .002
	part.mesh = shell
	part.scale = Vector3(at.z*.91,8.1,18.)
	part.position = Vector3(at.x,at.y-2.,-at.w+18.)*.001
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := ShaderMaterial.new()
	mat.shader = CAVITY
	RenderMaterials.set_override(part,mat)
