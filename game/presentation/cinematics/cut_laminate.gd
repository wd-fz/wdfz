extends RefCounted
## The cockpit glass is a curved grid, not a flat overlay. Read its UVs once,
## then project each crack and wiper joint onto the same pair of triangles.
const SIZE := Vector2(1.418,.688)
const PIVOT := Vector2(.621,.012)
const COATING := preload("res://game/presentation/cinematics/glass_rain.gdshader")
const FRACTURE := preload("res://game/presentation/cinematics/glass_cracks.gdshader")
var film := ShaderMaterial.new()
var split := ShaderMaterial.new()
var paths: MeshInstance3D
var drops := MeshInstance3D.new()
var root := Node3D.new()
var blade: Array[MeshInstance3D] = []
var columns := 0
var rows := 0
var grid := PackedVector3Array()
var origin := Vector2.ZERO
var reduced := false
var _rng := RandomNumberGenerator.new()
var _st: SurfaceTool


func _init(parent: Node3D, sheet: MeshInstance3D, chase: bool, low: bool, gentle: bool, breakable := true) -> void:
	root.name = "LaminatedGlass"
	parent.add_child(root)
	reduced = gentle
	var data := sheet.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = data[Mesh.ARRAY_TEX_UV]
	var step := Vector2.ONE
	for p: Vector2 in uv:
		if p.x>0.: step.x=minf(p.x,step.x)
		if p.y>0.: step.y=minf(p.y,step.y)
	columns = roundi(1./step.x)
	rows = roundi(1./step.y)
	grid.resize((columns+1)*(rows+1))
	for i in uv.size():
		grid[roundi(uv[i].x*columns)*(rows+1)+roundi(uv[i].y*rows)] = points[i]
	origin = Vector2(.254,.48) if chase else Vector2(.412,.46)
	_rng.seed = 6653 if chase else 6171
	film.shader = COATING
	film.render_priority = 2
	film.set_shader_parameter("pivot",PIVOT)
	film.set_shader_parameter("dimensions",SIZE)
	film.set_shader_parameter("impact",origin)
	film.set_shader_parameter("light_rain",not chase)
	film.set_shader_parameter("simple",low)
	_attach(drops,"MistedSheet",sheet.mesh,film)
	drops.position.z = .0015
	if breakable:
		paths = MeshInstance3D.new()
		split.shader = FRACTURE
		split.render_priority = 3
		_attach(paths,"Delamination",_fracture(low),split)
	var rubber := StandardMaterial3D.new()
	rubber.albedo_color = Color("11181d")
	rubber.roughness = .64
	rubber.metallic_specular = .34
	var arm := rubber.duplicate() as StandardMaterial3D
	arm.albedo_color = Color("404b50")
	arm.metallic = .38
	var shape := BoxMesh.new()
	for i in 13:
		var part := MeshInstance3D.new()
		_attach(part,"Blade%d"%i,shape,arm if i<5 else rubber)
		blade.append(part)


func _attach(instance: MeshInstance3D, label: String, model: Mesh, mat: Material) -> void:
	instance.name = label
	instance.mesh = model
	instance.material_override = mat
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(instance)


func at(uv: Vector2) -> Vector3:
	var p := uv.clamp(Vector2.ZERO,Vector2.ONE)*Vector2(columns,rows)
	var x := mini(floori(p.x),columns-1)
	var y := mini(floori(p.y),rows-1)
	var i := x*(rows+1)+y
	var a := p.x-x
	var b := p.y-y
	# Same diagonal as CarChaseView.CABIN._panel().
	return grid[i]*(1.-maxf(a,b)) + grid[i+rows+2]*minf(a,b) + (
		grid[i+rows+1]*(a-b) if a>b else grid[i+1]*(b-a))


func _shard(a: Vector2, b: Vector2, thickness: float, age: float, next_age: float, hue: float) -> void:
	var tangent := ((b-a)*SIZE).normalized()
	if tangent.is_zero_approx(): return
	var across := tangent.orthogonal()*thickness/SIZE
	var start := at(a)+Vector3.BACK*.0034
	var end := at(b)+Vector3.BACK*.0034
	var offset := at(a+across)-at(a)
	var points := [start-offset,start+offset,end+offset*.9,end-offset*.9]
	var uvs := [Vector2(0,age),Vector2(1,age),Vector2(1,next_age),Vector2(0,next_age)]
	_st.set_color(Color(hue,clampf(thickness/.004,.13,1.),0.,1.))
	for i in [0,1,2,0,2,3]:
		_st.set_uv(uvs[i])
		_st.add_vertex(points[i])


func _fracture(low: bool) -> ArrayMesh:
	_st = SurfaceTool.new()
	_st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count := 13 if low else 17
	var spokes: Array[PackedVector2Array] = []
	var rect := Rect2(.011,.015,.978,.97)
	for j in count:
		var spoke := PackedVector2Array([origin])
		var angle := TAU*(float(j)+_rng.randf_range(-.34,.34))/count
		var chain := angle
		var point := origin
		var width := _rng.randf_range(.002,.0043)
		var delay := _rng.randf_range(0.,.165)
		var segments := 24 if j%3!=1 else 9
		for k in segments:
			chain = lerp_angle(chain,angle,.45)+_rng.randf_range(-.29,.29)
			var onward := Vector2.from_angle(chain)
			var step := _rng.randf_range(.015,.044)*minf(1.,.32+.20*k)
			var next := point + onward*step/SIZE
			var age := delay+k*.026
			var hue := _rng.randf_range(.34,1.)
			var size := width*(1.-.63*k/segments)
			_shard(point,next,size,age,age+.027,hue)
			if not rect.has_point(next): break
			if k>=2 and _rng.randf()<(.16 if low else .37):
				var twig := next
				var turn := chain+_rng.randf_range(.46,1.37)*(-1. if _rng.randi()%2==0 else 1.)
				for l in _rng.randi_range(1,4):
					turn += _rng.randf_range(-.32,.32)
					var tip := twig+Vector2.from_angle(turn)*_rng.randf_range(.008,.032)/SIZE
					var bud := age+.027+l*.022
					_shard(twig,tip,maxf(.0012,size*.57),bud,bud+.023,hue*.65)
					if not rect.has_point(tip): break
					twig = tip
			spoke.append(next)
			point = next
		spokes.append(spoke)
	# Join select adjacent spokes. They follow the actual jagged paths
	# rather than forming a second, perfectly concentric spider web.
	for j in count:
		var spoke := spokes[j]
		var neighbor := spokes[(j+1)%count]
		for k in [1,2,3,5,8]:
			if k>=mini(spoke.size(),neighbor.size()) or _rng.randf()>.78-k*.065: continue
			var a := spoke[k]
			var b := neighbor[k]
			var joint := a.lerp(b,.47).lerp(origin,_rng.randf_range(-.18,.19))
			var age: float = .18+.048*k
			_shard(a,joint,.0014,age,age+.037,.74)
			_shard(joint,b,.0015,age+.037,age+.075,.57)
	_st.index()
	var mesh := _st.commit()
	_st = null
	return mesh


func _span(i: int, from: Vector2, to: Vector2, width: float, depth: float, lift: float) -> void:
	var a := at(from)
	var b := at(to)
	var part := blade[i]
	var axis := Basis.looking_at((b-a).normalized(),Vector3.BACK)
	var size := Vector3(width,depth,(b-a).length()+.0012)
	part.transform = Transform3D(axis.scaled_local(size),(a+b)*.5+Vector3.FORWARD*lift)


func sample(t: float, contact: float, hazard: float) -> void:
	var burst := smoothstep(contact,contact+(.245 if reduced else .142),t)
	var move := smoothstep(contact+.045,contact+.316,t)
	paths.visible = burst>0.
	split.set_shader_parameter("spread",burst)
	split.set_shader_parameter("amber",hazard)
	film.set_shader_parameter("spread",burst)
	film.set_shader_parameter("amber",hazard)
	sweep(t,move,smoothstep(contact+.27,1.,t))


## A full outward and return stroke on the same curved windscreen.
func sweep(t: float, move: float, rewet: float) -> void:
	var wipe := sin(PI*move)
	var angle := .091+1.671*wipe
	var axis := Vector2(-cos(angle),sin(angle))
	var bend := Vector2(axis.y,-axis.x)
	for i in 5:
		var start := i*.084
		var end := start+.084
		_span(i,PIVOT+(axis*start+bend*.032*sin(i*PI/5.))/SIZE,
			PIVOT+(axis*end+bend*.032*sin((i+1)*PI/5.))/SIZE,.014,.011,.021)
	for i in 8:
		var start := .188+i*.057
		_span(i+5,PIVOT+axis*start/SIZE,PIVOT+axis*(start+.057)/SIZE,.016,.012,.009)
	film.set_shader_parameter("phase",t)
	film.set_shader_parameter("blade_angle",angle)
	film.set_shader_parameter("swept_to",angle if move<.5 else 1.762)
	film.set_shader_parameter("rewet",rewet)
