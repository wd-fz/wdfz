extends RefCounted
## Three split yokes around a clear bore. Keep the four removable
## components and their socket faces free on both sides of the stand.
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Detail.Parts
const GUNMETAL := Color("283840")
const STEEL := Color("72838b")
const PORCELAIN := Color("ddd7bf")
const COPPER := Color("cc7944")
const BRASS := Color("d4a567")
const LIGHT := Color("9cf6fb")
var circuits: Array[MeshInstance3D] = []
var status: MeshInstance3D
var train: Node3D
var carriage: Node3D


func _init(bench: Node3D, ring: Node3D) -> void:
	_brace(bench)
	var casing := Parts.new()
	var turn := Parts.new()
	var outer := Parts.new()
	var filament := Parts.new()
	var amber := Parts.new()
	# Each pad has an outer shoe, a ceramic break and a split copper
	# jaw on the inner track. Radial layers overlap to avoid seams.
	for i in 60:
		var a := TAU*i/60.
		var r := Vector3(cos(a),sin(a),0)
		var rot := Vector3(0,0,a)
		var index := i%5
		var gap := index==0
		casing.part(r*.627+Vector3.FORWARD*.039,Vector3(.151,.068,.105),GUNMETAL,rot)
		casing.part(r*.69,Vector3(.054,.072,.126),STEEL if gap else GUNMETAL,rot)
		casing.part(r*.555,Vector3(.026,.061,.087),STEEL,rot)
		var winding := r*.68+Vector3.BACK*.071
		casing.part(winding,Vector3(.055,.066,.018),BRASS if gap else STEEL,rot)
		if gap:
			casing.part(winding+Vector3.BACK*.014,Vector3(.03,.049,.024),GUNMETAL,rot)
			casing.spindle(winding+Vector3.BACK*.027,winding+Vector3.BACK*.039,.013,.011,PORCELAIN,6)
		else:
			for slot in 2:
				var foot := winding+Vector3(-r.y,r.x,0)*(.017 if slot==0 else -.017)
				casing.part(foot+Vector3.BACK*.016,Vector3(.05,.009,.023),COPPER,rot)
		# The sockets sit behind the yokes in a head-on view. Carry the
		# ready lamps around to the exposed edge of the housing.
		if index in [1,2,3]:
			amber.part(r*.607+Vector3.BACK*.095,Vector3(.018,.059,.013),Color("ffc467"),rot)
		var seat := r*.57+Vector3.BACK*.072
		casing.part(seat,Vector3(.024,.055,.025),PORCELAIN if gap else GUNMETAL,rot)
		turn.part(r*.542+Vector3.BACK*.097,Vector3(.021,.055,.026),BRASS if index<3 else STEEL,rot)
		if gap: turn.part(r*.531+Vector3.BACK*.112,Vector3(.035,.024,.013),PORCELAIN,rot)
		outer.part(r*.714+Vector3.BACK*.051,Vector3(.013,.071,.026),BRASS,rot)
		if index!=4:
			filament.part(seat+Vector3.BACK*.015,Vector3(.009,.047,.007),LIGHT,rot)
		# The lower shoes are flush with the platform. Omit raised
		# clamping blocks opposite the lens and the lower mounting foot.
		if gap and absf(r.y)<.9:
			casing.part(r*.721,Vector3(.06,.068,.141),GUNMETAL,rot)
			casing.part(r*.74+Vector3.BACK*.071,Vector3(.019,.029,.012),PORCELAIN,rot)
	status = Detail.mount(ring,amber,"SocketRepeaters",true)
	var shell := Detail.mount(ring,casing,"SplitYokes",false,.265)
	var steel := shell.material_override as StandardMaterial3D
	steel.metallic = .47
	steel.roughness = .36
	train = Detail.mount(ring,turn,"IrisBearing",false,.37)
	carriage = Detail.mount(ring,outer,"Counterweight",false,.29)
	var leds := Detail.mount(ring,filament,"InductionSlots",true)
	circuits.append(leds)
	var gauge := Parts.new()
	for i in 36:
		var a := TAU*i/36.
		gauge.part(Vector3(.504*cos(a),.504*sin(a),.032),Vector3(.009,.067,.01),LIGHT,Vector3(0,0,a))
	circuits.append(Detail.mount(ring,gauge,"InnerRun",true))


func _brace(bench: Node3D) -> void:
	var kit := Parts.new()
	for side: float in [-1.,1.]:
		var foot := Vector3(side*.504,1.01,0)
		kit.part(foot,Vector3(.193,.063,.451),GUNMETAL)
		kit.part(foot+Vector3.UP*.035,Vector3(.155,.023,.401),STEEL)
		for z: float in [-.15,.15]:
			var seat := foot+Vector3(.0,.046,z)
			var joint := Vector3(side*.664,1.435,z*.24)
			kit.spindle(seat,joint,.023,.016,STEEL,10)
			kit.spindle(seat,seat.lerp(joint,.39),.033,.031,COPPER,10)
			kit.spindle(seat+Vector3.RIGHT*.053,seat+Vector3(.053,.017,0),.014,.014,PORCELAIN,6)
		kit.part(foot+Vector3(0,.004,.227),Vector3(.118,.016,.012),BRASS)
	for i in 9:
		kit.part(Vector3(-.25+i*.062, .967,.253),Vector3(.042,.013,.009),GUNMETAL)
	Detail.mount(bench,kit,"PivotStruts",false,.29)


func drive(clock: float, power: float, opening: float, enter: float, ready: bool) -> void:
	status.visible = ready
	train.rotation.z = power*.521+clock*.077*power
	carriage.rotation.z = -power*.314-clock*.13*power
	for i in circuits.size():
		var amount := power if i==0 else opening
		circuits[i].visible = amount>.01
		circuits[i].material_override.albedo_color = Color.WHITE.lerp(Color(.14,.14,.14),1.-amount*(.91+.09*enter))
