class_name OtherworldFigure
extends Node3D
## The campus actors face -Z. Their feet and routes belong to the simulation;
## their necks, expressions and uniforms belong to this presentation.
const DIRECTORY := "figure/%s"
const GarageFaceCycle := preload("res://game/presentation/actors/garage_face_cycle.gd")
const GRIN_SHADER := preload("res://game/presentation/world/campus/garage_grin.gdshader")
const APPARITION_SCALE := {"patroller":1.12, "roam":1.15}
static var _models: Dictionary = {}
static var _pupil_faces: Dictionary[String, Mesh] = {}
var face: MeshInstance3D
var animation: AnimationPlayer
var _face_cycle: GarageFaceCycle
var _patrol_time := 0.0
var _ponytail: Node3D


static func make(kind: String, packed: PackedScene = null, variant: int = 0, apparent: bool = true) -> OtherworldFigure:
	var path := DIRECTORY % kind
	var resolved := CampusData.actor_key(path)
	var actor := OtherworldFigure.new()
	var scene := _models.get(resolved) as PackedScene
	if scene == null:
		if packed != null and packed.resource_path == resolved: scene = packed
		else: scene = CampusData.actor_scene(path)
		if scene != null: _models[resolved] = scene
	var model := scene.instantiate() as Node3D if scene != null else null
	if model == null:
		actor.face = MeshInstance3D.new()
		actor.add_child(actor.face)
		return actor
	model.scale = Vector3.ONE * (float(APPARITION_SCALE.get(kind, 1.0)) if apparent else 1.0)
	actor.add_child(model)
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		finish(mesh)
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	actor.face = model.find_child("Visage", true, false) as MeshInstance3D
	if actor.face == null:
		actor.face = MeshInstance3D.new()
		model.add_child(actor.face)
	elif kind in ["person", "sit"] and variant % 2 == 1:
		# Both classroom appearances share geometry and materials across an entire seating row.
		var key := CampusData.actor_key(path)
		var pupil_face := _pupil_faces.get(key) as Mesh
		if pupil_face == null:
			pupil_face = actor.face.mesh.duplicate() as Mesh
			_pupil_faces[key] = pupil_face
			for index in pupil_face.get_surface_count():
				var base := pupil_face.surface_get_material(index) as StandardMaterial3D
				if base != null and base.resource_name.contains("cornea"):
					var cloudy := base.duplicate() as StandardMaterial3D
					cloudy.albedo_color = Color("98a29a")
					pupil_face.surface_set_material(index, cloudy)
		actor.face.mesh = pupil_face
	if kind in ["person", "sit"]:
		actor._ponytail = actor.face.get_node_or_null("Ponytail") as Node3D
	actor.animation = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if actor.animation != null:
		var rig := model.find_child("Skeleton3D", true, false) as Skeleton3D
		if rig == null:
			actor.animation = null
			return actor
		var mount := BoneAttachment3D.new()
		rig.add_child(mount)
		mount.bone_name = "Head"
		actor.face.owner = null
		actor.face.reparent(mount, false)
		actor.face.transform = Transform3D.IDENTITY
		FigureGait.attach(actor)
		if kind in ["patroller", "corridor", "roam", "teacher", "person", "perimeter", "x07", "x07b"]:
			FigureGait.fit_shoes(actor.animation, model, rig)
	return actor


static func finish(part: MeshInstance3D) -> void:
	if part.mesh == null: return
	for index in part.mesh.get_surface_count():
		var mat := part.mesh.surface_get_material(index) as BaseMaterial3D
		if mat != null and part.mesh.surface_get_format(index) & Mesh.ARRAY_FORMAT_COLOR:
			mat.vertex_color_use_as_albedo = true


static func garage_shadow() -> OtherworldFigure:
	var actor := make("roam")
	actor.name = "GarageShadow"
	var enamel := actor.face.get_node_or_null("LuminousGrin/Enamel") as MeshInstance3D
	if enamel != null:
		var glow := ShaderMaterial.new()
		glow.shader = GRIN_SHADER
		if enamel.mesh != null and enamel.mesh.get_surface_count() > 0:
			var tooth := enamel.mesh.surface_get_material(0) as BaseMaterial3D
			if tooth != null and tooth.albedo_texture != null:
				glow.set_shader_parameter(&"enamel", tooth.albedo_texture)
		RenderMaterials.set_override(enamel, glow)
	actor.face.rotation = Vector3(-.28, .20, -.24)
	return actor


## Only the live garage uses this skin. Cinematic figures keep the
## imported material, and preparing it never advances the expression.
func prepare_garage_face() -> void:
	if _face_cycle == null: _face_cycle = GarageFaceCycle.new(face)


func advance_garage_face(dt: float, hard: bool, san: float, reduced: bool) -> void:
	prepare_garage_face()
	_face_cycle.advance(dt, hard, san, reduced)


func set_limb(bone: String, degrees: Vector3) -> void:
	var rig := find_child("Skeleton3D", true, false) as Skeleton3D
	if rig == null: return
	var index := rig.find_bone(bone)
	if index >= 0: rig.set_bone_pose_rotation(index, Quaternion.from_euler(degrees * PI / 180.0))


func _global_bone_basis(rig: Skeleton3D, index: int, orientation: Basis) -> void:
	var parent := rig.get_bone_global_pose(rig.get_bone_parent(index)).basis.orthonormalized()
	rig.set_bone_pose_rotation(index, (parent.inverse() * orientation).get_rotation_quaternion())


func _reach(side: String, target: Vector3, elbow_hint: Vector3, palm: Basis, twist := Vector2.ZERO) -> void:
	var rig := find_child("Skeleton3D", true, false) as Skeleton3D
	if rig == null: return
	var arm := rig.find_bone("Arm" + side)
	var elbow := rig.find_bone("Elbow" + side)
	var hand := rig.find_bone("Hand" + side)
	var a := rig.get_bone_global_pose(arm).origin
	var b := rig.get_bone_global_pose(elbow).origin
	var c := rig.get_bone_global_pose(hand).origin
	var u := (target-a).normalized()
	var upper := a.distance_to(b)
	var lower := b.distance_to(c)
	var reach := clampf(a.distance_to(target), absf(upper-lower)+.001, upper+lower-.001)
	var along := (upper*upper-lower*lower+reach*reach)/(2.*reach)
	var outward := (elbow_hint-a).slide(u).normalized()
	var aim := a + u*along + outward*sqrt(maxf(0., upper*upper-along*along))
	var joint := rig.get_bone_global_pose(arm)
	_global_bone_basis(rig, arm, Basis(Quaternion((b-a).normalized(),(aim-a).normalized()))*joint.basis.orthonormalized())
	joint = rig.get_bone_global_pose(elbow)
	var end := rig.get_bone_global_pose(hand).origin
	_global_bone_basis(rig, elbow, Basis(Quaternion((end-joint.origin).normalized(),(target-joint.origin).normalized()))*joint.basis.orthonormalized())
	if twist != Vector2.ZERO:
		# Rotate about the solved bone axes. Keep the elbow and palm on
		# their marks while letting the sleeve and wrist share the turn.
		var forearm := rig.get_bone_global_pose(elbow)
		var wrist := rig.get_bone_global_pose(hand).origin
		var shoulder := Basis((forearm.origin - a).normalized(), twist.x)
		var pronation := Basis((wrist - forearm.origin).normalized(), twist.y)
		_global_bone_basis(rig, arm, shoulder * rig.get_bone_global_pose(arm).basis.orthonormalized())
		_global_bone_basis(rig, elbow, pronation * forearm.basis.orthonormalized())
	_global_bone_basis(rig, hand, palm)


# The body moves towards the coping while the wrist targets stay fixed in
# wall space. Fold each sleeve about its joint for this pose
# only. Undo the inherited scale at the wrist so the hand stays life-size.
const WALL_LEAN := 0.092
const WALL_UPPER := 0.76
const WALL_FOREARM := 0.86
const WALL_PITCH := 25.0


func at_wall() -> void:
	# X06 braces on the exterior of the wall. Dimensions are local metres.
	# The two ankle angles cancel the bend and keep both soles flat.
	var model := get_child(0) as Node3D
	model.position = Vector3(0, .180, .626 - WALL_LEAN)
	if not has_node("WallFooting"):
		var footing := MeshInstance3D.new()
		footing.name = "WallFooting"
		var stone := BoxMesh.new()
		stone.size = Vector3(.53, .2334, .724)
		footing.mesh = stone
		footing.position = Vector3(0, .1167, .542)
		var masonry := StandardMaterial3D.new()
		masonry.albedo_color = Color("535650")
		masonry.roughness = .94
		footing.material_override = masonry
		add_child(footing)
	face.position = Vector3(0, .026, .020)
	face.rotation = Vector3(deg_to_rad(WALL_PITCH), -.10, -.18)
	# Before tree entry a skeleton can read the bind pose between the
	# two IK solves. Apply the stance only after its hierarchy is active.
	if is_inside_tree():
		_brace_wall()
	elif not ready.is_connected(_brace_wall):
		ready.connect(_brace_wall, CONNECT_ONE_SHOT)


func _brace_wall() -> void:
	var rig := get_child(0).find_child("Skeleton3D", true, false) as Skeleton3D
	set_limb("Hips", Vector3(-15, 0, 0))
	set_limb("Spine", Vector3(-16, 0, 0))
	set_limb("Chest", Vector3(-4, 0, 0))
	for side: String in ["L", "R"]:
		var sign_x := 1.0 if side == "L" else -1.0
		set_limb("Clavicle" + side, Vector3(41, 25 * sign_x, 35 * sign_x))
		set_limb("Thigh" + side, Vector3(35, 0, 0))
		set_limb("Knee" + side, Vector3(-32, 0, 0))
		set_limb("Foot" + side, Vector3(12, 0, 0))
		for bone: String in ["Arm", "Elbow", "Hand", "Fingers"]:
			set_limb(bone + side, Vector3.ZERO)
		rig.set_bone_pose_scale(rig.find_bone("Arm" + side), Vector3.ONE * WALL_UPPER)
		rig.set_bone_pose_scale(rig.find_bone("Elbow" + side), Vector3.ONE * (WALL_FOREARM / WALL_UPPER))
		rig.set_bone_pose_scale(rig.find_bone("Hand" + side), Vector3.ONE / WALL_FOREARM)
		# Local +X points out of the right hand. Lay the finger pads
		# on the 1.62 m coping with the thumbs pointing towards each other.
		var palm := Basis(Vector3.UP * sign_x, Vector3.BACK, Vector3.RIGHT * sign_x)
		var tilt := Basis.from_euler(Vector3(-5, -4 * sign_x, -sign_x) * PI / 180.)
		_reach(side, Vector3(sign_x * .168, 1.487, -.672 + WALL_LEAN),
				Vector3(sign_x * 0.300, 1.127, -.150),
				tilt * palm, Vector2(-16, -4) * (-sign_x * PI / 180.))


func follow_wall(time: float, terrace_z: float) -> void:
	# The anomaly marker keeps its original trajectory and looks at the
	# player. Stabilize the planted feet in the east wall's coordinate system.
	var across := basis.transposed() * Basis(Vector3.UP, PI * .5)
	var model := get_child(0) as Node3D
	var footing := get_node("WallFooting") as Node3D
	# The surveyed east fence has 63 bays below the terrace and 43 above.
	# Draw both hands back behind the pier before passing the wider cap.
	var bay := (terrace_z - 10.57) / 63. if position.z < terrace_z else (434.43 - terrace_z) / 43.
	var gap := absf(wrapf(position.z - terrace_z, -bay * .5, bay * .5))
	gap = minf(gap, maxf(0., minf(position.z - 10.57, 434.43 - position.z)))
	var retreat := .191 * (1. - smoothstep(.51, .83, gap))
	model.transform = Transform3D(across, across * Vector3(0, .180, .626 - WALL_LEAN + retreat))
	footing.transform = Transform3D(across, across * Vector3(0, .1167, .542))
	var look := clampf(wrapf(rotation.y - PI * .5, -PI, PI), -.30, .30)
	set_face_pose(Vector3(deg_to_rad(WALL_PITCH), look, -.18 - .12 * sin(time * .75) + rotation.z))


# Baked local rotation vectors for X07, in radians. The elbow first
# comes back and out, leaving the palm on the far side of the glass
# through the whole lift. The same keys work before the rig enters
# the tree and while the mirror is being scrubbed in either direction.
const PRESS := [
	[Vector3.ZERO, Vector3.ZERO, Vector3.ZERO],
	[
		Vector3(-0.27616362, 0.15545585, 0.17246373),
		Vector3(0.84356183, 0.26472061, -0.07067493),
		Vector3(0.08284859, 0.47489977, 0.05109950),
	],
	[
		Vector3(-0.35434066, 0.23675089, 0.52506585),
		Vector3(1.69978448, 0.75401113, 0.16254443),
		Vector3(0.12810706, 1.31050236, 0.60541928),
	],
	[
		Vector3(0.00925222, 0.22747281, 0.58391587),
		Vector3(2.10663439, 0.63206567, 0.13250085),
		Vector3(0.27574732, 1.19420762, 0.71275800),
	],
	[
		Vector3(0.32279759, -0.05292017, 0.46412613),
		Vector3(2.31723968, 0.37692708, 0.15748334),
		Vector3(0.12183355, 0.93216098, 0.62276467),
	],
	[
		Vector3(0.64799941, 0.01600274, 0.26488624),
		Vector3(1.99315684, 0.20092762, 0.19956359),
		Vector3(0.09118643, 1.18403391, 0.59519049),
	],
]
const PRESS_BONES := [&"ArmL", &"ElbowL", &"HandL"]


func raise_palm(amount: float) -> void:
	var rig := find_child("Skeleton3D", true, false) as Skeleton3D
	if rig == null: return
	var phase := clampf(amount, 0.0, 1.0) * (PRESS.size() - 1)
	var index := mini(floori(phase), PRESS.size() - 2)
	for j in PRESS_BONES.size():
		var start: Vector3 = PRESS[index][j]
		var turn := start.cubic_interpolate(
			PRESS[index + 1][j], PRESS[maxi(index - 1, 0)][j],
			PRESS[mini(index + 2, PRESS.size() - 1)][j], phase - index
		)
		var pose := Quaternion.IDENTITY
		if not turn.is_zero_approx():
			pose = Quaternion(turn.normalized(), turn.length())
		rig.set_bone_pose_rotation(rig.find_bone(PRESS_BONES[j]), pose)


func turn_face(yaw: float, pitch: float, cant: float, dt: float) -> void:
	var target := Vector3(pitch, clampf(yaw, -1.42, 1.42), cant)
	set_face_pose(face.rotation.move_toward(target, 3.8 * dt))


func set_face_pose(pose: Vector3) -> void:
	if face.rotation.is_equal_approx(pose): return
	face.rotation = pose
	drape_hair(pose)


func drape_hair(pose: Vector3) -> void:
	if _ponytail == null: return
	# Cancel roll at the elastic and let the tail pass over the shoulder
	# on either side. In the death shots the head can turn all the way
	# round. sin² returns to zero over the chest as well as the back.
	var side := sin(pose.y)
	var arc := .25 * side * side + .28 * absf(pose.z) + .76 * pose.x
	arc += .075 * smoothstep(.16, .54, pose.x)
	_ponytail.basis = Basis(Vector3.BACK, -pose.z - .27 * side * side * side) * Basis(Vector3.RIGHT, -arc)


func patrol_pose(dt: float, distance: float, behavior: String) -> void:
	FigureGait.step(self, distance, dt)
	_patrol_time += dt
	var scan := sin(_patrol_time * .68)
	match behavior:
		"chase": turn_face(0, -.29, -.09, dt)
		"search", "investigate": turn_face(clampf(scan * 1.55, -1.1, 1.1), -.13, scan * .16, dt)
		_: turn_face(scan * .19, -.09, -.03, dt)


func exercise_pose(elapsed: float, index: int, to_player: Vector2) -> void:
	# One pupil completes the count late. The held pose exposes a separately turning head.
	var t := fposmod(elapsed - (.23 if index == 4 else 0.0), 3.4)
	if animation == null or not animation.has_animation("drill"): return
	if animation.current_animation != "drill": animation.play("drill", 0)
	animation.seek(t, true)
	var hold := smoothstep(1.48,1.84,t) * (1.0-smoothstep(2.61,3.1,t))
	set_face_pose(Vector3(-.13*hold,clampf(atan2(-to_player.x,-to_player.y),-1.42,1.42)*hold,.13*hold))
