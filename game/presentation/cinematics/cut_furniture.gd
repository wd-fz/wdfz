extends RefCounted
## Small, collision-free inserts. Bake the parts into a single vertex-coloured
## surface so a row of seats shares one mesh, including the seams and hardware.
const FRAME := Color("384844")
const WOOD := Color("ad8961")
const EDGE := Color("765c43")
const RUBBER := Color("252d2f")
var _st := SurfaceTool.new()
var _cube: Array
var _sphere: Array


func _init() -> void:
	_st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_cube = BoxMesh.new().get_mesh_arrays()
	var sphere := SphereMesh.new()
	sphere.radial_segments = 10
	sphere.rings = 5
	sphere.radius = .5
	sphere.height = 1.
	_sphere = sphere.get_mesh_arrays()


func part(at: Vector3, size: Vector3, tint: Color, turn: Vector3 = Vector3.ZERO, round_part := false) -> void:
	var arrays := _sphere if round_part else _cube
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var rot := Basis.from_euler(turn)
	_st.set_color(tint)
	for i in arrays[Mesh.ARRAY_INDEX]:
		_st.set_normal(rot*(normals[i]/size).normalized())
		_st.add_vertex(at+rot*(points[i]*size))


## Add a capped cylinder or taper to the same static surface.
func spindle(a: Vector3, b: Vector3, lower: float, upper: float, tint: Color, sides := 16) -> void:
	var tube := CylinderMesh.new()
	tube.bottom_radius = lower
	tube.top_radius = upper
	tube.height = a.distance_to(b)
	tube.radial_segments = sides
	tube.rings = 0
	var arrays := tube.get_mesh_arrays()
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var turn := Quaternion(Vector3.UP,(b-a).normalized())
	var center := (a+b)*.5
	_st.set_color(tint)
	for i in arrays[Mesh.ARRAY_INDEX]:
		_st.set_normal(turn*normals[i])
		_st.add_vertex(center+turn*points[i])


func finish() -> ArrayMesh:
	_st.index()
	return _st.commit()


static func material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.roughness = .79
	mat.metallic_specular = .22
	return mat


static func desk(with_chair: bool) -> ArrayMesh:
	var kit := new()
	# Floor at -1.60, work surface at .78 m and seat pan at .43 m.
	kit.part(Vector3(0,-.845,0),Vector3(.85,.041,.52),WOOD)
	kit.part(Vector3(0,-.871,0),Vector3(.84,.014,.515),EDGE)
	kit.part(Vector3(0,-.99,.014),Vector3(.73,.017,.42),FRAME)
	kit.part(Vector3(0,-.93,.218),Vector3(.73,.113,.018),FRAME)
	for side in [-1,1]:
		kit.part(Vector3(side*.36,-.93,.014),Vector3(.017,.113,.42),FRAME)
		for z in [-.18,.18]:
			kit.part(Vector3(side*.34,-1.29,z),Vector3(.031,.60,.031),FRAME)
			kit.part(Vector3(side*.34,-1.58,z),Vector3(.036,.04,.036),RUBBER)
		kit.part(Vector3(side*.34,-1.39,0),Vector3(.021,.021,.38),FRAME)
	# Exercise sheet, ruled answers, margin and one short pencil.
	kit.part(Vector3(.047,-.822,-.03),Vector3(.29,.003,.36),Color("cfccba"))
	for i in 8:
		kit.part(Vector3(.06,-.820,-.16+i*.035),Vector3(.195,.0008,.0016),Color("858d87"))
	kit.part(Vector3(.162,-.820,-.03),Vector3(.002,.001,.31),Color("b66e5c"))
	kit.part(Vector3(-.17,-.818,-.019),Vector3(.008,.009,.169),Color("c48a40"),Vector3(0,-.2,0))
	if with_chair:
		kit.part(Vector3(0,-1.187,-.75),Vector3(.41,.034,.38),EDGE)
		kit.part(Vector3(0,-.912,-.987),Vector3(.41,.148,.024),WOOD,Vector3(-.09,0,0))
		for side in [-1,1]:
			kit.part(Vector3(.159*side,-1.24,-.949),Vector3(.022,.683,.022),FRAME,Vector3(-.07,0,0))
			kit.part(Vector3(.159*side,-1.39,-.61),Vector3(.022,.42,.022),FRAME)
			kit.part(Vector3(.159*side,-.914,-1.002),Vector3(.014,.014,.005),FRAME)
			kit.part(Vector3(.159*side,-1.47,-.772),Vector3(.019,.019,.328),FRAME)
	return kit.finish()


static func meal() -> ArrayMesh:
	var kit := new()
	# Rolled stainless edges, three wells and a narrow rest for the chopsticks.
	var steel := Color("909995")
	var lip := Color("bbc0ba")
	kit.part(Vector3(0,.004,0),Vector3(.417,.008,.296),Color("666f70"))
	for side in [-1,1]:
		kit.part(Vector3(0,.018,side*.145),Vector3(.416,.025,.009),steel)
		kit.part(Vector3(0,.031,side*.145),Vector3(.415,.004,.012),lip)
		kit.part(Vector3(side*.204,.018,0),Vector3(.009,.025,.298),steel)
		kit.part(Vector3(side*.204,.031,0),Vector3(.012,.004,.293),lip)
	kit.part(Vector3(.005,.019,.023),Vector3(.009,.022,.238),steel)
	kit.part(Vector3(.105,.019,.016),Vector3(.19,.022,.009),steel)
	kit.part(Vector3(0,.017,-.096),Vector3(.398,.019,.008),steel)
	kit.part(Vector3(-.098,.014,.025),Vector3(.161,.074,.197),Color("beb89f"),Vector3.ZERO,true)
	for i in 24:
		var u := i*2.4
		var r := sqrt(i/24.)
		kit.part(Vector3(-.098+.069*cos(u)*r,.051-.015*r*r,.025+.082*sin(u)*r),
			Vector3(.014,.008,.026),Color("d2cbb3"),Vector3(0,u,0),true)
	for i in 9:
		kit.part(Vector3(.052+i%3*.05,.021+.008*sin(i),.077+.021*cos(i*2.4)),
			Vector3(.056,.026,.043),Color("4f6237").lightened((i%3)*.054),Vector3(.27,i*.89,.24),true)
	for i in 5:
		kit.part(Vector3(.045+.03*i,.022,-.041+.014*sin(i*1.4)),Vector3(.033,.029,.035),
			Color("88512c").darkened(.07*(i%3)),Vector3(.11,i*.46,.23))
	for i in 2:
		kit.part(Vector3(-.016,.014,-.123+i*.012),Vector3(.29,.009,.009),Color("b79763"))
		kit.part(Vector3(-.126,.014,-.123+i*.012),Vector3(.017,.0095,.0095),Color("632d22"))
	return kit.finish()


## Common vertex-colour material on both faces, so the player can
## recognise the same stationery after the water has gone overhead.
static func exercise_book() -> ArrayMesh:
	var book := new()
	book.part(Vector3.ZERO,Vector3(.203,.008,.277),Color("dfdccb"))
	for sign_y: float in [-1.,1.]:
		book.part(Vector3(0,.0042*sign_y,0),Vector3(.211,.001,.285),Color("72a39c"))
		book.part(Vector3(.013,.005*sign_y,-.048),Vector3(.135,.0009,.067),Color("ece2c2"))
		for j in 3:
			book.part(Vector3(.011,.0056*sign_y,-.063+j*.018),Vector3(.106,.0006,.003),Color("705d4f"))
	book.part(Vector3(-.099,0,0),Vector3(.014,.011,.285),Color("3b726e"))
	return book.finish()


static func pencil_case() -> ArrayMesh:
	var pouch := new()
	var denim := Color("475473")
	pouch.part(Vector3.ZERO,Vector3(.249,.064,.092),denim,Vector3.ZERO,true)
	pouch.part(Vector3(0,.001,0),Vector3(.187,.042,.067),denim)
	pouch.part(Vector3(0,.025,0),Vector3(.181,.009,.009),Color("dcd1b9"))
	pouch.part(Vector3(-.08,.034,.01),Vector3(.018,.004,.029),Color("ab8957"),Vector3(-.31,.12,0))
	pouch.part(Vector3(.044,.002,.035),Vector3(.048,.018,.005),Color("d99461"))
	return pouch.finish()
