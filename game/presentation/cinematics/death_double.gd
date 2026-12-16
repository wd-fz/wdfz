class_name DeathDouble
extends StudentAvatar
## Disposable local costume and skeleton. Sample an absolute clip time so replay
## scrubbing cannot accumulate a head turn or change a seated character's pose.
static func make(id: String) -> DeathDouble:
	var body := DeathDouble.new()
	body.name = "PlayerDouble"
	body.dress(id)
	return body

func sample(action: String, seconds: float, head_yaw: float = 0.0, head_roll := 0., head_pitch := 0.) -> void:
	if animation == null or not animation.has_animation(action): return
	_clip(action,seconds)
	_expression(seconds,head_yaw,head_roll,head_pitch)


## Cross-fade in pose space, never by carrying an AnimationPlayer blend
## from the previous frame. A backwards stride and a forwards stride can
## both stop at a particular collar pose when the timeline is scrubbed.
func step(seconds: float, phase: float, weight: float, look: Vector3) -> void:
	if weight<=0. or skeleton==null or animation==null or not animation.has_animation("walk"):
		sample("idle",seconds,look.y,look.z,look.x)
		return
	var idle: Array[Transform3D] = []
	if weight<1. and animation.has_animation("idle"):
		_clip("idle",seconds)
		for i in skeleton.get_bone_count(): idle.append(skeleton.get_bone_pose(i))
	_clip("walk",phase)
	for i in idle.size():
		var stride := skeleton.get_bone_pose(i)
		var pose := idle[i].interpolate_with(stride,weight)
		skeleton.set_bone_pose_position(i,pose.origin)
		skeleton.set_bone_pose_rotation(i,pose.basis.get_rotation_quaternion())
	_expression(seconds,look.y,look.z,look.x)


func _clip(action: String, seconds: float) -> void:
	if animation.current_animation != action: animation.play(action,0.0)
	var length := animation.get_animation(action).length
	animation.seek(fposmod(maxf(0,seconds),maxf(length,.001)),true)


func _expression(seconds: float, head_yaw: float, head_roll: float, head_pitch: float) -> void:
	if skeleton != null:
		var head := skeleton.find_bone(&"Head")
		if head >= 0:
			var pose := skeleton.get_bone_pose_rotation(head)
			skeleton.set_bone_pose_rotation(head,pose * Quaternion.from_euler(Vector3(head_pitch,head_yaw,head_roll)))
	var blink := 1.0 - smoothstep(0,.18,absf(fposmod(seconds,5.4)-3.25))
	for lid in _lids:
		lid.visible = blink > .015
		lid.scale.y = maxf(.02,blink)
	for part: MeshInstance3D in _eyelids:
		for index in _eyelids[part]: part.set_blend_shape_value(index,blink)

var _eyelids := {}
var _lids: Array[MeshInstance3D] = []

func _ready() -> void:
	for part: MeshInstance3D in find_children("*","MeshInstance3D",true,false):
		for i in part.get_blend_shape_count():
			var label := String(part.mesh.get_blend_shape_name(i)).to_lower()
			if "blink" in label or "eyelid" in label:
				if not _eyelids.has(part): _eyelids[part] = []
				_eyelids[part].append(i)

	if _eyelids.is_empty(): _fit_lids_to_rig()


## Some shipped uniforms have rigid eye surfaces instead of facial morphs.
## Fit the matte upper lids to that actor's actual eye surface in head space.
func _fit_lids_to_rig() -> void:
	if skeleton == null: return
	var head := skeleton.find_bone(&"Head")
	if head < 0: return
	var attachment := BoneAttachment3D.new()
	attachment.bone_name = &"Head"
	skeleton.add_child(attachment)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("aa8a78")
	for part: MeshInstance3D in _model.find_children("*","MeshInstance3D",true,false):
		var mesh := part.mesh as ArrayMesh
		if mesh == null: continue
		for surface in mesh.get_surface_count():
			var skin := mesh.surface_get_material(surface)
			if skin == null or String(skin.resource_name).to_lower() != "high-poly": continue
			var vertices: PackedVector3Array = mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
			if vertices.is_empty(): continue
			var rest := skeleton.get_bone_global_rest(head)
			var mesh_to_skeleton := skeleton.global_transform.affine_inverse()*part.global_transform
			for side in [-1,1]:
				var bounds := AABB()
				var initialized := false
				for v in vertices:
					if signf(v.x) != side: continue
					if initialized: bounds = bounds.expand(v)
					else:
						bounds = AABB(v,Vector3.ZERO)
						initialized = true
				if not initialized: continue
				var lid := MeshInstance3D.new()
				var shape := SphereMesh.new()
				shape.radial_segments = 10
				shape.rings = 4
				shape.radius = maxf(bounds.size.x*.53,.008)
				shape.height = maxf(bounds.size.y*1.08,.016)
				lid.mesh = shape
				lid.material_override = material
				lid.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				attachment.add_child(lid)
				lid.position = rest.affine_inverse()*mesh_to_skeleton*(bounds.get_center()+Vector3(0,0,-bounds.size.z*.48))
				lid.scale.z = .13
				lid.hide()
				_lids.append(lid)
			return


## Sample the base clip first. Place the wrist in skeleton space without
## stretching either bone, so a palm can meet the pane at full extension.
func reach(side: String, target: Vector3, palm: Basis, weight: float) -> void:
	if skeleton==null or weight<=0.: return
	var arm := skeleton.find_bone("Arm"+side)
	var elbow := skeleton.find_bone("Elbow"+side)
	var hand := skeleton.find_bone("Hand"+side)
	if mini(arm,mini(elbow,hand))<0: return
	var a := skeleton.get_bone_global_pose(arm).origin
	var b := skeleton.get_bone_global_pose(elbow).origin
	var h := skeleton.get_bone_global_pose(hand)
	var end := h.origin.lerp(target,weight)
	var axis := (end-a).normalized()
	var upper := a.distance_to(b)
	var lower := b.distance_to(h.origin)
	if minf(upper,lower)<.001 or axis.is_zero_approx(): return
	var span := clampf(a.distance_to(end), absf(upper-lower)+.0001,upper+lower-.0001)
	var along := (upper*upper-lower*lower+span*span)/(2.*span)
	var hint := Vector3(.64 if side=="L" else -.64,-1.,.3)
	var pole := (b-a).lerp(hint*.24,weight).slide(axis).normalized()
	if pole.is_zero_approx(): pole = axis.cross(Vector3.BACK).normalized()
	var joint := a+axis*along+pole*sqrt(maxf(0.,upper*upper-along*along))
	var turn := Basis(Quaternion((b-a).normalized(),(joint-a).normalized()))
	_orient(arm,turn*skeleton.get_bone_global_pose(arm).basis)
	var pivot := skeleton.get_bone_global_pose(elbow)
	var wrist := skeleton.get_bone_global_pose(hand).origin
	turn = Basis(Quaternion((wrist-pivot.origin).normalized(),(a+axis*span-pivot.origin).normalized()))
	_orient(elbow,turn*pivot.basis)
	_orient(hand,h.basis.orthonormalized().slerp(palm,weight))


func _orient(bone: int, target: Basis) -> void:
	var parent := skeleton.get_bone_global_pose(skeleton.get_bone_parent(bone))
	var basis := parent.basis.orthonormalized().transposed()*target.orthonormalized()
	skeleton.set_bone_pose_rotation(bone,basis.get_rotation_quaternion())
