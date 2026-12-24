class_name DeathInPlace
extends DeathShots
## Live death effects share the actual campus. No replacement rooms, floors,
## sky or lighting. Small effects are anchored to the captured gaze; existing
## people keep their scene positions and all borrowed visuals are restored.

const REACH := 2.4
## Only temporary close-ups use this layer exclusively. Borrowed actors and
## the physical still keep the world lighting as well as the cut's key.
const PROP_LAYER := CampusLighting.CUT_LAYER
const PAGE := Color("aa9f89")
const INK_DARK := Color("1e2023")
const CHALK := Color("bdbbb1")
const STEEL := Color("5d6264")
const Aftermath := preload("res://game/presentation/cinematics/death_aftermath.gd")
const Double := preload("res://game/presentation/cinematics/death_double.gd")
var _coda: Node3D
var _sedan: CutSedan
var _placement := {}
var _subject := ""
var _reach_y := Vector2.ZERO
var _archive_physics_frame := -1
var clearance := REACH
var _eye := Transform3D.IDENTITY
var _borrowed: Array[Dictionary] = []
var _classmates: Array[Dictionary] = []
var _borrowed_layers: Dictionary[GeometryInstance3D, int] = {}
var _key: SpotLight3D
var _edge: OmniLight3D
var _attacker: Node3D
var _attacker_start := Vector3.ZERO
var _attacker_goal := Vector3.ZERO
var _gaze: WindowGazeView
var _original: AnomalyProps
var _airborne: MultiMeshInstance3D


func build() -> void:
	layout = DeathSceneCatalog.layout(c.fx)
	_eye = c.cam.global_transform
	if c.fx=="trash": _eye = CutBin.gaze(_eye,c.shk)
	clearance = _clearance()
	if c._world is CampusWorld and (c._world as CampusWorld).archive_view == CampusWorld.ArchiveView.SITE:
		_archive_physics_frame = Engine.get_physics_frames()+1
	root = Node3D.new()
	root.name = "OnSiteDeathEffects"
	c.F.add_child(root)
	root.global_transform = _eye * Transform3D(Basis(Vector3.UP,PI),Vector3.ZERO)
	root.scale *= clearance / REACH
	base_camera = c.F.to_local(_eye.origin)
	c.cam.near = minf(c._camera_near,.008)
	c.veil(Color("03070a"))
	call("_build_"+layout+"_here")
	_build_details()
	_dress(true)
	if not c is DeathCG or (c as DeathCG).variant == "full": _build_aftermath()
	_presence_light()
	c.d["scene"] = root
	c.d["focus"] = focus
	c.d["layout"] = layout
	c.d["in_place"] = true


func _clearance() -> float:
	var result := REACH
	var space := c._player.get_world_3d().direct_space_state
	# Sample the small effect cone, including its sides. Props have no physics;
	# only the real scene can constrain their depth, even beside a desk or wall.
	for offset: Vector2 in [Vector2.ZERO,Vector2(-.65,0),Vector2(.65,0),Vector2(0,.5),Vector2(0,-.5)]:
		var direction := _eye.basis * Vector3(offset.x,offset.y,-1).normalized()
		var query := PhysicsRayQueryParameters3D.create(_eye.origin,_eye.origin+direction*REACH,1,[c._player.get_rid()])
		var hit := space.intersect_ray(query)
		if not hit.is_empty(): result = minf(result,maxf(.12,_eye.origin.distance_to(hit["position"])-.12))
	return result


func present(t: float) -> void:
	# New archive rooms join the physics space after the first tick. Live rooms
	# are already resident. Recheck the effect cone and camera against the room
	# before showing any coda from an immediate replay or a timeline seek.
	if _archive_physics_frame>=0 and Engine.get_physics_frames()>=_archive_physics_frame:
		_archive_physics_frame = -1
		var measured := _clearance()
		root.scale *= measured/clearance
		clearance = measured
		if drill!=null: drill.measure(c)
		if ritual!=null: ritual.measure(c,_original)
		if twin!=null: twin.measure(c,_original)
		if mist!=null: mist.measure(c)
		if laughter!=null:
			# Re-measure from the captured eye even if a preview was
			# scrubbed past the first shot before physics became ready.
			c.cam.transform = c._camera_transform
			c.cam.fov = c._camera_fov
			laughter.place(root,c)
			focus = laughter.faces[laughter.nearest]
			c.d["focus"] = focus
		_measure_vertical_clearance()
		if not _subject.is_empty(): _build_aftermath()
	_stage_people()
	_pose(t)
	call("_show_"+layout+"_here",t)
	_show_details(t)
	if insert: insert.sample(t)
	_light_subject(t)
	# Keeping the final close in the UI leaves the entire scene visible to the
	# physical coda camera. The original frame veil only supplies a faint wash.
	c.shade(.2+.75*knock.dim if knock!=null else .18*c.ss(t,.72,.86))


func _pose(_t: float, pitch: float = 0, yaw: float = 0, lift: float = 0, roll: float = 0, zoom: float = 0) -> void:
	c.cam.transform = c._camera_transform
	c.cam.rotate_object_local(Vector3.RIGHT,pitch*c.shk)
	c.cam.rotate_object_local(Vector3.UP,yaw*c.shk)
	c.cam.rotate_object_local(Vector3.BACK,roll*c.shk)
	c.cam.fov = c._camera_fov + (clampf(zoom,-10,10) if c.distortion >= 2 else 0.0)
	if lift != 0 and (not c.reduced_flash or c.options != null):
		c.cam.global_position += Vector3.UP*clampf(lift*clearance/REACH,-_reach_y.x,_reach_y.y)


func sound_position(cue := "") -> Vector3:
	if mist!=null: return mist.sound_position(cue)
	if twin!=null: return twin.sound_position(cue)
	if ritual!=null: return ritual.chalk.global_position
	if flood!=null and afterwards(): return flood.last.global_position
	if _sedan!=null and afterwards():
		return _sedan.light.global_position if _sedan.lane else _sedan.car.global_position+Vector3.UP*.9
	if waste!=null and not afterwards(): return waste.sound_position()
	if lift_car!=null and afterwards():
		return lift_car.landing.sill.to_global(Vector3(0,2.191,-.145))
	if laughter!=null:
		if laughter.speaker<0: return root.to_global(Vector3(0,0,.21))
		return laughter.faces[laughter.speaker].global_position
	if is_instance_valid(_attacker): return _attacker.global_position+Vector3.UP*1.4
	if is_instance_valid(_gaze) and _gaze.is_visible_in_tree(): return _gaze.global_position
	return focus.global_position if is_instance_valid(focus) else root.to_global(Vector3(0,0,1))


## The last picture, of what is left: somewhere else, a moment later.
func afterwards() -> bool:
	return is_instance_valid(_coda) and _coda.visible


func _player_double(at: Vector3, parent: Node3D = null) -> StudentAvatar:
	var actor := Double.make(c.character)
	(parent if parent != null else root).add_child(actor)
	actor.position = at
	return actor


func _pose_double(figure: StudentAvatar, clip: String, seconds: float, glance: Vector3) -> void:
	if figure is Double: figure.sample(clip,seconds,glance.y,glance.z,glance.x)
	else: super._pose_double(figure,clip,seconds,glance)


func _remember(node: Node3D) -> Dictionary:
	var state := {"node":node,"transform":node.transform,"visible":node.visible}
	_borrowed.append(state)
	return state


func _reset_borrowed() -> void:
	for state in _borrowed:
		var node: Variant = state["node"]
		if is_instance_valid(node):
			node.transform = state["transform"]
			node.visible = state["visible"]


## A live event may still be displaying its original formation. Leave
## that node intact and return it to its previous state after the shot.
func _bind_original(kind: String) -> void:
	var world := c._world as CampusWorld
	if world==null or not is_instance_valid(world.anomaly_fx): return
	var original := world.anomaly_fx._extra.get("original") as AnomalyProps
	if original==null or original.kind!=kind or not original.visible: return
	_original = original
	_remember(original)
	original.hide()


func _stage_people() -> void:
	_reset_borrowed()
	if is_instance_valid(_original): _original.hide()
	if is_instance_valid(_airborne): _airborne.hide()


func restore() -> void:
	if _sedan!=null: _sedan.occupy(false)
	super.restore()
	_reset_borrowed()
	for mesh in _borrowed_layers:
		if is_instance_valid(mesh): mesh.layers = _borrowed_layers[mesh]
	_borrowed_layers.clear()
	_borrowed.clear()
	_classmates.clear()
	_attacker = null
	_gaze = null
	_original = null
	_airborne = null


func _bind_attacker(garage: bool) -> void:
	var world := c._world as CampusWorld
	if world == null: return
	var node := world._garage_shadow if garage else world._patrol_figure
	if not is_instance_valid(node) or not node.is_visible_in_tree(): return
	_attacker = node
	_attacker_start = node.global_position
	var offset := _attacker_start-c._player.global_position
	offset.y = 0
	_attacker_goal = c._player.global_position+offset.normalized()*.8 if offset.length_squared()>.0001 else _attacker_start
	_attacker_goal.y = _attacker_start.y
	if _attacker_start.distance_squared_to(_attacker_goal)>.001:
		var lift := Vector3.UP*1.4
		var query := PhysicsRayQueryParameters3D.create(_attacker_start+lift,_attacker_goal+lift,1,[c._player.get_rid()])
		var hit := c._player.get_world_3d().direct_space_state.intersect_ray(query)
		if not hit.is_empty():
			var fraction := maxf(0,_attacker_start.distance_to(hit["position"]-lift)-.3)/_attacker_start.distance_to(_attacker_goal)
			_attacker_goal = _attacker_start.lerp(_attacker_goal,clampf(fraction,0,1))
	_remember(node)


func _approach(t: float) -> void:
	if not is_instance_valid(_attacker): return
	_attacker.global_position = _attacker_start.lerp(_attacker_goal,c.ss(t,.15,.78))
	# Turn only the presentation camera toward the actual attacker, never the
	# player's saved yaw/pitch. The attacker does not jump to another doorway.
	var target := _attacker.global_position+Vector3.UP*1.65
	if target.distance_squared_to(_eye.origin)>.01:
		var wanted := _eye.looking_at(target,Vector3.UP)
		var basis := Basis(_eye.basis.get_rotation_quaternion().slerp(wanted.basis.get_rotation_quaternion(),c.ss(t,.12,.55)*c.shk))
		c.cam.global_basis = basis




# ---- shared pieces ----
# Root coordinates: +z runs away from the eye, +y up, +x is the viewer's LEFT (the root is turned PI).

## The stage and the physical aftermath are siblings. Parent the key to
## their common frame so hiding the subjective set never blacks out the still.
func _presence_light() -> void:
	_key = c.key_light(Vector3.ZERO,Vector3.FORWARD,Color("d4dae1"),1.0,4.5,64,c.F)
	_key.light_cull_mask = PROP_LAYER
	_key.light_specular = .14
	if not c.low_detail:
		_edge = c.motive_light(Vector3(.7,.28,1.58),Color("8faab8"),.34,2.9,root)
		_edge.light_cull_mask = PROP_LAYER
		_edge.light_specular = .12
	# A room insert can already be indexed by the campus lamps when a
	# viewport is created mid-build. Unpair it under its old mask before
	# moving to the cut layer. Both changes happen before the first draw.
	root.hide()
	for node: GeometryInstance3D in root.find_children("*","GeometryInstance3D",true,false):
		if node.get_viewport()==root.get_viewport(): node.layers = PROP_LAYER
	root.show()
	if drill!=null:
		# The track lights are in front of us, facing the rows. Use a
		# short reach for the bounce off the cuffs at the camera.
		var bounce := c.motive_light(Vector3(.198,.269,-.233),Color("cbcfcf"),.32,1.26,root)
		bounce.light_cull_mask = PROP_LAYER
		bounce.light_specular = .05
		drill.bounce = bounce
	if is_instance_valid(_attacker):
		for mesh: GeometryInstance3D in _attacker.find_children("*","GeometryInstance3D",true,false):
			_borrowed_layers[mesh] = mesh.layers
			mesh.layers |= PROP_LAYER


func _light_subject(t: float) -> void:
	if mist!=null:
		mist.light(_key,_edge)
		return
	if twin!=null:
		twin.light(_key,_edge)
		return
	var scale := clearance/REACH
	var side := Vector3(-.64,.46,-.28)
	var target := Vector3(0,-.15,1.15)
	var energy := 1.02
	var tint := Color("d3e0e2")
	var rise := c.ss(t,.17,.55)
	var fall := c.ss(t,.69,.86)
	match layout:
		"trash":
			side = Vector3(-.215,.178,.142)
			target = Vector3(0,.053,waste.depth)
			tint = Color("d3d9ca")
			energy = .044+.862*waste.exposure
		"garage":
			tint = Color("d0ddd6")
			energy = (2.7+5.1*rise-5.7*fall)*(1.27 if c.low_detail else 1.)
		"crash":
			if windshield!=null:
				side = Vector3(.54,.33,-.12)
				target = Vector3(-.02,-.08,.657)
				tint = Color("afc8d3")
				energy = .45
		"backseat":
			side = Vector3(.45,.55,-.34)
			tint = Color("bbc9d4")
			energy = .62+.32*rise
		"assembly":
			energy = 14.04+1.93*rise
			tint = Color("ced5ce")
		"door","corridor","rollcall","classroom":
			energy = 1.65+.68*rise-.61*fall
			if layout=="rollcall": target.y = .12
			if knock!=null:
				target = knock.anchor.position
				side = target+Vector3(-.592,.463,-.716)
				tint = Color("e7d4ad")
				energy = knock.energy
			if lift_car!=null:
				target = lift_car.anchor.position
				side = target+Vector3(-.532,.47,-.63)
				tint = Color("c4d5d9")
				energy = lift_car.energy
			if climb!=null:
				target = climb.ledges[0].get_parent_node_3d().transform*climb.target()
				side = Vector3(-.44,.47,-.193)
				tint = Color("d8dedb")
				energy = 1.49-.41*climb.closing
			if school_exit!=null:
				target = school_exit.target()
				side = target+Vector3(-.58,.64,-.87)
				tint = Color("becfda")
				energy = 1.36
		"flood","frost","cup","mirror":
			tint = Color("a9d2df")
			energy = .92+.35*rise
			if cold_air!=null:
				target = cold_air.focus.position
				side = target+Vector3(.221,.487,-.318)
				tint = Color("c7ddeb")
				energy = 1.385-.384*cold_air.still
			if powder!=null:
				target = powder.focus.position
				side = target+Vector3(.271,.47,-.379)
				tint = Color("c4ddeb")
				energy = 1.574
			if snowman!=null:
				target = snowman.target()
				side = target+Vector3(-.67,.692,-.662)
				tint = Color("cbe3ec")
				energy = (1.064-.36*snowman.near)*(1.-.838*snowman.dim)
		"broadcast","banquet","paper","bell":
			tint = Color("e5d9c4")
			energy = .99-.26*rise
		"swarm":
			side = Vector3(-.32,.23,-.22)
			tint = Color("ecddb9")
			energy = 1.51+1.82*rise-2.14*fall
		"fence":
			target = (p.head as Node3D).position
			side = target+Vector3(-.55,.46,-.84)
			tint = Color("e3d9c8")
			energy = 6.8+11.1*c.ss(t,.38,.57)-2.1*fall
		"face":
			energy = 2.3+1.33*rise
			if stranger!=null:
				target = stranger.target()
				side = target+Vector3(-.48,.46,-.87)
				tint = Color("d2d2c4")
				energy = 3.1+1.3*rise
			elif laughter!=null:
				target = laughter.target()
				side = target+Vector3(-.53,.44,-.81)
				tint = Color("ddd6c6")
				energy = 1.24+.19*laughter.laugh-.27*laughter.looming
		"fall":
			energy = 2.17+1.78*rise
	var eye := root.to_global(side)
	var aim := root.to_global(target)
	if ritual!=null:
		scale = ritual.pin.global_basis.x.length()
		var side_glow := c.ss(t,.665,.797)
		aim = ritual.pin.to_global(Vector3(.083,.995,.886).lerp(Vector3(0.,0.,-.16),side_glow))
		eye = ritual.pin.to_global(Vector3(-.332,.623,-1.218).lerp(Vector3(.564,.645,.237),side_glow))
		tint = Color("ffd3a4").lerp(Color("b9eade"),side_glow)
		energy = lerpf(8.53+2.32*ritual.glow,.978,side_glow)
	if drill!=null:
		scale = drill.start.global_basis.x.length()
		aim = drill.start.to_global(Vector3(.18,.85,.69))
		eye = drill.start.to_global(Vector3(-1.32,2.827,-1.785))
	if is_instance_valid(_attacker):
		aim = _attacker.global_position+Vector3.UP*1.52
		eye = aim+c.cam.global_basis*Vector3(-.71,.61,.85)
		scale = 1.
	if garage!=null:
		aim = garage.head
		eye = aim+c.cam.global_basis*Vector3(.481,.325,.788)*scale
	_key.global_transform = Transform3D(Basis.IDENTITY,eye).looking_at(aim,c.cam.global_basis.y)
	_key.light_color = tint
	_key.light_specular = .14
	_key.light_energy = energy*pow(scale,_key.spot_attenuation)
	_key.spot_range = (1.95 if layout=="fence" else 4.5)*scale
	if ritual!=null: _key.spot_range = 6.892*scale
	if drill!=null:
		_key.spot_range = 7.32*scale
		var near_scale := clearance/REACH
		drill.bounce.global_position = root.to_global(Vector3(.198,.269,-.233))+drill.push
		drill.bounce.omni_range = 1.26*near_scale
		drill.bounce.light_energy = (.343-.245*rise*rise)*pow(near_scale,drill.bounce.omni_attenuation)
	if _edge != null:
		_edge.light_energy = (.27+.18*rise)*pow(scale,_edge.omni_attenuation)
		_edge.omni_range = 2.9*scale
		if waste!=null: _edge.light_energy *= waste.exposure
		if ritual!=null:
			_edge.global_position = ritual.pin.to_global(Vector3(-1.113,2.441,1.317))
			_edge.omni_range = 5.124*scale
			_edge.light_color = Color("9ebace")
			_edge.light_energy = 4.554*pow(scale,_edge.omni_attenuation)
		if drill!=null:
			_edge.global_position = drill.start.to_global(Vector3(1.687,2.52,2.282))
			_edge.omni_range = 5.46*scale
			_edge.light_color = Color("b2cadc")
			_edge.light_energy = (6.16+3.61*rise)*pow(scale,_edge.omni_attenuation)
		if garage!=null:
			_edge.global_position = aim+c.cam.global_basis*Vector3(-.384,.301,-.323)*scale
			_edge.light_color = Color("a2c6cc")
			_edge.light_energy = (1.44+.813*rise-.73*fall)*pow(scale,_edge.omni_attenuation)


func _light_aftermath() -> void:
	var at: Vector3 = _placement.focus
	var camera: Transform3D = _placement.camera
	var source := at + camera.basis * Vector3(-1.12,1.28,1.35)
	if _sedan!=null:
		var centre := _sedan.car.global_position
		at = centre+Vector3.UP*.78
		source = centre+camera.basis*Vector3(-.44,1.83,1.98)
		_key.light_specular = .046
	_key.global_transform = Transform3D(Basis.IDENTITY,source).looking_at(at,Vector3.UP)
	_key.light_color = Color("d8ded9")
	_key.light_energy = 6.58 if _sedan!=null else 1.75
	if _subject=="prints": _key.light_energy = 2.74
	if drill!=null: _key.light_energy = 13.72
	if ritual!=null: _key.light_energy = 9.841
	if twin!=null: _key.light_energy = 3.438
	_key.spot_range = 5.6


## The staged figure: dressed, matte, near-black clothes; dark skin; deep hollow sockets (see DeathShots._fig).
## It faces the eye unless away is set.
func _silhouette(kind: String = "person", x: float = 0, z: float = 2, away: bool = false, head: Dictionary = {}) -> Node3D:
	var opts := {"tone":SKIN,"mouth":"closed","skew":.2,"hair":true}
	opts.merge(head,true)
	var actor := _fig(Vector3(x,-1.6,z),kind,1.85/FigureModel.height(kind) if kind != "sit" else 1.0,Color("11141a"),opts,.3)
	actor.rotation.y = 0.0 if away else PI
	actors.append(actor)
	return actor


## Turn a figure's head towards the eye: 0 as built (with the body), 1 fully round (an owl turn when the
## body faces away). Pure: sets the rotation from scratch.
func _turn_head(actor: Node3D, amount: float, tilt: float = 0.0) -> void:
	var skull: Node3D = actor.get_meta("head")
	skull.rotation = Vector3(0,PI-PI*amount if actor.rotation.y==0.0 else PI,tilt)


func _face_at(x: float = 0, z: float = 1.8, opts: Dictionary = {}) -> Node3D:
	# Head, neck and shoulders of the jump scare: hollow sockets and a shut, too-wide mouth. The anchor keeps
	# the old ball's size (.22 m radius, twice a real head) so the callers' scales and distances still hold.
	var head := _anchor(Vector3(x,0,z))
	var look := {"mouth":"wide","open":0.0,"skew":.2,"eyes":"hollow","tone":Color(.16,.15,.14),"glow":.0,"body":.5,"cloth":Color("14161a")}
	look.merge(opts,true)
	var bust := HorrorKit.bust(look)
	if not (bust.get_meta("horror_bust")["torso"] as Node3D).has_meta(&"reference_finish"):
		HorrorKit.dress(bust.get_meta("horror_bust")["torso"],_fig_cloth(Color("161a24"),"jacket",.25))
	bust.scale = Vector3.ONE*1.9
	head.add_child(bust)
	head.set_meta("bust",bust)
	return head


## The broad paper surfaces bounce some light even on an unlit floor.
## Keep a soft ivory floor under the key so the ink survives both renderers.
func _surface(color: Color, alpha: float = -1, double: bool = false) -> StandardMaterial3D:
	var mat := super._surface(color,alpha,double)
	if color == PAGE:
		mat.emission_enabled = true
		mat.emission = Color("dfd3b5")
		mat.emission_energy_multiplier = .21
		mat.metallic_specular = .08
	return mat


## Ink or chalk on a surface: lit by the room (and the presence light), not glowing in the air.
func _ink(words: String, at: Vector3, height: float, color: Color = INK_DARK, parent: Node3D = null) -> Label3D:
	var label := _text(words,at,height,color,parent)
	label.shaded = true
	label.alpha_cut = Label3D.ALPHA_CUT_DISABLED
	return label


## Lay a label flat on a page that faces +y, its lines running to the viewer's right, read from the eye.
static func _flat(label: Label3D) -> Label3D:
	label.basis = Basis(Vector3(-1,0,0),Vector3(0,0,1),Vector3(0,1,0))
	return label


static var _soft_textures := {}

## A soft-edged quad: "disc" (a glow, a breath, a halo) or "ring" (a pressure ripple); unshaded and
## transparent, so it reads as light or haze rather than a solid plate.
func _soft(kind: String, size: Vector2, color: Color, at: Vector3, parent: Node3D = null, billboard: bool = false) -> MeshInstance3D:
	if not _soft_textures.has(kind):
		var gradient := Gradient.new()
		if kind == "ring":
			gradient.offsets = PackedFloat32Array([0.0,.62,.8,1.0])
			gradient.colors = PackedColorArray([Color(1,1,1,0),Color(1,1,1,0),Color(1,1,1,1),Color(1,1,1,0)])
		else:
			gradient.offsets = PackedFloat32Array([0.0,.35,1.0])
			gradient.colors = PackedColorArray([Color(1,1,1,1),Color(1,1,1,.45),Color(1,1,1,0)])
		var texture := GradientTexture2D.new()
		texture.gradient = gradient
		texture.fill = GradientTexture2D.FILL_RADIAL
		texture.fill_from = Vector2(.5,.5)
		texture.fill_to = Vector2(1,.5)
		texture.width = 128
		texture.height = 128
		_soft_textures[kind] = texture
	var quad := QuadMesh.new()
	quad.size = size
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = color
	material.albedo_texture = _soft_textures[kind]
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	if billboard: material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	return c.mesh(quad,material,at.x,at.y,at.z,parent if parent != null else root)


## A network of thin cracks from a point on a pane (in the plane z = origin.z): jagged runs that branch,
## and a few short concentric breaks round the impact. Each piece carries its own reveal order in [0, 1].
func _crack_net(origin: Vector3, runs: int, seed_value: int, color: Color = Color("a9b3b5"), width: float = .0016, reach: float = 1.0) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var out := []
	for b in runs:
		var angle := b*TAU/runs+rng.randf_range(-.3,.3)
		var at := origin
		var steps := rng.randi_range(5,8)
		for s in steps:
			angle += rng.randf_range(-.5,.5)
			var length := rng.randf_range(.035,.1)*reach*(1.0+s*.12)
			var next := at+Vector3(cos(angle)*length,sin(angle)*length*.85,0)
			var rod := _rod(at,next,width*(1.0-s*.07),color)
			rod.set_meta("order",(s+.5)/steps)
			out.append(rod)
			if rng.randf()<.35:
				var twig := angle+rng.randf_range(.6,1.1)*(1 if rng.randf()<.5 else -1)
				var end := next+Vector3(cos(twig),sin(twig)*.85,0)*length*.6
				var branch := _rod(next,end,width*.7,color)
				branch.set_meta("order",minf(1.0,(s+1.2)/steps))
				out.append(branch)
			at = next
	for ring in 2:
		var radius := (.045+ring*.05)*reach
		for i in 9:
			var a0 := i*TAU/9+rng.randf_range(-.1,.1)
			var a1 := a0+TAU/9*rng.randf_range(.55,.9)
			var rod := _rod(origin+Vector3(cos(a0),sin(a0)*.85,0)*radius,origin+Vector3(cos(a1),sin(a1)*.85,0)*radius,width*.8,color)
			rod.set_meta("order",.25+ring*.25)
			out.append(rod)
	return out


func _show_net(net: Array, t: float, start: float, span: float = .22) -> void:
	for rod: Node3D in net: rod.visible = t>start+float(rod.get_meta("order"))*span


# ---- people ----

func _build_rollcall_here() -> void:
	_bind_attacker(false)
	if _attacker == null:
		var visitor := OtherworldFigure.make("patroller")
		root.add_child(visitor)
		p["visitor"] = visitor
	# The register comes up by itself: a hardback held open low in the view, lines of names in ink, the last
	# line yours. Paper is lit by the room, so it stays darker than the people.
	var book := _anchor(Vector3(-.1,-.5,1.3))
	book.rotation_order = EULER_ORDER_YXZ
	p["book"] = book
	_box(Vector3(.47,.014,.33),Vector3(0,-.01,0),Color("2c2421"),book)
	var names := ["王 磊","陈晓雨","刘 洋","张 婷","李 浩","赵 敏","周 林"]
	for side: int in [-1,1]:
		var page := _box(Vector3(.215,.012,.31),Vector3(side*.113,0,0),PAGE,book)
		page.rotation.z = side*.05
		for row in 5:
			_box(Vector3(.194,.001,.0014),Vector3(0,.0066,.094-row*.054),Color("64655c"),page)
		_box(Vector3(.0013,.001,.253),Vector3(-.028,.0066,.002),Color("756458"),page)
		var title := _flat(_ink("姓名       出勤",Vector3(0,.007,.117),.017,INK_DARK,page))
		title.shaded = false
		for row in 4:
			var n := row if side==1 else row+4
			if n >= names.size(): break
			var z := .067-row*.054
			_flat(_ink(names[n],Vector3(.035,.0078,z),.022,INK_DARK,page))
			_flat(_ink("到",Vector3(-.061,.0078,z),.017,Color("514336"),page))
		if side == -1:
			p["name"] = _flat(_ink("未到",Vector3(.035,.008,-.095),.023,Color("6e2a20"),page))
			p["strike"] = _box(Vector3(.10,.0018,.0026),Vector3(.035,.009,-.095),Color("86251c"),page)
			p["new"] = _flat(_ink("你",Vector3(-.061,.008,-.095),.027,INK_DARK,page))
	_box(Vector3(.006,.016,.31),Vector3(0,.004,0),Color("1a1614"),book)
	focus = book


func _show_rollcall_here(t: float) -> void:
	var close := c.ss(t,.18,.8)
	var book: Node3D = p["book"]
	book.position = Vector3(-.1+.04*close,lerpf(-.5,-.272,close),lerpf(1.3,.565,close))
	book.rotation = Vector3(-.95+.25*close,.12*sin(t*3.0)*(1-close),.04*sin(t*5.0))
	# patrol: ticked present; grip: the name is struck through; names: the next line writes itself.
	p["name"].text = String(StudentCast.PEOPLE[c.character].name) if c.fx=="patrol" else "未到"
	p["strike"].visible = c.fx in ["patrol","grip"] and t>.50
	p["strike"].scale.x = clampf((t-.50)/.11,.001,1)
	p["new"].visible = c.fx=="names" and t>.55
	p["new"].modulate.a = clampf((t-.55)/.15,0,1)
	if _attacker != null:
		_approach(t)
		return
	var visitor: OtherworldFigure = p["visitor"]
	visitor.position = Vector3(lerpf(.32,.12,close),-1.6,lerpf(2.1,.91,c.ss(t,.3,.86)))
	visitor.face.rotation.z = .25 * c.ss(t,.55,.8)
	FigureGait.sample_clip(visitor.animation, "walk" if t > .3 and t < .86 else "idle", t * c.dur)
	_pose(t,.04*close,0,0,0,-4*close)


func _build_garage_here() -> void:
	_bind_attacker(true)
	var shadow := _attacker as OtherworldFigure
	if shadow==null:
		shadow = OtherworldFigure.garage_shadow()
		root.add_child(shadow)
		# Fixed lenses need a nearer initial mark. The stand-in never
		# changes its mark and an actual garage actor retains its own.
		shadow.position = Vector3(-.057,-1.631,lerpf(1.319,1.923,c.shk))
		p["shadow"] = shadow
	garage = CutGarage.new(shadow,c)
	focus = _anchor(Vector3(0,.05,1))


func _show_garage_here(t: float) -> void:
	# Never walk the camera through the coat or a nearby wall. The ray
	# bundle that placed the effect also bounds the three steps forward.
	var k := clearance/REACH if _attacker==null else 1.
	var offset := garage.actor.global_position-_eye.origin
	var along := -_eye.basis.z
	var space := maxf(0.,offset.dot(along))
	var stride := minf(minf(1.05*k,clearance*.48),maxf(0.,space-.843*k))
	garage.sample(t,maxf(0.,offset.slide(_eye.basis.y).length()-stride)/k)
	focus.global_position = garage.head
	var lift := minf(.026*k,_reach_y.y)*garage.step_height
	var at := _eye.origin+(along*stride*garage.weight+_eye.basis.y*lift)*c.shk
	var look := c.ss(t,.144,.559)*c.shk
	var aim := garage.head+_eye.basis.y*.024*k
	if (aim-at).slide(_eye.basis.y).length_squared()>.00001:
		var face := Transform3D(_eye.basis,at).looking_at(aim,_eye.basis.y)
		c.cam.global_basis = _eye.basis.slerp(face.basis,look)
	c.cam.global_position = at
	if c.distortion>=2: c.cam.fov = c._camera_fov-9.*look*garage.tilt


func _build_backseat_here() -> void:
	_build_backseat()


func _show_backseat_here(t: float) -> void:
	_show_backseat(t)


func _build_classroom_here() -> void:
	if c.fx == EntranceExam.CAUGHT_SOURCE:
		_build_exam_caught_here()
		return
	for child in c._world.get_children():
		if child is ClassmatesView:
			for entry: Dictionary in child.figures:
				_classmates.append(_remember(entry["node"]))
	# With nobody in the room, a few staged classmates stand in for them (behind the desks, backs to you).
	p["stand_ins"] = []
	var seen := false
	for state: Dictionary in _classmates:
		var node: Node3D = state["node"]
		if is_instance_valid(node) and node.is_visible_in_tree() and not c.cam.is_position_behind(node.global_position+Vector3.UP):
			seen = seen or (c.cam.unproject_position(node.global_position+Vector3.UP) as Vector2).distance_to(c.cam.get_viewport().get_visible_rect().get_center())<c.cam.get_viewport().get_visible_rect().size.x*.6
	if not seen and c.fx != "san":
		for spot: Vector2 in [Vector2(.75,1.7),Vector2(-.55,2.0),Vector2(.1,2.25)]:
			p["stand_ins"].append(_silhouette("person",spot.x,spot.y,true,{"skew":.25}))
	if c.fx=="chalk":
		# A chalk outline of a person, drawn on nothing, that will not rub out.
		p["outline"] = _anchor(Vector3(-.15,-.1,1.3))
		var pts := [Vector2(0,.62),Vector2(.09,.55),Vector2(.1,.42),Vector2(.06,.35),Vector2(.2,.28),Vector2(.24,0),Vector2(.2,-.32),
			Vector2(.12,-.1),Vector2(.1,-.65),Vector2(0,-.62),Vector2(-.1,-.65),Vector2(-.12,-.1),Vector2(-.2,-.32),Vector2(-.24,0),
			Vector2(-.2,.28),Vector2(-.06,.35),Vector2(-.1,.42),Vector2(-.09,.55),Vector2(0,.62)]
		p["strokes"] = []
		for i in pts.size()-1:
			var a: Vector2 = pts[i]
			var b: Vector2 = pts[i+1]
			var stroke := _rod(Vector3(a.x,a.y,0),Vector3(b.x,b.y,0),.0045,CHALK,p["outline"])
			RenderMaterials.set_override(stroke, _surface(Color("9d9b93"),.45))
			p["strokes"].append(stroke)
	p["writing"] = _ink("请回到座位",Vector3(0,-.02,1.15),.085,CHALK)
	focus = p["writing"]


func _show_classroom_here(t: float) -> void:
	if c.fx == EntranceExam.CAUGHT_SOURCE:
		_show_exam_caught_here(t)
		return
	var close := c.ss(t,.2,.78)
	var erase := c.fx in ["san","vignette","chalk"]
	for i in _classmates.size():
		var state: Dictionary = _classmates[i]
		var node: Variant = state["node"]
		if not is_instance_valid(node): continue
		if erase:
			node.visible = state["visible"] and t<.4+(i%5)*.075
		else:
			var target := atan2(node.global_position.x-_eye.origin.x,node.global_position.z-_eye.origin.z)
			node.global_rotation.y += wrapf(target-node.global_rotation.y,-PI,PI)*close
	for i in p["stand_ins"].size():
		var actor: Node3D = p["stand_ins"][i]
		if erase:
			actor.visible = t<.42+i*.1
		else:
			# One after another the heads come round, the bodies still facing the front.
			_turn_head(actor,c.ss(t,.22+i*.12,.42+i*.12),.15*sin(i*2.0)*close)
			if c.fx=="assimilation": actor.position.z = lerpf([1.7,2.0,2.25][i],[1.1,1.3,1.5][i],c.ss(t,.55,.85))
	if p.has("outline"):
		p["outline"].visible = t>.3
		for i in p["strokes"].size(): p["strokes"][i].visible = t>.3+i*.012
		p["outline"].position.z = lerpf(1.3,.8,c.ss(t,.5,.86))
	p["writing"].visible = t>.25
	p["writing"].text = "已归队" if c.fx=="assimilation" and t>.63 else ("你是谁" if erase else "请回到座位")
	p["writing"].modulate.a = close*.85
	_pose(t,0,0,0,.012*sin(t*9)*close,(-7 if c.fx=="assimilation" else 6)*close)


func _build_exam_caught_here() -> void:
	var examiner := _silhouette("person", -.48, 1.85, false, {"eyes": "hollow", "mouth": "closed"})
	examiner.position.y = -1.10
	p["examiner"] = examiner
	var paper := _anchor(Vector3(-.10, -.246, .73))
	p["exam_sheet"] = paper
	_box(Vector3(.23, .004, .29), Vector3.ZERO, PAGE, paper)
	_flat(_ink("综合测验", Vector3(0, .005, -.09), .026, INK_DARK, paper))
	for row in 4:
		_box(Vector3(.155, .001, .002), Vector3(0, .003, -.035 + row * .043), INK_DARK, paper)
	var phone := _anchor(Vector3(.16, -.30, .68))
	_box(Vector3(.084, .016, .14), Vector3.ZERO, Color("171b1c"), phone)
	var screen := _box(Vector3(.074, .001, .125), Vector3(0, .009, 0), Color("6b8880"), phone)
	RenderMaterials.set_override(screen, c._mat(Color("6b8880"), -1, false, false, true))
	p["exam_phone"] = phone
	p["exam_screen"] = screen
	var hand := HorrorKit.hand({"tone": "shadow", "long": 1.25, "thin": .4, "arm": .36})
	root.add_child(hand)
	p["exam_grip"] = hand
	focus = phone


func _show_exam_caught_here(t: float) -> void:
	var approach := c.ss(t, .19, .58)
	var reach := c.ss(t, .32, .61)
	var take := c.ss(t, .59, .76)
	var return_reach := c.ss(t, .77, .94)
	var examiner: Node3D = p["examiner"]
	examiner.position = Vector3(lerpf(-.48, -.18, approach), -1.10, lerpf(1.85, 1.06, approach))
	_turn_head(examiner, approach, -.24 * approach)
	var phone: Node3D = p["exam_phone"]
	phone.position = Vector3(.16, -.198, .68).lerp(Vector3(.45, -.05, 1.07), take)
	phone.rotation.x = lerpf(-.45,-.31,take)
	phone.visible = t < .84
	p["exam_screen"].visible = t < .62
	var hand: Node3D = p["exam_grip"]
	hand.position = Vector3(.51, .16, 1.24).lerp(Vector3(.17, -.162, .77), reach)
	hand.position = hand.position.lerp(Vector3(.46, .03, 1.17), take).lerp(Vector3(.02, -.01, .17), return_reach)
	hand.rotation = Vector3(.51 * reach, -.14, -.21)
	hand.visible = t > .29
	HorrorKit.pose_hand(hand, .15 + .64 * take - .53 * return_reach, .16)
	_pose(t, -.14 * (1.0 - approach) + .07 * approach, 0, 0, .035 * return_reach)


func _build_assembly_here() -> void:
	drill = CutDrill.new()
	drill.build(root,c)
	focus = drill.focus
	_bind_original("exercise")


func _show_assembly_here(t: float) -> void:
	drill.sample(t)
	_pose(t,drill.pitch(t),0,0,0,-3.4*c.ss(t,.45,.68))
	c.cam.global_position += drill.push


func _build_fence_here() -> void:
	_build_necker()


func _show_fence_here(t: float) -> void:
	_show_necker(t)


func _build_double_here() -> void:
	_bind_original("twin")
	twin = CutTwin.new()
	twin.build(root,c,_original)
	p["two"] = twin.cast
	focus = twin.focus


func _show_double_here(t: float) -> void:
	twin.sample(t,c)


func _build_door_here() -> void:
	_build_door()


func _show_door_here(t: float) -> void:
	_show_door(t)


func _build_face_here() -> void:
	if c.fx=="laugh":
		_build_laughter()
		return
	if c.fx=="trap_beg":
		stranger = CutStranger.new(root,c.low_detail)
		focus = stranger.head
		return
	if c.fx=="window_gaze":
		for child in c._world.get_children():
			if child is WindowGazeView and child.is_visible_in_tree(): _gaze = child
		_build_glass(true,_gaze)
		return
	match c.fx:
		"gaze":
			# Someone stands with their back to you, close; the head comes round before the body does.
			p["back"] = _silhouette("person",.12,1.35,true,{"skew":.3,"mouth":"wide"})
		"face":
			p["head"] = _face_at(0,1.8,{"mouth":"wide","skew":.2})
			# The extra smile: a second face looking over its shoulder.
			p["second"] = _face_at(-.3,2.0,{"mouth":"wide","skew":.5})
		_:
			p["head"] = _face_at(0,1.8)
	focus = _anchor(Vector3(0,0,1))


func _show_face_here(t: float) -> void:
	if laughter!=null:
		_show_laughter(t)
		return
	if stranger!=null:
		stranger.sample(t)
		return
	if c.fx=="window_gaze":
		_show_window_glass(t)
		return
	var close := c.ss(t,.2,.82)
	if p.has("head"):
		var head: Node3D = p["head"]
		head.position.z = lerpf(1.8,.4,close)
		head.rotation.z = .18*close
		var bust: Node3D = head.get_meta("bust")
		var skull: Node3D = bust.get_meta("horror_bust")["head"]
		HorrorKit.pose_head(skull,.3*c.ss(t,.8,.88))
	if p.has("second"):
		var second: Node3D = p["second"]
		second.visible = t>.45
		second.position = Vector3(lerpf(-.3,-.2,close),lerpf(-.1,.05,close),lerpf(2.0,.62,close))
		second.rotation.z = -.4
		second.scale = Vector3.ONE*.8
	if p.has("back"):
		var back: Node3D = p["back"]
		var turn := c.ss(t,.25,.55)
		_turn_head(back,turn,.25*turn)
		back.position = Vector3(.12-.1*close,-1.6,lerpf(1.35,.42,c.ss(t,.6,.84)))
		back.rotation.y = 0.0
	_pose(t,0,.015*sin(t*8)*close,0,0,-3*close)


func _build_mirror_here() -> void:
	_build_glass(false)


func _show_mirror_here(t: float) -> void:
	_show_mirror(t)


# ---- surroundings and things ----

func _build_crash_here() -> void:
	if c.fx!="shatter":
		windshield = CutImpact.new(root,c)
		focus = windshield.focus
		return
	p["cracks"] = _crack_net(Vector3(-.08,.06,.5),12,3,Color("8e9799"),.0012,.7)
	focus = _anchor(Vector3(0,0,.8))


func _show_crash_here(t: float) -> void:
	if windshield!=null:
		windshield.sample(t)
		return
	var hit := c.ss(t,.46,.63)
	_show_net(p["cracks"],t,.3)
	_pose(t,.035*hit,.025*hit,0,.05*sin(t*23)*hit,4*hit)


func _build_flood_here() -> void:
	flood = CutFlood.new(root,c)
	focus = flood.focus


func _show_flood_here(t: float) -> void:
	var pitch := .114*c.ss(t,.46,.81) + .014*sin(t*8.)*c.ss(t,.16,.51)
	flood.sample(t,pitch*c.shk)
	_pose(t,pitch,0,0,.012*sin(t*8.)*c.ss(t,.39,.83))


const _FROST := """
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
uniform float grow = 0.0;
varying vec2 uv;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
void vertex() { uv = UV; }
void fragment() {
	vec2 q = uv - .5;
	float edge = max(abs(q.x) * 1.15, abs(q.y)) * 2.0;
	float n = noise(uv * 14.0) * .45 + noise(uv * 37.0) * .35 + noise(uv * 90.0) * .2;
	// Feathery crystals: thin ridges of a stretched noise, growing in from the edges.
	// Fine grain and a few needles pointing inwards, no large shapes: a frosted pane, not a pattern.
	float grain = noise(uv * 180.0) * .6 + noise(uv * 420.0) * .4;
	float needle = smoothstep(.86, .97, noise(vec2(atan(q.y, q.x) * 60.0, length(q) * 6.0)));
	float reach = 1.0 - grow * .8;
	float cover = smoothstep(reach, reach + .35, edge + (n - .5) * .25);
	ALBEDO = vec3(.55, .62, .65) + vec3(.18) * (grain + needle * .3);
	ALPHA = cover * clamp(.24 + .3 * grain + .12 * needle, 0.0, .8);
}
"""

func _build_frost_here() -> void:
	# Keep the settled snow. Only one flurry may be in the air while
	# the scene clock controls the nearby flakes and the cuff.
	var yard := c._world as CampusWorld
	if c.fx in ["snow_weather","snowman","whiteout"] and yard!=null and is_instance_valid(yard._snow):
		_airborne = yard._snow.air
		if is_instance_valid(_airborne):
			_remember(_airborne)
			_airborne.hide()
	if c.fx=="frost_weather":
		_build_breath()
		return
	if c.fx == "snowman":
		_build_snowman()
		return
	if c.fx=="whiteout":
		_build_whiteout()
		return
	if c.fx=="snow_weather":
		_build_powder()
		return
	# Frost closes in from the edges of the view; in front, an empty school jacket hangs, turning slowly.
	var pane := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(1.6,1.0)
	pane.mesh = quad
	var shader := Shader.new()
	shader.code = _FROST
	var material := ShaderMaterial.new()
	material.shader = shader
	RenderMaterials.set_override(pane, material)
	c.put(pane,0,0,.42,root)
	p["frost"] = pane
	p["jacket"] = _anchor(Vector3(.1,.35,1.5))
	var body := _hanging_coat()
	if body != null:
		var shell := MeshInstance3D.new()
		shell.mesh = body
		for i in body.get_surface_count():
			var garment := (body as ArrayMesh).surface_get_name(i)
			shell.set_surface_override_material(i,_fig_cloth(Color("1d2433"),garment,.3))
		p["jacket"].add_child(shell)
		shell.position = Vector3(0,-1.6,0)
		shell.rotation.y = PI
	_rod(Vector3(0,.0,0),Vector3(0,.5,0),.006,STEEL,p["jacket"])
	focus = p["jacket"]


func _show_frost_here(t: float) -> void:
	if cold_air!=null:
		_show_breath(t)
		return
	if whiteout!=null:
		_show_whiteout(t)
		return
	if powder!=null:
		_show_powder(t)
		return
	if snowman!=null:
		_show_snowman(t)
		return
	(p["frost"].material_override as ShaderMaterial).set_shader_parameter("grow",c.ss(t,.12,.86))
	var jacket: Node3D = p["jacket"]
	jacket.visible = t>.15
	jacket.rotation = Vector3(0,.5*sin(t*2.5)+PI*c.ss(t,.55,.8),.03*sin(t*3.1))
	jacket.position.z = lerpf(1.5,1.0,c.ss(t,.4,.85))
	_pose(t,0,0,0,.006*sin(t*49)*c.ss(t,.4,.8),-4*c.ss(t,.3,.8))


func _build_broadcast_here() -> void:
	if c.fx=="voice":
		# The classroom speaker: a wooden box with a cloth grille, high in the corner, its red lamp on.
		var box := _anchor(Vector3(.5,.5,1.5))
		p["page"] = box
		_box(Vector3(.36,.26,.14),Vector3.ZERO,Color("4a3526"),box)
		p["grille"] = _box(Vector3(.3,.18,.01),Vector3(0,-.01,-.072),Color("26231f"),box)
		for i in 7: _box(Vector3(.3,.004,.004),Vector3(0,-.09+i*.027,-.078),Color("3b2c20"),box)
		p["lamp"] = _sphere(Vector3(.14,.105,-.07),.008,RUST,box)
		p["words"] = _ink("",Vector3.ZERO,.01,INK_DARK,box)
	else:
		# The notice: a sheet of typed lines; the last line is not the one that was there.
		var page := _anchor(Vector3(0,-.25,1.2))
		p["page"] = page
		_box(Vector3(.431,.57,.01),Vector3(0,-.003,.008),Color("503e32"),page)
		_box(Vector3(.42,.56,.004),Vector3.ZERO,PAGE,page)
		_box(Vector3(.094,.035,.012),Vector3(0,.274,-.006),STEEL,page)
		_box(Vector3(.058,.009,.014),Vector3(0,.28,-.015),INK_DARK,page)
		_ink("通 知",Vector3(0,.22,-.004),.035,INK_DARK,page)
		_box(Vector3(.352,.003,.002),Vector3(0,.177,-.004),Color("6e342b"),page)
		for row in 8:
			var width := .285+.045*sin(row*4.1)
			_box(Vector3(width,.004,.001),Vector3(.17-width*.5,.138-row*.033,-.004),Color("35373a"),page)
		_box(Vector3(.31,.001,.002),Vector3(.015,-.135,-.004),Color("63382a"),page)
		p["words"] = _ink("请停止阅读",Vector3(0,-.163,-.004),.03,INK_DARK,page)
		p["lamp"] = _box(Vector3(.06,.06,.002),Vector3(-.14,-.235,-.005),Color("7b2a1e"),page)
	focus = p["page"]


func _show_broadcast_here(t: float) -> void:
	var close := c.ss(t,.25,.8)
	var page: Node3D = p["page"]
	if c.fx=="voice":
		page.position = Vector3(lerpf(.5,.22,close),lerpf(.5,.25,close),lerpf(1.5,.6,close))
		page.rotation = Vector3(.25*close,-.35*(1-close),0)
		p["grille"].scale = Vector3.ONE*(1.0+.04*sin(t*90.0)*c.ss(t,.3,.5)*c.shk)
		p["lamp"].visible = c.reduced_flash or int(t*24)%3!=0
	else:
		page.position = Vector3(0,-.14+.19*close,lerpf(1.2,.57,close))
		page.rotation = Vector3(-.2*(1-close),0,.03*sin(t*4))
		p["words"].text = "读到这里的人留在原地" if t>.45 else "请按原稿宣读"
		p["words"].shaded = false
		p["lamp"].visible = t>.6
	_pose(t,.012*sin(t*27)*c.ss(t,.3,.8))


func _build_bell_here() -> void:
	# Sound and pressure cross the existing room: faint ripples in the air and dust shaken from above.
	for i in 5: pieces.append(_soft("ring",Vector2(1,1),Color(.8,.82,.8,.0),Vector3(0,.05,2)))
	p["dust"] = []
	for i in 40: p["dust"].append(_box(Vector3(.004,.004,.004),Vector3.ZERO,Color("8d8b84")))
	focus = _anchor(Vector3(0,0,1))


func _show_bell_here(t: float) -> void:
	for i in pieces.size():
		var progress := c.ss(t,.18+i*.085,.62+i*.07)
		var ring: MeshInstance3D = pieces[i]
		ring.visible = progress>0 and progress<1
		ring.position.z = lerpf(2,.4,progress)
		ring.scale = Vector3.ONE*(.4+progress*1.4)
		(ring.material_override as StandardMaterial3D).albedo_color.a = .16*sin(PI*progress)
	for i in p["dust"].size():
		var fall := fposmod(t*1.3+i*.137,1.0)
		var mote: Node3D = p["dust"][i]
		mote.position = Vector3(sin(i*5.3)*.9,.9-fall*1.8,.5+fmod(i*.37,1.5))
		mote.visible = t>.2
	_pose(t,.01*sin(t*38),0,0,.015*sin(t*38),3*c.ss(t,.45,.8))


func _build_banquet_here() -> void:
	# A canteen tray at table height: steel, compartments, rice and greens going grey. It keeps the same size
	# in the view while everything behind it stretches away (a dolly zoom): you never reach the table.
	var tray := _anchor(Vector3(0,-.36,.95))
	p["tray"] = tray
	p["meal"] = _meal(Vector3.ZERO,tray)
	focus = tray


func _show_banquet_here(t: float) -> void:
	var pull := c.ss(t,.2,.83)
	var tray: Node3D = p["tray"]
	# The tray comes closer while the lens widens, so it stays the same size and the room runs away.
	var z := lerpf(.95,.45,pull)
	tray.position = Vector3(0,lerpf(-.36,-.18,pull),z)
	tray.rotation.x = -.17-.45*pull
	var finish: StandardMaterial3D = p.meal.material_override
	finish.albedo_color = Color.WHITE.lerp(Color("777d82"),pull)
	var fov := rad_to_deg(2.0*atan(tan(deg_to_rad(c._camera_fov)*.5)*.95/z))
	_pose(t,0,0,0,0,minf(fov,140.0)-c._camera_fov)


func _build_cup_here() -> void:
	_build_falling_cup()


func _show_cup_here(t: float) -> void:
	_pose(t,.67*(c.ss(t,0,.13)-c.ss(t,.31,.59)))
	p.fall.sample(t,c.cam)


func _build_ritual_here() -> void:
	_bind_original("rite")
	ritual = CutRitual.new()
	ritual.build(root,c,_original)
	focus = ritual.focus


func _show_ritual_here(t: float) -> void:
	_pose(t,ritual.pitch(t),0,0,0,-4.3*c.ss(t,.35,.76))
	if not is_zero_approx(ritual.turn):
		c.cam.global_basis = Basis(Vector3.UP,ritual.turn)*c.cam.global_basis
	ritual.sample(t,c)
	c.cam.global_position += ritual.push


func _build_corridor_here() -> void:
	match c.fx:
		"fog_weather": _build_mist()
		"trap_wall":
			_build_climb()
		"trap_out":
			_build_exit_gate()
		"lamps":
			# A row of ceiling tubes ahead going out one by one, from the far end towards you.
			p["tubes"] = []
			for i in 4:
				var tube := _anchor(Vector3(0,.72,.9+i*.45))
				_box(Vector3(.6,.03,.1),Vector3(0,.02,0),Color("8a8c86"),tube)
				_box(Vector3(.56,.012,.05),Vector3.ZERO,LIGHT,tube)
				_soft("disc",Vector2(.9,.35),Color(.9,.95,.9,.35),Vector3(0,-.01,0),tube).rotation.x = PI*.5
				p["tubes"].append(tube)
			focus = _anchor(Vector3(0,0,1))
		"squeeze":
			# Plaster walls with the green dado sliding in from both sides; for "wall" a door in front fades.
			p["walls"] = []
			for side in [-1,1]:
				var wall := _anchor(Vector3(side*1.1,0,.75))
				_box(Vector3(.9,2.4,.04),Vector3(0,.0,0),Color("4d4c46"),wall)
				for k in 3: _soft("disc",Vector2(.35,.6),Color(.05,.05,.04,.35),Vector3(sin(k*2.1)*.25,.2-k*.3,-.025),wall)
				_box(Vector3(.9,1.0,.045),Vector3(0,-1.1,-.002),Color("3f5b4d"),wall)
				_box(Vector3(.9,.03,.05),Vector3(0,-.6,-.004),Color("2e4438"),wall)
				p["walls"].append(wall)
			focus = _anchor(Vector3(0,0,1))
		"wall":
			# The door in front of you is plastered over while you look at it.
			p["door"] = _anchor(Vector3(0,-.55,1.6))
			_box(Vector3(.9,2.1,.03),Vector3.ZERO,Color("4a3a2e"),p["door"])
			_box(Vector3(.98,.05,.05),Vector3(0,1.07,-.01),Color("2f2620"),p["door"])
			for side in [-1,1]: _box(Vector3(.05,2.15,.05),Vector3(side*.47,.02,-.01),Color("2f2620"),p["door"])
			_box(Vector3(.04,.04,.06),Vector3(-.35,0,-.04),STEEL,p["door"])
			_box(Vector3(.3,.2,.004),Vector3(0,.55,-.02),Color("2c2f30"),p["door"])
			p["plaster"] = _box(Vector3(1.1,2.25,.03),Vector3(0,-.55,1.585),Color("55544e"),null,0.0)
			focus = p["door"]
		_:
			# The green exit sign: lit, and every time you look it is a little further, or there are more.
			p["signs"] = []
			var sign := _anchor(Vector3(0,.5,1.4))
			RenderMaterials.set_override(_box(Vector3(.34,.13,.04),Vector3.ZERO,Color("1f6b45"),sign), c._mat(Color("2f8f5c")))
			_ink("安全出口",Vector3(.03,0,-.022),.045,Color("e6f2ea"),sign).shaded = false
			RenderMaterials.set_override(_box(Vector3(.05,.06,.002),Vector3(.12,0,-.022),Color("e6f2ea"),sign), c._mat(Color("e6f2ea")))
			_soft("disc",Vector2(.7,.35),Color(.3,.9,.55,.25),Vector3(0,0,-.03),sign)
			p["signs"].append(sign)
			focus = p["signs"][0]


func _show_corridor_here(t: float) -> void:
	if mist!=null:
		_show_mist(t)
		return
	if climb!=null:
		_show_climb(t)
		return
	if school_exit!=null:
		_show_exit_gate(t)
		return
	var close := c.ss(t,.15,.84)
	var narrow := c.fx in ["wall","squeeze"]
	if p.has("tubes"):
		for i in p["tubes"].size():
			p["tubes"][i].visible = t<.75-i*.13
	if p.has("walls"):
		for i in 2:
			var breathe := .03*sin(t*9.0)*c.shk if c.fx=="squeeze" else 0.0
			# They stop a hand's width apart: the room is still there through the slit.
			p["walls"][i].position.x = (-1 if i==0 else 1)*(1.1-close*.6+breathe)
	if p.has("door"):
		(p["plaster"].material_override as StandardMaterial3D).albedo_color.a = c.ss(t,.35,.72)
		p["door"].visible = t<.74
		p["door"].position.z = lerpf(1.6,1.05,close)
		p["plaster"].position.z = p["door"].position.z-.015
	if p.has("signs"):
		for i in p["signs"].size():
			var sign: Node3D = p["signs"][i]
			sign.position.z = 1.4+i*.55+(1.2 if c.fx=="loop" else .4)*close
	_pose(t,0,0,0,.012*sin(t*9)*close,(-4 if narrow else 7)*close)


func _build_paper_here() -> void:
	if c.fx=="slit":
		# A sheet right in front of you tears along a line; through the gap, an eye.
		for side in [-1,1]:
			var half := _anchor(Vector3(0,0,.55))
			_box(Vector3(.5,.7,.003),Vector3(side*.25,0,0),PAGE,half)
			pieces.append(half)
		p["eye"] = _anchor(Vector3(0,0,.62))
		var white := _sphere(Vector3.ZERO,.03,Color("8e8b80"),p["eye"])
		white.scale = Vector3(1.4,.8,.6)
		_sphere(Vector3(0,0,-.012),.012,Color("1b1612"),p["eye"])
		_box(Vector3(.12,.08,.01),Vector3(0,0,.025),Color("050506"),p["eye"])
		focus = p["eye"]
	else:
		var wing := _surface(PAGE,-1,true)
		wing.vertex_color_use_as_albedo = true
		wing.emission_energy_multiplier = .225
		for i in 7:
			var dart := _anchor(Vector3.ZERO)
			c.mesh(_b_plane_mesh(),wing,0,0,0,dart).scale = Vector3.ONE*.42
			pieces.append(dart)
		var letter := _anchor(Vector3(0,.038,.6))
		p["letter"] = letter
		p["flaps"] = []
		_box(Vector3(.164,.432,.002),Vector3.ZERO,PAGE,letter)
		for side in [-1,1]:
			var flap := Node3D.new()
			c.put(flap,side*.082,0,0,letter)
			p.flaps.append(flap)
			_box(Vector3(.091,.432,.002),Vector3(side*.0455,0,0),PAGE,flap)
			_box(Vector3(.0016,.425,.001),Vector3(0,0,-.0013),Color("957e63"),flap)
			for i in 6:
				var length := .037+.022*cos(i*2.+side)
				_box(Vector3(length,.002,.0008),Vector3(side*length*.5,.043-i*.026,-.0017),Color("535452"),flap)
		for i in 6:
			_box(Vector3(.163,.002,.0008),Vector3(0,.043-i*.026,-.0017),Color("535452"),letter)
		_box(Vector3(.136,.002,.001),Vector3(0,.083,-.0018),Color("6c3026"),letter)
		var words := _ink("你回来了",Vector3(0,.117,-.0023),.033,INK_DARK,letter)
		words.shaded = false
		_box(Vector3(.043,.041,.001),Vector3(-.048,-.159,-.002),Color("6e3027"),letter).rotation.z = .12
		focus = letter


func _show_paper_here(t: float) -> void:
	if c.fx=="slit":
		var tear := c.ss(t,.35,.75)
		for i in pieces.size():
			var half: Node3D = pieces[i]
			half.position = Vector3((-1 if i==0 else 1)*.05*tear,0,lerpf(.8,.55,c.ss(t,.1,.35)))
			half.rotation.y = (-1 if i==0 else 1)*.4*tear
		p["eye"].visible = t>.45
		p["eye"].position.z = lerpf(.7,.6,c.ss(t,.6,.86))
		return
	for i in pieces.size():
		var dart: Node3D = pieces[i]
		var last := i == pieces.size()-1
		var side := 1 if i%2==0 else -1
		var flight := c.ss(t,.112+i*.052,.387+i*.042)
		var a := Vector3(.08*side,0,2.18)
		var b := Vector3(side*(.62+.18*sin(i)),.63*cos(i*2.3),1.69)
		var mid := Vector3(-side*.48,.25*sin(i*3.9),.93)
		var end := Vector3(0,.038,.63) if last else Vector3(-side*1.17,.24*cos(i*4.),.39)
		dart.position = _b_bez(a,b,mid,end,flight)
		var tangent := _b_bez(a,b,mid,end,flight+.003)-_b_bez(a,b,mid,end,flight-.003)
		dart.basis = Basis.looking_at(tangent.normalized())*Basis(Vector3.BACK,.48*sin(i+flight*4))
		dart.visible = flight > 0 and flight < 1
	var open := c.ss(t,.639,.727)
	p.letter.visible = t>=.639
	p.letter.scale = Vector3.ONE*lerpf(.42,1.,open)
	p.letter.position.z = lerpf(.63,.52,c.ss(t,.64,.83))
	p.letter.rotation = Vector3(.48*(1.-open),-.12*(1.-open),.045*sin(t*9.))
	for i in 2:
		p.flaps[i].rotation.y = (2*i-1)*2.77*(1.-open)


func _build_fall_here() -> void:
	_build_falling_facade()


func _show_fall_here(t: float) -> void:
	_show_fall(t)


func _build_trash_here() -> void:
	_build_trash()


func _show_trash_here(t: float) -> void:
	c.cam.global_transform = _eye
	_show_trash(t)


func _build_swarm_here() -> void:
	_build_flock(24 if c.low_detail else 64,Color("e4d6bc"))
	focus = _anchor(Vector3(0,0,.8))


func _show_swarm_here(t: float) -> void:
	for i in int(p.count):
		var close := c.ss(t,.19+.025*(i%5),.79+.014*(i%6))
		var angle := i*2.399+t*(3+i%3)
		var radius := lerpf(.5+(i%7)*.055,.046+(i%7)*.048,close)
		var depth := lerpf(1.8,.24+.041*(i%8),close)
		var at := Vector3(cos(angle)*radius,sin(angle*1.3)*radius*.65,depth)
		var flap := sin(t*c.dur*(17+i%9)+i)*.85
		CutMoth.pose_flock(p.bodies.multimesh,p.wings.multimesh,i,at,angle,flap,.78+.075*(i%6))


func _measure_vertical_clearance() -> void:
	var space := c._player.get_world_3d().direct_space_state
	for i in 2:
		var direction := Vector3.DOWN if i==0 else Vector3.UP
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(_eye.origin,_eye.origin+direction,1,[c._player.get_rid()]))
		_reach_y[i] = .85 if hit.is_empty() else clampf(_eye.origin.distance_to(hit.position)-.14,0,.85)

func _build_details() -> void:
	_measure_vertical_clearance()
	var space := c._player.get_world_3d().direct_space_state
	match c.fx:
		"garage","shadow":
			CutGarage.ceiling(root)
			p["exit_lamp"] = _text("←  出口",Vector3(-.625,.328,1.846),.061,Color("b5e2c8"))
			_soft("disc",Vector2(1.22,.49),Color(.82,.76,.56,.19),Vector3(-.025,.54,1.85))
		"paper_sender":
			p["sender"] = _silhouette("person",.64,1.94,true,{"mouth":"none"})
		"swarm":
			var moth := _anchor(Vector3(0,0,.55))
			p["last_moth"] = moth
			p["moth_night"] = _box(Vector3(5,4,.018),Vector3(0,0,1.05),Color("030405"))
			var mat := CutMoth.material(Color.WHITE)
			var wing_mesh := CutMoth.wing(true)
			p["last_wings"] = []
			for side in [-1,1]:
				var wing := c.mesh(wing_mesh,mat,0,0,0,moth)
				p.last_wings.append(wing)
			c.mesh(CutMoth.body(),mat,0,0,0,moth)
		"patrol":
			p["cover"] = Node3D.new()
			c.put(p.cover,-.23,.022,0,p.book)
			_box(Vector3(.46,.014,.32),Vector3(.23,0,0),Color("483330"),p.cover)
			_box(Vector3(.14,.001,.07),Vector3(.23,.008,.042),PAGE,p.cover)
			_flat(_ink("点 名 册",Vector3(.23,.01,.042),.025,INK_DARK,p.cover))
		"misread":
			var mic := _anchor(Vector3(.32,-.08,.91))
			_rod(Vector3.ZERO,Vector3(0,-.36,0),.016,STEEL,mic)
			_sphere(Vector3.ZERO,.062,INK,mic).scale = Vector3(.81,1.4,.81)
			p["on_air"] = _ink("播音中",Vector3(.06,.17,1.02),.045,RUST)
			p["stamp"] = _ink("留校",Vector3(-.14,-.235,-.008),.036,RUST,p.page)
			p["speaker"] = _anchor(Vector3(-.37,.14,1.54))
			_box(Vector3(.42,.30,.16),Vector3.ZERO,Color("4d3d2d"),p.speaker)
			for i in 8: _box(Vector3(.34,.014,.015),Vector3(0,-.10+.028*i,-.09),INK,p.speaker)
		"assimilation":
			p["own_desk"] = _desk(Vector3(0,0,1.9))
			p["seated_double"] = _player_double(Vector3(0,-1.6,1.15))
		"san":
			for old: Node3D in p.stand_ins: old.hide()
			p.stand_ins.clear()
			p["circle_mates"] = []
			for i in 6:
				var az := lerpf(-1.12,1.12,float(i)/5)
				var end := _eye.origin+root.global_basis*Vector3(sin(az)*2.15,-.23,cos(az)*2.15)
				if not space.intersect_ray(PhysicsRayQueryParameters3D.create(_eye.origin,end,1,[c._player.get_rid()])).is_empty(): continue
				var figure := _silhouette("person",0,0,false,{"mouth":"none","eyes":"none","skew":.12})
				p.circle_mates.append([figure,az,i])


func _show_details(t: float) -> void:
	match c.fx:
		"misread":
			p.on_air.visible = t<.55
			p.stamp.visible = t>=.45 and t<.74
			p.words.modulate = INK_DARK.lerp(Color("77291f"),c.ss(t,.18,.48))
			p.page.visible = t<.75
			p.stamp.shaded = false
			p.speaker.visible = t>.31
			p.speaker.scale = Vector3.ONE*(1+.008*sin(t*130)*c.ss(t,.52,.78))
		"paper_sender":
			p.sender.visible = t>.60
			p.sender.position.y = -1.80
		"swarm":
			var last: Node3D = p.last_moth
			p.moth_night.visible = t>.85
			last.visible = t>.85 and t<.98
			var away := c.ss(t,.92,.98)
			last.position = Vector3(-.024+.54*away,.012+.24*away,.26+.32*away)
			last.rotation = Vector3(1.35-.7*away,0,-.21+.84*away)
			var flap := .24+sin(t*103)*(.28+.43*away)
			for i in 2:
				p.last_wings[i].basis = Basis(Vector3.BACK,flap if i == 0 else PI-flap)
			p.bodies.visible = t<.84
			p.wings.visible = t<.84
		"patrol":
			var page := c.ss(t,.72,.86)
			p.cover.visible = page > .001
			p.cover.rotation.z = (1.-page)*1.52
			if t > .39:
				c.cam.rotate_object_local(Vector3.RIGHT,-.39*c.ss(t,.39,.60)*c.shk)
		"san":
			for row: Array in p.circle_mates:
				var node: Node3D = row[0]
				var az := float(row[1])
				var radius := lerpf(2.15,1.43,c.ss(t,.42,.70))
				node.position = Vector3(sin(az)*radius,-1.55,cos(az)*radius)
				node.visible = t>.19+int(row[2])*.047
				node.rotation.x = .30*c.ss(t,.43,.62)
			_pose(t,-.08*c.ss(t,.36,.72),0,0,0,-9*c.ss(t,.25,.78))
		"assimilation":
			p.seated_double.visible = t > .18
			var turn := c.ss(t,.37,.53)-c.ss(t,.67,.80)
			p.seated_double.rotation.y = PI*(1-.84*turn)
			p.seated_double.sample("sit",t*6.4,-.46*turn)
			_pose(t,-.06*c.ss(t,.35,.65),0,-.58*c.ss(t,.30,.70))


func _build_aftermath() -> void:
	_subject = String(DeathSceneCatalog.BEATS[c.fx].aftermath)
	if _subject == "": return
	var exclude: Array[RID] = [c._player.get_rid()]
	var space := c._player.get_world_3d().direct_space_state
	var ground := _eye.origin - _eye.basis.z.slide(Vector3.UP).normalized() * minf(.84,clearance*.4)
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(ground,ground+Vector3.DOWN*3.5,1,exclude))
	ground.y = c._player.global_position.y if hit.is_empty() else float(hit.position.y)
	if c._world is CarChaseView: ground.y = _eye.origin.y-CarChaseView.EYE
	var height: float = {"speaker":1.0,"bin":.52,"lift":1.157,"rail":1.36,"window":1.42,"prints":1.39,"stairs":1.0,"roof":1.0,"vehicle":.65,"seat":.76,"line":.9,"circle":.4}.get(_subject,.14)
	var aim := ground + Vector3.UP*height
	var reverse := _subject in ["window","lift"] or (_subject=="prints" and c.distortion<2)
	var bay := CutSedan.nearby(c._world,_eye) if c.fx=="car_entry" else {}
	var station := CutBin.station(c._world) if waste!=null else Transform3D.IDENTITY
	var service := station!=Transform3D.IDENTITY
	if drill!=null and not drill._world_floor and c._world is CampusWorld:
		_placement = {}
		if is_instance_valid(_coda): _coda.hide()
		return
	if twin!=null:
		_placement = twin.placement
		ground = twin.door.sill.global_position
	elif ritual!=null:
		_placement = ritual.placement
		ground = ritual.pin.global_position
	elif drill!=null and drill._world_floor:
		ground = drill.start.global_position
		aim = ground+Vector3.UP*.871
		var angles: Array[Vector3] = []
		for y: float in [1.15,1.873]:
			for side: float in [-1.,1.]:
				angles.append(drill.start.global_basis*Vector3(side*.85,y,-4.17))
		_placement = Aftermath.choose(_eye.origin,aim,angles,space,exclude)
	elif service:
		var angles: Array[Vector3] = []
		for back: float in [2.46,2.97,1.83]:
			for side: float in [-1.,1.]:
				angles.append(station.basis*Vector3(1.374*side,.53,back))
		aim = station*Vector3(0,.738,.467)
		_placement = Aftermath.choose(_eye.origin,aim,angles,space,exclude)
	elif flood!=null:
		# A grazing angle lets the last wave cross the reflection of the
		# original skyline. Tight spaces retain the tested overhead angles.
		var away := _eye.basis.z.slide(Vector3.UP).normalized()
		var side := Vector3.UP.cross(away)
		var angles: Array[Vector3] = []
		for lift: float in [.674,1.071]:
			for sign_x: float in [1.,-1.]:
				angles.append(away*1.61+side*(1.329*sign_x)+Vector3.UP*lift)
		aim = ground+Vector3.UP*.062
		_placement = Aftermath.choose(_eye.origin,aim,angles,space,exclude)
		if _placement.is_empty(): _placement = Aftermath.place(_eye,aim,space,exclude,true)
	elif not bay.is_empty():
		_placement = Aftermath.place(bay.site,bay.focus,space,exclude,false,true,2.27)
	else:
		_placement = Aftermath.place(_eye,aim,space,exclude,_subject in ["paper","cup","circle"],
			reverse,2.084 if _subject=="lift" else 1.62)
	if _placement.is_empty():
		if is_instance_valid(_coda): _coda.hide()
		return
	var heading := _eye.basis.get_euler().y if c._world is CarChaseView else c._player.global_rotation.y
	var subject_pose := station if service else Transform3D(Basis(Vector3.UP,heading),ground)
	if drill!=null:
		if drill._world_floor: subject_pose = drill.start.global_transform
		else: subject_pose.basis = Basis(Vector3.UP,heading+PI)
	if _subject in ["window","prints","lift"]:
		var toward := (Vector3(_placement.camera.origin)-ground).slide(Vector3.UP)
		if _subject=="lift":
			var front := -_eye.basis.z.slide(Vector3.UP).normalized()
			if front.dot(toward.normalized())>.92: toward = front
		subject_pose.basis = Basis.looking_at(toward,Vector3.UP,true)
	if is_instance_valid(_coda):
		_coda.global_transform = subject_pose
		if _sedan!=null: _sedan.park(_placement.camera.origin,bay)
		return
	_coda = Node3D.new()
	_coda.name = "Aftermath"
	c.F.add_child(_coda)
	_coda.global_transform = subject_pose
	_coda.hide()
	match _subject:
		"speaker":
			_box(Vector3(.43,.30,.17),Vector3(0,1,0),Color("483e32"),_coda)
			for i in 10: _box(Vector3(.37,.012,.02),Vector3(0,.89+i*.024,.095),INK,_coda)
		"bin":
			waste.outside(_coda,service)
		"lift":
			lift_car.outside(_coda)
		"puddle":
			flood.outside(_coda,c)
		"seat":
			var desk := _desk(Vector3.ZERO)
			desk.reparent(_coda,false)
			desk.position.y = 1.60
			var student := _player_double(Vector3(0,0,-.75),_coda) as Double
			student.rotation.y = PI
			student.sample("sit",1.4)
		"rail":
			var railing := _make_rail(Vector3(0,1.36,0),_coda)
			railing.set_blend_shape_value(0,.76)
			p["bent"] = railing
		"roof":
			for i in 7:
				_rod(Vector3((i-3)*.24,0,0),Vector3((i-3)*.24+(.065 if i==4 else 0),1,0),.018,STEEL,_coda)
			_rod(Vector3(-.8,1,0),Vector3(.8,1,0),.03,STEEL,_coda)
		"cup":
			var cup := FallingProps.model("cup",CampusData.tier)
			_coda.add_child(cup)
			p["landed"] = cup
			var water := _ring(Vector3(0,.015,0),.23,.015,Color("626d66"),_coda)
			water.rotation.x = PI/2
		"paper":
			# The outline remains after the visitor has gone.
			var outline := [Vector2(0,-.93),Vector2(.18,-.81),Vector2(.16,-.62),
				Vector2(.36,-.50),Vector2(.48,-.23),Vector2(.53,.03),
				Vector2(.31,.04),Vector2(.27,.28),Vector2(.23,.55),
				Vector2(.19,.84),Vector2(0,.66),Vector2(-.19,.84),
				Vector2(-.23,.55),Vector2(-.27,.28),Vector2(-.31,.04),
				Vector2(-.53,.03),Vector2(-.48,-.23),Vector2(-.36,-.50),
				Vector2(-.16,-.62),Vector2(-.18,-.81)]
			for i in outline.size():
				var plane: Node3D = pieces[0].duplicate()
				_coda.add_child(plane)
				var point: Vector2 = outline[i]
				var along: Vector2 = outline[(i+1)%outline.size()]-point
				plane.position = Vector3(point.x,.026,point.y)
				plane.rotation = Vector3(.074,atan2(-along.x,-along.y),.06*sin(i*2.1))
				plane.scale = Vector3.ONE*.72
				plane.visible = true
		"window":
			var casing := c.mesh(CutGlass.frame_mesh(true),Furniture.material(),0,1.42,0,_coda)
			casing.scale = Vector3.ONE*1.32
			for side in [-1.,1.]:
				_box(Vector3(1.73,2.89,.136),Vector3(side*1.578,1.42,-.122),Color("646d67"),_coda)
				_box(Vector3(1.45,1.02,.136),Vector3(0,1.42+side*1.21,-.122),Color("646d67"),_coda)
			_box(Vector3(1.68,.045,.23),Vector3(0,.707,.016),Color("818988"),_coda)
			p["trace"] = CutGlass.trace(Vector2(1.31,1.31),Vector3(0,1.42,.003),_coda,1.)
		"prints":
			CutClimb.aftermath(_coda,_masonry("A01",.826),_masonry("A08",.168))
		"lane","vehicle":
			_sedan = CutSedan.new(_coda,c,_subject=="lane",bay)
			_sedan.park(_placement.camera.origin,bay)
	for mesh: GeometryInstance3D in _coda.find_children("*","GeometryInstance3D",true,false):
		mesh.layers |= PROP_LAYER


func present_aftermath(t: float, full: bool) -> bool:
	if _subject == "": return false
	var start: float = minf(DeathSceneCatalog.BEATS[c.fx].coda[0],1.0-.8/float(DeathSceneCatalog.SCENES[c.fx][2]))
	# See the final drop fall for a few frames before its immediate
	# recorded attack. The sound, impact and crown all share one cue.
	if flood!=null: start = flood.coda-.134/flood.duration
	var active := full and t >= start and _archive_physics_frame<0 and not _placement.is_empty()
	root.visible = not active
	if is_instance_valid(_coda): _coda.visible = active
	if _sedan!=null: _sedan.occupy(active)
	if drill!=null: drill.lineup(active,_coda)
	if twin!=null: twin.outside(active)
	if active:
		_stage_people()
		if is_instance_valid(_attacker): _attacker.hide()
		c.cam.global_transform = _placement.camera
		_light_aftermath()
		c.cam.fov = c._camera_fov
		if _sedan!=null:
			_sedan.sample(inverse_lerp(start,1.,t))
			if c.distortion>=2: c.cam.fov = minf(c._camera_fov,76.)
		if drill!=null and c.distortion>=2: c.cam.fov = minf(c._camera_fov,41.)
		if twin!=null: c.cam.fov = twin.landing_fov(c)
		if ritual!=null and c.distortion>=2: c.cam.fov = maxf(c._camera_fov,88.)
		if flood!=null:
			if c._world is CampusWorld: flood.reflect_site(c.cam)
			flood.drip((t-flood.coda)*flood.duration)
			if c.distortion>=2: c.cam.fov = minf(c._camera_fov,29.)
		if _subject=="bin" and c.distortion>=2: c.cam.fov = minf(c._camera_fov,34.)
		if _subject=="lift":
			lift_car.landing.empty_at(inverse_lerp(start,1.,t))
			if c.distortion>=2:
				var distance := c.cam.global_position.distance_to(_placement.focus)
				c.cam.fov = minf(c._camera_fov,rad_to_deg(2.*atan2(1.431,distance)))
		if _subject=="window" and p.has("trace"):
			var wet := p.trace.material_override as ShaderMaterial
			wet.set_shader_parameter("print_amount",1.-.91*c.ss(t,start,1.))
			wet.set_shader_parameter("breath",1.-.77*c.ss(t,start,1.))
			if c.distortion>=2: c.cam.fov = minf(c._camera_fov,37.)
		if _subject=="prints" and c.distortion>=2:
			c.cam.fov = minf(c._camera_fov,37.)
		if _subject=="rail" and p.has("bent"):
			var seconds := (t-start)*c.dur
			var wobble := .086*sin(22.*seconds)*exp(-5.*seconds) if c.shk>0 and not c.reduced_flash else 0.
			p.bent.set_blend_shape_value(0,.76+wobble)
			if c.distortion>=2: c.cam.fov = minf(c._camera_fov,30.)
		if _subject=="cup" and p.has("landed"):
			p.landed.rotation.y = PI*(1.-pow(1.-c.ss(t,start,1.),2))
			if c.distortion >= 2: c.cam.fov = minf(c._camera_fov,31.)
		c.shade(0)
	if ritual!=null: ritual.outside(active,c.cam)
	return active

## Subjective occlusion before cutting to the physical still. Expressed purely
## as scene progress so the last blink survives pausing and backwards seeking.
func subjective_mask(t: float) -> Vector2:
	match c.fx:
		"twin": return Vector2(5,twin.blink())
		"san","assimilation": return Vector2(6,.77*c.ss(t,.62,.87))
		"trash": return Vector2(0,.83*c.ss(t,.737,.858))
		"drown": return Vector2(0,.174*c.ss(t,.61,.84))
		"floor": return Vector2(7,.42*(c.ss(t,.45,.563)-c.ss(t,.58,.7)))
		"campus_fall": return Vector2(3,c.ss(t,.72,.82))
		"window_gaze": return Vector2(5,.74*c.ss(t,.70,.86))
		"laugh": return Vector2(5,c.ss(t,.787,.864))
		"swarm":
			if t<.64: return Vector2(2,.38*c.ss(t,.33,.63))
			if t<.85:
				var blink := .5-.5*cos(TAU*(t-.64)/.07)
				return Vector2(5,(.22 if c.reduced_flash else .6)*blink)
			return Vector2(5,.84*(1-c.ss(t,.86,.90))+.3)
		"liftdoor","rules_knock": return Vector2(8,.78*c.ss(t,.70,.90))
		"trap_wall": return Vector2(4,.50*c.ss(t,.704,.86))
	return Vector2.ZERO
