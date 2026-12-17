extends RefCounted
## A bystander seen from behind. Keep the jacket and shoulders stationary,
## pivot the head at the actual rig joint and let the rim catch the gate light.
const Furniture := preload("res://game/presentation/cinematics/cut_furniture.gd")
const STATURE := 1.082
# Width, height, depth, lift at the corners, centre Y, reflected value.
# The first rings run from the unlit bottom of the hollow to its lip. The
# remaining rings continue over the temples and around the back of the skull.
const PROFILE := [
	[.0001,.0001, .072, .000,.009,.000],
	[.036, .025,  .053, .008,.006,.000],
	[.051, .036,  .011, .016,.003,.008],
	[.062, .043, -.032, .029,.000,.018],
	[.068, .048, -.067, .041,.000,.041],
	[.070, .050, -.083, .052,.001,.104],
	[.072, .052, -.094, .055,.002,.228],
	[.075, .056, -.100, .053,.002,.490],
	[.078, .062, -.101, .048,.003,.591],
	[.082, .074, -.099, .039,.007,.567],
	[.086, .094, -.092, .027,.011,.456],
	[.090, .109, -.076, .014,.015,.408],
	[.094, .120, -.050, .009,.017,.356],
	[.098, .127, -.010, .000,.020,.306],
	[.096, .123,  .027, .000,.022,.251],
	[.084, .109,  .066, .000,.026,.180],
	[.059, .085,  .089, .000,.028,.123],
	[.032, .043,  .103, .000,.029,.092],
	[.0001,.0001, .109, .000,.030,.060],
]
var actor := OtherworldFigure.make("person")
var head := Node3D.new()
var hollow := MeshInstance3D.new()
var pivot := Vector3.ZERO


func _init(parent: Node3D, low: bool) -> void:
	parent.add_child(actor)
	actor.name = "Passerby"
	actor.rotation.y = PI
	actor.scale = Vector3.ONE*STATURE
	actor.face.hide()
	FigureGait.sample_clip(actor.animation,"idle",.25)
	var rig := actor.find_child("Skeleton3D",true,false) as Skeleton3D
	pivot = Vector3(0,1.517,-.026)
	if rig!=null and rig.find_bone(&"Head")>=0:
		pivot = actor.to_local(rig.to_global(rig.get_bone_global_pose(rig.find_bone(&"Head")).origin))
	head.name = "Turn"
	head.position = pivot
	actor.add_child(head)
	hollow.name = "Hollow"
	hollow.mesh = _surface(48 if low else 80)
	var clay := Furniture.material()
	clay.albedo_color = Color("d1d6d4")
	clay.roughness = .78
	clay.metallic_specular = .089
	hollow.material_override = clay
	hollow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	head.add_child(hollow)
	# Retain only the hair from the close-up asset. No eye, jaw, teeth or
	# facial plane is drawn in or behind the aperture.
	var stock := HorrorKit.head({"mouth":"none","hair":true})
	var fringe := stock.find_child("Hair",true,false) as MeshInstance3D
	if fringe!=null and fringe.mesh!=null:
		var hair := MeshInstance3D.new()
		hair.name = "Fringe"
		hair.mesh = fringe.mesh
		if fringe.material_override!=null: hair.material_override = fringe.material_override
		hair.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		hair.position = Vector3(0,.009,.002)
		hair.scale = Vector3(1.13,1.036,1.07)
		head.add_child(hair)
	stock.free()


static func _surface(count: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in PROFILE.size():
		var ring: Array = PROFILE[j]
		for i in count:
			var angle := TAU*i/count
			var x := cos(angle)
			var y := sin(angle)
			var taper := 1.-.123*smoothstep(.06,.96,-y)
			var corner := pow(absf(x),3.5)
			var lip := smoothstep(2.,6.,j)*(1.-smoothstep(8.,13.,j))
			var v := Vector3(x*ring[0]*taper,
				ring[4]+y*ring[1]+(ring[3]+.009*lip)*corner+.003*x*lip,
				ring[2]+x*x*.023*lip)
			var value := float(ring[5])*(1.-.19*maxf(-y,0.)+.024*sin(7.*angle+j*.19))
			st.set_color(Color(value,value*.984,value*.923))
			st.add_vertex(v)
	for j in PROFILE.size()-1:
		for i in count:
			var a := j*count+i
			var b := j*count+(i+1)%count
			for index in [a,a+count,b,b,a+count,b+count]: st.add_index(index)
	st.generate_normals()
	return st.commit()


func sample(t: float) -> void:
	var listen := smoothstep(.127,.222,t)
	var turn := smoothstep(.176,.532,t)
	var recoil := smoothstep(.57,.728,t)
	var close := smoothstep(.701,.896,t)
	var z := lerpf(1.455,.95,smoothstep(.532,.627,t))
	z = lerpf(z,.189,close)
	actor.position = Vector3(.063*(1.-close),-.014-pivot.y*STATURE+.009*close,z)
	head.rotation = Vector3(.068*listen-.079*close,(PI+.349)*turn-.365*recoil,
		.112*listen-.225*turn+.146*close)


func target() -> Vector3:
	return actor.transform*head.position
