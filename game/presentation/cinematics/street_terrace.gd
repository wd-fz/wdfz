extends RefCounted
## A row of shops with flats above. The same neighbourhood wraps
## round the two exits. Windows, wares and signs share one bay index.
const Displays := preload("res://game/presentation/cinematics/west_displays.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const THEME := preload("res://content/ui/theme.tres")
const STEEL_GREY := Color("778482")
const CEMENT := Color("9c9889")
const TRIM := Color("d5ceba")
const BRICK := Color("996545")
const BAR := Color("314042")
const SKY := Color("7d9698")
const DARK := Color("233136")
const LAMP := Color("fff2cc")
const TITLES := ["文具店","图文印刷","书店","早点","花店"]
const COLOURS := [Color("a04531"),Color("28695f"),Color("8a432c"),Color("38586b"),Color("94663e")]
var _low := false
var _displays: Displays
var _street: Node3D
var _offset := 0


func build(street: Node3D, kit: Parts, low: bool, first: int, last: int, offset := 0) -> void:
	_street = street
	_low = low
	_displays = Displays.new(kit,low)
	_offset = offset
	for i in range(first,last+1):
		var z := i*6.6+.721
		var floors := 2+posmod(i+1,2)+int(i<0)
		var brick := BRICK if posmod(i,3)==0 else Color("c5b393")
		var height := 3.617+3.24*floors
		kit.part(Vector3(-12.4,height*.5,z),Vector3(8.,height,6.598),brick)
		kit.part(Vector3(-8.421,height,z),Vector3(.47,.217,6.624),CEMENT)
		kit.part(Vector3(-8.377,1.728,z),Vector3(.421,3.477,6.48),DARK)
		for side: float in [-1.,1.]:
			kit.part(Vector3(-8.221,1.707,z+side*3.12),Vector3(.57,3.416,.347),CEMENT)
		_window(kit,i,z)
		for floor_id in floors:
			var y := 3.581+3.24*floor_id
			kit.part(Vector3(-8.316,y,z),Vector3(.291,.159,6.597),TRIM)
			for j in 3:
				var p := Vector3(-8.398,y+1.611,z+1.967*(j-1))
				if absi(i)>2:
					kit.part(p,Vector3(.139,1.57,1.492),SKY if (j+i)%2==0 else DARK)
				else:
					_bay(kit,p,posmod(j*3+floor_id*4+i*7,5)>=2)
		kit.spindle(Vector3(-8.122,0,z-3.15),Vector3(-8.122,height,z-3.15),.053,.055,TRIM,8)
		kit.part(Vector3(-8.126,height+.31,z+2.),Vector3(.68,.611,1.09),CEMENT)
		kit.spindle(Vector3(-8.017,height,z+2.317),Vector3(-8.017,height+1.765,z+2.317),.025,.016,BAR,6)


func _window(kit: Parts, index: int, z: float) -> void:
	var kind := posmod(index+2+_offset,COLOURS.size())
	var colour: Color = COLOURS[kind]
	var sign_at := Vector3(-7.913,3.051,z)
	kit.part(sign_at,Vector3(.294,.841,5.963),colour)
	kit.part(sign_at+Vector3(.151,.373,0),Vector3(.022,.029,5.771),TRIM)
	kit.part(sign_at+Vector3(.151,-.373,0),Vector3(.022,.029,5.771),TRIM)
	var level := Vector3(-8.082,1.318,z)
	kit.part(level,Vector3(.327,.178,5.868)+Vector3.UP*2.33,Color("283938"))
	for i in 5:
		var centre := Vector3(-7.889,1.371,z+1.137*(i-2))
		var tint := Color("496c6b") if (i+index)%3==1 else Color("364f51")
		if kind==2 or kind==3: tint = Color("554637")
		if i==2: tint = DARK
		tint.a = .5
		kit.part(centre,Vector3(.019,2.183,1.124),tint)
		kit.part(centre+Vector3(.027,.757,0),Vector3(.036,.068,1.137),BAR)
		kit.part(centre+Vector3(.027,.014,.561),Vector3(.036,2.21,.047),TRIM)
		kit.part(centre+Vector3(.028,.931,0),Vector3(.039,.021,.79),LAMP)
		kit.part(centre+Vector3(.027,-.303,0),Vector3(.031,.045,1.137),colour)
		if i==2:
			kit.part(centre+Vector3(.044,-.262,-.49),Vector3(.053,.379,.034),TRIM)
			continue
		if absi(index)<=2: _displays.fill(kind,centre,i,colour)
	kit.part(Vector3(-7.91,.097,z),Vector3(.981,.197,6.17),CEMENT)
	if absi(index)>2: return
	var cover := Vector3(-7.425,2.562,z)
	kit.part(cover,Vector3(.91,.063,5.948),colour,Vector3(0,0,-.183))
	kit.part(cover+Vector3(.441,-.132,0),Vector3(.047,.137,5.945),colour)
	for side: float in [-1.,1.]:
		var end := cover+Vector3(.399,-.109,2.776*side)
		kit.spindle(end,end+Vector3(-.92,-.416,0),.011,.012,BAR,6)
	_displays.outside(kind,z,colour)
	_words(TITLES[kind],sign_at+Vector3(.171,0,0),.551)


func _words(words: String, at: Vector3, height: float) -> void:
	var sign := Label3D.new()
	sign.font = THEME.default_font
	sign.text = words
	sign.font_size = 64
	sign.pixel_size = height/64.
	sign.outline_size = 0
	sign.modulate = LAMP
	sign.rotation.y = PI*.5
	sign.position = at
	_street.add_child(sign)


func _bay(kit: Parts, centre: Vector3, light: bool) -> void:
	kit.part(centre,Vector3(.125,1.71,1.548),BAR)
	kit.part(centre+Vector3(.067,0,0),Vector3(.054,1.507,1.422),SKY if light else DARK)
	kit.part(centre+Vector3(.116,-.82,0),Vector3(.343,.125,1.673),CEMENT)
	kit.part(centre+Vector3(.106,.436,0),Vector3(.026,.055,1.468),TRIM)
	kit.part(centre+Vector3(.106,0,.143),Vector3(.026,1.523,.047),TRIM)
	if light:
		kit.part(centre+Vector3(.106,-.163,-.49),Vector3(.029,1.161,.376),Color("b8b5a5"))
	elif not _low:
		kit.part(centre+Vector3(.35,-.966,.378),Vector3(.443,.537,.823),TRIM)
		kit.spindle(centre+Vector3(.565,-.966,.304),centre+Vector3(.589,-.966,.304),.22,.209,STEEL_GREY)
		for j in 7:
			kit.part(centre+Vector3(.591,-1.138+.057*j,.308),Vector3(.011,.014,.411),CEMENT)
