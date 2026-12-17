extends RefCounted
## The chase is usually seen over the rim. On the last look down we see
## all the way to the footwell, including the collar behind the hub.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Mirror := preload("res://game/presentation/cinematics/cut_rearview.gd")
const Cockpit := preload("res://game/presentation/cinematics/cut_cockpit.gd")
const SHELL := Color("282e30")
const VINYL := Color("363d3e")
const NOTCH := Color("101516")
const STEEL := Color("757d79")
const BONE := Color("cac6ad")
const SLANT := Vector3(-.307,0.,0.)


static func fit(cab: Cockpit) -> void:
	cab.bay.get_node("ColumnShroud").hide()
	var kit := Parts.new()
	# Attach both stalks to the stationary shaft, clear of the grips.
	var axis := cab.bay.get_node("SteeringColumn") as Node3D
	var pipe := Parts.new()
	pipe.spindle(Vector3(0,0,-.231),Vector3(0,0,-.063),.091,.062,SHELL,28)
	pipe.spindle(Vector3(0,0,-.083),Vector3(0,0,-.059),.066,.063,VINYL,28)
	pipe.spindle(Vector3(0,0,-.06),Vector3(0,0,-.046),.059,.056,NOTCH,28)
	pipe.spindle(Vector3(0,0,-.047),Vector3(0,0,-.044),.049,.048,SHELL,28)
	pipe.spindle(Vector3(0,0,-.044),Vector3(0,0,-.041),.018,.017,Color("4b5354"),6)
	pipe.spindle(Vector3(0,0,-.041),Vector3(0,0,-.039),.014,.014,NOTCH,6)
	for side: float in [-1.,1.]:
		var stalk := Vector3(.173*side,.004,-.087)
		var end := stalk+Vector3(.074*side,.003,.021)
		pipe.spindle(Vector3(0.,-.011,-.104),stalk,.012,.008,SHELL)
		pipe.spindle(stalk,end,.012,.017,VINYL)
		for i in 5:
			var at := .3+i*.139
			pipe.spindle(stalk.lerp(end,at),stalk.lerp(end,at+.032),.016,.016,
				STEEL if i==0 else NOTCH)
		pipe.part(end,Vector3(.016,.033,.032),SHELL,Vector3.ZERO,true)
		pipe.part(end+Vector3(-side*.012,.002,.015),Vector3(.009,.002,.001),BONE)
	Mirror.mount(axis,pipe).name = "IndicatorStalks"
	# A rubber knee bolster is set back under the existing fascia. Nothing
	# here crosses the plane of the rim, even in a steep downward shot.
	kit.part(Vector3(-.083,-.418,-.602),Vector3(.611,.177,.183),SHELL,SLANT)
	kit.part(Vector3(-.079,-.343,-.567),Vector3(.628,.067,.159),VINYL,SLANT,true)
	kit.part(Vector3(-.088,-.37,-.511),Vector3(.584,.004,.007),NOTCH,SLANT)
	kit.part(Vector3(-.22,-.319,-.544),Vector3(.114,.046,.03),NOTCH,SLANT)
	for i in 4:
		var a := Vector3(-.259+.026*i,-.316,-.527)
		kit.part(a,Vector3(.023,.031,.009),VINYL,SLANT)
		if i%2==0: kit.part(a+Vector3(.0,.002,.005),Vector3(.009,.002,.002),STEEL)
	_console(kit)
	_trousers(kit)
	kit.part(Vector3(0,-.787,-.481),Vector3(.434,.024,.554),NOTCH)
	for rib in 15:
		kit.part(Vector3((rib-7)*.026,-.775,-.481),Vector3(.019,.006,.534),SHELL)
	kit.part(Vector3(.0,-.897,-.117),Vector3(2.15,.057,1.648),NOTCH)
	kit.part(Vector3(.952,-.65,-.101),Vector3(.081,.637,1.579),SHELL)
	kit.part(Vector3(-.48,-.705,-.101),Vector3(.071,.564,1.579),SHELL)
	Mirror.mount(cab.bay,kit).name = "LowerFascia"


static func _console(kit: Parts) -> void:
	kit.part(Vector3(.378,-.511,-.463),Vector3(.291,.362,.134),SHELL,SLANT)
	var plate := Vector3(.378,-.403,-.429)
	kit.part(plate,Vector3(.277,.106,.012),NOTCH,SLANT)
	var normal := Basis.from_euler(SLANT)
	for x: float in [-.086,.0,.086]:
		var p := plate+Vector3(x,0,0)
		kit.spindle(p,p+normal.z*.014,.037,.034,STEEL,22)
		kit.spindle(p+normal.z*.014,p+normal.z*.028,.032,.029,VINYL,22)
		kit.part(p+normal*Vector3(0,.019,.029),Vector3(.004,.013,.002),BONE,SLANT)
		for i in 9:
			var angle := -2.14+i*.535
			var colour := STEEL
			if x>0.: colour = Color("577688") if i<5 else Color("934b44")
			kit.part(p+normal*Vector3(sin(angle)*.041,cos(angle)*.041,.006),
				Vector3(.003,.005,.002),colour,SLANT)
	for sign_x: float in [-1.,1.]:
		kit.part(plate+Vector3(sign_x*.142,-.034,.004),Vector3(.005,.198,.009),STEEL,SLANT)
	kit.part(Vector3(.381,-.601,-.156),Vector3(.256,.247,.4),SHELL,Vector3(-.08,0,0))
	kit.part(Vector3(.372,-.494,-.225),Vector3(.216,.093,.242),NOTCH,Vector3(-.059,0,0),true)
	kit.spindle(Vector3(.383,-.506,-.232),Vector3(.381,-.421,-.202),.071,.027,VINYL)
	kit.spindle(Vector3(.381,-.421,-.202),Vector3(.381,-.382,-.193),.019,.019,STEEL)
	kit.part(Vector3(.38,-.377,-.186),Vector3(.083,.087,.097),VINYL,SLANT,true)


static func _trousers(kit: Parts) -> void:
	var cloth := Color("232b39")
	for side: float in [-1.,1.]:
		var knee := Vector3(side*.163,-.494,-.255)
		var hip := Vector3(side*.127,-.627,.187)
		kit.spindle(hip,knee,.121,.081,cloth,15)
		kit.part(knee,Vector3(.176,.151,.177),cloth,Vector3(-.26,.04*side,0.),true)
		kit.spindle(knee,knee+Vector3(.014*side,-.386,-.129),.078,.058,cloth,11)
		for n in 4:
			kit.part(knee+Vector3(.0,.059-n*.008,.008+n*.039),Vector3(.147,.043,.039),
				Color("2c3545"),Vector3(-.065,side*.094*(n-2),side*.075),true)
