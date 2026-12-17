extends Node3D
## Local -Z points to the board. The fore edge is 14 cm ahead of
## the seat. Its mesh surface is a little below the nominal desk top.
const Primer := preload("res://game/presentation/cinematics/wake_book.gd")
const Palms := preload("res://game/presentation/cinematics/cut_palms.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const WOOD := preload("res://game/presentation/cinematics/wake_desk.gdshader")
const OPEN := Vector3(-.077,Primer.DESK,-.369)
const SURFACE := Primer.DESK-.0001
var shade := ShaderMaterial.new()
var book: Primer
var hand: Palms.Palm
var on_paper := false
var _depth := 0.
var _size := 1.
var _pads := PackedVector4Array()
var focus := Vector3.ZERO


func _init(id: String, character: String, primer: Primer) -> void:
	name = "ReadingDesk"
	book = primer
	_sign(OpeningStory.student_name(character))
	_pen()
	_shadow()
	on_paper = id=="cyber"
	if not on_paper and id!="car_tail": return
	_size = HandsView.SIZE[character]
	_depth = float(Palms.FIT[character][0])*_size
	hand = Palms.Palm.new(self,character,"R")
	_pads.resize(5)


func _shadow() -> void:
	var mesh := MeshInstance3D.new()
	mesh.name = "DesktopShade"
	var plane := PlaneMesh.new()
	plane.size = Vector2(.779,.519)
	shade.shader = WOOD
	plane.material = shade
	mesh.mesh = plane
	mesh.position = Vector3(0,SURFACE+.00024,-.4)
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mesh)


func _pen() -> void:
	# Fit a nib, a grip ring and a clip to the existing blue barrel.
	var axis := Vector3(.14,0,.029625).normalized()
	var left := Vector3(.08005,.76348,-.34035)
	var right := left+axis*.1431
	var kit := Parts.new()
	var metal := Color("c8c6bb")
	var rubber := Color("273447")
	kit.spindle(left-axis*.0024,left+axis*.003,.0053,.00597,rubber)
	kit.spindle(left+axis*.003,left+axis*.005,.00595,.00595,metal)
	kit.spindle(right-axis*.041,right-axis*.038,.00591,.0059,metal)
	kit.spindle(right-axis*.038,right+axis*.0002,.0059,.00583,rubber)
	kit.spindle(right,right+axis*.011,.00582,.0011,metal)
	kit.spindle(right+axis*.011,right+axis*.013,.0011,.00042,rubber)
	kit.part(left+axis*.021+Vector3.UP*.0057,Vector3(.039,.0016,.0033),metal,Vector3(0,-.2085,0))
	var tip := MeshInstance3D.new()
	tip.name = "BallpointTrim"
	tip.mesh = kit.finish()
	tip.material_override = Parts.material()
	add_child(tip)


func _sign(student: String) -> void:
	# This is the near leaf of the real folded sign. Its reverse
	# bears the printed registration mark meant for the invigilator.
	var slip := Node3D.new()
	slip.name = "DeskName"
	add_child(slip)
	slip.position = Vector3(.17,.7875,-.54047)
	slip.rotation.x = -.29
	var kit := Parts.new()
	kit.part(Vector3.ZERO,Vector3(.121,.0625,.0006),Color("f0e9d1"))
	kit.part(Vector3(0,.009,.0004),Vector3(.112,.00072,.0001),Color("62877d"))
	for side in [-1.,1.]:
		kit.part(Vector3(side*.049,-.006,.0004),Vector3(.0014,.017,.0001),Color("a54735"))
	var cover := MeshInstance3D.new()
	cover.mesh = kit.finish()
	cover.material_override = Parts.material()
	slip.add_child(cover)
	for row in 2:
		var text := Label3D.new()
		text.font = Primer.THEME.default_font
		text.font_size = 64
		text.pixel_size = (.011 if row==0 else .026)/64.
		text.outline_size = 0
		text.modulate = Primer.GREEN if row==0 else Primer.PRINT
		text.position = Vector3(0.,.019 if row==0 else -.009,.00063)
		text.text = "高二（二）班" if row==0 else student
		slip.add_child(text)


func sample(t: float, rise: float) -> void:
	book.sample(t)
	if hand==null: return
	var model := hand.model
	var land := smoothstep(1.183,1.857,t)
	var slide := 1.-land
	var breath := sin((t-.439)*3.28)
	var yaw := .733 if on_paper else .268+.086*slide
	var target := Vector3(.113,OPEN.y+Primer.TOP,-.191) if on_paper else Vector3(.178,SURFACE,-.121)
	target.y += _depth+.000083
	# Stay on the exercise page through the chair sound. At the
	# desk edge, the heel of the palm settles before the fingers.
	if not on_paper: target += Vector3(.009,.013,.021)*slide
	var pitch := 0. if on_paper else .093*slide
	var axes := Basis(Vector3.UP,yaw)*Basis(Vector3.RIGHT,-.5*PI+pitch)
	model.transform = Transform3D(axes,target)
	hand.pose(false,1.)
	var press := smoothstep(1.282,1.61,t)-smoothstep(1.695,2.268,t)
	if hand.joints.size()==15:
		for digit in 5:
			var flex: float = [-.076,.0,.018,.058,.165][digit] if on_paper else .026*slide
			if digit>1 and on_paper: flex *= 1.-press
			model.skeleton.set_bone_pose_rotation(hand.joints[3*digit],hand.pressed[3*digit]*Quaternion(Vector3.RIGHT,flex))
	var shoulder := Vector3(.152,1.037+.085*rise+.004*breath,.058+.026*rise)
	var elbow := Vector3(.332,.871+.035*(1.-rise),.054)
	model.bend_arm(axes.inverse()*(shoulder-target),axes.inverse()*(elbow-target))
	_contacts(target,1. if on_paper else lerpf(.15,1.,land))


func _contacts(wrist: Vector3, pressure: float) -> void:
	focus = wrist+hand.model.basis.y*.069
	if hand.joints.size()!=15: return
	var rig := hand.model.skeleton
	# Include any scene import transforms in the skeleton-to-desk map.
	var space := global_transform.affine_inverse()*rig.global_transform
	for i in 5:
		var a := space*rig.get_bone_global_pose(hand.joints[3*i]).origin-OPEN
		var end := space*rig.get_bone_global_pose(hand.joints[3*i+2])
		var b := end*Vector3(0,.016*_size,0)-OPEN
		_pads[i] = Vector4(a.x,a.z,b.x,b.z)
		if i==1 and on_paper: focus = b+OPEN
	var p := wrist-OPEN
	var q := p+hand.model.basis.y*.088*_size
	for surface: ShaderMaterial in [shade,book.paper]:
		surface.set_shader_parameter("pads",_pads)
		surface.set_shader_parameter("palm",Vector4(p.x,p.z,q.x,q.z))
		surface.set_shader_parameter("pressure",pressure)
