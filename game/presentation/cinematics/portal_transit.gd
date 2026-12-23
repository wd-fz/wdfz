extends RefCounted
## A camera-only continuation of the laboratory aperture. Positions are in
## metres along the ring's local -Z axis. No off-screen viewport or teleports.
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Detail.Parts
const LAYER := 1 << 15
const EXIT := 8.12
const GOLD := Color("ffe095")
const ICE := Color("a9fafa")
var stage := Node3D.new()
var pages: Array[Node3D] = []
var shell := MeshInstance3D.new()
var exit_rim: MeshInstance3D
var guides: StandardMaterial3D
var mask: int
var near: float
var far: float


func _init(rig: PortalDevice, cam: Camera3D) -> void:
	mask = cam.cull_mask
	near = cam.near
	far = cam.far
	stage.name = "Passage"
	stage.hide()
	rig._ring.add_child(stage)
	_iris(rig.field)
	_guides()
	_horizon()
	for item: GeometryInstance3D in stage.find_children("*","GeometryInstance3D",true,false):
		item.layers = LAYER
		item.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func radial(angle: float) -> Vector3:
	return Vector3(cos(angle),sin(angle),0.)


## A hole in the projected field reveals the desks beyond the last rib.
## Keep the mesh origin at the laboratory ring, just like the entrance.
func _iris(field: ShaderMaterial) -> void:
	# Start with a closed centre so changing the camera layer preserves
	# the projected vortex. Move just the inner vertices to uncover the
	# far room, leaving the origin and projection of the field fixed.
	var closed := PackedVector3Array()
	var opened := PackedVector3Array()
	var rim := Parts.new()
	var at := Vector3.FORWARD*EXIT
	for i in 96:
		var a := radial(TAU*i/96.)
		var b := radial(TAU*(i+1)/96.)
		for edge: Vector3 in [a*.91,b*.91,b*40.,b*40.,a*40.,a*.91]:
			closed.append(at if edge.length_squared()<1. else at+edge)
			opened.append(at+edge)
		Detail.stroke(rim,at+a*.914,at+b*.914,.031,GOLD)
		if i%4!=0:
			Detail.stroke(rim,at+a*.958,at+b*.958,.012,Color("fffcdf"))
	var surface := []
	surface.resize(Mesh.ARRAY_MAX)
	var target := surface.duplicate()
	surface[Mesh.ARRAY_VERTEX] = closed
	target[Mesh.ARRAY_VERTEX] = opened
	var iris := ArrayMesh.new()
	iris.add_blend_shape("Aperture")
	iris.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
	iris.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,surface,[target])
	shell.mesh = iris
	RenderMaterials.set_override(shell,field)
	stage.add_child(shell)
	exit_rim = Detail.mount(stage,rim,"ExitRim",true)


func _guides() -> void:
	var kit := Parts.new()
	for i in 8:
		var depth := .77+i*.925
		var radius := .49+.048*depth
		var z := Vector3.FORWARD*depth
		for j in 48:
			var a := TAU*j/48.-.81*depth
			var v := radial(a)
			var start := z+v*radius
			var tint := Color("76cddc") if j%24<17 else GOLD
			if j%24<14 or j%24>=20:
				Detail.stroke(kit,start,z+radial(a+TAU/48.)*radius,.005,tint)
			if j%6==0:
				Detail.stroke(kit,start,start-v*.031,.008,tint)
				Detail.stroke(kit,start,start+Vector3.FORWARD*.19,.007,tint)
		for j in 14:
			var angle := i*3.71+j*2.4
			var offset := radial(angle)*(radius-.035*(j%6))
			var start := z+offset+Vector3.FORWARD*(j*.038)
			Detail.stroke(kit,start,start+Vector3.FORWARD*(.054+.074*(j%5)),.003,GOLD if j%3==0 else ICE)
	var rails := Detail.mount(stage,kit,"GuideRails",true)
	guides = rails.material_override
	guides.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	# The ruled sheets keep their size as they pass, so they give a much
	# stronger depth cue than streaks printed on the wall.
	for i in 6:
		var page := Parts.new()
		page.part(Vector3.ZERO,Vector3(.135,.191,.002),Color("fff2cd") if i%2==0 else Color("cce9fa"))
		for j in 9:
			page.part(Vector3(0,.044-j*.014,.0013),Vector3(.109,.0018,.0005),Color("7298a6"))
		page.part(Vector3(-.018,.065,.0013),Vector3(.075,.007,.0005),Detail.INK)
		page.part(Vector3(-.042,0,.0014),Vector3(.002,.169,.0006),Color("d46c4c"))
		for j in 3:
			page.part(Vector3(-.061,.063-j*.063,.0015),Vector3(.006,.006,.001),Detail.INK)
		pages.append(Detail.mount(stage,page,"Sheet",true))


func _horizon() -> void:
	var kit := Parts.new()
	var wood := Color("885337")
	var frame := Color("523a33")
	var shade := Color("373438")
	kit.part(Vector3(0,0,-12.4),Vector3(10,7,.12),Color("efb675"))
	kit.part(Vector3(0,-1.05,-10.69),Vector3(10,.07,4.94),Color("ba7b52"))
	kit.part(Vector3(0,-.63,-12.21),Vector3(10,.84,.1),wood)
	for i in range(-4,5):
		var x := i*.82
		for j in 4:
			kit.part(Vector3(x,.016+.415*j,-12.24),Vector3(.81,.416,.03),
				[Color("ffca85"),Color("ffe4a0"),Color("fff5cb"),Color("fff9e4")][j])
		kit.part(Vector3(x-.41,.637,-12.165),Vector3(.042,1.74,.06),frame)
		for j in 3:
			kit.part(Vector3(x,1.38-.085*j,-12.11),Vector3(.822,.052,.052),Color("c48551"))
		# A distant roofline and the lit edge of a water tank.
		var roof := -.028+.082*sin(1.62*i)
		kit.part(Vector3(x,roof-.12,-12.19),Vector3(.819,.24,.035),Color("916965"))
		kit.part(Vector3(x,roof,-12.189),Vector3(.82,.018,.043),Color("ffb455"))
		for j in 5:
			kit.part(Vector3(x-.35+.161*j,roof-.082,-12.167),Vector3(.097,.072,.009),Color("463c51"))
		if i%3==1:
			kit.part(Vector3(x-.18,roof+.05,-12.188),Vector3(.19,.1,.026),frame)
			kit.part(Vector3(x-.18,roof+.13,-12.188),Vector3(.009,.17,.017),frame)
	for side: float in [-1.,1.]:
		kit.part(Vector3(3.685*side,.637,-12.153),Vector3(.072,1.74,.085),frame)
		kit.part(Vector3(4.306*side,.637,-12.194),Vector3(1.2,3.6,.046),wood)
	for y: float in [-.211,.602,1.48]:
		kit.part(Vector3(0,y,-12.12),Vector3(7.44,.051,.084),frame)
	for row in 3:
		for col in [-2,-1,1,2]:
			var pos := Vector3(col*.85,-.31,-9.57-row*.94)
			kit.part(pos,Vector3(.69,.057,.44),Color("f8b961"))
			kit.part(pos+Vector3.DOWN*.104,Vector3(.65,.16,.4),wood)
			kit.part(pos+Vector3(0,-.126,.206),Vector3(.574,.078,.018),shade)
			for side: float in [-1.,1.]:
				for z: float in [-.154,.154]:
					kit.part(pos+Vector3(.27*side,-.38,z),Vector3(.029,.69,.029),shade)
				kit.part(pos+Vector3(.27*side,-.55,0),Vector3(.02,.02,.33),frame)
				kit.part(pos+Vector3(.206*side,-.316,.423),Vector3(.033,.75,.038),shade)
			kit.part(pos+Vector3(0,.018,.42),Vector3(.49,.119,.046),wood)
			kit.part(pos+Vector3(-.086,.05,.02),Vector3(.28,.035,.18),Color("ffdfa4"),Vector3(0,.21*col,0))
			kit.part(pos+Vector3(.106,.048,.02),Vector3(.012,.015,.171),wood,Vector3(0,-.24,0))
			kit.part(pos+Vector3(.0,-.305,.441),Vector3(.46,.035,.378),wood)
			for i in 3:
				kit.part(pos+Vector3(-.18+.04*i,-.124+.018*i,.219),Vector3(.17,.013,.057),GOLD)
	var room := Detail.mount(stage,kit,"SunlitDesks",true)
	var light := ShaderMaterial.new()
	light.shader = preload("res://game/presentation/cinematics/portal_sun.gdshader")
	RenderMaterials.set_override(room,light)


func sample(cam: Camera3D, t: float, distance: float, quiet: bool) -> void:
	# Switch only once the aperture covers even the corners of the frame.
	var aspect := cam.get_viewport().get_visible_rect().size.aspect()
	var inside := distance < minf(.16,.42/(tan(deg_to_rad(cam.fov)*.5)*sqrt(1.+aspect*aspect)))
	if not inside:
		release(cam)
		if t>8.5: cam.near = minf(near,.018)
		return
	stage.show()
	cam.cull_mask = LAYER
	cam.near = .018
	cam.far = maxf(far,24.)
	# Both transitions are tied to the eye crossing the lip, including on
	# a direct seek. The rim recedes at the same rate as the opening.
	var aperture := smoothstep(.0,1.38,-distance)
	shell.set_blend_shape_value(0,aperture)
	exit_rim.visible = aperture>.01
	exit_rim.scale = Vector3(maxf(.01,aperture),maxf(.01,aperture),1.)
	guides.albedo_color.a = smoothstep(.0,.97,-distance)
	var spin := .0 if quiet else (t-9.6)
	for i in pages.size():
		var a := i*2.59+.44+spin*.86
		var page := pages[i]
		page.position = radial(a)*(.33+.037*i)+Vector3.FORWARD*(.96+i*1.163)
		page.rotation = Vector3(.61*sin(a+spin),.89*cos(a+spin*2.),a-.51+spin)
		page.scale = Vector3.ONE*maxf(.01,smoothstep(9.596,9.716,t))


func release(cam: Camera3D) -> void:
	if is_instance_valid(stage): stage.hide()
	if is_instance_valid(cam):
		cam.cull_mask = mask
		cam.near = near
		cam.far = far
