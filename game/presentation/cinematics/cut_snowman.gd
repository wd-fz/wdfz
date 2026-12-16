extends RefCounted
## Preserve the two snowballs and their irregular profile. A cinematic
## surface on this particular instance adds the hollows and powdered lip.
const SURFACE := preload("res://game/presentation/cinematics/snow_surface.gdshader")
const Flurry := preload("res://game/presentation/cinematics/cut_flurry.gd")
var figure := SnowmanFigure.new()
var head: MeshInstance3D
var body: MeshInstance3D
var bank := MeshInstance3D.new()
var snow: Flurry
var pitch := 0.
var tilt := 0.
var near := 0.
var dim := 0.
var elapsed := 0.


func _init(parent: Node3D, stage: DeathStage) -> void:
	parent.add_child(figure)
	figure.name = "Soot"
	for ball: MeshInstance3D in figure.get_children():
		var top: bool = ball.material_override.get_shader_parameter("head")
		if top: head = ball
		else: body = ball
		var ice := ShaderMaterial.new()
		ice.shader = SURFACE
		ice.set_shader_parameter("face",top)
		ice.set_shader_parameter("plain",stage.low_detail)
		ball.mesh = _packed(top,stage.low_detail)
		ball.material_override = ice
		ball.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var ice_sheet := ShaderMaterial.new()
	ice_sheet.shader = SURFACE
	ice_sheet.set_shader_parameter("drift",true)
	ice_sheet.set_shader_parameter("plain",stage.low_detail)
	bank.mesh = _drift(stage.low_detail)
	bank.material_override = ice_sheet
	bank.name = "UnbrokenDrift"
	bank.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(bank)
	snow = Flurry.new(parent,stage)
	sample(0.,stage.shk,stage.reduced_flash)


## One bank, with a compressed hollow beneath the lower ball and a
## thin, scalloped perimeter. Keep the top continuous across the seam.
static func _drift(low: bool) -> ArrayMesh:
	var sector := 48 if low else 96
	var rings := 9 if low else 16
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_color(Color.WHITE)
	surface.set_uv(Vector2(.5,.5))
	surface.add_vertex(Vector3.ZERO)
	for k in rings:
		var f := float(k+1)/rings
		for j in sector:
			var a := TAU*j/sector
			var r := f*(1.+f*(.041*sin(5.*a)+.055*sin(8.*a+1.)+.026*sin(14.*a)))
			var x := .729*r*sin(a)
			var z := .502*r*cos(a)
			var swell := .072+.017*sin(x*16.+z*10.)+.008*cos(z*54.-x*18.)
			var lip := smoothstep(.14,.47,r)*(1.-smoothstep(.53,1.,f))
			var y := .017+swell*lip-.027*smoothstep(.73,1.,f)
			surface.set_color(Color(1.,1.,1.,1.-smoothstep(.708,.998,f)))
			surface.set_uv(Vector2(x+.5,z+.5))
			surface.add_vertex(Vector3(x,y,z))
			var at := 1+sector*k+j
			var after := 1+sector*k+(j+1)%sector
			surface.add_index(0 if k==0 else at-sector)
			surface.add_index(after)
			surface.add_index(at)
			if k>0:
				surface.add_index(at-sector)
				surface.add_index(after-sector)
				surface.add_index(after)
	surface.generate_normals()
	return surface.commit()


static func _packed(top: bool, low: bool) -> ArrayMesh:
	var ball := SphereMesh.new()
	ball.radial_segments = (64 if low else 128) if top else (32 if low else 52)
	ball.rings = ball.radial_segments*2/3
	var stock := ball.get_mesh_arrays()
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for v: Vector3 in stock[Mesh.ARRAY_VERTEX]:
		var lump := sin(v.x*22.+v.y*7.)*sin(v.z*19.-v.y*16.)
		var p := v*(1.+.045*lump+.025*sin(v.y*45.+v.z*8.))
		var crust := sin(p.y*68.-p.x*21.)*sin(v.z*87.+v.x*43.)
		p += v*.012*crust
		if top and v.z<-.129:
			var left := Vector2(v.x+.19,(v.y-.045)*.83).length()
			var right := Vector2(v.x-.19,(v.y-.075)*.85).length()
			var mouth := Vector2((v.x-.025)*.80,(v.y+.23)*1.7).length()
			var d := minf(left,right)+.007*crust
			var dip := .137*(1.-smoothstep(.029,.169,d))
			var lip := .018*(1.-smoothstep(.001,.049,absf(d-.153)))
			dip += .056*(1.-smoothstep(.019,.136,mouth))
			p.z += (dip-lip)*(1.-smoothstep(-.31,-.129,v.z))
		if not top: p.y = maxf(-.47,p.y)
		surface.set_uv(Vector2(v.x+.5,v.y+.5))
		surface.add_vertex(p)
	for index in stock[Mesh.ARRAY_INDEX]: surface.add_index(index)
	surface.generate_normals()
	return surface.commit()


func sample(t: float, motion: float, calm: bool) -> void:
	elapsed = 5.2*t
	var drift := smoothstep(.146,.383,t)
	var approach := smoothstep(.391,.675,t)
	near = smoothstep(.628 if calm else .697,.867,t)
	dim = smoothstep(.829,.975,t)
	var pause := smoothstep(.296,.417,t)*(1.-smoothstep(.606,.7,t))
	# With a locked camera, leave enough room below the snow for the
	# first caption. Only the figure moves, on the same approach curve.
	var fixed := 1.-minf(motion,1.)
	var depth := 1.938-.469*drift-.804*approach-.304*near+.241*fixed*(1.-drift)
	var x := (.154+.416*fixed)*(1.-drift)-.038*pause+.104*near
	var level := -.691+.595*fixed+.026*drift
	level = lerpf(level,-.052,approach)
	level = lerpf(level,-.039,near)
	var centre := Vector3(x,level,depth)
	figure.position = centre-head.position
	head.rotation = Vector3(-.076*(1.-approach),.126*(1.-drift)-.027*near,-.061+.113*pause-.062*near)
	bank.position = figure.position-Vector3.UP*.015
	bank.visible = t<.65
	pitch = -.387-.066*drift+.338*approach+.107*near
	tilt = .026*pause
	var fog := smoothstep(.412,.46,t)*(1.-smoothstep(.476,.568,t))
	var breath := .46*fog+.265*smoothstep(.681,.834,t)
	snow.sample(elapsed,(.68+.29*drift)*(1.-smoothstep(.49,.826,t)),.72 if calm else 1.14,
		smoothstep(.09,.79,t),breath,dim)


func target() -> Vector3:
	return figure.position+head.position
