extends RefCounted
## Shop displays share the facade's single baked mesh and its material.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const PAPER := Color("e6dbc1")
const LACQUER := Color("904928")
const BAMBOO := Color("d09b58")
const METAL := Color("899697")
const CHARCOAL := Color("334646")
const LEAF := Color("567343")
var _kit: Parts
var _low: bool


func _init(batch: Parts, low: bool) -> void:
	_kit = batch
	_low = low


func fill(kind: int, pane: Vector3, index: int, coat: Color) -> void:
	match kind:
		0: _stationery(pane,index)
		1: _prints(pane,index,coat)
		2: _books(pane,index)
		3: _breakfast(pane,index)
		4: _flowers(pane,index)


func _stationery(p: Vector3, i: int) -> void:
	for row in 2:
		var peg := p+Vector3(.037,-.662+.618*row,0)
		_kit.part(peg,Vector3(.072,.036,1.092),PAPER)
		for n in 3:
			var tone: Color = [BAMBOO,LACQUER,METAL,CHARCOAL][(i+n+row)%4]
			var bag := peg+Vector3(.041,.25,.336*(n-1))
			_kit.part(bag,Vector3(.181,.434,.293),tone)
			if _low: continue
			_kit.part(bag+Vector3(.1,-.087,0),Vector3(.039,.173,.216),tone.darkened(.26))
			_kit.part(bag+Vector3(.102,-.036,0),Vector3(.043,.026,.226),PAPER)


func _prints(p: Vector3, i: int, coat: Color) -> void:
	_kit.part(p+Vector3(.055,-.608,0),Vector3(.145,.817,1.1),CHARCOAL)
	for j in 2:
		var at := p+Vector3(.06,.296+.096*sin(i+j),j*.476-.231)
		_kit.part(at,Vector3(.023,.633,.409),PAPER)
		_kit.part(at+Vector3(.023,.066,0),Vector3(.03,.311,.339),BAMBOO if (j+i)%3==1 else coat)
		for row in 2:
			_kit.part(at+Vector3(.021,-.156-.065*row,0),Vector3(.021,.029,.306-.038*row),CHARCOAL)


func _books(p: Vector3, i: int) -> void:
	for shelf in (2 if _low else 4):
		var at := p+Vector3(.044,-.911+shelf*.38,0)
		_kit.part(at,Vector3(.075,.043,1.07),BAMBOO)
		for book in (4 if _low else 9):
			var h := .162+.146*absf(sin(book*2.647+shelf*.813+i))
			var size := .244 if _low else .111
			var card: Color = [METAL,PAPER,LACQUER,CHARCOAL,BAMBOO][(i+book+2*shelf)%5]
			_kit.part(at+Vector3(.03,h*.5,size*book-.477),Vector3(.036,h,size-.013),card)


func _breakfast(p: Vector3, i: int) -> void:
	var top := p+Vector3(.277,-.339,0)
	_kit.part(top-Vector3.UP*.324,Vector3(.434,.68,1.123),LACQUER)
	_kit.part(top,Vector3(.476,.087,1.124),PAPER)
	for j in 2:
		var a := top+Vector3(.031,.044,j*.516-.252)
		for n in (1 if _low else 2+(i+j)%3):
			_kit.spindle(a,a+Vector3.UP*.142,.21,.204,BAMBOO,10)
			a.y += .142
			_kit.spindle(a,a+Vector3.UP*.022,.213,.213,LACQUER,10)
			a.y += .022
		_kit.part(a,Vector3(.441,.139,.441),BAMBOO,Vector3.ZERO,true)


func _flowers(p: Vector3, i: int) -> void:
	for j in 2:
		var pot := p+Vector3(.222,-1.174,j*.471-.232)
		_kit.spindle(pot,pot+Vector3.UP*.416,.112,.214,LACQUER,7)
		var head := pot+Vector3.UP*(.633+.15*sin(i+j))
		_kit.part(head,Vector3(.416,.724,.433),LEAF,Vector3.ZERO,true)
		if _low: continue
		for n in 5:
			var bud := head+Vector3(.145,.166,.096).rotated(Vector3.UP,n*2.4)
			_kit.part(bud,Vector3(.163,.137,.158),PAPER if i%2 else Color("dc785d"),Vector3.ZERO,true)


func outside(kind: int, z: float, coat: Color) -> void:
	if kind in [0,3,4]:
		for i in 12:
			var at := Vector3(-7.421,2.592,z+.491*(i-5.5))
			_kit.part(at,Vector3(.911,.016,.221),PAPER,Vector3(0,0,-.183))
			_kit.part(at+Vector3(.469,-.162,0),Vector3(.015,.144,.223),PAPER)
	if _low: return
	if kind in [0,1,2]:
		var foot := Vector3(-6.765,.023,z+1.156)
		for side: float in [-1.,1.]:
			var top := foot+Vector3(.0,.621,.0)
			_kit.part(top+Vector3(.136*side,.0,0),Vector3(.049,1.272,.73),BAMBOO,Vector3(0,0,.219*side))
		var board := foot+Vector3(.159,.705,.0)
		_kit.part(board,Vector3(.046,.917,.602),coat,Vector3(0,0,.219))
		for j in 4:
			_kit.part(board+Vector3(.058+j*.027,.163-j*.122,0),Vector3(.036,.057,.41),PAPER,Vector3(0,0,.219))
	elif kind==3:
		for j in 3:
			var seat := Vector3(-6.939,.404,z+.737+j*.741)
			_kit.spindle(seat,seat+Vector3.UP*.059,.202,.202,LACQUER,10)
			for n in 4:
				var edge := seat+Vector3(.139,0,0).rotated(Vector3.UP,n*PI*.5)
				_kit.spindle(edge,edge-Vector3.UP*.404,.024,.025,METAL,6)
