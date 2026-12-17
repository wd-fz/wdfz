extends RefCounted
## Three footsteps belong to the viewer. The shadow keeps both feet planted,
## folding at the spine only once the third step has come to rest.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const BOW := {
	"Spine": Vector3(-32.,-3.,1.),
	"Chest": Vector3(-13.,5.,2.),
	"Neck": Vector3(11.,1.,-3.),
	"Head": Vector3(33.,-3.,-5.),
	"ArmR": Vector3(42.,-7.,-5.),
	"ArmL": Vector3(39.,7.,6.),
	"ElbowR": Vector3(5.,0.,2.),
	"ElbowL": Vector3(10.,0.,-1.),
}
var actor: OtherworldFigure
var rig: Skeleton3D
var eyes: StandardMaterial3D
var tilt := 0.
var weight := 0.
var step_height := 0.
var head := Vector3.ZERO
var _socket := -1
var _surface: Material
var _visible := true
var _face: Transform3D
var _bones: Dictionary[int,Quaternion] = {}
var _turns: Dictionary[int,Quaternion] = {}
var _head_index := -1
var _still := false
var _beats: Array[float] = []


func _init(figure: OtherworldFigure, stage: DeathStage) -> void:
	actor = figure
	_still = stage.reduced_flash
	for cue: Array in DeathCueSheet.script_for("garage"):
		if cue[1]=="step.garage": _beats.append(cue[0])
	_face = actor.face.transform
	_visible = actor.face.visible
	rig = actor.find_child("Skeleton3D",true,false) as Skeleton3D
	if rig!=null:
		_head_index = rig.find_bone("Head")
		for name: String in BOW:
			var index := rig.find_bone(name)
			if index<0: continue
			_bones[index] = rig.get_bone_pose_rotation(index)
			_turns[index] = Quaternion.from_euler(BOW[name]*(PI/180.))
	# Follow the existing cornea UVs and sockets of the actual cast. Never
	# change the shared material or the live actor's randomized skin cycle.
	if actor.face.mesh==null: return
	for i in actor.face.mesh.get_surface_count():
		var mat := actor.face.get_active_material(i) as StandardMaterial3D
		if mat==null or not mat.resource_name.contains("cornea"): continue
		_surface = actor.face.get_surface_override_material(i)
		_socket = i
		eyes = mat.duplicate()
		eyes.emission_enabled = true
		eyes.emission = Color("d1ad72")
		eyes.emission_energy_multiplier = 0.
		RenderMaterials.set_surface_override(actor.face,i,eyes)
		break


func sample(t: float, space: float) -> void:
	weight = 0.
	step_height = 0.
	for i in _beats.size():
		var plant := smoothstep(_beats[i],_beats[i]+.066,t)
		weight += plant/float(_beats.size())
		step_height += sin(PI*plant)
	var bend := smoothstep(.479,.759,t)
	var look := smoothstep(.556,.738,t)
	tilt = bend*smoothstep(.298,.747,space)
	if is_instance_valid(rig):
		for i in _bones: rig.set_bone_pose_rotation(i,_bones[i]*Quaternion.IDENTITY.slerp(_turns[i],tilt))
	if is_instance_valid(rig) and _head_index>=0:
		head = rig.to_global(rig.get_bone_global_pose(_head_index).origin)
	else: head = actor.face.global_position
	actor.face.basis = _face.basis*Basis.from_euler(Vector3(.248,-.17,.123)*look)
	if eyes!=null:
		var dark := 0. if _still else smoothstep(.611,.638,t)*(1.-smoothstep(.661,.70,t))
		eyes.emission_energy_multiplier = .122*bend*(1.-dark)*(1.-smoothstep(.76,.827,t))


func restore() -> void:
	if is_instance_valid(rig):
		for i in _bones: rig.set_bone_pose_rotation(i,_bones[i])
	if is_instance_valid(actor) and is_instance_valid(actor.face):
		actor.face.transform = _face
		actor.face.visible = _visible
		if _socket>=0: RenderMaterials.set_surface_override(actor.face,_socket,_surface)


## A continuous rail connects the exit sign to the double fluorescent housing.
static func ceiling(parent: Node3D) -> void:
	var trim := Parts.new()
	var light := Parts.new()
	var steel := Color("575e5c")
	var enamel := Color("bbbba5")
	var shade := Color("222e2b")
	trim.part(Vector3(0,.668,1.937),Vector3(2.85,.096,.149),steel)
	trim.part(Vector3(0,.674,1.739),Vector3(2.85,.036,.036),Color("7d4330"))
	for side: float in [-1.,1.]:
		trim.part(Vector3(-.625+.159*side,.47,1.899),Vector3(.013,.292,.021),steel)
		trim.part(Vector3(-.025+.373*side,.584,1.937),Vector3(.032,.047,.178),steel)
		trim.part(Vector3(-.025,.599,1.937+side*.089),Vector3(.784,.058,.015),steel)
		light.part(Vector3(-.025,.572,1.937+side*.047),Vector3(.706,.022,.026),Color("e3e0c7"))
	trim.part(Vector3(-.025,.609,1.937),Vector3(.789,.027,.192),enamel)
	trim.part(Vector3(-.625,.328,1.899),Vector3(.484,.178,.056),shade)
	trim.part(Vector3(-.625,.328,1.868),Vector3(.462,.156,.013),enamel)
	light.part(Vector3(-.625,.328,1.857),Vector3(.453,.148,.011),Color("245545"))
	var shell := MeshInstance3D.new()
	shell.mesh = trim.finish()
	shell.material_override = Parts.material()
	parent.add_child(shell)
	var tubes := MeshInstance3D.new()
	tubes.mesh = light.finish()
	var unlit := Parts.material()
	unlit.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tubes.material_override = unlit
	parent.add_child(tubes)
