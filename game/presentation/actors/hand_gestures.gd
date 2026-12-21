extends RefCounted
## Metric wrist/contact targets and the finger keyframes used by both play and film.
const Contacts := preload("res://game/presentation/actors/hand_contacts.gd")
const LENGTH := {"inspect": 1.5, "pickup": .88, "drop": .85, "door": .81, "drawer": .92, "keyboard": 1.02,
	"usb": .91, "key": 1.0, "card": 1.18, "pill": 1.62, "snack": 1.48, "medkit": 1.60, "chalk": 1.12,
	"watch": 1.46, "map": 1.52, "radio": .9, "wake": 1.42, "cover": .92, "phone_tap": .68}
const GRIP_PHASE := {"pickup": .42, "drop": .56}
const WHEEL_TURN_DEGREES := 57.0
const WHEEL_CENTER := Vector3(-.007,-.197,-.392)
const WHEEL_UP := Vector3(0,.89,-.455)
# Centre of the 29 mm leather rim in each student's wrist space. These points
# and the steer finger rotations are fitted against the final skinned surfaces.
const WHEEL_PAD := {
	"lin":Vector3(.00017,.08846,-.03726), "shen":Vector3(.00017,.08855,-.03668),
	"qiao":Vector3(.00026,.08862,-.03847), "xu":Vector3(.00021,.08855,-.03924),
}
const REFLECTION := Basis(Vector3(-1,0,0), Vector3.UP, Vector3.BACK)
# Rest points are camera-local metres, authored for the right wrist.
# Five knuckles and the second thumb joint use short axis-angle corrections
# in degrees after the relaxed reference grips are blended.
const INSPECT := {
	"lin": {
		"wrist": Vector3(0.03535, -0.06347, -0.24395), "pole": Vector3(0.30748, -0.45395, -0.08026),
		"across": Vector3(-0.840831, -0.5404, -0.031161), "along": Vector3(-0.540544, 0.835229, 0.101022),
		"rest": 1.0, "thumb": 0.6962,
		"bend": [0.26, 1.0, 1.0, 0.9985, 0.71],
		"turns": [
			Vector3(-9.64, 17.06, -18.0), Vector3(11.33, -7.79, -16.0), Vector3(-6.57, -11.66, -6.64),
			Vector3(-9.6, -2.32, 2.96), Vector3(0.99, 5.41, -2.48), Vector3(6.73, 1.8, 8.71),
		],
	},
	"shen": {
		"wrist": Vector3(0.03535, -0.06888, -0.20976), "pole": Vector3(0.32352, -0.43469, -0.08139),
		"across": Vector3(-0.790342, -0.58376, -0.185966), "along": Vector3(-0.408453, 0.728286, -0.550242),
		"rest": 0.807, "thumb": 0.9978,
		"bend": [0.26, 1.0, 1.0, 1.0, 0.8904],
		"turns": [
			Vector3(-2.63, 9.43, -2.25), Vector3(18.99, 7.02, -18.0), Vector3(-1.52, -5.06, -2.61),
			Vector3(9.85, -6.07, 0.99), Vector3(-8.92, 0.61, 3.97), Vector3(0.04, -0.33, -3.89),
		],
	},
	"qiao": {
		"wrist": Vector3(0.02763, -0.05314, -0.22785), "pole": Vector3(0.31265, -0.44843, -0.08079),
		"across": Vector3(-0.868462, -0.489988, 0.075403), "along": Vector3(-0.469799, 0.764845, -0.440796),
		"rest": 0.6724, "thumb": 0.2463,
		"bend": [0.0, 0.0, 0.0, 0.66, 0.0783],
		"turns": [
			Vector3(13.52, 16.16, 10.38), Vector3(6.34, 4.99, -2.92), Vector3(4.89, -5.62, -14.0),
			Vector3(1.44, 3.52, -10.28), Vector3(-3.34, -1.51, -14.0), Vector3(0.84, 0.5, 4.07),
		],
	},
	"xu": {
		"wrist": Vector3(0.0357, -0.07261, -0.20721), "pole": Vector3(0.29071, -0.46863, -0.07837),
		"across": Vector3(-0.799067, -0.511317, -0.316302), "along": Vector3(-0.43758, 0.85536, -0.277279),
		"rest": 0.0, "thumb": 0.819,
		"bend": [0.26, 1.0, 0.7797, 1.0, 0.7695],
		"turns": [
			Vector3(1.45, 9.18, -6.4), Vector3(6.51, -12.54, -3.37), Vector3(8.21, -4.19, -10.54),
			Vector3(20.0, -5.08, -5.93), Vector3(-10.62, 7.78, 6.85), Vector3(4.18, 4.07, 1.76),
		],
	},
}

const AXES := {
	"rest": [Vector3(-.75,-.11,-.65),Vector3(-.22,.87,-.44)],
	"palm": [Vector3(-.89,.18,.32),Vector3(.12,.87,-.30)],
	"torch": [Vector3(.36,-.64,.68),Vector3(.23,.80,.56)],
	"brolly": [Vector3(-.28,-.94,.19),Vector3(-.75,.02,-.67)],
	"phone": [Vector3(.19,-.97,-.12),Vector3(-.96,-.16,.19)],
	"reach": [Vector3(.70,.43,-.58),Vector3(-.33,.49,-.81)],
	"down": [Vector3(.88,-.18,-.44),Vector3(-.46,-.06,-.88)],
	"pinch": [Vector3(.51,-.29,.81),Vector3(-.58,.54,-.65)],
	"overhand": [Vector3(.34,.20,-.92),Vector3(-.55,.79,-.13)],
	"support": [Vector3(.10,-.67,-.73),Vector3(-.73,.38,-.46)],
	"watch": [Vector3(.15,.97,-.10),Vector3(-.98,.14,-.11)],
	"page": [Vector3(.93,.04,.32),Vector3(-.19,.85,-.48)],
	"shield": [Vector3(.90,.20,.39),Vector3(-.20,.92,.16)],
	"wheel": [Vector3(.27,-.92,.28),Vector3(.34,-.427,-.84)],
}


static func axes(x: Vector3, y: Vector3) -> Basis:
	var right := x.normalized()
	var up := (y - y.dot(right) * right).normalized()
	return Basis(right, up, right.cross(up))


static func frame(orientation: String, left: bool) -> Basis:
	var v: Array = AXES[orientation]
	var b := axes(v[0], v[1])
	return REFLECTION * b * REFLECTION if left else b


static func pose(wrist: Vector3, orientation: String, initial: String, final: String, blend: float, left: bool) -> Dictionary:
	if left: wrist.x *= -1.
	return {"position": wrist, "basis": frame(orientation, left), "from": initial, "to": final,
		"blend": blend, "object": "", "prop": Transform3D.IDENTITY}


static func put(p: Dictionary, item: String, grip: Vector3, model_axes: Basis = Basis.IDENTITY, model_anchor: Vector3 = Vector3.ZERO) -> Dictionary:
	p.object = item
	p.prop = Transform3D(model_axes, grip - model_axes * model_anchor)
	return p


static func finger(length_ratio: float, left: bool, point: Vector3) -> Vector3:
	if left: point.x *= -1
	return point * length_ratio


## V02/V03/V08. Fit a single grip in metres before hand sway. The X
## axis of the torch hand points back along the barrel. Its rotation
## leaves the switch under the thumb, including while changing gait.
static func equipped(item: String, left: bool, ratio: float, other := "", walk := 0., sprint := 0., crouched := false, character: String = StudentCast.DEFAULT) -> Dictionary:
	if item.is_empty(): return {}
	var s := -1. if left else 1.
	var p: Dictionary
	match item:
		"torch":
			var fit: Dictionary = Contacts.TABLE.lamp[character]
			var grip := finger(1.,left,fit.grip)
			var align := axes(fit.along,fit.across)
			var at := Vector3(.069,-.243,-.286)
			var back := Vector3(.072,-.157,.982)
			var across := Vector3(-.947,-.303,.038)
			if other == "phone":
				at = Vector3(.172,-.264,-.369)
				back = Vector3(-.048,-.117,.992)
			elif other == "brolly":
				at = Vector3(.109,-.276,-.231)
				back = Vector3(-.062,.038,.997)
			elif crouched:
				at = Vector3(.117,-.311,-.379)
				back = Vector3(.16,.25,.95)
				across = Vector3(-.602,-.754,.267)
			at = at.lerp(Vector3(.116,-.221,-.451),walk).lerp(Vector3(.155,-.143,-.417),sprint)
			back = back.lerp(Vector3(.028,-.07,.997),walk).lerp(Vector3(.095,-.272,.958),sprint)
			across = across.lerp(Vector3(-.613,-.785,-.096),walk).lerp(Vector3(-.638,-.707,-.24),sprint)
			p = pose(Vector3.ZERO,"torch","lamp","lamp",1.,left)
			p.basis = axes(back, across) * align.transposed()
			anchored(p,at,grip)
			return put(p,item,grip,align*Basis(Vector3.UP,PI*.5*s),Vector3(0,.04,.010))
		"brolly":
			var fit: Dictionary = Contacts.TABLE.rain[character]
			var grip := finger(1.,left,fit.grip)
			var align := axes(fit.along,fit.across)
			if left: align = REFLECTION * align * REFLECTION
			var at := Vector3(-.137,-.066,-.214)
			var shaft := Vector3(-.233, .971, .036)
			var across := Vector3(.68,.175,-.708)
			if other == "torch":
				at = Vector3(-.085,-.155,-.180)
				shaft = Vector3(-.173,.972,-.132)
			elif other == "phone":
				at = Vector3(-.123,-.133,-.302)
				shaft = Vector3(.077,.906,-.414)
			p = pose(Vector3.ZERO,"brolly","rain","rain",1.,left)
			p.basis = axes(shaft,across) * align.transposed()
			anchored(p,at,grip)
			var crook := axes(Vector3(-.94,-.25,-.20).slide(shaft.normalized()),shaft)
			return put(p,"open_umbrella",grip,(p.basis as Basis).transposed()*crook)
		"phone":
			p = pose(Vector3.ZERO,"phone","display","display",1.,left)
			var b := axes(Vector3(0,-s,0),Vector3.FORWARD)
			var fit: Dictionary = Contacts.TABLE.display[character]
			var grip := finger(1.,left,fit.grip)
			var align := axes(fit.along,fit.across)
			if left: align = REFLECTION * align * REFLECTION
			b = align * b
			var at := Vector3(.13*s,-.154 if left else -.11,-.325)
			var glass := axes(Vector3(.981,.084*s,-.168*s),Vector3(.038*s,.473,.879))
			p.basis = glass * b.transposed()
			anchored(p,at,grip)
			return put(p,item,grip,b,Vector3(0,.006,0))
	return {}


static func wheel_rotation(steer: float) -> float:
	return -deg_to_rad(WHEEL_TURN_DEGREES) * clampf(steer, -1.0, 1.0)


static func wheel(left: bool, steer: float, ratio: float, character: String = StudentCast.DEFAULT) -> Dictionary:
	var turn := wheel_rotation(steer)
	var a := deg_to_rad(168.0 if left else 12.0) + turn
	var up := WHEEL_UP.normalized()
	var center := WHEEL_CENTER
	var target := center + .163 * (Vector3.RIGHT * cos(a) + up * sin(a))
	var b := frame("wheel", left)
	var normal := Vector3.RIGHT.cross(up).normalized()
	b = Basis(normal, turn) * b
	var grip := finger(ratio,left,WHEEL_PAD.get(character,WHEEL_PAD.lin))
	var p := pose(Vector3.ZERO, "wheel", "steer", "steer", 1, left)
	p.basis = b
	p.position = target - b * grip
	return p


## The right hand uncurls around the rim in steering-column space.
## Returning to the wheel reverses the same movement, even on a bend.
static func release_wheel(steer: float, ratio: float, who: String, fraction: float) -> Dictionary:
	var p := wheel(false,steer,ratio,who)
	var frame := axes(Vector3.RIGHT,WHEEL_UP) * Basis(Vector3.BACK,wheel_rotation(steer))
	var at := WHEEL_CENTER + frame * Vector3(.159438,.033891,0.)
	var move := Vector3.ZERO.bezier_interpolate(Vector3(.008785,-.009623,.005169),
			Vector3(.018261,-.002055,.032397),Vector3(.029488,-.002402,.100356),fraction)
	# Clear the inboard stitching as the thumb unhooks. Pin both end poses.
	if who == "qiao" or who == "xu":
		var offset := Vector3(-.0005,0.,.001) if who == "qiao" else Vector3(.0005,-.002,.0005)
		move += offset * pow(sin(fraction * PI),2.)
	var tilt := Vector3.ZERO.bezier_interpolate(Vector3(.00070,-.03570,.32640),
			Vector3(.14120,-.41020,.02490),Vector3(.05120,-.40900,-.03860),fraction)
	var turn := Basis.IDENTITY
	if not tilt.is_zero_approx(): turn = Basis((frame*tilt).normalized(),tilt.length())
	p.position = at+frame*move+turn*((p.position as Vector3)-at)
	p.basis = turn * p.basis
	p.to = "open"
	p.blend = fraction
	return p


static func window(t: float, rise: float, peak: float, hold: float, end: float) -> float:
	return smoothstep(rise,peak,t) * (1.-smoothstep(hold,end,t))


static func rest(left: bool) -> Dictionary:
	return pose(Vector3(.207,-.284,-.316), "rest", "relax", "relax", 1., left)


static func mix_pose(a: Dictionary, b: Dictionary, amount: float) -> Dictionary:
	var result := b.duplicate()
	var first: Basis = a.basis
	result.basis = first.slerp(b.basis, amount)
	var pos: Vector3 = a.position
	result.position = pos.lerp(b.position, amount)
	return result


static func anchored(p: Dictionary, target: Vector3, pad: Vector3, strength: float = 1.) -> void:
	var b: Basis = p.basis
	var pos: Vector3 = p.position
	p.position = pos.lerp(target - b * pad, strength)


static func looked_at(target: Vector3, usual: Vector3) -> Vector3:
	# A distant reachable interaction still points at the same location on screen.
	if not target.is_finite() or target.z > -.075: return usual
	if target.length()<=.60: return target
	var depth := clampf(-target.z,.35,.57)
	var here := target * depth / -target.z
	here.x = clampf(here.x,-.27,.28)
	here.y = clampf(here.y,-.25,.17)
	return here


static func held_small(p: Dictionary, item: String, ratio: float, left: bool, opened: bool = false) -> void:
	var s := -1. if left else 1.
	var pinch := finger(ratio,left,Vector3(-.029,.113,-.056))
	var grip := finger(ratio,left,Vector3(.001,.087,-.029))
	var broad := axes(Vector3(-s,0,0),Vector3(0,0,-1))
	match item:
		"key", "roomkey", "archivekey", "broadcastkey":
			put(p,item,pinch,axes(Vector3(0,1,0),Vector3(0,0,-1)),Vector3(-.029,.005,0))
		"usb": put(p,item,pinch,axes(Vector3(0,1,0),Vector3(0,0,-1)),Vector3(-.016,.005,0))
		"card", "seat_card", "receipt": put(p,"card",pinch,broad,Vector3(s*.034,.002,.024))
		"chalk", "pen": put(p,item,pinch,Basis(Vector3.RIGHT,-PI*.53),Vector3(0,.005,.006))
		"pill", "loose_pill": put(p,"loose_pill" if opened else "pill",pinch,broad)
		"snack": put(p,"open_snack" if opened else item,grip,broad,Vector3(-s*.04,.01,0))
		"medkit": put(p,"open_medkit" if opened else item,grip,broad,Vector3(s*.055,.015,.031))
		"chalk_box": put(p,item,finger(ratio,left,Vector3(.001,.091,-.038)),axes(Vector3.RIGHT,Vector3.BACK),Vector3(s*.037,.025,.008))
		"bottle_cap": put(p,item,pinch,broad)
		"medicine_bottle": put(p,item,grip,Basis(Vector3.BACK,s*PI*.5),Vector3(0,.025,0))
		"strap_watch": put(p,item,Vector3.ZERO)
		_: put(p,item,grip,broad)


## A fitted pose is measured about a point on the item. Reflect that frame
## for the left hand. The item keeps a right-handed frame on both sides.
static func in_grip(key: String, who: String, left: bool, id: String, pivot: Vector3,
		rotation: Basis, anchor: Vector3 = Vector3.ZERO) -> Dictionary:
	var fit: Dictionary = Contacts.TABLE[key][who]
	var local := axes(fit.along,fit.across)
	if left: local = REFLECTION * local * REFLECTION
	var grip := finger(1.,left,fit.grip)
	var b := rotation * local.transposed()
	var wrist := pivot - b * grip
	var p := pose(Vector3.ZERO,"pinch",key,key,1.,left)
	p.basis = b
	p.position = wrist
	if id != "": put(p,id,grip,local,anchor)
	return p


static func reaching(action: String, t: float, item: String, target: Vector3, left: bool, ratio: float, surface_up: Vector3 = Vector3.UP, character: String = StudentCast.DEFAULT) -> Dictionary:
	if left: return {}
	var p := pose(Vector3(.14,-.17,-.39),"reach","reach","cylinder",0.,false)
	var reach := window(t, 0., .34, .76, 1.)
	var local_pad := Vector3(-.016,.125,-.023) * ratio
	var goal := Vector3(.015,-.017,-.46)
	match action:
		"door", "drawer":
			var latch := action == "door"
			var clip := "lever" if latch else "pull"
			var fit: Dictionary = Contacts.TABLE[clip][character]
			var local := axes(fit.along,fit.across)
			var normal := surface_up if target.is_finite() else Vector3.UP
			var fixture := axes(Vector3.RIGHT,normal)
			var home := Vector3(.075,-.073,-.535) if latch else Vector3(.064,-.068,-.552)
			goal = looked_at(target,home)
			# Roll in from the right. Uncurl the fingers only after the
			# knuckles are clear of the front of the cabinet or door.
			var squeeze := window(t,.223,.46,.632,.79) if latch else window(t,.17,.386,.63,.834)
			var clear := 1. - window(t,.21,.457,.63,.892)
			var travel := smoothstep(.407,.673,t)

			p["from"] = "reach"
			p.to = clip
			p.blend = squeeze
			var turn := Basis(Vector3.RIGHT,-.12*clear) * Basis(Vector3.BACK,.07*clear)
			if latch:
				# Follow a cubic around the free end of the 19 mm lever. The
				# same curve drives opening and closing, in the lever frame.
				var u := 1.-squeeze
				var offset := Vector3.ZERO.bezier_interpolate(Vector3(-.015702,.024744,-.004436),
						Vector3(.02970,.024225,.03417),Vector3(.048,.020701,.04925),u)
				var roll := Vector3.ZERO.bezier_interpolate(Vector3(-.11095,-.44727,.88908),
						Vector3(.19007,.238,-.04916),Vector3(.22909,.14167,-.05647),u)
				goal += fixture * offset
				turn = Basis(roll.normalized(),roll.length()) if not roll.is_zero_approx() else Basis.IDENTITY
			else:
				goal += fixture * (Vector3(.039,-.020,.124) * clear)
				goal += fixture.z*.067*travel
			p.basis = fixture * turn * local.transposed()
			local_pad = fit.grip
			reach = window(t,.02,.217,.752,.996) if latch else window(t,.02,.37,.63,.985)
		"keyboard":
			p = pose(Vector3(.12,-.13,-.38),"down","reach","press",window(t,.07,.265,.70,.92),false)
			var up := surface_up if target.is_finite() else Vector3(0,.454,.891).normalized()
			var desk := axes(Vector3.RIGHT,up)
			p.basis = desk * axes(Contacts.TYPE_X,Contacts.TYPE_Y)
			var press := window(t,.31,.412,.452,.514) + window(t,.469,.518,.57,.666)
			var key := Vector3(.067,-.060,-.489)
			goal = looked_at(target,key)
			goal += desk.y*(.00059+.012*(1.-press))
			goal += desk.x*(.004*sin(PI*2.*t))
			p.position = goal - desk*(Contacts.TYPE_PAD[character] as Vector3)
			return mix_pose(rest(false),p,window(t,0.,.278,.715,1.))
		"chalk":
			# Lead with the tip. All three fingers stay at the same points
			# on the stick throughout the stroke, including the return arc.
			goal = looked_at(target,Vector3(.0604,-.0152,-.4745))
			goal += Vector3((smoothstep(.22,.72,t)-.45)*.083,.013*sin(t*PI*4),0)
			# Turn the knuckles out while keeping the writing tip on the same path.
			var stick := axes(Vector3(-.967893,-.0030097,.2513446),Vector3(.1110794,.8918742,.4384311))
			goal += Vector3(.055,-.285,.097)*(1.-reach)
			return in_grip("chalk",character,false,"chalk",goal-stick.z*.034,stick,Vector3(0,.005,0))
		"usb", "key", "card":
			p = pose(Vector3(.15,-.12,-.37),"pinch","pinch","press",.06,false)
			goal = looked_at(target,Vector3(.027,.008,-.46))
			var carried := item if not item.is_empty() else action
			held_small(p,carried,ratio,false)
			local_pad = Vector3(-.029,.123,-.056)*ratio
			if action in ["usb","key"]:
				var instrument := axes(Vector3.FORWARD,Vector3.UP)
				var held_at := Vector3(-.016,.005,0)
				var tip := Vector3(.0245,.006,0)
				if action=="key":
					held_at = Vector3(-.029,.005,0)
					tip = Vector3(.041,.005,0)
				put(p,carried,Vector3(-.029,.113,-.056)*ratio,(p.basis as Basis).inverse()*instrument,held_at)
				local_pad = (p.prop as Transform3D)*tip
			if action == "key":
				p.basis = p.basis * Basis(Vector3.UP, .53*window(t,.32,.51,.60,.80))
		"pickup", "drop":
			var pickup := action == "pickup"
			var grab := smoothstep(.33,.48,t) if pickup else 1.-smoothstep(.48,.60,t)
			p = pose(Vector3(.16,-.18,-.352),"down","open","box",grab,false)
			goal = looked_at(target,Vector3(.004,-.084,-.50))
			if pickup: goal.y += .075*smoothstep(.47,.79,t)
			else: goal.y -= .040*smoothstep(.20,.51,t)
			if (pickup and t>=float(GRIP_PHASE.pickup)) or (not pickup and t<float(GRIP_PHASE.drop)):
				held_small(p,item if not item.is_empty() else "chalk_box",ratio,false)
			local_pad = Vector3(.003,.097,-.033)*ratio
	anchored(p,goal,local_pad)
	return mix_pose(rest(false),p,reach)


static func together(action: String, t: float, left: bool, ratio: float, character: String, support: Transform3D, projected := false) -> Dictionary:
	var s := -1. if left else 1.
	var p: Dictionary
	var extent := window(t,0.,.24,.78,1.)
	match action:
		"inspect":
			if projected and INSPECT.has(character):
				var fit: Dictionary = INSPECT[character]
				p = pose(fit.wrist,"palm","inspect","inspect",0.,left)
				var palm := axes(fit.across,fit.along)
				p.basis = REFLECTION * palm * REFLECTION if left else palm
				return p
			p = pose(Vector3(.039,-.052,-.287),"palm","open","relax",.55,left)
			p.basis = Basis(Vector3.BACK,s*.62) * p.basis
			return p
		"wake":
			p = pose(Vector3(.123,-.143,-.35),"palm","relax","open",.65*smoothstep(.04,.59,t),left)
			p.basis = Basis(Vector3.RIGHT,.13*cos(t*PI*2)) * p.basis
		"cover":
			# The right hand catches the glare first. The lower left palm
			# follows it from below, leaving a narrow diagonal sight line.
			var reach := window(t,.083 if left else .034,.354 if left else .293,.695,.932)
			p = pose(Vector3(.151,-.043,-.325) if left else Vector3(.181,.044,-.354),
					"shield","open","spread",.22,left)
			p.basis = axes(Vector3(.7396,-.6724,-.0297),Vector3(.6725,.7401,-.0099)) if left else axes(
					Vector3(.5706,.7614,.3076),Vector3(-.7963,.6046,-.0192))
			p.position.y += .003*sin((t-.5)*TAU)
			return mix_pose(rest(left),p,reach)
		"watch":
			if not left: return {}
			p = pose(Vector3(-.017,-.079,-.355),"watch","reach","cylinder",.972,true)
			p.basis = axes(Vector3(-.04,-.966,.257),Vector3(.990,-.056,-.101))
			var tuck := 1. - extent
			p.position += Vector3(-.172,-.313,.091)*tuck
			if character != "qiao": held_small(p,"strap_watch",ratio,true)
			return p
		"map":
			# Both hands move with the same sheet through the entire lift,
			# including the first/last frames below the camera.
			var key := "fold_left" if left else "fold_right"
			if CampusData.selected_model_detail < CampusData.EXTENDED_MIN_DETAIL: key = "field_map"
			var fit: Dictionary = Contacts.TABLE[key][character]
			var align := axes(fit.along,fit.across)
			var map_basis := axes(Vector3.RIGHT,Vector3(0,.6865,.7271))
			var map_center := Vector3(0,-.1424,-.4366)
			map_center += Vector3(0,-.318,.107) * (1.-extent)
			var edge := Vector3(.150*s,.0058,.039)
			var grasp := axes(Vector3.BACK, Vector3.LEFT)
			var wrist := map_basis * grasp * align.transposed()
			p = pose(Vector3.ZERO,"page",key,key,1.,left)
			p.basis = REFLECTION * wrist * REFLECTION if left else wrist
			anchored(p,map_center+map_basis*edge,finger(1.,left,fit.grip))
			if not left:
				var inverse := wrist.transposed()
				put(p,"open_map",inverse*(map_center-p.position),inverse*map_basis)
			return p
		"pill":
			# V06a. Keep the cap above the neck. The wrist turns the lid, then
			# lifts it free. Change tools only when both hands are below view.
			if t<.493:
				var show_jar := window(t,0.,.181,.366,.493)
				var loosen := smoothstep(.157,.354,t)
				var release := smoothstep(.295,.415,t)
				var body := Basis(Vector3.RIGHT,.43) * Basis(Vector3.BACK,-.153)
				var base := Vector3(-.016,-.116,-.386)
				base += Vector3(-.094,-.302,.086)*(1.-show_jar)
				if left: return in_grip("jar",character,true,"medicine_bottle",base,body)
				var cap := body * Basis(Vector3.UP,-.408+.535*loosen)
				var seat := Vector3.ZERO
				seat.y = (.07427 if CampusData.selected_model_detail < CampusData.EXTENDED_MIN_DETAIL else .0708)+.002*loosen+.008*release
				seat.x = .011*release
				var carry := Vector3(.242,0,0)*(1.-show_jar)
				return in_grip("twist",character,false,"bottle_cap",base+body*seat+carry,cap)
			# V06b. The tablet is pinched between the pads, over the open palm.
			var show_pill := window(t,.493,.617,.806,1.)
			if left:
				p = pose(Vector3(.046,-.180,-.36),"palm","open","relax",.39,true)
				p.basis = axes(Vector3(-.96,-.07,-.23), Vector3(.146,.689,-.73))
				p.position += Vector3(-.07,-.282,.083)*(1.-show_pill)
				return p
			var at := Vector3(.011,-.073,-.386)
			at += Vector3(.107,-.276,.099)*(1.-show_pill)
			return in_grip("tablet",character,false,"loose_pill",at,Basis(Vector3.BACK,-.48)*Basis(Vector3.RIGHT,-.87))
		"medkit":
			var fixed := support.origin.is_finite()
			var rotation := support.basis if fixed else axes(Vector3.RIGHT,Vector3(0,.956,.293))
			var center := support.origin if fixed else Vector3(-.003,-.185,-.356)
			var lift := smoothstep(.22,.387,t)
			var opened := t>=.30
			var take := t>=.805
			var shown := window(t,0.,.213,.813,1.)
			var corner := Vector3(-.078 if left else .079,.134,-.094)
			var lid := Vector3(corner.x,.078,-.008)
			lid.y += .093*smoothstep(.206,.31,t)
			var edge := lid.lerp(corner,lift)
			if opened and t < .387:
				edge = corner+Vector3(0,.047,0. if left else .034)*(1.-lift)
			var approach := Vector3(.109*s,.048,.158)*(1.-shown)
			if not fixed: center += Vector3(0,-.318,.091)*(1.-shown)
			else: edge += approach
			# Keep the panel anchored to the desk while both hands follow the
			# welt. Only the dressing leaves the kit on the return stroke.
			if left:
				var kind := ("used_medkit" if take else "open_medkit") if opened else "medkit"
				return in_grip("seam",character,true,kind,center+rotation*edge,rotation,edge)
			edge += Vector3(.023,.043,.031)*smoothstep(.56,.626,t)
			var slider := in_grip("zip",character,false,"",center+rotation*edge,rotation)
			if t < .618: return slider
			var pick := Vector3(.072,.089,.012)
			pick += Vector3(.049,.10,-.037)*(1.-smoothstep(.65,.797,t))
			pick += Vector3(.036,.068,.04)*smoothstep(.805,.94,t)
			if fixed: pick += approach
			var roll := rotation * Basis(Vector3.BACK,.18) * Basis(Vector3.RIGHT,.21)
			var take_roll := in_grip("roll",character,false,"dressing" if take else "",center+rotation*pick,roll)
			if t>=.716: return take_roll
			var closing := smoothstep(.618,.716,t)
			take_roll["from"] = "zip"
			take_roll.blend = closing
			return mix_pose(slider,take_roll,closing)
		"snack":
			# Pinch the sealed end of the wrapper and pull the short strip away
			# from the biscuit. The wrapper and foil have separate pivots.
			var film := axes(Vector3(.49,.796,-.29),Vector3(.07,.33,.921))
			var bar := Vector3(-.023,-.148,-.353)
			bar += Vector3(0,-.31,.091)*(1.-extent)
			if left:
				var place := Vector3(-.034,.007,0)
				return in_grip("wrapper",character,true,"open_snack" if t>.31 else "snack",bar+film*place,film,place)
			var peel := smoothstep(.279,.642,t)
			var tip := Vector3(.083+.004*peel,.008+.006*peel,0.)
			var tab := Vector3(-.006,-.00057,0)
			var at := bar+film*tip
			return in_grip("tear",character,false,"foil_tab" if t>.31 else "",at,film,tab)
	if p.is_empty(): return {}
	return mix_pose(rest(left),p,extent)


static func crouch(support: Transform3D, ratio: float) -> Dictionary:
	var p := pose(Vector3(.16,-.18,-.38),"down","relax","open",.86,true)
	if not support.origin.is_finite(): return p
	var dorsal := support.basis.y
	var forward := (-support.basis.z+support.basis.x*.15).normalized()
	p.basis = Basis(forward.cross(dorsal),forward,dorsal)
	p["from"] = "open"
	p.to = "spread"
	p.blend = .56
	# Keep the fingers nearly coplanar across the four spreads. Tilt about
	# the pad, then clear the support by the measured fingertip depth.
	var tilt := support.basis * Basis(Vector3.BACK,.020) * Basis(Vector3.RIGHT,-.113)
	var pivot := (p.basis as Basis) * (Vector3(0,.084,-.010)*ratio)
	p.basis = tilt * support.basis.inverse() * p.basis
	p.position = support.origin - pivot + dorsal * (.03375*ratio)
	return p
