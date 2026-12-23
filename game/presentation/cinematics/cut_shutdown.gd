extends RefCounted
## The last row of disks winds down first. Only local bouncing light and
## fan rotation follow each rack's power; the terminal log is the original.
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Detail.Parts
const DARK := Color("11191e")
const PANEL := Color("303e44")
const BRIGHT := Color("a8aeac")
var spindles: Array[Node3D] = []
var aisle: OmniLight3D
var alarm: OmniLight3D
var edge: OmniLight3D
var desk: OmniLight3D
var lamp: OmniLight3D
var flock := Node3D.new()
var _birds: Array[Node3D] = []
var _wings: Array[MeshInstance3D] = []


func _init(rooms: Array, facade: Transform3D) -> void:
	_gallery(rooms[0])
	_hall(rooms[1])
	_terminal(rooms[2])
	sky(rooms[3],facade.translated(-rooms[3].position))


func _gallery(room: Node3D) -> void:
	var cage := Parts.new()
	var rotor := Parts.new()
	rotor.spindle(Vector3.ZERO,Vector3.BACK*.012,.039,.039,Detail.STEEL,12)
	for j in 6:
		var a := j*TAU/6.
		rotor.part(Vector3(cos(a),sin(a),0)*.068,Vector3(.092,.037,.009),
			Color("677c7e"),Vector3(.36,0,a+.36))
	var hub := Detail.mount(room,rotor,"Extractor",false,.14)
	for n in 10:
		var s := -1. if n%2==0 else 1.
		var z := -4.+floorf(n/2.)*1.25
		var panel := Vector3(s*.995,1.14,z)
		cage.part(panel,Vector3(.04,2.02,.829),PANEL)
		for rail in [-.386,.386]:
			cage.part(panel+Vector3(-s*.03,0,rail),Vector3(.058,2.018,.022),BRIGHT)
		for j in 5:
			var row := Vector3(.957*s,1.851-.3*j,z)
			cage.part(row,Vector3(.047,.277,.709),DARK)
			for m in 7:
				cage.part(row+Vector3(-s*.026,.109-m*.035,.106),Vector3(.014,.012,.414),Detail.STEEL)
			cage.part(row+Vector3(-s*.034,-.079,-.173),Vector3(.015,.049,.185),Detail.IVORY)
			cage.part(row+Vector3(-s*.05,.006,-.25),Vector3(.026,.056,.046),PANEL)
		var wheel := hub if n==0 else hub.duplicate() as MeshInstance3D
		if n>0: room.add_child(wheel)
		wheel.position = Vector3(s*.945,.331,z)
		wheel.rotation.y = -PI*.5*s
		spindles.append(wheel)
		# The patch leads dip under gravity between rack and tray.
		for lane in 3:
			var path := PackedVector3Array()
			for j in 10:
				var u := j/9.
				path.append(Vector3(s*(1.17-.93*u),2.12+.912*u-.166*sin(PI*u),z+.048*lane+.15*sin(PI*u)))
			Detail.tube(cage,path,.013,[Detail.BRASS,Detail.JADE,BRIGHT][lane])
	for s: float in [-1.,1.]:
		cage.part(Vector3(.872*s,.014,-.67),Vector3(.041,.006,8.73),Detail.BRASS)
		for j in 26:
			cage.part(Vector3(.78*s,.015,3.33-.32*j),Vector3(.084,.004,.115),Color("798483"))
	cage.part(Vector3(0,1.47,-4.379),Vector3(1.093,.406,.046),DARK)
	Detail.mount(room,cage,"RackFeetAndPatchPanels",false,.118)
	aisle = Detail.point(room,Vector3(-.21,1.62,.32),Color("8cdbe8"),3.43,1.2)
	Detail.point(room,Vector3(0,2.7,-3.24),Color("eebd88"),3.79,1.35)


func _hall(room: Node3D) -> void:
	var trim := Parts.new()
	for i in 4:
		var z := 3.-6.*i
		var dz := z-.275
		trim.part(Vector3(-1.52,1.,dz),Vector3(.038,.189,.091),Detail.BRASS)
		trim.part(Vector3(-1.488,1.03,dz+.08),Vector3(.03,.036,.164),BRIGHT)
		trim.part(Vector3(-1.52,2.385,z),Vector3(.083,.249,.65),PANEL)
		var plaque := Detail.label(room,"%02d"%(i+1),Vector3(-1.469,2.38,z),.166,Detail.IVORY)
		plaque.rotation.y = PI*.5
		for side: float in [-1.,1.]:
			trim.part(Vector3(1.58*side,.063,z-2.94),Vector3(.043,.112,6.),DARK)
			trim.part(Vector3(1.585*side,1.2,z-2.94),Vector3(.039,.051,6.),Detail.STEEL)
		for lane in 2:
			var at := Vector3(1.474,.944,z-1.5-3.*lane)
			trim.part(at,Vector3(.308,.063,1.768),BRIGHT)
			for n in 6:
				trim.part(at+Vector3(-.031,1.274-n*.08,.0),Vector3(.031,.035,1.596),
					Detail.STEEL,Vector3(.0,.0,-.52))
	for i in 37:
		trim.part(Vector3(0,.003,5.62-i*.646),Vector3(3.17,.003,.01),PANEL)
	for lane in 5: trim.part(Vector3((lane-2)*.62,.003,-6),Vector3(.01,.004,24),PANEL)
	Detail.mount(room,trim,"HallTrim",false,.126)
	alarm = Detail.point(room,Vector3(-1.23,1.77,-1.62),Color("ee4834"),3.55,1.)
	edge = Detail.point(room,Vector3(1.,1.75,-3.73),Color("9fdaea"),3.26,.827)
	lamp = Detail.point(room,Vector3(-.23,2.82,.09),Color("ceeace"),4.11,.63)
	var shade := Detail.contacts(room,1)
	Detail.shadow(shade,0,Vector3(0,.014,-3.),1.74,2.11,.77)


func _terminal(room: Node3D) -> void:
	var fittings := Parts.new()
	for i in 15:
		for row in 4:
			fittings.part(Vector3(-.246+.0278*i,.789,-.333-.0291*row),
				Vector3(.024,.007,.024),BRIGHT if i==14 else Color("445556"))
	fittings.part(Vector3(.295,.783,-.419),Vector3(.08,.052,.126),Detail.STEEL,Vector3.ZERO,true)
	Detail.tube(fittings,[Vector3(.30,.771,-.47),Vector3(.327,.774,-.56),
		Vector3(.272,.771,-.611),Vector3(.063,.774,-.729)],.003,DARK)
	fittings.part(Vector3(-.443,.764,-.586),Vector3(.214,.007,.29),Detail.IVORY,Vector3(0,-.093,0))
	for i in 7:
		fittings.part(Vector3(-.441,.768,-.65+.019*i),Vector3(.147-.032*(i%3),.001,.003),PANEL,Vector3(0,-.093,0))
	fittings.spindle(Vector3(-.392,.773,-.54),Vector3(-.327,.773,-.688),.005,.005,DARK)
	Detail.mount(room,fittings,"KeyboardAndNotes",false,.13)
	desk = Detail.point(room,Vector3(.013,.99,-.596),Color("7dceb2"),1.22,.423)
	Detail.point(room,Vector3(-1.02,1.864,-.03),Color("a4cded"),3.6,.613)


func sky(parent: Node3D, facade: Transform3D) -> void:
	parent.add_child(flock)
	flock.transform = facade
	for i in 7:
		var birds := Parts.new()
		birds.part(Vector3.ZERO,Vector3(.17,.066,.066),DARK,Vector3.ZERO,true)
		var bird := Detail.mount(flock,birds,"Swift",true)
		_birds.append(bird)
		for side: float in [-1.,1.]:
			var span := Parts.new()
			span.part(Vector3(.0,.015,.12*side),Vector3(.084,.018,.252),DARK,Vector3(-.24*side,-.21*side,0))
			span.part(Vector3(-.058,.049,.283*side),Vector3(.058,.016,.115),DARK,Vector3(.15,.59*side,0))
			var wing := Detail.mount(bird,span,"Wing",true)
			_wings.append(wing)


func sample(t: float, stage: int, strength: float) -> void:
	if stage==0:
		aisle.position.z = .5-2.76*smoothstep(0.,3.2,t)
		aisle.light_energy = 1.47-1.12*smoothstep(.61,2.7,t)
		for i in spindles.size():
			var off := .55+.11*i
			var coast := clampf(t-off,0.,.76)
			# Integrate the linear loss of angular velocity up to the stop.
			spindles[i].rotation.z = .81*i+4.28*(minf(t,off)+coast-.5*coast*coast/.76)
	elif stage==1:
		alarm.light_energy = 1.52*(1.-smoothstep(4.87,5.92,t))
		edge.light_energy = .53+.84*strength
		lamp.light_energy = .14+.51*strength
	elif stage==2:
		desk.light_energy = .13+.167*smoothstep(7.29,8.04,t)+.063*smoothstep(9.45,10.41,t)
	else:
		for i in _birds.size():
			var dt := t-11.2
			_birds[i].position = Vector3(-10.+4.73*dt-.56*i,9.41+3.26*dt+.46*sin(dt+i),4.71+.32*(i%3)+.59*i)
			var beat := .18+sin(dt*13.+i)*.64
			_wings[2*i].rotation.x = beat
			_wings[2*i+1].rotation.x = -beat
