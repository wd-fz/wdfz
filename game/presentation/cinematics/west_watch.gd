extends RefCounted
## The crowd occupies the lane itself. Each mark is X, Z, and a uniform
## scale. Leave clearance for the open wings, casing and stone threshold.
const Walk := preload("res://game/presentation/cinematics/west_walk.gd")
const CONTACT := preload("res://game/presentation/cinematics/west_contact.gdshader")
const MARKS := [
	Vector3(-1.438,-.353,1.037),Vector3(-1.213,.364,.992),Vector3(-1.603,1.205,1.067),
	Vector3(-1.194,-1.083,.953),Vector3(-1.049,1.884,1.02),Vector3(-.739,-.041,1.092),
	Vector3(-.456,1.327,.972),Vector3(.401,-.364,1.047),Vector3(.523,.461,.968),
	Vector3(.47,1.586,1.049),Vector3(1.214,.962,1.073),Vector3(1.11,-1.66,1.026),
	Vector3(1.552,.032,.996),Vector3(1.897,2.523,.96),Vector3(2.334,-.467,.949),
]
const ARRIVE := [4.831,5.293,5.633,5.048,6.319,5.888,6.191,6.043,6.537,6.719,6.867,6.398,6.927,7.111,7.207]
var figures: Array[OtherworldFigure] = []
var _watchers: Array[Witness] = []


class Witness:
	var body: OtherworldFigure
	var rig: Skeleton3D
	var head: int
	var shift: float
	var angle: float
	var contact := ShaderMaterial.new()
	var clothes: Array[MeshInstance3D] = []
	var veils: Array[StandardMaterial3D] = []
	var _alpha := -1.


	func prepare(index: int, sole: PlaneMesh) -> void:
		var mark: Vector3 = MARKS[index]
		shift = sin(index*2.365+.42)
		body = OtherworldFigure.make("person",null,index)
		body.scale = Vector3.ONE*mark.z
		body.position = Vector3(mark.x,.0,mark.y)
		var delta := body.position-Walk.eye(6.318,.0)
		angle = atan2(delta.x,delta.z)+shift*.193
		body.rotation.y = angle
		body.hide()
		rig = body.find_child("Skeleton3D",true,false) as Skeleton3D
		if rig!=null:
			head = rig.find_bone("Head")
			body.set_limb("Spine",Vector3(1.94*shift,-1.64*shift,shift*2.81))
			body.set_limb("Chest",Vector3(-.816,shift*3.22,shift*-1.37))
			body.set_limb("ElbowL",Vector3(6.8+shift*5.7,0.,2.4))
			body.set_limb("ElbowR",Vector3(8.2-shift*6.,0.,-1.3))
			body.set_limb("ArmL",Vector3(.34+shift*5.,1.,1.46))
			body.set_limb("ArmR",Vector3(-1.38*shift,-.97,-1.403))
		for mesh: MeshInstance3D in body.find_children("*","MeshInstance3D",true,false):
			if mesh.mesh==null: continue
			mesh.layers = CampusLighting.CUT_LAYER
			clothes.append(mesh)
			for j in mesh.mesh.get_surface_count():
				var base := mesh.get_active_material(j) as StandardMaterial3D
				var veil := base.duplicate() as StandardMaterial3D if base!=null else null
				if veil!=null: veil.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
				veils.append(veil)
		var shadow := MeshInstance3D.new()
		shadow.mesh = sole
		shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		shadow.layers = CampusLighting.CUT_LAYER
		shadow.position = Vector3(0,.004,-.037)
		contact.shader = CONTACT
		RenderMaterials.set_override(shadow,contact)
		body.add_child(shadow)


	func sample(t: float, eye: Vector3, index: int) -> void:
		var arrive: float = ARRIVE[index]
		var dissolve := 10.849-.063*index
		var clear := smoothstep(arrive,arrive+.359,t)*(1.-smoothstep(dissolve-.417,dissolve,t))
		body.visible = clear>.001
		if not body.visible: return
		_opacity(clear)
		if rig==null or head<0: return
		# Feet, hips and shoulders stay on their marks. Only the heads follow.
		var delta := body.position-eye
		var turn := wrapf(atan2(delta.x,delta.z)-angle,-PI,PI)
		var lean := (.068+.117*absf(shift))*(1. if shift>0. else -1.)
		var pitch := atan2(eye.y-1.513*body.scale.y,Vector2(delta.x,delta.z).length())
		rig.set_bone_pose_rotation(head,Quaternion.from_euler(Vector3(pitch-.053,turn,lean)))


	func _opacity(value: float) -> void:
		if is_equal_approx(value,_alpha): return
		# Only fading figures pass through the alpha prepass. Restore the
		# shared opaque materials while they wait, including each eye variant.
		var fade := value<1.
		var change := _alpha<.0 or fade!=(_alpha<1.)
		var k := 0
		for mesh in clothes:
			for j in mesh.mesh.get_surface_count():
				var veil := veils[k]
				k += 1
				if veil==null: continue
				if fade: veil.albedo_color.a = value
				if change: RenderMaterials.set_surface_override(mesh,j,veil if fade else null)
		contact.set_shader_parameter("density",value)
		_alpha = value


func gather(parent: Node3D) -> void:
	var footprint := PlaneMesh.new()
	footprint.size = Vector2(.778,.59)
	for i in MARKS.size():
		var person := Witness.new()
		person.prepare(i,footprint)
		parent.add_child(person.body)
		_watchers.append(person)
		figures.append(person.body)


func sample(t: float, eye: Vector3) -> void:
	for i in _watchers.size(): _watchers[i].sample(t,eye,i)
