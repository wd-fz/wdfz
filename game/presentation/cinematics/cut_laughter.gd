extends RefCounted
## A laugh travels along the real walls before the nearest relief leaves
## its surface. The four expressions use one copy of the campus smile mesh.
const GLAZE := preload("res://game/presentation/cinematics/smile_ceramic.gdshader")
const SOURCE := "res://assets/campus/fx/smile.glb"
const PLACES := [Vector2(.128,.374),Vector2(.865,.553),Vector2(.317,.532),Vector2(.708,.302)]
const STAGGER := [.179,.278,.361,.437]
const ROLL := [-.19,.27,.116,-.104]
var faces: Array[MeshInstance3D] = []
var homes: Array[Transform3D] = []
var nearest := 0
var looming := 0.
var laugh := 0.
var speaker := -1
var _fov_scale := 1.


func _init(parent: Node3D, stage: DeathStage) -> void:
	var mask := _centred(stage.low_detail)
	for i in PLACES.size():
		var part := MeshInstance3D.new()
		part.name = "Smile%d" % i
		part.mesh = mask
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var material := ShaderMaterial.new()
		material.shader = GLAZE
		material.set_shader_parameter("wear",i*.187)
		material.set_shader_parameter("plain",stage.low_detail)
		part.material_override = material
		part.extra_cull_margin = .29
		parent.add_child(part)
		faces.append(part)
		homes.append(Transform3D.IDENTITY)
	place(parent,stage)


## The original relief has a separate chin patch which cuts across
## the lip when it opens. Keep the lids, grin and teeth at their original
## offset on a single curved shell. Use surface data, never import indices.
static func _centred(low: bool) -> Mesh:
	var stock := load(SOURCE) as PackedScene
	if stock==null: return null
	var visual := stock.instantiate() as Node3D
	var parts := visual.find_children("*","MeshInstance3D",true,false)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var shape := SphereMesh.new()
	shape.radius = .61
	shape.height = 1.56
	shape.radial_segments = 36 if low else 66
	shape.rings = 22 if low else 46
	var shell := shape.get_mesh_arrays()
	var positions: PackedVector3Array = shell[Mesh.ARRAY_VERTEX]
	for v in positions:
		var side := absf(v.x)
		var taper := 1.-.19*smoothstep(.045,.71,-v.y)
		var at := Vector3(v.x*taper,v.y,v.z*.199)
		var ridge := 1.-smoothstep(0.,.088,side)
		var brow := 1.-smoothstep(.032,.135,absf(v.y-.272))
		var cheek := 1.-smoothstep(.06,.23,absf(side-.269))
		if v.z>0.:
			at.z += .052*ridge*(1.-smoothstep(.021,.257,absf(v.y+.042)))
			at.z -= .017*brow*cheek
			at.z += .012*cheek*(1.-smoothstep(.018,.119,absf(v.y-.078)))
		var value := .807-.19*brow*cheek-.23*smoothstep(.55,.8,-v.y)
		st.set_color(Color(value,value*.962,value*.928))
		st.add_vertex(at)
	for index in shell[Mesh.ARRAY_INDEX]: st.add_index(index)
	st.generate_normals()
	var data := st.commit_to_arrays()
	for part: MeshInstance3D in parts:
		for i in part.mesh.get_surface_count():
			_expression(data,part.mesh.surface_get_arrays(i))
	visual.free()
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
	return result


static func _expression(data: Array, arrays: Array) -> void:
	# SurfaceTool may merge coincident vertices along the shell seam
	# while generating normals. Index against the finished shell.
	var vertices: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
	var shades: PackedColorArray = data[Mesh.ARRAY_COLOR]
	var directions: PackedVector3Array = data[Mesh.ARRAY_NORMAL]
	var indices: PackedInt32Array = data[Mesh.ARRAY_INDEX]
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var triangles: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var kept := {}
	for j in points.size():
		var v := points[j]-Vector3.UP*1.72
		# Black relief includes the curled lids and the entire mouth. The
		# little tooth meshes sit just proud of its upper edge.
		var tooth := v.z>.127 and v.y<.006 and absf(v.x)<.39
		if not tooth and colors[j].r>.05: continue
		kept[j] = vertices.size()
		vertices.append(v)
		shades.append(colors[j])
		directions.append(normals[j])
	for i in range(0,triangles.size(),3):
		var a := triangles[i]
		var b := triangles[i+1]
		var c := triangles[i+2]
		if kept.has(a) and kept.has(b) and kept.has(c):
			indices.append(kept[a])
			indices.append(kept[b])
			indices.append(kept[c])
	data[Mesh.ARRAY_VERTEX] = vertices
	data[Mesh.ARRAY_COLOR] = shades
	data[Mesh.ARRAY_NORMAL] = directions
	data[Mesh.ARRAY_INDEX] = indices


func place(parent: Node3D, stage: DeathStage) -> void:
	var cam := stage.cam
	var size := cam.get_viewport().get_visible_rect().size
	var space := stage._player.get_world_3d().direct_space_state
	var world_to_set := parent.global_basis.orthonormalized().transposed()
	var best := INF
	_fov_scale = tan(deg_to_rad(stage._camera_fov)*.5)/.68
	for i in PLACES.size():
		var local := cam.project_local_ray_normal(size*PLACES[i])
		var ray := cam.global_basis*local
		# A studio set levels the captured pitch before the laugh starts.
		var direction := world_to_set*ray if stage.live_scene else Vector3(-local.x,local.y,-local.z)
		var normal := -direction
		var point := direction*(1.82+.086*i)
		if stage.live_scene:
			var origin := cam.global_position
			var query := PhysicsRayQueryParameters3D.create(origin,origin+ray*6.4,1,[stage._player.get_rid()])
			var hit := space.intersect_ray(query)
			if not hit.is_empty() and origin.distance_to(hit.position)>.18:
				point = parent.to_local(hit.position)
				normal = (world_to_set*(hit.normal as Vector3)).slerp(-direction,.44).normalized()
		var scale := point.z*_fov_scale*(.144 if i<2 else .111)
		point += normal*scale*.185
		var basis := Basis.looking_at(normal,Vector3.UP,true)*Basis(Vector3.BACK,ROLL[i])
		homes[i] = Transform3D(basis.scaled(Vector3.ONE*scale),point)
		if point.length_squared()<best:
			best = point.length_squared()
			nearest = i


func sample(t: float, calm: bool) -> void:
	speaker = -1
	var sync := smoothstep(.41,.555,t)
	var shut := smoothstep(.684,.716,t)
	looming = smoothstep(.609 if calm else .665,.739 if calm else .712,t)
	var open := smoothstep(.183,.58,t)
	var beat := (t-.175)*TAU*15.6
	laugh = (.5-.5*cos(beat))*open*(1.-shut)
	for i in faces.size():
		var part := faces[i]
		var hero := i==nearest
		var delay := float(STAGGER[i])
		if t>=delay: speaker = i
		var reveal := smoothstep(delay,delay+(.099 if calm else .063),t)
		if not hero: reveal *= 1.-shut
		part.visible = reveal>.001
		var pulse := .5-.5*cos(beat+.66*i*(1.-sync))
		var motion := pulse*open*(1.-shut)
		var gasp := .067+(.2+motion*.52)*open
		if hero: gasp = lerpf(gasp,.93+.067*sin(beat*.69),looming)
		var surface := part.material_override as ShaderMaterial
		surface.set_shader_parameter("opening",gasp)
		surface.set_shader_parameter("presence",reveal)
		var pose := homes[i]
		pose = pose.rotated_local(Vector3.RIGHT,(.081 if calm else .145)*motion)
		if hero:
			var up := smoothstep(.72,.87,t)
			var final := Transform3D(Basis.from_euler(Vector3(.029,PI-.045,.184-.072*up)),
				Vector3(-.008,.016,.405-.055*up))
			final.basis = final.basis.scaled(Vector3.ONE*(.245*_fov_scale))
			pose = pose.interpolate_with(final,looming)
		part.transform = pose
	if t>=.665: speaker = nearest


func target() -> Vector3:
	return faces[nearest].position
