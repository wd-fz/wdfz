extends SceneTree
## Run in Godot 4.7.2 with --script studio.gd -- /absolute/output [sheet[,sheet…]].
## All hand, object and wheel transforms come from the production gesture paths.
var hands := HandsView.new()
var stage := Node3D.new()
var camera := Camera3D.new()
var out := ""
var sheet := ""


func _initialize() -> void:
	call_deferred("run")


func desk_at(top: Vector3) -> void:
	var source := preload("res://assets/campus/architecture/furnishings.glb").instantiate()
	var desk := MeshInstance3D.new()
	desk.mesh = source.find_child("Desk",true,false).mesh
	source.free()
	for i in desk.mesh.get_surface_count():
		var finish := desk.mesh.surface_get_material(i).resource_name.trim_prefix("WDFZ_SLOT_")
		var mat := ReferenceFinishes.material(finish,CampusData.tier)
		if mat: desk.set_surface_override_material(i,mat)
	stage.add_child(desk)
	desk.position = top - Vector3.UP * desk.get_aabb().end.y


func table_action(action: String, item: String, t: float) -> void:
	var origin := Vector3(.006,-.123,-.413)
	var released := Transform3D.IDENTITY
	var picking := action == "pickup"
	var floor_tile := MeshInstance3D.new()
	floor_tile.mesh = PlaneMesh.new()
	floor_tile.material_override = ReferenceFinishes.material("B02",CampusData.tier)
	floor_tile.position = origin + Vector3.DOWN*.39
	stage.add_child(floor_tile)
	desk_at(origin + Vector3(-.30 if picking else -.52,0,-.070))
	if not picking:
		# Use the same release transform and quadratic 0.2 s fall as GroundItems.
		hands.pose_at(action,.559,item,origin+hands.Rig.pickup_point(item)+Vector3.UP*.040)
		released = hands.release_pose()

	if picking:
		hands.play_action(action,item)
		hands.set_pickup_origin(Transform3D(Basis.IDENTITY,origin))
		hands.update(t*float(hands.Gestures.LENGTH[action]),false,false,false,true,false,false)
	else:
		hands.pose_at(action,t,item,origin + hands.Rig.pickup_point(item) + Vector3.UP*.040)
	if picking == (t < float(hands.Gestures.GRIP_PHASE[action])):
		var box := hands.Rig.SHARED.make(item,hands.Rig.GESTURE_OBJECTS)
		stage.add_child(box)
		box.position = origin
		if not picking:
			var elapsed := (t-float(hands.Gestures.GRIP_PHASE.drop))*float(hands.Gestures.LENGTH.drop)
			var landed := Transform3D(Basis(Vector3.UP,.20),origin+Vector3(-.025,-.39,-.013))
			box.transform = released.interpolate_with(landed,pow(clampf(elapsed/.20,0.,1.),2.))


func workstation() -> void:
	var hand := hands.hand_node("R")
	var tip: Vector3 = hand._prop.global_transform * Vector3(.0245,.006,0)
	# The lab terminal carries the detailed connector. Seat that connector
	# on the student tower at its own USB target from computer_contact().
	var tower := preload("res://assets/campus/props/desk_computer.glb").instantiate() as Node3D
	stage.add_child(tower)
	tower.position = tip - Vector3(.246,.361,.167)
	var panel := preload("res://assets/campus/props/terminal_controls.glb").instantiate() as Node3D
	stage.add_child(panel)
	panel.position = tip - Vector3(.27,.80,.311)
	# The GLB stores the paint in COLOR_0. Leave its shared resources untouched.
	for node: Node3D in [tower, panel]:
		for part: MeshInstance3D in node.find_children("*","MeshInstance3D",true,false):
			for i in part.mesh.get_surface_count():
				if part.mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR:
					var finish := part.mesh.surface_get_material(i).duplicate() as BaseMaterial3D
					finish.vertex_color_use_as_albedo = true
					part.set_surface_override_material(i,finish)


func reader_at_card() -> void:
	var reader := preload("res://game/presentation/cinematics/west_reader.gd").new("林澈",true)
	stage.add_child(reader)
	reader.sample(1.65,Color("#65f2bb"))
	for part: GeometryInstance3D in reader.find_children("*","GeometryInstance3D",true,false):
		part.layers = 1
	var hand := hands.hand_node("L")
	var tip: Vector3 = hand._prop.global_transform * Vector3(0,.002,-.032)
	reader.rotation.y = -PI/2.
	reader.position = tip - reader.basis * Vector3(.144,.775,-1.14)


func shot(id: String, role: String, action: String, t: float, item := "", yaw := 0., pitch := 0., fov := 50.) -> void:
	if sheet != "":
		var match_id := false
		for prefix in sheet.split(",",false):
			if id.begins_with(prefix):
				match_id = true
				break
		if not match_id: return
	if OS.get_environment("WDFZ_NATIVE_CELLS") == "1":
		root.content_scale_size = Vector2i.ZERO
		root.size = Vector2i(768, 512)
		if id.begins_with("V02"):
			root.size = Vector2i(512, 1024)
			fov = {"V02a": 78., "V02b": 91., "V02c": 111.}[id]
		elif id.left(3) in ["V04", "V05", "V06"]:
			root.size = Vector2i(512, 512)
	hands.set_character(role)
	hands.cancel_action()
	hands.set_driving(false)
	hands.set_crouched(false)
	hands.update(0.,false,false,false,true,false,false)
	for child in stage.get_children(): child.free()
	match action:
		"torch", "brolly", "both", "phone_left", "phone_right", "walk", "run", "crouch":
			if action=="crouch": hands.set_crouched(true,Vector3(-.14,-.16,-.37))
			hands._phase = t
			hands._sprint_grip = 1.0 if action == "run" else 0.0
			hands._walk_grip = 1.0 if action in ["walk","run"] else 0.0
			hands.update(0.,action in ["torch","both","phone_left","walk","run","crouch"],action in ["brolly","both","phone_right"],action in ["phone_left","phone_right"],true,action in ["walk","run"],action=="run")
		"pickup", "drop":
			table_action(action,item,t)
		"wheel", "radio":
			var steer := t if action=="wheel" else .25
			hands.set_driving(true,steer)
			hands.update(0.,false,false,false,true,false,false)
			if action=="radio": hands.pose_at(action,t)
			# Film the cabin the escape actually drives: the shared rim and gauges
			# plus the shell with its vents, hazard switch and stereo.
			var wheel := CarChaseView.build_cabin(stage,true)
			wheel.rotation.z = hands.Gestures.wheel_rotation(steer)
			var shell := CarChaseView.CABIN.new()
			stage.add_child(shell)
			var glass := StandardMaterial3D.new()
			glass.albedo_color = Color("#20262a")
			shell.build(glass)
			CarChaseView.gauge_needle(stage,-.057)
			CarChaseView.gauge_needle(stage,.067)
		_:
			hands.pose_at(action,t,item)
	if action=="card" and item=="receipt": reader_at_card()
	if action=="usb": workstation()
	if OS.get_environment("WDFZ_INTERACTION_STAGE") == "1":
		preload("fixture_review.gd").dress(self,action,t)
	if action=="crouch": desk_at(Vector3(-.39,-.16,-.57))
	hands.light(.16,Color("#e4e6ef"),hands.held("R")=="torch")
	if hands.held("R")=="torch" and hands._lens.size()!=2:
		push_error("Unbound lens "+id)
	camera.position = Vector3.ZERO
	camera.rotation_degrees = Vector3(-pitch,-yaw,0)
	camera.fov = fov
	if id.begins_with("V04"):
		camera.position = Vector3(.04,.22,-.16)
		camera.look_at(Vector3(.04,-.068,-.365),Vector3.UP)
		camera.fov = 46.
		if action=="drop":
			camera.look_at(Vector3(.028,-.154,-.407),Vector3.UP)
			camera.fov = 48.
	if id == "V08c":
		camera.position = Vector3(.018,.064,-.028)
		camera.look_at(Vector3(-.016,-.117,-.36),Vector3.UP)
		camera.fov = 52.
	if id == "V05f":
		# The stick goes into the side of the tower: look across the hand from
		# the left and from above, so the arm enters from the lower right.
		camera.position = Vector3(-.169,.121,-.192)
		camera.look_at(Vector3(.038,-.037,-.35),Vector3.UP)
		camera.rotate_object_local(Vector3.BACK,.33)
		camera.fov = 36.
	if id == "V06d":
		camera.position = Vector3(-.178,.095,-.165)
		camera.look_at(Vector3(.042,-.035,-.33),Vector3.UP)
		camera.fov = 35.
	if id == "V06f":
		camera.position = Vector3(-.067,.218,-.155)
		camera.look_at(Vector3(-.009,-.026,-.338),Vector3.UP)
		camera.fov = 35.
	await process_frame
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	image.save_png(out.path_join(id+".png"))
	if OS.get_environment("WDFZ_CAPTURE_DEFORMATION") == "1": _record(id,role)
	print("Shot ",id)


func _record(id: String, role: String) -> void:
	var details := preload("bind_sample.gd").state(hands,camera,root.size,role)
	var f := FileAccess.open(out.path_join(id+".json"),FileAccess.WRITE)
	if f == null:
		push_error("Missing hand pose output")
		quit(1)
		return
	f.store_string(JSON.stringify(details,"",true,true))
	f.close()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0]
	if args.size()>1: sheet = args[1]
	DirAccess.make_dir_recursive_absolute(out)
	CampusData.selected_model_detail = 2
	CampusData.tier = 2
	root.add_child(camera)
	root.add_child(stage)
	root.add_child(hands)
	for tier in [1,2,1,2]:
		CampusData.selected_model_detail = tier
		CampusData.tier = tier
		hands.update(0.,true,false,true,true,false,false)
		for side in ["L","R"]:
			var hand: Variant = hands.hand_node(side)
			# Every tier uses the approved projected hands since aa04fa3b; only the finish changes per tier.
			if not hand.projected or hand._poses.size() < 12 or hand.skeleton.get_bone_count() != 18:
				push_error("Hand import or quality switch failed on tier %d, side %s" % [tier,side])
		if hands._lens.size() != 2: push_error("Missing light surfaces on tier %d" % tier)
		print("Hand quality ",tier," projected ",hands.hand_node("R").projected)
	camera.near = .024
	camera.far = 4.
	camera.current = true
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#343a43")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#d5deee")
	environment.ambient_light_energy = .57
	camera.environment = environment
	var sun := DirectionalLight3D.new()
	root.add_child(sun)
	sun.rotation_degrees = Vector3(-34,28,0)
	sun.light_color = Color("#fff3dd")
	sun.light_energy = .89
	sun.shadow_enabled = false
	root.msaa_3d = Viewport.MSAA_2X
	await shot("V01a","lin","inspect",.5,"L",0,7,60)
	await shot("V01b","shen","inspect",.5,"L",0,7,60)
	await shot("V01c","qiao","inspect",.5,"R",0,7,60)
	await shot("V01d","xu","inspect",.5,"L",0,7,60)
	await shot("V02a","lin","torch",0.,"",6,17,42)
	await shot("V02b","lin","brolly",0.,"",-18,0,74)
	await shot("V02c","lin","both",0.,"",0,11,65)
	await shot("V03a","lin","phone_left",0.,"",0,18,58)
	await shot("V03b","lin","phone_right",0.,"",0,10,56)
	await shot("V03c","lin","map",.5,"",0,11,50)
	await shot("V03d","lin","watch",.5,"",0,14,30)
	await shot("V04a","lin","pickup",.34,"chalk_box",8,15,33)
	await shot("V04b","lin","pickup",.49,"chalk_box",7,15,32)
	await shot("V04c","lin","pickup",.72,"chalk_box",7,8,32)
	await shot("V04d","lin","drop",.33,"chalk_box",7,19,33)
	await shot("V04e","lin","drop",.689,"chalk_box",7,20,33)
	await shot("V04f","lin","drop",.838,"chalk_box",11,22,35)
	await shot("V05a","lin","door",.3,"",8,7,28)
	await shot("V05b","lin","door",.53,"",8,8,28)
	await shot("V05c","lin","door",.82,"",10,10,32)
	await shot("V05d","lin","drawer",.54,"",8,7,32)
	await shot("V05e","lin","keyboard",.52,"",14,6,36)
	await shot("V05f","lin","usb",.5,"usb",11,6,26)
	await shot("V06a","lin","pill",.37,"",0,7,42)
	await shot("V06b","lin","pill",.66,"",0,9,42)
	await shot("V06c","lin","snack",.55,"",0,16,40)
	await shot("V06d","lin","chalk",.5,"chalk",12,7,31)
	await shot("V06e","lin","medkit",.53,"",1,13,56)
	await shot("V06f","lin","card",.55,"receipt",0,5,34)
	await shot("V07a","lin","wheel",0.,"",0,20,56)
	await shot("V07b","lin","wheel",.54,"",0,20,56)
	await shot("V07c","lin","radio",.34,"",0,20,56)
	await shot("V07d","lin","radio",.58,"",0,20,56)
	await shot("V08a","lin","walk",1.2,"",3,6,49)
	await shot("V08b","lin","run",4.2,"",4,5,49)
	await shot("V08c","lin","crouch",2.,"",0,18,47)
	await shot("V08d","lin","cover",.5,"",0,0,56)
	hands.free()
	stage.free()
	quit()
