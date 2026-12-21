extends SceneTree
## Capture the actual third-person pose and its transform into imported prop coordinates.
## No camera, world transform or reference pictures enter the intersection test.
const Matrix := preload("hands/bind_sample.gd")
var output: FileAccess


func _initialize() -> void:
	call_deferred("_sample")


func _record(actor: StudentAvatar, bit: int, action: String) -> void:
	var sk := actor.skeleton
	var m: BoneAttachment3D = actor._props[bit]
	var p: Node3D = m.get_child(0)
	var item: MeshInstance3D = p.get_child(0)
	var frame := sk.get_bone_global_pose(actor._bones[m.bone_name]) * p.transform * item.transform
	var bones := {}
	for i in sk.get_bone_count():
		var skin := sk.get_bone_global_pose(i) * sk.get_bone_global_rest(i).affine_inverse()
		bones[sk.get_bone_name(i)] = Matrix._columns(frame.affine_inverse()*skin)
	var pose := {"role":actor.character,"detail":CampusData.selected_model_detail,
		"bone":m.bone_name,"bit":bit,"bones":bones,"action":action}
	output.store_line(JSON.stringify(pose,"",true,true))


func _sample() -> void:
	output = FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	if not output:
		quit(1)
		return
	var actor := StudentAvatar.new()
	root.add_child(actor)
	for who: String in ["lin","shen","qiao","xu"]:
		actor.dress(who)
		for level in [0,2]:
			CampusData.selected_model_detail = level
			CampusData.tier = level
			for action: String in ["idle","walk","run","sit","type"]:
				for mask: int in [1,2,4,6]:
					for frame in 18:
						actor.advance(action,1./24.,1.,mask)
					_record(actor,4 if mask==6 else mask,action)
	output.close()
	actor.free()
	quit()
