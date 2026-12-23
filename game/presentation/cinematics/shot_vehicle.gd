extends "res://game/presentation/cinematics/shot_insert.gd"
## Everything on the inside of the rear window belongs to the mirror's
## world. The housing, glass and dashboard are in the driver's space.
var impact := .36
var strike := Vector3.ZERO
var reflection: MeshInstance3D
var beacon: MeshInstance3D


func assemble(root: Node3D, p: Dictionary) -> void:
	match cause:
		"garage","shadow": _pipes(root)
		"car_entry","drive_caught","hand": _rear(p.rear.mirror)
		"drive_return_school": _barrier(p.turn)
		"shatter": _splinters(root)
		_: _glass(p.hit)


func _pipes(root: Node3D) -> void:
	var kit := Parts.new()
	var pipe := Color("7a4c36")
	for j in 2:
		var at := Vector3(0,.588-j*.068,1.689-.09*j)
		kit.spindle(at+Vector3.LEFT*1.31,at+Vector3.RIGHT*1.81,.023,.023,pipe,10)
		for side: float in [-1.,1.]:
			var joint := at+Vector3.RIGHT*(side*.584)
			kit.spindle(joint,joint+Vector3.RIGHT*.045,.035,.035,ALLOY,12)
			kit.part(joint+Vector3.UP*.079,Vector3(.018,.158,.026),ALLOY)
	kit.part(Vector3(.611,.342,1.961),Vector3(.064,.651,.087),DARK)
	for j in 4:
		kit.part(Vector3(.611,.407-.096*j,1.916),Vector3(.034,.051,.012),BRASS,Vector3(0,0,-.33))
	kit.part(Vector3(.61,.037,1.915),Vector3(.12,.079,.052),DARK)
	kit.part(Vector3(.61,.064,1.903),Vector3(.129,.026,.078),ALLOY)
	anchor = panel(root,kit,"Sprinkler",Vector3.ZERO if onsite else Vector3(0,.274,1.5),.43)
	var bob := Parts.new()
	if cause=="garage":
		Detail.tube(bob,[Vector3.ZERO,Vector3(.093,-.065,0),Vector3(.339,-.121,0),Vector3(.51,-.081,0),Vector3(.595,0,0)],.007,DARK)
		for i in 3:
			bob.part(Vector3(.242+i*.058,-.113+.001*i,0),Vector3(.018,.031,.029),BRASS)
	else:
		bob.spindle(Vector3.ZERO,Vector3.DOWN*.292,.006,.006,ALLOY)
		bob.part(Vector3.DOWN*.313,Vector3(.07,.045,.049),BRASS)
		arc(bob,Vector3.DOWN*.378,.048,.007,ALLOY)
	moving = panel(anchor,bob,"SwingingCable",Vector3(-.412,.579,1.552),.57)


func _rear(mirror: RefCounted) -> void:
	var trim := Parts.new()
	for side: float in [-1.,1.]:
		for i in 5:
			trim.part(Vector3(side*(.132-i*.009),-.069,.004),Vector3(.005,.003,.002),ALLOY)
		trim.part(Vector3(.169*side,0,.004),Vector3(.005,.109,.002),ALLOY)
	var home: Node3D = mirror.housing
	anchor = panel(home,trim,"MirrorTrim")
	var cabin := Parts.new()
	for s: float in [-1.,1.]:
		for j in 2:
			cabin.part(Vector3(.424*s,1.071+.109*j,.392),Vector3(.269,.005,.014),ALLOY)
		cabin.part(Vector3(.647*s,1.041,.42),Vector3(.055,.722,.032),DARK,Vector3(0,0,-s*.14))
		cabin.part(Vector3(.612*s,.898,.395),Vector3(.059,.068,.019),RUST)
	if cause=="drive_caught":
		for j in 6:
			cabin.part(Vector3(0,1.001+.081*j,.631),Vector3(1.36,.0028,.004),Color("70523b"))
	else:
		cabin.part(Vector3(0,1.458,.38),Vector3(.281,.024,.117),DARK)
		cabin.part(Vector3(0,1.436,.38),Vector3(.209,.022,.091),PAPER)
	reflection = panel(mirror.room,cabin,"BenchWebbing",Vector3.ZERO,.32)
	var token := Parts.new()
	token.spindle(Vector3.ZERO,Vector3.DOWN*.049,.0018,.0018,BRASS,6)
	if cause=="car_entry":
		arc(token,Vector3.DOWN*.065,.021,.003,BRASS)
		for i in 4:
			token.part(Vector3.DOWN*(.091+i*.006),Vector3.ONE*.006,JADE,Vector3.ZERO,true)
	elif cause=="hand":
		token.part(Vector3.DOWN*.085,Vector3(.043,.073,.006),PAPER)
		token.part(Vector3.DOWN*.086,Vector3(.038,.041,.007),JADE)
		token.part(Vector3.DOWN*.056,Vector3(.016,.005,.009),BRASS)
	else:
		for i in 5:
			token.part(Vector3(.006*i,-.074,0),Vector3(.003,.049,.003),ALLOY,Vector3(0,0,.06*i))
		token.part(Vector3(.012,-.099,0),Vector3(.03,.012,.006),RUST)
	moving = panel(anchor,token,"Pendant",Vector3(.108,-.063,0),.41)


func _glass(hit: RefCounted) -> void:
	impact = hit.contact
	var pane = hit.pane
	var rim := Parts.new()
	var center: Vector2 = pane.origin
	strike = pane.at(center)
	for j in 19:
		var a := j*TAU/19.
		var uv := center+Vector2(.046*cos(a),.084*sin(a))*(.788+.325*sin(j*1.941))
		var start: Vector3 = pane.at(uv)
		var end: Vector3 = pane.at(uv.lerp(center,.22+.26*sin(j)))
		Detail.stroke(rim,start+Vector3.BACK*.009,end+Vector3.BACK*.009,.002+.0018*absf(cos(j*2.17)),ALLOY)
	anchor = panel(hit.cab.bay,rim,"CrushRing",Vector3.ZERO,.64)
	var marks := Parts.new()
	for j in 7:
		var edge := Vector2(.15+.103*j,.167+.005*sin(j))
		var width := .037 if cause=="drive_crash" else .009
		var location: Vector3 = pane.at(edge)
		Detail.stroke(marks,location+Vector3.BACK*.008,pane.at(edge+Vector2(width,.004))+Vector3.BACK*.008,.0035,BRASS if cause=="drive_crash" else ALLOY)
	beacon = panel(hit.cab.bay,marks,"ReflectedDials")
	var grit := Parts.new()
	grit.part(Vector3.ZERO,Vector3(.005,.014,.002),Color("a8c2cb"),Vector3(.5,.6,-.45))
	grit.part(Vector3(.002,.006,.001),Vector3(.004,.005,.003),PAPER,Vector3(.3,-.4,.89))
	pieces = moving_batch(hit.cab.bay,grit,11,"GlassChip")


func _splinters(root: Node3D) -> void:
	var wedge := Parts.new()
	for i in 3:
		wedge.part(Vector3(0,-.012*i,0),Vector3(.029-i*.009,.013,.003),[ALLOY,Color("708989"),DARK][i],Vector3(0,0,.091))
	wedge.part(Vector3(.002,0,-.002),Vector3(.022,.002,.001),PAPER)
	pieces = moving_batch(root,wedge,14,"Edge")
	anchor = pieces[0]
	strike = Vector3(-.08,.06,.52)


func _barrier(scene: RefCounted) -> void:
	var bumper := Parts.new()
	var lamps := Parts.new()
	for side: float in [-1.,1.]:
		for j in 3:
			var base := Vector3(side*1.783,.015,-.7-j*1.146)
			bumper.spindle(base,base+Vector3.UP*.422,.055,.032,DARK,10)
			bumper.spindle(base+Vector3.UP*.39,base+Vector3.UP*.44,.04,.038,BRASS)
			lamps.part(base+Vector3(0,.342,-.041),Vector3(.064,.057,.021),Color("ffe2a4"))
		for j in 2:
			bumper.part(Vector3(.012+side*2.12,.64,.01),Vector3(.07,1.28,.04),ALLOY)
			lamps.part(Vector3(side*2.12,1.12-.2*j,-.028),Vector3(.071,.092,.015),Color("fff2bc"))
	anchor = panel(scene.gate,bumper,"GuidePosts")
	moving = Detail.mount(scene.gate,lamps,"Reflectors",true)
	var gate_trim := Parts.new()
	gate_trim.part(Vector3(0,2.923,0),Vector3(4.81,.096,.081),BRASS)
	for i in 9:
		gate_trim.part(Vector3(-2.+i*.5,2.93,.05),Vector3(.186,.038,.078),PAPER)
	reflection = panel(scene.reflected,gate_trim,"RearMarkers")


func sample(t: float) -> void:
	match cause:
		"garage","shadow":
			moving.rotation.z = sin(13.*t)*(.29 if cause=="shadow" else .043)
			moving.rotation.x = sin(8.*t)*.133
		"car_entry","hand","drive_caught":
			var decay := maxf(.0,t-.24)
			moving.rotation.z = .67*exp(-2.6*decay)*sin(decay*24.) if cause!="drive_caught" else .16*sin(t*32.)
			moving.rotation.x = -.25+.24*cos(t*18.)
			reflection.material_override.albedo_color = Color.WHITE*(.95-.63*smoothstep(.49,.73,t))
		"drive_return_school":
			moving.material_override.albedo_color = Color.WHITE*(.39+.61*smoothstep(.08,.48,t))
		_:
			var shatter := cause=="shatter"
			if not shatter:
				anchor.visible = t>=impact
				beacon.visible = t<impact+.193
			for i in pieces.size():
				var seconds := (t-impact-.004*i)*4.8
				var a := 2.39*i
				var spread := 1.47 if shatter else .784
				var velocity := Vector3(cos(a)*spread,.32+sin(a)*spread,.53+.23*sin(i*3.8))
				if shatter: velocity.z *= -.38
				pieces[i].visible = seconds>0. and seconds<.63
				pieces[i].position = strike+velocity*seconds+Vector3.DOWN*2.96*seconds*seconds
				pieces[i].rotation = Vector3(i+15.*seconds,a-8.*seconds,seconds*7.)
