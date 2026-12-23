extends RefCounted
## Five powered channels, a single continuous path from upstairs and the
## same open stretch of pavement seen from the other side of the gate.
const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
const Parts := Detail.Parts
const Street := preload("res://game/presentation/cinematics/north_avenue.gd")
const GateFrame := preload("res://game/presentation/cinematics/north_slider.gd")
const CABINET := Color("3f4947")
var gate := GateFrame.new()
var meter: Node3D
var penumbra: MultiMesh
var stairs := Curve3D.new()
var sunlight: OmniLight3D
var height: float


func amplifier(room: Node3D, radio: BroadcastProps, at: Vector3, lights: Array) -> void:
	for child in radio.get_children():
		if child is Node3D and is_equal_approx(child.position.y,1.85):
			child.hide()
	var kit := Parts.new()
	kit.part(Vector3(0,1.775,-.48),Vector3(1.66,.48,.3),CABINET)
	for s: float in [-.76,.76]:
		kit.part(Vector3(s,1.253,-.483),Vector3(.033,.57,.07),Detail.STEEL)
	for n in 5:
		var c := Vector3((n-2)*.319,1.805,-.325)
		kit.part(c,Vector3(.302,.38,.019),Detail.INK)
		for j in 12:
			kit.part(c+Vector3(0,.144-j*.016,.012),Vector3(.26,.008,.012),Detail.STEEL)
		lights.append(RealityWake.ink_box(room,Vector3(.072,.034,.021),at+c+Vector3(-.075,-.118,.013),CABINET))
		var dial := c+Vector3(.073,-.116,.018)
		kit.spindle(dial,dial+Vector3.BACK*.04,.047,.04,Detail.STEEL,12)
		kit.part(dial+Vector3(.008,.015,.04),Vector3(.006,.023,.004),Detail.INK,Vector3(0,0,-.5))
	kit.part(Vector3(.296,1.07,.039),Vector3(.153,.075,.018),Detail.IVORY)
	for j in 11:
		var angle := -.96+.192*j
		kit.part(Vector3(.296+sin(angle)*.063,1.025+cos(angle)*.074,.049),Vector3(.002,.011,.001),Detail.INK,Vector3(0,0,-angle))
	Detail.tube(kit,[Vector3(-.2,.99,0),Vector3(-.4,.99,.066),Vector3(-.514,.988,.029),Vector3(-.62,.98,-.28),Vector3(-.74,1.58,-.38)],.006,Detail.INK)
	Detail.mount(room,kit,"Relay",false,.16).position = at
	var pin := Parts.new()
	pin.part(Vector3(0,.03,0),Vector3(.005,.061,.003),Color("a54724"))
	meter = Detail.mount(room,pin,"Level",true)
	meter.position = at+Vector3(.296,1.035,.052)
	Detail.point(room,at+Vector3(-.22,1.65,.49),Color("ffd299"),2.2,.75)


func classroom(room: Node3D, students: Array, seat: Vector3) -> void:
	var kit := Parts.new()
	for i in students.size():
		var paper: Vector3 = students[i].seat+Vector3(-.435,CampusGeometry.CLASSROOM_DESK_TOP+.006,.05*sin(i*4.))
		var angle := Vector3(0,cos(i)*.12,0)
		kit.part(paper,Vector3(.266,.013,.184),Detail.IVORY,angle)
		kit.part(paper+Vector3.UP*.007,Vector3(.268,.003,.19),[Detail.JADE,Detail.IVORY,Detail.BRASS][i%3],angle)
		kit.part(paper+Vector3(-.045,.009,0),Vector3(.051,.002,.114),Detail.IVORY,angle)
		kit.part(paper+Vector3(.071,.014,.027),Vector3(.012,.01,.166),Detail.INK,angle)
	Detail.mount(room,kit,"ExerciseBooks")
	sunlight = Detail.point(room,seat+Vector3(2.82,2.52,-1.9),Color("ffcd8c"),7.,1.32)
	Detail.point(room,seat+Vector3(-1.29,1.94,-1.65),Color("ffcd8c"),6.,.91)


func stairwell(room: Node3D) -> void:
	var config := CampusPortals.stair_config(CampusData.campus().stair_layout,"stair_teach_w")
	height = config.rise*.5
	var line := CampusPortals.stair_line(2,config.rise,CampusPortals.stair_half_width(config))
	stairs.add_point(Vector3(0,0,-2.85))
	for p in line:
		stairs.add_point(Vector3(p.x,p.h,p.z))
	stairs.add_point(Vector3(0,2.*height,-2.85))
	var kit := Parts.new()
	for side: float in [-1.,1.]:
		var center := Vector3(side*(CampusPortals.stair_half_width(config)-.11),height+1.,5.6)
		Detail.stroke(kit,center,Vector3(center.x,1.+height*(1.+side),.8),.052,Detail.BRASS)
		Detail.stroke(kit,center,center+Vector3.BACK*1.17,.052,Detail.BRASS)
	kit.part(Vector3(0,height+1.91,7.115),Vector3(1.09,.155,.075),Detail.STEEL)
	kit.part(Vector3(0,height+1.899,7.064),Vector3(.972,.105,.039),Detail.IVORY)
	Detail.mount(room,kit,"Landing",false,.43)
	Detail.point(room,Vector3(.0,height+1.78,6.17),Color("ffdc9e"),5.8,2.3)
	Detail.point(room,Vector3(-.82,2.35,1.95),Color("8dbfce"),4.6,1.35)


func descend(actor: OtherworldFigure, slot: int, t: float) -> void:
	var d := 3.7+slot*1.295-1.18*t
	actor.visible = d>=0.
	actor.position = stairs.sample_baked(d)
	var tangent := stairs.sample_baked(d+.29)-stairs.sample_baked(d-.29)
	actor.rotation.y = atan2(tangent.x,tangent.z)
	FigureGait.sample_clip(actor.animation,"walk",t*.98+slot*.289)


func outside(stage: Node3D, world: Node3D, entry: Vector3) -> void:
	var road := Street.new()
	stage.add_child(road)
	road.position.x = GateFrame.OFFSET
	road.build(CampusData.tier<=1,false)
	gate.open(world,entry)
	penumbra = Detail.contacts(stage,8)


func walk(student: StudentAvatar, slot: int, t: float) -> void:
	var lane := GateFrame.OFFSET+(slot%3-1)*1.071+.174*sin(1.92*slot)
	var distance := t*(7.17+.42*(slot%3))
	var z := 4.8-slot*.935-distance
	student.position = Vector3(lane,.014,z)
	FigureGait.sample_clip(student.animation,"walk",distance/1.25+slot*.21)
	Detail.shadow(penumbra,slot,Vector3(lane,.024,z),.894,1.58,.72,.16)


func windows(stage: Node3D, facade: Transform3D, rows: Array) -> void:
	var kit := Parts.new()
	for i in 10:
		for j in 3:
			var x := (i-4.5)*1.958+.494*(j-1)
			kit.part(Vector3(x,0,0),Vector3(.453,.592,.032),Color.from_hsv(.094,.24+.07*(j%2),.68+.26*absf(sin(5*i+j))))
			kit.part(Vector3(x,.423,0),Vector3(.453,.158,.032),Detail.IVORY)
	var first := Detail.mount(stage,kit,"Transoms",true)
	for i in 5:
		var row := first if i==0 else first.duplicate() as MeshInstance3D
		if i>0:
			stage.add_child(row)
			RenderMaterials.set_override(row,first.material_override.duplicate())
		row.transform = facade.translated_local(Vector3(0,2.55+i*3.2,.04))
		row.visible = false
		rows.append(row)
