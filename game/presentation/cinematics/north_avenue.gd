extends Node3D
## Origin at the middle of the sliding vehicle gate. The driver leaves
## the campus along -Z. An unbroken mesh carries both intersecting roads.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Mirror := preload("res://game/presentation/cinematics/cut_rearview.gd")
const Terrace := preload("res://game/presentation/cinematics/street_terrace.gd")
const Trees := preload("res://game/presentation/cinematics/west_trees.gd")
const Roadside := preload("res://game/presentation/cinematics/west_street.gd")
const ROAD := preload("res://game/presentation/cinematics/north_road.gdshader")
const CENTRE := -1.879
const CROSS := -18.38
const VERGE := 4.36
const PATH := 3.68
const GROUND := .012
const WALK := .144
const DARK := Color("273436")
const SILL := Color("747c7e")
const POST := Color("475759")
const CHALK := Color("beb59d")
const LINE := Color("db9c32")
const GLASS := Color("6c8384")
const BULBS := [Color("551e14"),Color("5b4122"),Color("46ff91")]
var road := ShaderMaterial.new()
var trees := Trees.new()
var _low := false


func build(low: bool, inside: bool) -> void:
	name = "LastJunction"
	_low = low
	var kit := Parts.new()
	var lamps := Parts.new()
	_streets()
	_signal(kit,lamps)
	_kerbs(kit,inside)
	_town(kit)
	if inside:
		_horizon(kit)
		_terraces()
		_corners(kit)
		_bus_stop(kit)
		var line := Node3D.new()
		line.position = Vector3(CENTRE,WALK,-68.43)
		line.scale.x = 1.176
		add_child(line)
		trees.plant(line,low)
		_lamps(kit,lamps)
	else:
		_shops_by_gate()
	var surfaces := Mirror.mount(self,kit)
	surfaces.name = "Footpaths"
	surfaces.material_override = _facade()
	Mirror.mount(self,lamps,true).name = "TrafficLights"
	for part: GeometryInstance3D in find_children("*","GeometryInstance3D",true,false):
		part.layers = CampusLighting.CUT_LAYER
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func sample(t: float, at: Vector2) -> void:
	road.set_shader_parameter("vehicle",at)
	if trees.leaves.shader!=null: trees.leaves.set_shader_parameter("seconds",t)


func _facade() -> ShaderMaterial:
	var finish := ShaderMaterial.new()
	finish.shader = Roadside.WALL
	finish.set_shader_parameter("grain",Roadside.PAVERS)
	return finish


func _plane(title: String, at: Vector3, size: Vector2, finish: Material, offset := false) -> void:
	var mesh := PlaneMesh.new()
	mesh.size = size
	var strip := MeshInstance3D.new()
	strip.name = title
	strip.mesh = mesh
	mesh.material = finish
	if offset: mesh.center_offset = at
	else: strip.position = at
	add_child(strip)


func _streets() -> void:
	var surface := ReferenceFinishes.material("D03",CampusData.tier)
	road.shader = ROAD
	road.set_shader_parameter("paving",Roadside.PAVERS)
	road.set_shader_parameter("simple",_low)
	road.set_shader_parameter("junction",Vector2(CENTRE,CROSS))
	road.set_shader_parameter("verge",VERGE)
	if surface!=null: road.set_shader_parameter("asphalt",surface.albedo_texture)
	_plane("Intersection",Vector3(CENTRE,GROUND,-158.03),Vector2(142.,316.),road,true)
	var footway := ShaderMaterial.new()
	footway.shader = Roadside.PAVING
	footway.set_shader_parameter("paving",Roadside.PAVERS)
	footway.set_shader_parameter("pavement",true)
	footway.set_shader_parameter("simple",_low)
	if surface!=null: footway.set_shader_parameter("asphalt",surface.albedo_texture)
	for side: float in [-1.,1.]:
		var x := CENTRE+side*(VERGE+.5*PATH)
		_plane("Pavement",Vector3(x,WALK,CROSS-VERGE-61.),Vector2(PATH,122.),footway)
		_plane("Entrance",Vector3(x,WALK,CROSS+VERGE+6.087),Vector2(PATH,12.174),footway)


func _kerbs(kit: Parts, inside: bool) -> void:
	for side: float in [-1.,1.]:
		var x := CENTRE+side*(VERGE+.043)
		var trim := Vector3(.123,WALK,.0)
		kit.part(Vector3(x,WALK*.5,CROSS-VERGE-61.),trim+Vector3.BACK*122.,CHALK)
		kit.part(Vector3(x,WALK*.5,CROSS+VERGE+6.087),trim+Vector3.BACK*12.174,CHALK)
		for zsign: float in [-1.,1.]:
			var corner := Vector3(x,.073,CROSS+zsign*(VERGE+.059))
			kit.part(corner+Vector3(side*24.,0,0),Vector3(48.,WALK,.118),CHALK)
			kit.part(corner+Vector3(side*25.859,-.023,zsign*2.035),Vector3(44.382,.168,4.13),SILL)
			for d in 4:
				var bollard := corner+Vector3(.36*side,0.,zsign*(.47+d*1.125))
				kit.spindle(bollard,bollard+Vector3.UP*.905,.087,.064,POST,9)
				kit.spindle(bollard+Vector3.UP*.71,bollard+Vector3.UP*.826,.071,.07,LINE,9)
		if not inside: continue
		for i in (7 if _low else 11):
			var a := Vector3(x-.245*side,GROUND+.007,-26.734-8.14*i)
			kit.part(a,Vector3(.298,.012,.58),DARK)
			for j in 8:
				kit.part(a+Vector3(0,.009,j*.065-.226),Vector3(.285,.007,.019),SILL)
		for i in (6 if _low else 10):
			var z := -31.113-3.55*i
			if side>0. and i in [1,2]: continue
			var corner := Vector3(x+side*.205,WALK,z)
			for h: float in [.251,.829]:
				kit.part(corner+Vector3(0,h,-1.781),Vector3(.061,.057,3.577),POST)
			for n in 10:
				var upright := corner+Vector3(0,.538,-.355*n)
				kit.part(upright,Vector3(.03,.529,.036),SILL)
			for j in 2:
				var e := corner+Vector3(0,.432,-3.55*j)
				kit.part(e,Vector3(.078,.874,.079),POST)
				kit.part(e+Vector3(0,.316,.0),Vector3(.084,.067,.083),CHALK)


func _signal(kit: Parts, lamps: Parts) -> void:
	var a := Vector3(CENTRE+VERGE+.535,WALK,-26.395)
	var b := a+Vector3.UP*5.418
	kit.spindle(a,b,.122,.074,SILL)
	kit.spindle(a,a+Vector3.UP*.865,.154,.132,POST)
	kit.spindle(b,b+Vector3.LEFT*6.127,.081,.054,SILL)
	kit.spindle(b-Vector3.UP*.652,b+Vector3.LEFT*1.99,.057,.043,SILL)
	var signal_at := b+Vector3(-4.311,-.496,.0)
	kit.part(signal_at,Vector3(1.526,.571,.281),DARK)
	for side: float in [-1.,1.]:
		kit.part(signal_at+Vector3(.375*side,.371,0),Vector3(.061,.316,.082),POST)
	for i in 3:
		var p := signal_at+Vector3(.474*(i-1),0,.119)
		kit.spindle(p,p+Vector3.BACK*.107,.226,.231,POST,20)
		kit.part(p+Vector3(0,.203,.202),Vector3(.461,.042,.381),DARK,Vector3(-.085,0,0))
		lamps.spindle(p+Vector3.BACK*.106,p+Vector3.BACK*.121,.192,.194,BULBS[i],24)
	# The reverse is a pedestrian signal facing the people at the gate.
	var end := Vector3(CENTRE-VERGE-.418,WALK,-10.889)
	kit.spindle(end,end+Vector3.UP*3.09,.079,.065,POST)
	kit.part(end+Vector3(.0,2.574,-.146),Vector3(.454,.832,.293),DARK)
	for i in 2:
		var p := end+Vector3(.0,2.758-.371*i,-.299)
		lamps.spindle(p,p+Vector3.FORWARD*.039,.139,.14,Color("d04422") if i==0 else DARK,17)


func _terraces() -> void:
	var length := 6 if _low else 10
	for side: int in [-1,1]:
		var row := Node3D.new()
		row.name = "Shops" if side<0 else "AcrossTheStreet"
		row.position = Vector3(CENTRE,WALK,-43.14 if side<0 else -45.181)
		if side>0: row.rotation.y = PI
		add_child(row)
		var brick := Parts.new()
		var start := -length if side<0 else -2
		var stop := 2 if side<0 else length
		Terrace.new().build(row,brick,_low,start,stop,side*2)
		var block := Mirror.mount(row,brick)
		block.name = "Flats"
		block.material_override = _facade()


func _town(kit: Parts) -> void:
	# Distant apartment blocks close the sight line beyond the two
	# branches. Their window bands carry through the junction's haze.
	for side: float in [-1.,1.]:
		for i in 8:
			if i==4: continue
			var h := 11.804+fposmod(i*5.781+side,12.)
			var x := CENTRE+side*(16.+(i%4)*13.389)
			var z := -110.-14.221*sin(i*2.13) if i<4 else -7.831
			var tint := Color("998576") if i%3==0 else CHALK
			kit.part(Vector3(x,h*.5,z),Vector3(13.33,h,9.774),tint)
			for floor_id in int((h-1.)/3.12):
				var y := 2.11+floor_id*3.12
				kit.part(Vector3(x,y,z),Vector3(13.514,1.423,9.869),GLASS)
			for j in 6:
				kit.part(Vector3(x+2.45*(j-2.5),h*.5,z),Vector3(.571,h,10.04),tint)
		for i in 3:
			var at := Vector3(CENTRE+side*(i*15.871+13.741),7.01,-122.153+10.114*sin(i+side))
			kit.part(at,Vector3(15.776,17.267,11.),Color("b8ac92"))
			for j in 5:
				var p := at+Vector3(0,3.109*j-5.49,5.487)
				kit.part(p,Vector3(14.421,1.229,.153),GLASS)


func _lamps(kit: Parts, lamps: Parts) -> void:
	for side: float in [-1.,1.]:
		for i in (4 if _low else 6):
			var bottom := Vector3(CENTRE+side*4.798,WALK,-32.451-i*16.46+side*2.659)
			var top := bottom+Vector3.UP*6.834
			var rim := top+Vector3(-side*1.574,.276,.0)
			kit.spindle(bottom,top,.106,.057,POST,10)
			kit.spindle(bottom,bottom+Vector3.UP*.762,.139,.121,SILL,10)
			kit.spindle(top,rim,.061,.047,POST,9)
			kit.part(rim,Vector3(1.012,.148,.439),SILL,Vector3.ZERO,true)
			lamps.part(rim-Vector3.UP*.046,Vector3(.883,.154,.359),CHALK,Vector3.ZERO,true)


func _bus_stop(kit: Parts) -> void:
	var at := Vector3(CENTRE+VERGE+1.572,WALK,-39.531)
	kit.part(at+Vector3(.6,1.489,0.),Vector3(.081,1.714,4.917),GLASS)
	kit.part(at+Vector3(.61,1.417,0.),Vector3(.109,.126,4.984),Color("496b65"))
	kit.part(at+Vector3(0,2.61,0.),Vector3(1.992,.164,5.915),POST,Vector3(0,0,-.083))
	for side: float in [-1.,1.]:
		var end := at+Vector3(.529,.0,side*2.529)
		kit.spindle(end,end+Vector3.UP*2.598,.085,.069,SILL)
		kit.part(end+Vector3(-.688,2.319,0.),Vector3(1.656,.427,.104),Color("3c6958"))
		kit.part(end+Vector3(-.604,2.327,.055),Vector3(.974,.062,.018),CHALK)
	for i in 4:
		var a := at+Vector3(.124,.482,.59*(i-1.512))
		kit.part(a,Vector3(.493,.083,.537),Color("755746"))
		kit.spindle(a-Vector3.UP*.49,a,.082,.079,SILL)


func _corners(kit: Parts) -> void:
	# The gables at the junction face across the zebra, rather than
	# along the avenue like the five narrow shop bays on each side.
	for side: float in [-1.,1.]:
		var end := -25.92 if side<0. else -29.4
		var at := Vector3(CENTRE+side*12.4,WALK,end)
		var storeys := 3 if side<0. else 4
		_gable(kit,at,side,storeys)
		for j in 4:
			var curb := at+Vector3((j-1.5)*1.739,.491,1.726)
			kit.spindle(curb-Vector3.UP*.517,curb+Vector3.UP*.286,.111,.071,SILL,10)
			kit.spindle(curb+Vector3.UP*.112,curb+Vector3.UP*.204,.085,.083,LINE,10)
		for i in 3:
			var h := 8.054+1.761*(i%2)
			var block := at+Vector3(side*(10.31+11.873*i),h*.5,-4.982)
			kit.part(block,Vector3(11.786,h,9.91),CHALK)
			for j in 2:
				kit.part(block+Vector3(0,3.28*j-2.07,4.971),Vector3(11.77,1.989,.24),POST)
			for j in 9:
				kit.part(block+Vector3(1.353*j-5.371,.0,5.136),Vector3(.12,h,.101),SILL)


func _gable(kit: Parts, at: Vector3, side: float, storeys: int) -> void:
	var height := 3.617+3.24*storeys
	kit.part(at+Vector3(.0,1.68,.038),Vector3(7.897,3.327,.118),POST)
	for i in 4:
		var sill := at+Vector3((i-1.5)*1.918,1.623,.103)
		kit.part(sill,Vector3(1.773,2.436,.082),GLASS)
		kit.part(sill+Vector3(.0,.733,.063),Vector3(1.781,.079,.079),DARK)
		kit.part(sill+Vector3(.0,-.074,.063),Vector3(.055,2.389,.079),DARK)
		for n in 6:
			var x := .253*n-.615
			kit.part(sill+Vector3(x,.078,.047),Vector3(.077,2.277,.043),SILL)
	kit.part(at+Vector3(0,3.108,.178),Vector3(7.984,.436,.417),
		Color("3b6758") if side<0. else Color("874435"))
	kit.part(at+Vector3(.0,3.317,.526),Vector3(8.121,.091,1.164),CHALK)
	for j in storeys:
		var y := 3.581+3.24*j
		kit.part(at+Vector3(0,y,.043),Vector3(8.092,.173,.232),CHALK)
		for i in 3:
			var window := at+Vector3(2.418*(i-1),y+1.61,.079)
			kit.part(window,Vector3(1.664,1.727,.164),DARK)
			kit.part(window+Vector3.BACK*.094,Vector3(1.491,1.551,.041),GLASS if (i+j)%2==0 else POST)
			kit.part(window+Vector3(.093,.0,.143),Vector3(.046,1.57,.059),CHALK)
			kit.part(window+Vector3(0,.406,.143),Vector3(1.517,.046,.055),CHALK)
			kit.part(window+Vector3(0,-.847,.17),Vector3(1.726,.145,.404),CHALK)
	var gutter := at+Vector3(-side*3.61,.0,.149)
	kit.spindle(gutter,gutter+Vector3.UP*height,.067,.058,SILL,8)


func _shops_by_gate() -> void:
	# The camera now faces the short return of the shops between
	# the campus wall and the zebra. Their gables face the crossing.
	var sites: Array[Transform3D] = []
	for side: int in [-1,1]:
		var row := Node3D.new()
		row.position = Vector3(CENTRE,WALK,-7.13+side*4.021)
		if side>0: row.rotation.y = PI
		add_child(row)
		var trim := Parts.new()
		Terrace.new().build(row,trim,_low,0,1,2 if side<0 else 0)
		var wall := Mirror.mount(row,trim)
		wall.material_override = _facade()
		var end := Node3D.new()
		end.position = Vector3(CENTRE+12.4*side,WALK,-13.731)
		end.rotation.y = PI
		add_child(end)
		var corner := Parts.new()
		_gable(corner,Vector3.ZERO,-side,3 if side<0 else 2)
		Mirror.mount(end,corner).material_override = _facade()
		var x := CENTRE+side*(VERGE+(1.538 if side>0 else 1.163))
		var z := -5.211 if side<0 else -5.819
		var bend := Basis(Vector3.UP,side*1.466)
		if side>0: bend = bend.scaled(Vector3(.812,.917,.873))
		sites.append(Transform3D(bend,Vector3(x,WALK-.01,z)))
	trees.plant(self,_low,sites)


func _horizon(kit: Parts) -> void:
	# Keep the vanishing point open between the last two rows. Give
	# the road a far bank to fade against instead of a bare sky seam.
	for side: float in [-1.,1.]:
		for i in 6:
			var z := -136.61-16.387*i
			var at := Vector3(CENTRE+side*(11.73+1.746*sin(side+i*4.459)),0,z)
			var floors := 4+posmod(i*5+int(side),6)
			var height := 3.124*floors
			var wash := Color("c0b89f") if i%2==0 else Color("a69982")
			kit.part(at+Vector3.UP*(height*.5),Vector3(9.14,height,15.884),wash)
			for j in floors:
				var row := at+Vector3.UP*(1.762+3.124*j)
				kit.part(row+Vector3(-4.573*side,0,0),Vector3(.094,1.412,14.931),GLASS)
				kit.part(row+Vector3(0,0,7.944),Vector3(8.169,1.412,.114),GLASS)
			for j in 4:
				var mullion := at+Vector3((j-1.5)*2.311,height*.5,8.033)
				kit.part(mullion,Vector3(.452,height,.174),wash)
			kit.part(at+Vector3(1.36,height+.64,.821),Vector3(4.881,1.564,5.021),CHALK)
		for i in 9:
			var root := Vector3(CENTRE+side*(5.41+.36*sin(i)),WALK,-104.21-i*8.978+side*1.729)
			var h := 4.246+.608*sin(1.712*i+side)
			kit.spindle(root,root+Vector3.UP*h,.188,.129,POST,6)
			var tint := Color("717b50") if i%2==0 else Color("576c47")
			kit.part(root+Vector3.UP*h,Vector3(3.77,h*.71,4.17),tint,Vector3(0,i,.17),true)
			kit.part(root+Vector3(side*.753,h+.94,.56),Vector3(2.84,2.976,3.57),tint,Vector3(0,i,.49),true)
