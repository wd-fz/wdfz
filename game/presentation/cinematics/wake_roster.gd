extends Node3D
## Pose the roll book from a single spine, with both hands following
## the two rigid covers. The model's original book deforms with the arms.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const Drill := preload("res://game/presentation/cinematics/cut_drill.gd")
const Limb := preload("res://game/presentation/cinematics/cut_limb.gd")
const THEME := preload("res://content/ui/theme.tres")
const WING := .168
const TILT := .284
const HALF := .006
const RED := Color("843826")
var lids: Array[Node3D] = []


func _init(teacher: StudentAvatar) -> void:
	name = "AttendanceBook"
	if teacher._reading_book!=null: teacher._reading_book.hide()
	teacher.add_child(self)
	var spine := Parts.new()
	spine.spindle(Vector3(0,0,-.112),Vector3(0,0,.112),.007,.007,Color("672b24"))
	_bake(self,spine)
	for s in [-1.,1.]:
		var lid := Node3D.new()
		add_child(lid)
		lid.rotation.z = s*TILT
		lids.append(lid)
		var wing := Parts.new()
		wing.part(Vector3(.5*WING*s,-.005,0),Vector3(WING,.002,.223),RED)
		wing.part(Vector3(.5*WING*s,.001,0),Vector3(WING-.002,.010,.22),Color("ede7cf"))
		wing.part(Vector3(.009*s,-HALF,0),Vector3(.002,.0006,.222),Color("b0673a"))
		if s<0.:
			wing.part(Vector3(-.084,-.0063,-.027),Vector3(.117,.0006,.073),Color("dfc398"))
			wing.part(Vector3(-.084,-.0067,-.027),Vector3(.114,.0004,.07),Color("f5ecc8"))
			_text(lid,"点 名 册",-.041,.026)
			_text(lid,"高二（二）班",-.012,.016)
		_bake(lid,wing)


func _bake(parent: Node3D, kit: Parts) -> void:
	var obj := MeshInstance3D.new()
	obj.mesh = kit.finish()
	obj.material_override = Parts.material()
	parent.add_child(obj)


func _text(lid: Node3D, words: String, z: float, height: float) -> void:
	var label := Label3D.new()
	label.text = words
	label.position = Vector3(-.084,-.0073,z)
	label.basis = Basis(Vector3.LEFT,Vector3.FORWARD,Vector3.DOWN)
	label.font = THEME.default_font
	label.font_size = 56
	label.pixel_size = height/56.
	label.outline_size = 0
	label.modulate = Color("552d20")
	label.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lid.add_child(label)


func sample(pupil: Drill.Pupil, t: float, look: float) -> void:
	var breath := sin(2.2*t)
	position = Vector3(-.011,1.284+.004*breath-.039*look,-.357-.012*look)
	rotation = Vector3(.785-.077*look,.041+.017*breath,-.047+.021*look)
	var rig := pupil.rig
	var local := rig.global_transform.affine_inverse()*global_transform
	for i in 2:
		var side := "R" if i==0 else "L"
		var s := -1. if i==0 else 1.
		var arm: int = pupil.joints.get("Arm"+side,-1)
		var hinge: int = pupil.joints.get("Elbow"+side,-1)
		var wrist: int = pupil.joints.get("Hand"+side,-1)
		if mini(arm,mini(hinge,wrist))<0: continue
		# Keep the thumb over the paper and the finger pads under the
		# cover. The same rest shape is mirrored on the second hand.
		var wing := local*lids[i].transform
		var goal := wing*Vector3(s*(WING+.02868),-.02628,.061)
		var palm := Basis(Vector3.UP,s*.1392)*Basis(Vector3.RIGHT,1.39836)*Basis(Vector3.UP,-s*.26671)
		var axes := wing.basis.orthonormalized()*palm
		Limb.reach(rig,arm,hinge,wrist,goal,Vector3(s*.427,-1.,.129),axes)
