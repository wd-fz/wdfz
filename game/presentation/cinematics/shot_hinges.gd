extends "res://game/presentation/cinematics/shot_insert.gd"
## Plate, rubber, latches and hinges use the very same pivots as the
## moving parts, even when the scene is scaled down near a real wall.
var glints: Array[MeshInstance3D] = []


func assemble(_root: Node3D, p: Dictionary) -> void:
	match cause:
		"trash": _lid(p.bin.lid,p.bin.mouth)
		"liftdoor":
			_landing(p.lift.car)
			if p.lift.landing: _landing(p.lift.landing)
		"rules_knock": _card(p.dorm.leaf)


func _lid(lid: Node3D, mouth: Node3D) -> void:
	var paneling := Parts.new()
	var latch := Parts.new()
	for side: float in [-1.,1.]:
		for j in 5:
			var z := .134+.119*j
			paneling.part(Vector3(.311*side,-.024,z),Vector3(.024,.014,.097),JADE)
			paneling.part(Vector3(.311*side,-.033,z),Vector3(.019,.011,.019),ALLOY,Vector3.ZERO,true)
		for i in 7:
			paneling.part(Vector3(.158*side,-.023,.246+.022*i),Vector3(.068,.008,.009),DARK)
		var joint := Vector3(.257*side,-.03,.011)
		paneling.spindle(joint+Vector3.LEFT*.064,joint+Vector3.RIGHT*.064,.024,.024,ALLOY,10)
		for j in 6:
			var pin := joint+Vector3.RIGHT*(.011*j-.029)
			paneling.spindle(pin,pin+Vector3.RIGHT*.006,.029,.029,DARK,10)
		var edge := Vector3(.394*side,-.016,0)
		latch.part(edge,Vector3(.02,.038,.677),Color("3c6057"))
		for i in 8:
			latch.part(edge+Vector3(-.016*side,-.001,.275-.081*i),Vector3(.013,.026,.041),BRASS,Vector3(.13,0,0))
	paneling.part(Vector3(0,-.025,.499),Vector3(.225,.006,.09),Color("adad83"))
	for i in 13:
		paneling.part(Vector3(-.085+.014*i,-.029,.498),Vector3(.004+.003*(i%2),.002,.051),DARK)
	anchor = panel(lid,paneling,"SpringClips",Vector3.ZERO,.126)
	panel(mouth,latch,"RubberSeal",Vector3.ZERO,.235)
	var handle := Parts.new()
	Detail.tube(handle,[Vector3(-.068,0,0),Vector3(-.068,-.046,-.069),Vector3(.068,-.046,-.069),Vector3(.068,0,0)],.007,ALLOY)
	handle.spindle(Vector3(-.05,-.046,-.069),Vector3(.05,-.046,-.069),.012,.012,DARK,10)
	moving = panel(lid,handle,"DropHandle",Vector3(0,-.047,.792),.137)


func _landing(frame: RefCounted) -> void:
	for i in 2:
		var side := -1. if i==0 else 1.
		var seal := Parts.new()
		var rubber := Vector3(-side*.238,.0,-.024)
		seal.part(rubber,Vector3(.044,2.063,.006),Color("253339"))
		for j in 19:
			var slot := rubber+Vector3(0,.932-.104*j,-.006)
			seal.part(slot,Vector3(.018,.036,.006),ALLOY,Vector3(0,0,side*.34))
			if j%3==0: seal.part(slot+Vector3(0,.043,0),Vector3(.033,.012,.004),BRASS)
		var arrow := Vector3(side*.16,.464,-.025)
		for s: float in [-1.,1.]:
			Detail.stroke(seal,arrow,arrow+Vector3(-side*.076,.054*s,0),.011,Color("96aaa7"))
		anchor = panel(frame.leaves[i],seal,"SensorRail",Vector3.ZERO,.109)
		var diode := Parts.new()
		for j in 13:
			diode.part(rubber+Vector3(.0,.918-.159*j,-.013),Vector3(.011,.009,.004),Color("cf784d"))
		glints.append(Detail.mount(anchor,diode,"EdgeSensors",true))


func _card(leaf: Node3D) -> void:
	var plate := Parts.new()
	var at := Vector3(0,1.75,-.071)
	for side: float in [-1.,1.]:
		plate.part(at+Vector3(.197*side,.0,.028),Vector3(.011,.16,.014),ALLOY)
		plate.part(at+Vector3(.0,.077*side,.021),Vector3(.38,.005,.008),Color("d1a867"))
		for k in 4:
			plate.part(at+Vector3(.191*side,.06-.04*k,.014),Vector3(.009,.014,.004),DARK)
	plate.part(at+Vector3(0,-.076,.003),Vector3(.061,.034,.011),DARK)
	plate.part(at+Vector3(0,-.076,-.004),Vector3(.043,.017,.006),BRASS)
	arc(plate,at+Vector3(0,-.19,.025),.036,.009,BRASS)
	plate.spindle(at+Vector3(0,-.19,.038),at+Vector3(0,-.19,.024),.031,.031,DARK,12)
	anchor = panel(leaf,plate,"Eyelet",Vector3.ZERO,.153)
	var key := Parts.new()
	arc(key,Vector3.DOWN*.017,.017,.004,ALLOY)
	key.part(Vector3(0,-.059,0),Vector3(.036,.056,.004),JADE,Vector3(0,0,.067))
	key.part(Vector3(0,-.06,-.003),Vector3(.022,.027,.002),PAPER)
	moving = panel(leaf,key,"Sleeve",at+Vector3(0,-.08,-.008),.15)


func sample(t: float) -> void:
	match cause:
		"liftdoor":
			for lamp in glints: lamp.material_override.albedo_color = Color.WHITE*(.21+.73*smoothstep(.238,.484,t))
		"trash":
			moving.rotation.x = .49*smoothstep(.21,.56,t)-.81*smoothstep(.53,.69,t)
		"rules_knock":
			var swing := 0.
			for beat: float in [.064,.181,.304]:
				var elapsed := maxf(t-beat,0.)
				swing += .39*sin(elapsed*65.)*exp(-12.*elapsed)
			moving.rotation.z = swing
