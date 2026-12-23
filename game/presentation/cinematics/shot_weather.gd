extends "res://game/presentation/cinematics/shot_insert.gd"
const SNOW := Color("d0e6ea")
const GLASS := Color("74a1ac")
var arm: Node3D
var rig: Skeleton3D
var bone := -1


func assemble(root: Node3D, props: Dictionary) -> void:
	var kit := Parts.new()
	match cause:
		"snow_weather":
			var cuff = props.powder
			arm = cuff.wrist
			rig = cuff.wrist.skeleton
			if rig: bone = rig.find_bone("Forearm")
			# The stars land on sampled triangles of the worn costume.
			for i in range(0,cuff.sites.size(),4):
				var at: Transform3D = cuff.sites[i]
				for j in 6:
					var a := j*PI/3.
					var stem := at.basis.orthonormalized()*Vector3(cos(a),sin(a),0)*.008
					var branch := at.basis.orthonormalized()*Vector3(-sin(a),cos(a),0)*.0022
					Detail.stroke(kit,at.origin,at.origin+stem,.00087,SNOW)
					Detail.stroke(kit,at.origin+stem*.47,at.origin+stem*.77+branch,.00079,GLASS)
			if not cuff.sites.is_empty(): moving = panel(root,kit,"Rime",Vector3.ZERO,.58)
		"frost_weather":
			for i in 6:
				var a := TAU*i/6.
				Detail.stroke(kit,Vector3.ZERO,Vector3(cos(a),sin(a),0)*.005,.001,SNOW)
			pieces = moving_batch(root,kit,17,"BreathIce")
		"fog_weather":
			var width := .015
			for i in 2:
				var side := 1. if i==0 else -1.
				Detail.stroke(kit,Vector3(side*.119,1.383,-.01),Vector3(side*.064,1.288,-.142),width,JADE)
				Detail.stroke(kit,Vector3(side*.064,1.288,-.142),Vector3(0,1.132,-.144),width,JADE)
			kit.part(Vector3(0,1.081,-.142),Vector3(.081,.11,.011),ALLOY)
			kit.part(Vector3(0,1.081,-.15),Vector3(.073,.095,.006),PAPER)
			kit.part(Vector3(-.01,1.091,-.154),Vector3(.032,.04,.004),DARK)
			panel(props.mist.student,kit,"SchoolPass")
			var pool := Parts.new()
			arc(pool,Vector3.ZERO,.149,.006,Color("628186"),26,Basis(Vector3.RIGHT,PI*.5))
			pieces = moving_batch(props.mist.field,pool,5,"StepRipples")
			for i in 5: pieces[i].position = Vector3(-.128 if i%2 else .128,.011,props.mist.stop+i*.258)
		"snowman":
			# Loose, dirty snow on the edge of the bank, clear of the
			# soot on the two packed balls.
			for i in 43:
				var a := i*2.4
				var r := .7+.07*cos(i*3.1)
				var at := Vector3(.729*r*cos(a),.048+.012*cos(i),.502*r*sin(a))
				var size := .019+.011*(i%4)
				kit.part(at,Vector3(size*1.44,size,size),Color("728994") if i%4==1 else SNOW,Vector3.ZERO,true)
			panel(props.snowman.bank,kit,"SnowCrust")
		"whiteout":
			arc(kit,Vector3.FORWARD*.059,.04,.009,ALLOY,20)
			for j in 8:
				var a := j*TAU/8.
				var at := Vector3(cos(a),sin(a),0)*.04
				kit.spindle(at+Vector3.FORWARD*.055,at+Vector3.FORWARD*.069,.005,.004,BRASS,6)
			panel(props.whiteout.canopy,kit,"Hub")
		"freeze":
			var coat: Node3D = props.props.jacket if onsite else props.props.coat
			kit.part(Vector3(.107,-.197,-.104),Vector3(.128,.122,.014),JADE)
			for i in 4: kit.part(Vector3(.107,-.158-.021*i,-.113),Vector3(.079,.007,.004),PAPER)
			for i in 7:
				kit.spindle(Vector3(.052+i*.017,-.249,-.107),Vector3(.05+i*.017,-.313+.034*cos(i*4.),-.115),.009,.001,GLASS,6)
			panel(coat,kit,"FrozenPatch")


func sample(t: float) -> void:
	match cause:
		"snow_weather":
			if not moving: return
			moving.transform = arm.transform*rig.get_bone_global_pose(bone) if bone>=0 else arm.transform
			moving.visible = t>.26
		"frost_weather":
			for i in pieces.size():
				var u := fposmod(.618*i+t*1.53,1.)
				var amount := sin(PI*u)*smoothstep(.24,.52,t)*(1.-smoothstep(.76,.96,t))
				pieces[i].position = Vector3(.181*sin(i*2.4+u*1.7)+u*.11,-.14+.35*u,.36+.434*u+.076*cos(i*2.41))
				pieces[i].scale = Vector3.ONE*maxf(.001,amount)
				pieces[i].rotation.z = i+3.15*u
		"fog_weather":
			for i in pieces.size():
				var u := smoothstep(.12*(4-i),.15+.12*(4-i),t)
				pieces[i].scale = Vector3(1.,1.,.49)*maxf(.001,u)
				pieces[i].visible = u>0. and t<.51+.1*(4-i)
