extends "res://game/presentation/cinematics/shot_insert.gd"
## Stationery stays in the space of its parent page throughout the
## approach. The red marks never sit over a name or a line of dialogue.
var darken: MeshInstance3D
var tag: Node3D


func assemble(root: Node3D, p: Dictionary) -> void:
	match cause:
		"grip","names","patrol": _roster(p)
		"misread","voice": _desk(p)
		"bell": _bell(root,p)
		"deep": _dinner(p)
		"exam_caught" when onsite: _phone(p)
		_: _classroom(root,p)


func _roster(p: Dictionary) -> void:
	var kit := Parts.new()
	var bookmark := Parts.new()
	var tone := BRASS if cause=="names" else (RUST if cause=="patrol" else JADE)
	for i in 8:
		var at := Vector3(0,.014,-.128+.036*i)
		kit.spindle(at+Vector3.LEFT*.013,at+Vector3.RIGHT*.013,.0017,.002,tone,6)
	for side: float in [-1.,1.]:
		for end: float in [-1.,1.]:
			var corner := Vector3(.217*side,.012,.143*end)
			kit.part(corner,Vector3(.021,.004,.023),BRASS)
			kit.part(corner+Vector3.UP*.003,Vector3(.006,.003,.006),DARK)
		kit.part(Vector3(.227*side,.002,0),Vector3(.005,.011,.297),tone)
	for row in 4:
		kit.part(Vector3(-.232,.001,.106-.051*row),Vector3(.021,.008,.029),tone if row==3 else PAPER)
	var clip := Vector3(.121,.012,.162)
	kit.spindle(clip,clip+Vector3.LEFT*.159,.007,.007,DARK,10)
	kit.spindle(clip,clip+Vector3.RIGHT*.037,.007,.001,BRASS,10)
	kit.part(clip+Vector3(-.131,.008,0),Vector3(.067,.002,.004),BRASS)
	anchor = panel(p.book,kit,"Binding")
	if not onsite:
		anchor.rotation.x = -PI*.5
		anchor.scale = Vector3(.878,1.,1.68)
		anchor.position.z = -.034
	bookmark.part(Vector3(0,0,-.059),Vector3(.019,.002,.119),tone)
	bookmark.part(Vector3(0,.001,-.104),Vector3(.021,.002,.005),BRASS)
	moving = panel(anchor,bookmark,"PageMarker",Vector3(.008,.011,-.101))
	if cause=="names":
		var wet := Parts.new()
		for i in 13:
			wet.part(Vector3(.025*sin(i*3.19),.013,-.043-.009*i),Vector3.ONE*(.003+.007*absf(cos(i*4.1))),DARK,Vector3.ZERO,true)
		darken = panel(anchor,wet,"Blots",Vector3(-.08,0,0))
	elif cause=="grip":
		for side: float in [-1.,1.]:
			var wrap := Parts.new()
			wrap.part(Vector3(0,0,0),Vector3(.019,.004,.311),Color("623024"))
			for i in 14:
				wrap.part(Vector3(.005,.003,-.133+i*.021),Vector3(.002,.001,.013),BRASS)
			pieces.append(panel(anchor,wrap,"Strap",Vector3(side*.205,.016,0)))


func _desk(p: Dictionary) -> void:
	var mesh := Parts.new()
	var loudspeaker: Node3D = p.page if onsite and cause=="voice" else p.speaker
	var grille := Vector3(.0,.0,-.085 if onsite else -.116)
	arc(mesh,grille,.071,.008,ALLOY,28)
	arc(mesh,grille,.058,.004,DARK,28)
	for side: float in [-1.,1.]:
		for end: float in [-1.,1.]:
			mesh.spindle(grille+Vector3(side*.139,end*.079,0),grille+Vector3(side*.139,end*.079,-.008),.006,.004,BRASS,8)
	Detail.tube(mesh,[Vector3(.17,.09,0),Vector3(.23,.106,0),Vector3(.293,.216,.021),Vector3(.29,.391,.019)],.006,DARK)
	anchor = panel(loudspeaker,mesh,"Baffle")
	var core := Parts.new()
	core.spindle(Vector3.ZERO,Vector3.FORWARD*.019,.054,.029,Color("445455"))
	arc(core,Vector3.FORWARD*.02,.031,.003,BRASS)
	moving = panel(anchor,core,"Cone",grille)
	if cause=="voice":
		var vents := Parts.new()
		for i in 19:
			vents.part(grille+Vector3(-.12+i*.013,-.006,-.028),Vector3(.003,.144,.004),ALLOY)
		panel(loudspeaker,vents,"Grille")
		return
	var kit := Parts.new()
	for x in [.173,.18]:
		kit.part(Vector3(x,-.012,-.006),Vector3(.0017,.504,.001),RUST)
	for j in 12:
		var x := -.12+.012*j
		kit.part(Vector3(x,.227,-.008),Vector3(.002,.021+.013*absf(sin(j)),.001),DARK)
	kit.part(Vector3(.0,.256,-.013),Vector3(.103,.009,.008),BRASS)
	for side: float in [-1.,1.]:
		kit.spindle(Vector3(side*.039,.262,-.012),Vector3(side*.039,.262,-.024),.006,.005,DARK,10)
	var note: Node3D = p.page if onsite else p.notice
	var offset := Vector3.ZERO if onsite else Vector3(0,.05,-.047)
	panel(note,kit,"Letterhead",offset)
	var stamp := Parts.new()
	arc(stamp,Vector3.ZERO,.037,.003,RUST)
	arc(stamp,Vector3.ZERO,.044,.002,RUST)
	darken = panel(note,stamp,"Seal",offset+Vector3(-.14,-.233,-.012))


func _classroom(root: Node3D, p: Dictionary) -> void:
	var kit := Parts.new()
	var content: Label3D = p.writing
	if onsite:
		content.shaded = false
		content.outline_size = 5
		content.outline_modulate = Color("10191c")
	var owner: Node3D = root
	match cause:
		"assimilation":
			owner = p.own_desk if onsite else p.own
			if not onsite:
				for pupil in p.students:
					var plate_kit := Parts.new()
					plate_kit.part(Vector3.ZERO,Vector3(.18,.107,.013),JADE)
					plate_kit.part(Vector3(.0,.0,-.009),Vector3(.158,.081,.005),PAPER)
					for j in 3:
						plate_kit.part(Vector3(-.037+.039*j,0,-.013),Vector3(.021,.039,.006),DARK)
					panel(pupil,plate_kit,"SeatNumber",Vector3(0,.907,-.227))
			# Locate the plate on the chair back or the lip of the
			# unoccupied desk. Both surfaces are local to the furniture.
			var plate := Vector3(0,-.912,-1.018) if onsite else Vector3(0,-.891,-.269)
			kit.part(plate,Vector3(.243,.097,.009),JADE)
			kit.part(plate+Vector3.FORWARD*.005,Vector3(.223,.077,.004),PAPER)
			for side: float in [-1.,1.]:
				kit.part(plate+Vector3(.099*side,0,-.009),Vector3(.012,.012,.005),BRASS)
			tag = Detail.label(owner,"座 位",plate+Vector3.FORWARD*.01,.041,DARK)
			tag.rotation.y = PI
			tag.outline_size = 0
		"chalk":
			var chalk := Vector3(-.11,-.43,.983)
			kit.spindle(chalk,chalk+Vector3(.17,.087,0),.013,.011,PAPER)
			for j in 11:
				kit.part(chalk+Vector3(.038*sin(j*1.8),-.023*j,.023*cos(j)),Vector3.ONE*.009,PAPER)
		"stare":
			# Pin the notices to the pupils' backs. Never attach a prop
			# to a live classmate borrowed from the room.
			var actors: Array = p.stand_ins if onsite else p.students
			var slip := Parts.new()
			slip.part(Vector3.ZERO,Vector3(.107,.137,.002),PAPER)
			slip.part(Vector3(.0,.055,-.002),Vector3(.011,.011,.003),RUST,Vector3.ZERO,true)
			for side: float in [-1.,1.]:
				slip.part(Vector3(side*.047,0,-.0012),Vector3(.001,.122,.0004),RUST)
				slip.part(Vector3(0,side*.061,-.0012),Vector3(.094,.001,.0004),RUST)
			for j in 6:
				var y := .032-.013*j
				slip.part(Vector3(.018,y,-.0014),Vector3(.031+.007*sin(2.*j),.002,.0005),DARK)
				slip.part(Vector3(-.019,y,-.0014),Vector3(.018+.012*cos(5.*j),.002,.0005),DARK)
			for actor in actors:
				# The seated torso leans towards the lens. Pin the note
				# below the shoulder blades so it clears the turning jaw.
				var pin := Vector3(0,1.24,-.15) if onsite else Vector3(0,1.023,-.115)
				pieces.append(panel(actor,slip,"Notice",pin))
			owner = content
			for side: float in [-1.,1.]:
				kit.part(Vector3(.292*side,.0,.002),Vector3(.014,.077,.008),BRASS)
		"vignette":
			for i in 6:
				var at := Vector3(-.04,-.14,1.162+i*.19)
				for side: float in [-1.,1.]:
					kit.part(at+Vector3(.49*side,.003,0),Vector3(.012,.579,.012),JADE)
					kit.part(at+Vector3(0,.29*side,0),Vector3(.98,.012,.012),PAPER)
		_:
			# The last remaining line of chalk breaks into loose flecks.
			for i in 23:
				kit.part(Vector3(-.156+.014*i,-.077+.002*sin(i*4.41),1.14),Vector3(.013,.004,.004),PAPER)
	anchor = panel(owner,kit,"DeskSign" if cause=="assimilation" else "Chalk")
	if cause in ["san","chalk","exam_caught"]:
		var dust := Parts.new()
		for j in 41:
			dust.part(Vector3(.374*cos(j*4.6),.119*sin(j*5.2),.995+.101*sin(j)),Vector3(.007,.009,.004),PAPER,Vector3(0,0,j))
		moving = panel(root,dust,"RubbedOut")


func _bell(root: Node3D, p: Dictionary) -> void:
	var kit := Parts.new()
	if not onsite:
		for side: float in [-1.,1.]:
			var pin := Vector3(side*.334,.511,-.016)
			kit.spindle(pin+Vector3.BACK*.172,pin+Vector3.FORWARD*.172,.046,.046,ALLOY,8)
			arc(kit,pin+Vector3.FORWARD*.175,.034,.014,BRASS,12)
			for i in 4:
				var x := side*(.573+.048*i)
				kit.part(Vector3(x,.344,.454),Vector3(.015,.31,.039),DARK)
		anchor = panel(p.bell,kit,"Pivot")
		var cable := Parts.new()
		for i in 21:
			cable.part(Vector3(.417,-.031*i,-.033),Vector3(.022,.04,.024),BRASS if i%2 else ALLOY,Vector3(.1,0,.24))
		cable.part(Vector3(.417,-.646,-.033),Vector3(.041,.063,.047),BRASS,Vector3.ZERO,true)
		moving = panel(anchor,cable,"Chain",Vector3(0,.49,0))
		return
	for i in 4:
		var at := Vector3(0,-.023*i,0)
		kit.spindle(at,at+Vector3.DOWN*.026,.057+i*i*.005,.062+(i+1)*(i+1)*.005,BRASS,20)
	kit.spindle(Vector3.UP*.14,Vector3.ZERO,.009,.009,DARK)
	kit.spindle(Vector3.DOWN*.128,Vector3.DOWN*.107,.147,.133,ALLOY,20)
	anchor = panel(root,kit,"Gong",Vector3(.347,.297,1.046))
	var bob := Parts.new()
	bob.spindle(Vector3.ZERO,Vector3.DOWN*.153,.005,.005,DARK)
	bob.part(Vector3.DOWN*.15,Vector3.ONE*.052,RUST,Vector3.ZERO,true)
	moving = panel(anchor,bob,"Striker")


func _dinner(p: Dictionary) -> void:
	# The edge and join lines belong to the extending tabletop. Bowls
	# and diners use rigid seats, so they slide without stretching.
	var top := Parts.new()
	if onsite:
		top.part(Vector3(0,-.024,.081),Vector3(.72,.038,.566),Color("605447"))
		top.part(Vector3(0,-.041,-.201),Vector3(.734,.056,.018),ALLOY)
		for side: float in [-1.,1.]:
			top.part(Vector3(side*.354,-.004,.081),Vector3(.014,.012,.569),BRASS)
			top.part(Vector3(side*.291,-.243,-.095),Vector3(.039,.405,.039),DARK)
		for i in 3:
			top.part(Vector3(-.205+i*.205,-.004,.08),Vector3(.002,.002,.56),DARK)
		panel(p.tray,top,"Counter",Vector3.ZERO,.19)
	else:
		for side: float in [-1.,1.]:
			top.part(Vector3(side*.685,-.775,11),Vector3(.03,.046,20),JADE)
			top.part(Vector3(side*.672,-.75,11),Vector3(.008,.006,20),ALLOY)
			top.part(Vector3(side*.077,-.753,11),Vector3(.013,.007,20),Color("69756c"))
			top.part(Vector3(side*.648,-.791,1.),Vector3(.102,.092,.07),DARK)
		for i in 12:
			var z := 1.15+i*1.796
			top.part(Vector3(0,-.752,z),Vector3(1.34,.004,.009),Color("575650"))
			for j in 6:
				top.part(Vector3(0,-.749,z+.109+j*.049),Vector3(.101,.003,.016),Color("61605a"))
		panel(p.table,top,"EdgeStrips")
		var shutter := Parts.new()
		for i in 13:
			shutter.part(Vector3(0,.35-.052*i,-.09),Vector3(1.536,.009,.05),Color("242f2c"))
		for i in [-1,1]:
			shutter.part(Vector3(1.573*i,.35,-.082),Vector3(.65,.936,.012),Color("47736b"))
			for j in 7:
				shutter.part(Vector3(1.573*i,.621-.087*j,-.097),Vector3(.39+.11*sin(j*7.),.018,.008),PAPER)
		panel(p.mouth,shutter,"ServingWindow")
	var bowl := Parts.new()
	bowl.spindle(Vector3.ZERO,Vector3.UP*.056,.038,.051,ALLOY,18)
	bowl.spindle(Vector3.UP*.056,Vector3.UP*.058,.046,.046,Color("713e26"),18)
	for i in 9:
		bowl.part(Vector3(.036*cos(i*2),.059,.033*sin(i*2.8)),Vector3(.014,.002,.009),JADE,Vector3(0,i,0))
	# A turned-down rim catches the tube light. The shadow follows
	# the stainless tray, not its z-position on the moving table.
	arc(bowl,Vector3.UP*.058,.051,.004,PAPER,18,Basis(Vector3.RIGHT,PI*.5))
	if not onsite:
		bowl.part(Vector3(-.134,-.033,-.074),Vector3(.447,.003,.327),Color("615e51"))
		bowl.part(Vector3(-.134,-.024,-.294),Vector3(.175,.004,.067),PAPER,Vector3(0,-.15,0))
		for i in 4:
			bowl.part(Vector3(-.19+i*.018,-.021,-.294),Vector3(.008,.003,.038),RUST)
	var plates: Array = [p.tray] if onsite else p.plates
	for plate in plates:
		var cup := panel(plate,bowl,"Broth",Vector3(.134,.031,.074)) if anchor==null else anchor.duplicate() as Node3D
		if anchor==null: anchor = cup
		else: plate.add_child(cup)
		pieces.append(cup)
	var spoon := Parts.new()
	spoon.part(Vector3(0,.016,-.109),Vector3(.012,.009,.169),PAPER)
	spoon.part(Vector3(0,.016,-.029),Vector3(.046,.014,.067),ALLOY,Vector3.ZERO,true)
	moving = panel(anchor,spoon,"Spoon",Vector3(-.101,.014,.022))


func _phone(p: Dictionary) -> void:
	var kit := Parts.new()
	for j in 5:
		kit.part(Vector3(-.006,.011,.041-.017*j),Vector3(.052-.027*(j%2),.001,.003),PAPER)
	for side: float in [-1.,1.]:
		kit.part(Vector3(side*.04,.009,0),Vector3(.005,.004,.135),ALLOY)
	anchor = panel(p.exam_phone,kit,"Status",Vector3.ZERO,.94)
	var sheet := Parts.new()
	for row in 4:
		for col in 3:
			var at := Vector3(.026*col-.079,.006,.043*row-.026)
			sheet.part(at,Vector3(.015,.001,.008),JADE if col==(row+1)%3 else ALLOY)
	sheet.part(Vector3(.091,.006,.006),Vector3(.002,.001,.257),RUST)
	panel(p.exam_sheet,sheet,"Answers")
	var bar := Parts.new()
	bar.part(Vector3.ZERO,Vector3(.06,.001,.006),JADE)
	moving = panel(anchor,bar,"Cursor")


func sample(t: float) -> void:
	match cause:
		"patrol","names","grip":
			moving.rotation.x = -.3+.18*sin(t*13.)
			if darken: darken.visible = t>.43
			for i in pieces.size():
				pieces[i].position.x = (1. if i else -1.)*(.206-.11*smoothstep(.41,.69,t))
		"misread","voice":
			moving.scale.z = 1.+.39*sin(109.*t)*smoothstep(.16,.37,t)
			if darken: darken.visible = t>.48
		"assimilation":
			tag.visible = t>.37
		"stare":
			for i in pieces.size():
				pieces[i].rotation.z = .118*sin(t*13.+i)*smoothstep(.25,.67,t)
		"vignette":
			anchor.position.z = -.42*smoothstep(.16,.72,t)
			anchor.scale.y = 1.-.81*smoothstep(.43,.88,t)
		"bell": moving.rotation.z = (.893 if onsite else .14)*sin(36.*t)*smoothstep(.05,.23,t)*(1.-smoothstep(.71,.88,t))
		"deep": moving.rotation.y = .43*smoothstep(.25,.76,t)
		"exam_caught" when onsite:
			anchor.visible = t<.62
			moving.position = Vector3(0,.012,.041-.068*smoothstep(.17,.57,t))
		_:
			var fall := smoothstep(.31,.78,t)
			anchor.visible = t>.29
			anchor.scale.x = 1.-.95*smoothstep(.53,.79,t) if cause=="san" else 1.
			moving.visible = t>.3
			moving.position = Vector3(.17*fall,-.033-.52*fall*fall,0)
			moving.scale.x = .36+fall
