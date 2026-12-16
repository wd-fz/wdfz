extends RefCounted
## A single pair of meshes for the entire flock. The close-up uses the same
## silhouette, with finer scallops and a second ring of scales around each spot.
## Local -Z is the head. Each wing folds around its attachment to the thorax.

static func _edge(u: float, hind: bool) -> Vector3:
	var edge: Vector3
	if hind:
		edge = Vector3(.039*cos(u*1.46)+.006, -.001, .004+.032*sin(u*1.78))
	else:
		var x := .014+.056*sin(u*2.21)
		var z := -.022-.016*sin(u*PI)+.041*pow(u,4)
		edge = Vector3(x,.002,z)
	# An irregular fringe, not a straight triangular trailing edge.
	return edge * (1.0-.043*pow(sin(u*PI*5.0),2))


static func wing(close_up: bool = false) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var steps := 30 if close_up else 10
	for hind in [true,false]:
		var base := Vector3(.002,0,.008 if hind else -.009)
		var bands := [0.,.38,.63,.72,.81,.93,1.]
		var tones := ["47372e","88765e","6c5845","372f2b","948262","463a33","baa57f"]
		for i in steps+1:
			var u := float(i)/steps
			var rib := i % (3 if close_up else 2) == 0
			var end := _edge(u,hind)
			var offset := (i + (0 if hind else steps+1))*bands.size()
			for j in bands.size():
				var v: float = bands[j]
				var point := base.lerp(end,v)
				point.y += sin(v*PI)*(.003 if hind else .006) + (.0006 if rib else 0.)*v
				var color := Color(tones[j])
				if j in [1,2] and absf(u-.5)<.12: color = Color("201c1a") if j == 1 else Color("c3ab7e")
				if hind: color = color.darkened(.21)
				if rib: color = color.darkened(.3)
				st.set_color(color)
				st.set_normal(Vector3(.28*(v-.5),1,.16*sin(u*PI)).normalized())
				st.add_vertex(point)
				if i > 0 and j > 0:
					var b := offset+j
					var a := b-bands.size()
					for k in [a-1,a,b,b,b-1,a-1]: st.add_index(k)
	return st.commit()


static func body() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Rounded head, fur collar, thorax and a tapering, banded abdomen.
	var radii := [.001,.005,.0058,.004,.007,.006,.004,.0045,.0036,.003,.0006]
	var tones := ["171618","51443a","342821","241e1c","ac956b","68513a","2b2520","6c523a","382a24","594432","221d1a"]
	for j in radii.size():
		for i in 8:
			var angle := TAU*i/8.
			var normal := Vector3(cos(angle),sin(angle),0)
			st.set_normal(normal)
			st.set_color(Color(tones[j]))
			st.add_vertex(Vector3(0,0,-.021+.005*j)+normal*float(radii[j]))
			if j > 0:
				var a := (j-1)*8+i
				var b := (j-1)*8+(i+1)%8
				for k in [a,a+8,b,b,a+8,b+8]: st.add_index(k)
	for side: int in [-1,1]:
		var start := radii.size()*8 + (0 if side < 0 else 12)
		for i in 6:
			var u := i/5.
			var at := Vector3(side*(.003+.016*u),.004+.005*u,-.018-.022*u+.009*u*u)
			st.set_color(Color("806948"))
			st.set_normal(Vector3.UP)
			for sign_x in [-1,1]:
				st.add_vertex(at+Vector3(sign_x*.00086*(1-.75*u),0,0))
			if i > 0:
				var a := start+(i-1)*2
				for k in [a,a+1,a+2,a+1,a+3,a+2]: st.add_index(k)
	return st.commit()


static func material(tint: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.albedo_color = tint
	mat.roughness = .94
	mat.metallic_specular = .12
	return mat


static func pose_flock(bodies: MultiMesh, wings: MultiMesh, i: int, at: Vector3,
		heading: float, flap: float, size: float) -> void:
	# Bank into the orbit. Seen from eye level, a flat horizontal flock would
	# collapse into a single thin line whenever the wings come to rest.
	var bank := .95+.47*sin(heading*1.3+i)
	var roll := .65*sin(heading+i*.37)+.22*cos(heading*2)
	var basis := Basis(Vector3.BACK,roll)*Basis(Vector3.RIGHT,bank)*Basis(Vector3.UP,heading)
	var frame := Transform3D(basis.scaled(Vector3.ONE*size),at)
	bodies.set_instance_transform(i,frame)
	var folded := frame * Transform3D(Basis(Vector3.BACK,flap),Vector3.ZERO)
	wings.set_instance_transform(i*2,folded)
	wings.set_instance_transform(i*2+1,frame*Transform3D(Basis(Vector3.BACK,PI-flap),Vector3.ZERO))
