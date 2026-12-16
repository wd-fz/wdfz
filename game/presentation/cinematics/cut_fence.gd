extends RefCounted
## Campus ironwork. The bent and straight versions share their transverse
## rails, chipped enamel and brick footing. Only the centre pair deforms.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const BAR := Color("474f50")
const EDGE := Color("7b827c")
const RUST := Color("935b40")
const BASE := Color("393f40")
const STEP := .218
const REACH := .089


static func build() -> ArrayMesh:
	var kit := Parts.new()
	kit.part(Vector3(0,-1.115,0),Vector3(6.68,1.18,.244),BASE)
	kit.part(Vector3(0,-.55,0),Vector3(6.72,.078,.295),Color("868681"))
	kit.part(Vector3(0,-.597,0),Vector3(6.69,.024,.267),Color("242829"))
	for row in 7:
		for column in range(-9,10):
			var x := (column + .5*(row%2))*.385
			var shade := .12+.13*sin(column*12.761+row*2.162)
			kit.part(Vector3(x,-.697-row*.168,0),Vector3(.382,.165,.25),
				Color("66665e").lerp(Color("8b685a"),shade))
	for height in [-.407,.47]:
		kit.part(Vector3(0,height,0),Vector3(6.6,.049,.052),BAR)
		kit.part(Vector3(0,height+.019,0),Vector3(6.605,.008,.055),EDGE)
	for i in range(-15,15):
		var x := (i+.5)*STEP
		if i not in [-1,0]:
			kit.part(Vector3(x,.056,0),Vector3(.031,1.16,.033),BAR)
			kit.part(Vector3(x-.013,.056,0),Vector3(.004,1.16,.034),EDGE)
		else:
			# Short sections provide enough rings for a smooth permanent bend.
			for j in 22:
				var y := -.524+(j+.5)*1.16/22.
				kit.part(Vector3(x,y,0),Vector3(.031,1.16/22.,.033),BAR)
				kit.part(Vector3(x-.013,y,0),Vector3(.004,1.16/22.,.034),EDGE)
		kit.part(Vector3(x,.618,0),Vector3(.045,.059,.045),EDGE)
		kit.part(Vector3(x,.662,0),Vector3(.061,.061,.061),BAR,Vector3(0,0,PI/4))
		for height in [-.407,.47]:
			kit.part(Vector3(x,height,0),Vector3(.063,.073,.061),BASE)
			kit.part(Vector3(x,height+.027,0),Vector3(.065,.008,.063),RUST if i%3==0 else EDGE)
			kit.part(Vector3(x,height,0),Vector3(.017,.017,.070),EDGE,Vector3(0,0,PI/4))
		for fleck in 3:
			var chip := .14*sin(1.12*i+4.27*fleck)
			kit.part(Vector3(x+.008,chip+fleck*.12-.21,0),Vector3(.011,.015+.008*cos(i+fleck),.036),RUST)
	for x in [-2.72,2.72]:
		kit.part(Vector3(x,-.491,0),Vector3(.338,2.4,.36),BASE)
		kit.part(Vector3(x,.71,0),Vector3(.405,.103,.427),EDGE)
		kit.part(Vector3(x,.795,0),Vector3(.35,.068,.369),BASE)
	var mesh := kit.finish()
	var base := mesh.surface_get_arrays(0)
	var bend := []
	bend.resize(Mesh.ARRAY_MAX)
	var points: PackedVector3Array = base[Mesh.ARRAY_VERTEX]
	var offsets := PackedVector3Array()
	var normals := PackedVector3Array()
	offsets.resize(points.size())
	normals.resize(points.size())
	for i in points.size():
		var v := points[i]
		if absf(v.x)>.13 or v.y<-.39 or v.y>.437: continue
		var weight := smoothstep(0.,1.,1.-absf(v.y-.006)/.365)
		offsets[i] = Vector3(signf(v.x)*REACH,0,-.027)*weight
	bend[Mesh.ARRAY_VERTEX] = offsets
	bend[Mesh.ARRAY_NORMAL] = normals
	var model := ArrayMesh.new()
	model.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_RELATIVE
	model.add_blend_shape("Spread")
	model.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,base,[bend])
	return model


## The authored close-up includes a flare extending 26 cm into its coat.
## Taper that lower part *inside* the animated neck. Preserve the chin, skin
## weights, UVs, cracks, hair and shared actor mesh at their original scale.
static func fit_face(source: Mesh, hair := false) -> Mesh:
	if source.get_blend_shape_count()>0 or source.get_aabb().position.y>-.13: return source
	var fitted := ArrayMesh.new()
	for i in source.get_surface_count():
		var arrays := source.surface_get_arrays(i)
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for j in verts.size():
			var v := verts[j]
			if v.y>-.078: continue
			if hair:
				# The tied tail normally lies over the jacket. Keep the loose
				# temple strands, tuck the back of the knot against the nape.
				if v.z>.042:
					verts[j].y = -.078-(-v.y-.078)*.24
					verts[j].z = lerpf(v.z,.056,smoothstep(.085,.18,-v.y))
				continue
			var k := smoothstep(.078,.107,-v.y)
			var radius := Vector2(v.x,v.z-.028).limit_length(.028)
			verts[j] = v.lerp(Vector3(radius.x,-.113,radius.y+.028),k)
		arrays[Mesh.ARRAY_VERTEX] = verts
		fitted.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
		fitted.surface_set_material(i,source.surface_get_material(i))
	return fitted


## Transport each ring along the spine so a direct seek gives the same
## profile as continuous playback. Occlusion increases at the two joins.
static func throat(mesh: ArrayMesh, points: PackedVector3Array, end_radius: float, seg: int) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := points.size()
	var normal := Vector3.ZERO
	for i in n:
		var tangent := (points[mini(i+1,n-1)]-points[maxi(i-1,0)]).normalized()
		if i==0:
			var ref := Vector3.RIGHT if absf(tangent.x)<.9 else Vector3.UP
			normal=(ref-tangent*ref.dot(tangent)).normalized()
		else:
			normal=(normal-tangent*normal.dot(tangent)).normalized()
		var binormal := tangent.cross(normal)
		var u := float(i)/maxf(1,n-1)
		var r := lerpf(.054,end_radius,u)*(1.+.071*sin(u*PI*3.)*(1.-u))
		var shade := 1.-.214*smoothstep(.81,.99,u)-.302*(1.-smoothstep(.01,.23,u))
		for j in seg+1:
			var a := TAU*j/seg
			var radial := normal*cos(a)+binormal*sin(a)
			var tendon := cos(4.*a+.7*sin(PI*u))
			var value := shade*(.97+.03*tendon)
			st.set_color(Color(value,value,value))
			st.set_normal(radial)
			st.add_vertex(points[i]+radial*r*(1.+.037*tendon))
	for i in n-1:
		for j in seg:
			var a := i*(seg+1)+j
			var b := a+seg+1
			st.add_index(a)
			st.add_index(b)
			st.add_index(a+1)
			st.add_index(a+1)
			st.add_index(b)
			st.add_index(b+1)
	mesh.clear_surfaces()
	st.commit(mesh)
