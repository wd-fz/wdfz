extends "res://game/presentation/cinematics/shot_insert.gd"
## Frames and fittings around glass, notices and corridor openings.


func assemble(root: Node3D, props: Dictionary) -> void:
	var p: Dictionary = props.props
	match cause:
		"paper_sender","slit": _paper(p,props.folds)
		"window_gaze","mirror": _glass(props.glass.pane)
		"trap_out":
			var arm := Parts.new()
			arm.spindle(Vector3(0,0,-.114),Vector3(0,0,-.16),.105,.084,ALLOY,12)
			arc(arm,Vector3(0,0,-.171),.063,.016,DARK,12)
			for i in 9:
				var at := Vector3(.418+i*.431,0,-.06)
				arm.part(at,Vector3(.098,.059,.031),DARK)
				arm.part(at+Vector3.FORWARD*.017,Vector3(.071,.031,.014),BRASS)
				arm.part(at+Vector3.DOWN*.089,Vector3(.377,.025,.064),DARK)
			panel(props.gate.barrier,arm,"Reflectors",Vector3.ZERO,.52)
			var metal := Parts.new()
			for i in 11:
				metal.part(Vector3(-2.03,.772-.041*i,-.884),Vector3(.206,.013,.019),ALLOY)
			for gate in props.gate.gates: panel(gate,metal,"MotorCase")
		"trap_wall":
			for ledge in props.wall.ledges:
				var lip := Parts.new()
				for i in range(-3,4):
					var x := i*.533-.149
					lip.part(Vector3(x,.001,.073),Vector3(.225,.005,.068),ALLOY)
					for j in [-1,1]:
						lip.spindle(Vector3(x+j*.081,.004,.073),Vector3(x+j*.081,.01,.073),.012,.009,DARK,6)
					Detail.stroke(lip,Vector3(x+.174,.002,.15),Vector3(x+.203,.002,.061),.004,DARK)
					Detail.stroke(lip,Vector3(x+.203,.002,.061),Vector3(x+.195,.002,.008),.003,DARK)
				panel(ledge,lip,"Splices")
			for side in 2:
				var seams := Parts.new()
				for i in 6:
					var height := -.89+i*.302
					var at := Vector3((1. if side==0 else -1.)*.032,height,0)
					seams.part(at,Vector3(.077,.078,.122),Color("6c6756"))
				panel(props.wall.sides[side],seams,"CrampIrons")
		"trap_beg":
			var collar := Parts.new()
			for i in [-1,1]:
				Detail.stroke(collar,Vector3(i*.105,-.142,.013),Vector3(i*.048,-.234,-.108),.021,JADE)
				Detail.stroke(collar,Vector3(i*.048,-.234,-.108),Vector3(0,-.306,-.117),.012,BRASS)
			panel(props.stranger.head,collar,"Cord")
			var card := Parts.new()
			card.part(Vector3(0,-.058,0),Vector3(.079,.113,.008),JADE)
			card.part(Vector3(0,-.057,-.005),Vector3(.067,.09,.003),PAPER)
			card.part(Vector3(.006,-.047,-.007),Vector3(.039,.043,.003),DARK)
			card.part(Vector3(0,-.083,-.007),Vector3(.048,.004,.003),BRASS)
			moving = panel(props.stranger.head,card,"BlankPass",Vector3(0,-.301,-.124),.51)
		"laugh":
			var cracks := Parts.new()
			for i in [-1,1]:
				var start := Vector3(i*.517,.131,.072)
				for j in 7:
					var end := start+Vector3(-.036*i,-.036-.039*(j%2),.023-.0038*j)
					Detail.stroke(cracks,start,end,.009,DARK)
					if j%2==0: Detail.stroke(cracks,end,end+Vector3(.057*i,-.053,-.012),.006,DARK)
					start = end
			for face in props.laugh.faces: panel(face,cracks,"GlazeFissures")
		"gaze","face":
			anchor = p.back if onsite and cause=="gaze" else p.head
			var patch := Parts.new()
			for side: float in [-1.,1.]:
				var point := Vector3(.089*side,.008,-.02)
				patch.part(point,Vector3(.032,.064,.047),Color("846756"),Vector3(0,0,.18*side),true)
				patch.part(point+Vector3(.0,.0,-.021),Vector3(.012,.037,.009),DARK,Vector3.ZERO,true)
			if onsite and cause=="gaze":
				anchor = p.back.get_meta("head",p.back)
			panel(anchor,patch,"Ears")
		_: _corridor(root,p)


func _glass(pane: Node3D) -> void:
	var window := cause=="window_gaze"
	var kit := Parts.new()
	var w := .505 if window else .444
	var h := .496 if window else .54
	for side: float in [-1.,1.]:
		for y: float in [-1.,1.]:
			var point := Vector3(side*w,y*h,-.041)
			kit.part(point,Vector3(.078,.043,.019),JADE if window else ALLOY)
			for j in [-1,1]:
				kit.part(point+Vector3(.024*j,0,-.011),Vector3(.009,.009,.005),DARK,Vector3.ZERO,true)
		if window:
			kit.part(Vector3(side*w,.021,-.037),Vector3(.034,.137,.022),DARK)
			kit.part(Vector3(side*(w-.033),.023,-.058),Vector3(.094,.021,.026),BRASS)
		else:
			kit.part(Vector3(side*.414,0,-.009),Vector3(.008,1.071,.011),Color("9ebbb4"))
	panel(pane,kit,"Clips",Vector3.ZERO,.42)
	var bead := Parts.new()
	bead.part(Vector3.ZERO,Vector3(.008,.014,.004),Color("719593"),Vector3.ZERO,true)
	bead.part(Vector3(.001,.003,-.0021),Vector3(.003,.005,.002),PAPER,Vector3.ZERO,true)
	pieces = moving_batch(pane,bead,9,"Bead")


func _paper(p: Dictionary, folds: Array) -> void:
	if not onsite:
		var edge := Parts.new()
		edge.part(Vector3(-.172,0,-.003),Vector3(.005,.56,.002),RUST)
		for j in 3:
			edge.part(Vector3(-.19,.21*j-.21,-.003),Vector3(.019,.019,.003),DARK,Vector3.ZERO,true)
		for sheet in p.sheets: panel(sheet,edge,"Stubs")
	elif cause=="slit":
		for i in 2:
			var rip := Parts.new()
			var side := 1. if i==0 else -1.
			for j in 32:
				var width := .003+.009*absf(cos(7.3*j))
				rip.part(Vector3(width*.35*side,.256-.016*j,-.003),Vector3(width,.017,.004),PAPER)
			panel(folds[i],rip,"PaperFibres")
	else:
		var seal := Parts.new()
		for i in range(-2,3):
			seal.part(Vector3(i*.006-.048,-.159,-.003),Vector3(.002,.021+.008*cos(i),.001),PAPER)
		arc(seal,Vector3(.037,-.151,-.0027),.032,.002,RUST,24)
		arc(seal,Vector3(.037,-.151,-.0027),.025,.001,RUST,24)
		for i in 5:
			var a := i*TAU/5.
			var b := a+TAU*2./5.
			Detail.stroke(seal,Vector3(.037+.017*cos(a),-.151+.017*sin(a),-.003),
				Vector3(.037+.017*cos(b),-.151+.017*sin(b),-.003),.0015,RUST)
		panel(p.letter,seal,"Impression")
		for i in 2:
			var strip := Parts.new()
			var x := -.076 if i==0 else .076
			strip.part(Vector3(x,0,-.0018),Vector3(.002,.405,.001),RUST)
			for j in 8: strip.part(Vector3(x-.006,.17-j*.049,-.002),Vector3(.006,.006,.001),DARK,Vector3.ZERO,true)
			panel(p.flaps[i],strip,"Perforations")


func _corridor(_root: Node3D, p: Dictionary) -> void:
	if not onsite:
		for bay in p.bays:
			var kit := Parts.new()
			var side := -signf(bay.get_parent().position.x)
			var base := Vector3(.148*side,-.513,-.318)
			kit.part(base,Vector3(.023,.239,.067),ALLOY)
			kit.part(base+Vector3(.048*side,.028,.05),Vector3(.081,.029,.156),BRASS)
			for i in 4:
				kit.part(Vector3(side*.14,-1.18+.073*i,0),Vector3(.02,.03,.577),JADE)
			panel(bay,kit,"Latch")
	if cause=="lamps":
		var socket := Parts.new()
		for side: float in [-1.,1.]:
			var x := .287 if onsite else .493
			socket.part(Vector3(x*side,0,0),Vector3(.043,.061,.122),ALLOY)
			socket.part(Vector3(x*side,-.034,0),Vector3(.019,.011,.042),BRASS)
		for light in (p.tubes if onsite else p.lamps): panel(light,socket,"Ballast")
	elif onsite and cause=="wall":
		var lock := Parts.new()
		lock.part(Vector3(-.349,-.05,-.026),Vector3(.067,.216,.019),BRASS)
		lock.part(Vector3(-.349,-.073,-.04),Vector3(.019,.044,.009),DARK)
		for j in 6: lock.part(Vector3(0,-.649-.059*j,-.02),Vector3(.56,.031,.013),DARK)
		panel(p.door,lock,"Lock")
	elif onsite and cause=="squeeze":
		for wall in p.walls:
			var pipes := Parts.new()
			for j in 7:
				pipes.part(Vector3(-.395+j*.13,0,-.052),Vector3(.017,2.25,.034),ALLOY)
			panel(wall,pipes,"Ribs")
	elif onsite and cause=="loop":
		var sign := Parts.new()
		for j in [-1,1]:
			sign.part(Vector3(j*.176,0,0),Vector3(.013,.149,.064),DARK)
			sign.part(Vector3(0,j*.07,0),Vector3(.363,.013,.066),ALLOY)
		for item in p.signs: panel(item,sign,"SignCase")


func sample(t: float) -> void:
	if cause in ["window_gaze","mirror"]:
		var margin := .337 if cause=="window_gaze" else .314
		for i in pieces.size():
			var u := fposmod(.618*i+.56*t,1.)
			pieces[i].position = Vector3((margin+.031*(i%4))*(-1. if i%2==0 else 1.),.479-.936*u*u,-.008)
			pieces[i].scale = Vector3.ONE*maxf(.002,sin(u*PI)*1.32)
	elif cause=="trap_beg":
		moving.rotation.z = .146*sin(15.*t)
