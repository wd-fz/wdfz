extends RefCounted
## A school clock, seen from the floor as well as in close-up.
## The caller owns the time of the sweep hand, including when it stops.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const THEME := preload("res://content/ui/theme.tres")
const IVORY := Color("efe9d6")
const INK := Color("262a28")
const RED := Color("b73120")


static func make(parent: Node3D, at: Vector3) -> Node3D:
	var dial := Node3D.new()
	dial.name = "ClassClock"
	parent.add_child(dial)
	dial.position = at
	var frame := Parts.new()
	frame.spindle(Vector3(0,0,-.037),Vector3(0,0,.005),.271,.274,Color("2d3231"),88)
	frame.spindle(Vector3(0,0,.005),Vector3(0,0,.013),.274,.269,Color("536261"),88)
	_disk(frame,.014,.268,Color("303937"))
	_disk(frame,.015,.256,Color("af9673"))
	_disk(frame,.016,.252,INK)
	_disk(frame,.017,.249,Color("b9b2a2"))
	_disk(frame,.018,.245,Color("dad0b8"))
	_disk(frame,.019,.241,IVORY)
	for i in 60:
		var hour := i%5==0
		var tick := TAU*i/60.
		var face := Vector3(sin(tick),cos(tick),0.)
		var length := .027 if hour else .013
		var mark := Vector3(.0081 if hour else .0026,length,.00054)
		frame.part(face*(.231-length*.5)+Vector3(0,0,.0194),mark,INK,Vector3(0,0,-tick))
		if hour:
			var number := 12 if i==0 else floori(i/5.)
			_number(dial,str(number),face*.176,.042 if i%15==0 else .0345)
	# The minute hand sits just past six. The hour hand is halfway
	# between four and five. Each casts a small shadow on the enamel.
	_needle(frame,.37596*TAU,.127,.015,.024)
	_needle(frame,.5115*TAU,.148,.0105,.028)
	_disk(frame,.032,.014,INK)
	_bake(dial,frame,"Enamel")
	var second := Node3D.new()
	second.name = "SecondHand"
	dial.add_child(second)
	var sweep := Parts.new()
	sweep.part(Vector3(0,.085,.035),Vector3(.0042,.275,.0018),RED)
	sweep.part(Vector3(0,-.042,.035),Vector3(.009,.032,.0019),RED)
	_disk(sweep,.037,.0108,RED)
	_disk(sweep,.038,.0041,Color("d3bc87"))
	_bake(second,sweep,"Sweep")
	return second


static func _bake(parent: Node3D, data: Parts, title: String) -> void:
	var node := MeshInstance3D.new()
	node.name = title
	node.mesh = data.finish()
	node.material_override = Parts.material()
	parent.add_child(node)


static func _disk(frame: Parts, z: float, radius: float, tint: Color) -> void:
	var end := Vector3(0,0,z)
	frame.spindle(end+Vector3.FORWARD*.0012,end,radius,radius,tint,88 if radius>.1 else 20)


static func _needle(frame: Parts, angle: float, length: float, width: float, z: float) -> void:
	var axis := Vector3(sin(angle),cos(angle),0.)
	var rot := Vector3(0,0,-angle)
	var size := Vector3(width,length+.013,.002)
	var center := axis*((length-.013)*.5)
	frame.part(center+Vector3(-.003,-.003,.0201),size,Color("b6a987"),rot)
	frame.part(center+Vector3(0,0,z),size,INK,rot)
	frame.part(axis*(length*.58)+Vector3(0,0,z+.0011),Vector3(width*.43,length*.54,.00036),IVORY,rot)


static func _number(dial: Node3D, value: String, at: Vector3, height: float) -> void:
	var numeral := Label3D.new()
	numeral.text = value
	numeral.font = THEME.default_font
	numeral.font_size = 56
	numeral.pixel_size = height/56.
	numeral.outline_size = 0
	numeral.modulate = INK
	numeral.position = at+Vector3(0,0,.0195)
	numeral.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dial.add_child(numeral)
