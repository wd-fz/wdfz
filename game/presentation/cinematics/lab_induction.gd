extends RefCounted
## Powered only during the shot. A mechanical meter reads the rail charge;
## loose fibres arc in from the laboratory, then disappear through the aperture.
const Props := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Props.Parts
const BRONZE := Color("a4693a")
const CERAMIC := Color("dadbc8")
const BLUE := Color("a3eeea")
var dial := Node3D.new()
var flux := MultiMesh.new()
var amber: OmniLight3D
var steady := false
var device: PortalDevice


func _init(rig: PortalDevice, quiet: bool) -> void:
	device = rig
	steady = quiet
	rig.shake = not quiet
	var band := Parts.new()
	for i in 72:
		var a := TAU*i/72
		var radial := Vector3(cos(a),sin(a),0)
		var major := i%6==0
		band.part(radial*.62+Vector3.BACK*.044,Vector3(.056 if major else .022,.008,.009),
			CERAMIC if major else BRONZE,Vector3(0,0,a))
		if major:
			band.spindle(radial*.62+Vector3.BACK*.048,radial*.62+Vector3.BACK*.065,.013,.011,Props.STEEL,6)
	Props.mount(rig._ring,band,"Vernier",false,.22)
	var meters := Parts.new()
	for side: float in [-1.,1.]:
		meters.part(Vector3(.483*side,.928,.172),Vector3(.067,.038,.115),Props.INK)
		var path := PackedVector3Array()
		for j in 15:
			var point := j/14.
			path.append(Vector3(side*(.676-.21*sin(point*PI*.5)),1.31-.31*point-.102*sin(point*PI),
				.02+.143*point))
		Props.tube(meters,path,.009,BRONZE if side>0 else Props.INK)
		for j in 4:
			meters.part(Vector3(.66*side,1.405+.032*j,.031),Vector3(.068,.012,.029),BRONZE)
	var origin := Vector3(.0,1.01,.258)
	meters.part(origin,Vector3(.314,.167,.064),Props.INK)
	meters.part(origin+Vector3.BACK*.033,Vector3(.273,.139,.004),CERAMIC)
	dial.position = origin+Vector3(0,-.058,.04)
	for i in 25:
		var angle := (i/24.-.5)*1.98
		var dir := Vector3(sin(angle),cos(angle),0)
		meters.part(dial.position+dir*.118,Vector3(.003,.009 if i%4 else .023,.004),Props.INK,Vector3(0,0,-angle))
	Props.mount(rig,meters,"InductionMeter",false,.25)
	rig.add_child(dial)
	var needle := Parts.new()
	needle.part(Vector3(0,.054,.008),Vector3(.005,.109,.002),Color("8a1f14"))
	needle.spindle(Vector3.ZERO,Vector3(0,0,.014),.013,.013,Props.INK)
	Props.mount(dial,needle,"Pointer",true)
	amber = Props.point(rig,Vector3(-.542,1.183,.48),Color("ff9f4e"),1.96,0.)
	# A single batched draw for the arc. Density is the only preset difference.
	var dust := MultiMeshInstance3D.new()
	dust.name = "Induction"
	rig._ring.add_child(dust)
	var chip := BoxMesh.new()
	chip.size = Vector3(.01,.006,.018)
	chip.material = PortalDevice.bas(BLUE)
	flux.transform_format = MultiMesh.TRANSFORM_3D
	flux.mesh = chip
	flux.instance_count = 28 if CampusData.tier<=1 else 64
	dust.multimesh = flux
	dust.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func sample(seconds: float) -> void:
	# PortalDevice also serves interactive play. Here it must be seekable.
	device.t = seconds
	device.tick(0.)
	for i in device._layers.size():
		device._layers[i].rotation.z = seconds*device._layer_spin[i]
	var power := smoothstep(.12,2.83,seconds)
	dial.rotation.z = .96-1.89*power+.034*sin(seconds*19)*power*(0. if steady else 1.)
	amber.light_energy = .24+1.52*power*(1.-smoothstep(2.6,4.11,seconds))
	var count := flux.instance_count
	var density := smoothstep(.38,2.93,seconds)*(1.-smoothstep(9.27,10.38,seconds))
	flux.visible_instance_count = count if density>.001 else 0
	for i in flux.visible_instance_count:
		var u := fposmod(.618034*i+seconds*(.21+.037*(i%7)),1.)
		var a := 2.39996*i+2.65*u*u+seconds*.51
		var r := lerpf(.98+.08*(i%5),.032,u)
		var at := Vector3(cos(a)*r,sin(a)*r,.14+.36*(1.-u)+.09*sin(a))
		var width := maxf(.002,density*sin(PI*u)*(.86+.14*(i%3)))
		var basis := Basis.from_euler(Vector3(.2,1.21,a+1.15)).scaled(Vector3.ONE*width)
		flux.set_instance_transform(i,Transform3D(basis,at))
