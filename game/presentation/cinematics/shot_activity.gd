extends "res://game/presentation/cinematics/shot_insert.gd"
## Keep small details on the same side of each cut as their subject.
const FLAT := Basis(Vector3.RIGHT,PI*.5)
const WAX := Color("f0c978")


func assemble(root: Node3D, props: Dictionary) -> void:
	var p: Dictionary = props.props
	match cause:
		"drown","water":
			anchor = props.flood.surface if props.flood else p.water
			for i in 9:
				var leaf := Parts.new()
				var color := RUST if i%3==0 else BRASS
				for j in range(-3,4):
					var half := .009*(4-absi(j))
					leaf.part(Vector3(j*.013,0,0),Vector3(.014,.003,half),color)
				leaf.part(Vector3(.012,.002,0),Vector3(.116,.002,.003),DARK)
				for side: float in [-1.,1.]:
					Detail.stroke(leaf,Vector3(.016,.002,0),Vector3(-.012,.003,.014*side),.002,PAPER)
				pieces.append(panel(anchor,leaf,"RainLeaf",Vector3.ZERO,.48))
		"swarm":
			# A single pale moth crosses against the stream. Bifid antennae
			# and paired eye spots follow the wing hinges, including on seek.
			anchor = Node3D.new()
			root.add_child(anchor)
			var body := Parts.new()
			body.part(Vector3.ZERO,Vector3(.009,.048,.011),BRASS,Vector3.ZERO,true)
			for side: float in [-1.,1.]:
				Detail.stroke(body,Vector3(0,.019,0),Vector3(.016*side,.043,0),.0015,PAPER)
				var wing := Parts.new()
				wing.part(Vector3(.027*side,.007,0),Vector3(.069,.037,.003),PAPER,Vector3(0,0,.59*side),true)
				wing.part(Vector3(.021*side,-.015,0),Vector3(.051,.031,.004),BRASS,Vector3(0,0,-.53*side),true)
				for j in 4:
					Detail.stroke(wing,Vector3(0,0,-.0017),Vector3(.045*side,-.002+.011*j,-.002),.0012,RUST)
				wing.part(Vector3(.037*side,.014,-.002),Vector3(.014,.013,.002),DARK,Vector3.ZERO,true)
				wing.part(Vector3(.038*side,.014,-.003),Vector3(.006,.006,.002),WAX,Vector3.ZERO,true)
				pieces.append(panel(anchor,wing,"Forewing",Vector3.ZERO,.8))
			panel(anchor,body,"Feeler")
		"follow":
			var mark := Parts.new()
			for side: float in [-1.,1.]:
				mark.part(Vector3(.211*side,.011,0),Vector3(.026,.005,.481),BRASS)
				for end: float in [-1.,1.]:
					mark.part(Vector3(.156*side,.011,.23*end),Vector3(.111,.005,.021),PAPER)
			if props.drill:
				anchor = props.drill.field
				for pupil in props.drill.team:
					if pupil==null: continue
					var at: Vector3 = pupil.body.position
					pieces.append(panel(anchor,mark,"Lane",Vector3(at.x,0,at.z)))
			else:
				pieces = moving_batch(root,mark,6,"Lane")
				for i in 6: pieces[i].position = Vector3((i%3-1)*1.52,-1.543,3.1+floori(i/3.)*1.04)
		"ring":
			var dish := Parts.new()
			dish.spindle(Vector3.ZERO,Vector3.UP*.012,.094,.075,DARK)
			arc(dish,Vector3.UP*.016,.082,.007,BRASS,18,FLAT)
			for j in 6:
				dish.part(Vector3(.042*cos(j),.016,.035*sin(j)),Vector3(.045,.01,.032),WAX,Vector3.ZERO,true)
			if props.ritual:
				anchor = props.ritual.field
				for wick in props.ritual.candles: pieces.append(panel(wick.holder,dish,"Wax"))
			else:
				pieces = moving_batch(root,dish,6,"Wax")
				for i in 6: pieces[i].position = Vector3(sin(i*PI/3.)*1.8,-1.53,4.+cos(i*PI/3.)*1.8)
		"neck":
			var iron := Parts.new()
			for i in range(-8,8):
				var x := (i+.5)*.218
				iron.part(Vector3(x,.372,-.018),Vector3(.051,.041,.05),BRASS)
				iron.part(Vector3(x,.372,-.047),Vector3(.015,.017,.014),DARK,Vector3.ZERO,true)
				if i%3==0:
					Detail.stroke(iron,Vector3(x,.331,-.022),Vector3(x+.041,.187,-.054),.013,RUST)
			panel(p.rail,iron,"Ferrules")
			var streamer := Parts.new()
			for j in 3:
				streamer.part(Vector3(.004*j,-.056-.096*j,-.011*j),Vector3(.044-j*.007,.098,.007),RUST,Vector3(.1,0,.075))
			moving = panel(p.rail,streamer,"TornTie",Vector3(-.329,.34,-.042),.48)
		"twin":
			var door: Node3D = props.twin.door.sill
			var hinge := Parts.new()
			for side: float in [-1.,1.]:
				hinge.part(Vector3(side*.421,.047,0),Vector3(.051,.094,.16),ALLOY)
			for i in 14:
				hinge.part(Vector3((i-6.5)*.052,.022,0),Vector3(.031,.009,.124),BRASS,Vector3(0,.415,0))
			panel(door,hinge,"Threshold")
			var badge := Parts.new()
			badge.part(Vector3(0,-.048,0),Vector3(.071,.096,.006),ALLOY)
			badge.part(Vector3(0,-.051,-.004),Vector3(.064,.082,.003),PAPER)
			badge.part(Vector3(-.012,-.038,-.006),Vector3(.024,.033,.003),JADE)
			for i in 3: badge.part(Vector3(0,-.064-.008*i,-.006),Vector3(.051,.003,.002),DARK)
			for side: float in [-1.,1.]:
				Detail.stroke(badge,Vector3(0,0,0),Vector3(.075*side,.204,.111),.009,JADE)
			moving = panel(props.twin.cast,badge,"Card",Vector3(0,1.247,-.166))
		"floor":
			var rings := Parts.new()
			for y: float in [.061,.068,.084]:
				arc(rings,Vector3.UP*y,.0454,.0021,BRASS if y>.08 else JADE,40,FLAT)
			for i in 14:
				var a := 2.4*i
				rings.part(Vector3(.044*cos(a),.085,.044*sin(a)),Vector3(.003,.003,.003),PAPER,Vector3.ZERO,true)
			panel(p.fall.cup,rings,"GildedLip")
			var rows := Parts.new()
			for i in 4:
				var z := .60+.273*i
				rows.part(Vector3(0,.138,z),Vector3(.396,.021,.051),DARK)
				rows.part(Vector3(0,.126,z),Vector3(.361,.006,.033),PAPER)
				for side: float in [-1.,1.]:
					rows.part(Vector3(.15*side,.19,z),Vector3(.004,.10,.004),ALLOY)
					rows.part(Vector3(.099*side,-.288,z),Vector3(.049,.002,.242),JADE)
			panel(p.fall.well,rows,"ReflectedTubes",Vector3.ZERO,.64)
		"campus_fall":
			var wall := Parts.new()
			for level in 8:
				for col in range(-3,4):
					if (col+level*3)%4!=0: continue
					var at := Vector3(col*.74,-level*.91-.331,-.137)
					wall.part(at,Vector3(.311,.139,.144),ALLOY)
					for j in 6:
						wall.part(at+Vector3(.063,j*.017-.043,-.074),Vector3(.139,.008,.009),DARK)
					arc(wall,at+Vector3(-.079,0,-.078),.054,.008,DARK,12)
					for j in 3:
						wall.part(at+Vector3(-.079,0,-.081),Vector3(.089,.009,.007),DARK,Vector3(0,0,PI*j/3.))
					Detail.stroke(wall,at+Vector3(.15,0,0),at+Vector3(.278,.024,.07),.018,BRASS)
			panel(p.fall.facade,wall,"WindowVents")


func sample(t: float) -> void:
	match cause:
		"drown","water":
			for i in pieces.size():
				var wind := t*5.6+i*2.4
				var z := .51+.316*(i%4) if onsite else -3.96+.34*(i%4)
				pieces[i].position = Vector3((i-4)*.277+.135*sin(wind),.013+.009*cos(3.*wind),z-.35*t)
				pieces[i].rotation = Vector3(.12*sin(wind),wind*.56,.19*cos(wind))
		"swarm":
			var u := smoothstep(.33,.827,t)
			anchor.position = Vector3(.77-1.04*u,.175+.131*sin(t*24.),1.48-1.207*u)
			anchor.rotation.z = .314*sin(t*17.)
			anchor.visible = t<.84
			for i in 2: pieces[i].rotation.y = (.52+.44*sin(t*115.))*(1. if i==0 else -1.)
		"neck": moving.rotation.z = -.15+.36*sin(12.*t)+.052*sin(37.*t)
		"twin": moving.rotation.z = .083*sin(t*21.)*(1.-smoothstep(.39,.63,t))
