extends "res://tests/support/test_suite.gd"

const Weather := preload("res://tests/suites/death_weather.gd")


func _box(parent: Node3D, position: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = size
	mesh.mesh = shape
	mesh.position = position
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = color
	mesh.material_override = material
	parent.add_child(mesh)
	return mesh


func _collider(parent: Node3D, position: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.position = position
	body.collision_layer = 1
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	parent.add_child(body)
	return body


func _frame(cg: DeathCG) -> Array:
	var result: Array = [cg.cam.transform,cg.cam.fov]
	for node in cg.F.find_children("*","Node3D",true,false): result.append([node.transform,node.visible])
	return result


func _same_frame(a: Array, b: Array) -> bool:
	if a.size()!=b.size() or not a[0].is_equal_approx(b[0]) or not is_equal_approx(a[1],b[1]): return false
	for i in range(2,a.size()):
		if not a[i][0].is_equal_approx(b[i][0]) or a[i][1]!=b[i][1]: return false
	return true


func _smile_intact(mesh: Mesh) -> bool:
	var data := mesh.surface_get_arrays(0)
	var points: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
	var shades: PackedColorArray = data[Mesh.ARRAY_COLOR]
	var indices: PackedInt32Array = data[Mesh.ARRAY_INDEX]
	var lids := 0
	var grin := 0
	for i in range(0,indices.size(),3):
		for k in 3:
			var a := indices[i+k]
			var b := indices[i+(k+1)%3]
			if a>=points.size() or b>=points.size(): return false
			# A displaced index stretches a triangle across the expression.
			if points[a].distance_squared_to(points[b])>.20*.20: return false
			if shades[a].r>.05: continue
			if points[a].y>.2: lids += 1
			if points[a].y<-.2: grin += 1
	return lids>50 and grin>50


func _palm_clear(hand: Node3D, top: Vector3) -> bool:
	var chains := HorrorKit.hand_joints(hand)
	var thumb_tip: Node3D = chains[0][-1]
	var room := hand.get_parent_node_3d()
	var braced := room.to_local(thumb_tip.to_global(Vector3(0,0,-.027)))-top
	if braced.z>-.006 or braced.z<-.033 or braced.y>=0.: return false
	for f in range(1,chains.size()):
		var tip: Node3D = chains[f][-1]
		var end := room.to_local(tip.to_global(Vector3(0,0,-.022)))
		if end.x*signf(hand.position.x)<.018: return false
		for joint: Node3D in chains[f]:
			var at := room.to_local(joint.global_position)-top
			if at.z<.16 and at.y<.008: return false
	return true


## Measure the actual joint meshes against the sliding slab, in the
## sill's coordinate system. The thumb stays behind; four nails come in.
func _holds_leaf(hand: Node3D, width: float) -> bool:
	var sill := hand.get_parent_node_3d()
	var digits := HorrorKit.hand_joints(hand)
	for i in digits.size():
		var nearest := -INF
		var joints: Array = digits[i]
		if i>0 and joints.size()!=4: return false
		for joint: Node3D in joints:
			for child in joint.get_children():
				if not child is MeshInstance3D: continue
				var bone := child as MeshInstance3D
				var relative := sill.global_transform.affine_inverse()*bone.global_transform
				var points: PackedVector3Array = bone.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				for v: Vector3 in relative*points:
					if v.x<=width*.5: continue
					if i==0:
						if v.z<.021: return false
					else:
						if v.z>-.024: return false
						nearest = maxf(nearest,v.z)
		if i>0 and nearest<-.028: return false
	return true


func _check_shoulder(digits: Array, cloth: MeshInstance3D, grasped: bool) -> void:
	var inv := cloth.global_transform.affine_inverse()
	check(digits.size()==5,"the entire hand reaches the uniform")
	for digit: Array in digits:
		var distance := INF
		for child in digit.back().get_children():
			if not child is MeshInstance3D: continue
			var local: Transform3D = inv*child.global_transform
			var points: PackedVector3Array = child.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			for pt in points: distance = minf(distance,(local*pt).length())
		check((distance>.975 and distance<1.015) if grasped else distance>1.02,
			"each fingertip clears the shoulder before closing against the uniform")


func _check_drill(cg: DeathCG, shot: DeathInPlace) -> void:
	var team := shot.drill
	check(team.team.size()==6 and (team.seventh.body as DeathDouble).character==cg.character
		and not team.seventh.body.visible,"the first six students leave the selected costume off the mark")
	var first := team.team[3]
	var last := team.team[0]
	cg.update(.296)
	var low := first.rig.get_bone_global_pose(first.joints.Head).origin.y
	var tall := last.rig.get_bone_global_pose(last.joints.Head).origin.y
	cg.update(.803)
	check(tall-low>.09 and first.rig.get_bone_global_pose(first.joints.Head).origin.y>low+.09
		and last.rig.get_bone_global_pose(last.joints.Head).origin.y<tall-.09,
		"the bow crosses the formation in screen order during the first count")
	cg.update(1.94)
	for i in team.hands.size():
		var hand := team.hands[i]
		var arm := hand._upper_arm
		var span := absf(hand.skeleton.get_bone_rest(arm).origin.y)
		var shoulder := hand.transform*(hand.skeleton.get_bone_global_pose(arm)*(Vector3.DOWN*span*1.17))
		var expected := Vector3((2*i-1)*.178,-.218,.04)*float(HandsView.SIZE[cg.character])
		check(hand.model_id==cg.character and hand.visible and hand._joints.size()==15
			and shoulder.distance_to(expected)<.001,"the raised cuff stays connected to this student's shoulder")
	var leader := team.team[2]
	for i in 3:
		var time := team.together+i*.5
		cg.update(time-.19)
		var free := leader.right[2] if i%2==0 else leader.left[2]
		var fixed := leader.left[2] if i%2==0 else leader.right[2]
		var rig := leader.rig
		var start := rig.get_bone_global_rest(free)
		var support := rig.get_bone_global_rest(fixed)
		check((rig.get_bone_global_pose(free).origin-start.origin).y>.12
			and support.is_equal_approx(rig.get_bone_global_pose(fixed)),
			"one knee rises while the other foot stays planted before each recorded track beat")
		cg.update(time)
		check(team.lift.is_zero_approx() and start.is_equal_approx(rig.get_bone_global_pose(free))
			and support.is_equal_approx(rig.get_bone_global_pose(fixed)),
			"both feet return to the ground at the impact and half-second repeats")
	cg.update(4.066)
	var backs: Array[Transform3D] = []
	for actor in team.team: backs.append(actor.rig.get_bone_global_pose(actor.joints.Head))
	cg.update(4.716)
	var gaze: Array[Transform3D] = []
	for i in team.team.size():
		var actor := team.team[i]
		var pose := actor.rig.get_bone_global_pose(actor.joints.Head)
		gaze.append(pose)
		check(pose.basis.z.dot(backs[i].basis.z)<.1,
			"each student looks back at the camera at the end of the count")
	var arm := team.hands[0].transform
	cg.update(5.227)
	for i in team.team.size():
		var actor := team.team[i]
		check(gaze[i].is_equal_approx(actor.rig.get_bone_global_pose(actor.joints.Head)),
			"the six heads hold still until the exterior cut")
	check(not arm.is_equal_approx(team.hands[0].transform),"the viewer's arms alone keep moving")
	var visitor := team.team[4]
	var head := visitor.joints.Head
	cg.update(4.52)
	var look := visitor.rig.get_bone_global_pose(head)
	cg.update(5.99)
	cg.update(1.68)
	check(not look.is_equal_approx(visitor.rig.get_bone_global_pose(head))
		and not team.seventh.body.visible,"seeking back restores the empty place and unturned head")
	cg.update(4.52)
	check(look.is_equal_approx(visitor.rig.get_bone_global_pose(head))
		and visitor.rig.has_node("LeftSleeve"),"the head turn and attached armband reproduce on a seek")


func _check_circle(cg: DeathCG, shot: DeathInPlace) -> void:
	var ring := shot.ritual
	var speed := 0.
	var pitch := ring.pitch(0.)
	for i in range(1,601):
		var next := ring.pitch(i/600.)
		speed = maxf(speed,absf(next-pitch)*600./ring.duration)
		pitch = next
	check(speed<=PI*.5,"the look up from the chalk and the look down to the shoes stay below 90 degrees a second")
	check(ring.pupils.size()==5 and ring.candles.size()==4 and (ring.sixth.body as DeathDouble).character==cg.character
		and not ring.sixth.body.visible,"the chalk outline reserves a sixth place for the chosen costume")
	cg.update(.253)
	var first := ring.chalk.transform
	check(ring.stroke>.31 and ring.stroke<.43 and ring.crumbs.visible_instance_count>0
		and ring.crumbs.visible_instance_count<ring.crumbs.instance_count
		and shot.sound_position().is_equal_approx(ring.chalk.global_position),
		"the moving sound and dust start at the tip of the partial stroke")
	cg.update(.54)
	var rest := ring.chalk.transform
	cg.update(1.08)
	check(ring.chalk.transform.is_equal_approx(rest) and ring.stroke<.7,
		"the first recorded scratch leaves a short gap during the pause")
	var supports: Array[Vector3] = []
	for pupil in ring.pupils:
		supports.append(pupil.rig.to_global(pupil.rig.get_bone_global_pose(pupil.right[2]).origin))
	cg.update(1.38)
	for i in ring.pupils.size():
		var pupil := ring.pupils[i]
		var left := pupil.rig.get_bone_global_pose(pupil.left[2])
		var right := pupil.rig.get_bone_global_pose(pupil.right[2])
		check(left.origin.y-right.origin.y>.085 and pupil.rig.to_global(right.origin).distance_to(supports[i])<.002,
			"the standing foot stays on its own tile as each of the five students steps forward")
	cg.update(1.55)
	check(is_equal_approx(ring.stroke,1.) and ring.crumbs.visible_instance_count==ring.crumbs.instance_count
		and absf(ring.chalk.position.length()-2.1)<.013,"the tip completes the arc at the recorded footstep")
	for pupil in ring.pupils:
		var left := pupil.rig.get_bone_global_pose(pupil.left[2])
		var right := pupil.rig.get_bone_global_pose(pupil.right[2])
		check(absf(left.origin.y-right.origin.y)<.002,"both soles reach the floor as the circle closes")
	cg.update(3.43)
	var person := ring.field.to_local(ring._eye+ring.push)
	for candle in ring.candles:
		var tilt := candle.flame.basis.y.slide(Vector3.UP)
		var toward := (person-candle.holder.position).slide(Vector3.UP)
		check(tilt.length()>.7 and tilt.normalized().dot(toward.normalized())>.999,
			"the flame follows the participant through the candlelight")
	cg.update(5.395)
	var joined := ring.end.transform
	cg.update(5.51)
	check(ring.end.position.y>.049 and ring.end.position.x>.03,
		"the end of the chalk jumps at the last sound")
	cg.update(5.93)
	check(ring.end.position.x>.09 and is_zero_approx(ring.end.position.y),
		"both fragments have settled on the floor")
	cg.update(.253)
	check(first.is_equal_approx(ring.chalk.transform) and joined.is_equal_approx(ring.end.transform)
		and not ring.sixth.body.visible,"rewinding rejoins the chalk and vacates the impression")


func _check_inserts(cg: DeathCG, id: String) -> void:
	var shot := cg.shots as DeathInPlace
	if shot == null: return
	check(CampusLighting.WORLD_LIGHT_MASK & DeathInPlace.PROP_LAYER == 0,
		"the camera fill cannot bleach a scaled near-field prop")
	match id:
		"snow_weather","frost_weather","fog_weather": Weather.new(_runner).check_insert(cg,shot)
		"follow": _check_drill(cg,shot)
		"ring": _check_circle(cg,shot)
		"twin":
			var roof := shot.twin
			var body := roof.actor
			cg.update(3.56)
			var forward := cg.cam.global_basis
			var neck := body.rig.get_bone_global_pose(body.joints.Neck)
			var wrist := body.rig.get_bone_global_pose(body.joints.HandR)
			check(roof.hands.palms[1].model.global_position.distance_to(body.rig.to_global(wrist.origin))<.001
				and shot.sound_position().distance_to(roof.field.to_global(roof.hands.joining.origin))<.001,
				"the hot hand meets its cuff and the heartbeat comes from the contact")
			cg.update(4.112)
			check(cg.cam.global_basis.z.dot(forward.z)<-.9 and cg.cam.is_position_in_frustum(roof.focus.global_position),
				"the second locked angle keeps the same hands and face in front of the lens")
			cg.update(4.81)
			check(roof.cast.animation.current_animation=="walk" and not roof.door.sill.visible
				and roof.placement.is_empty(),"a room without a real roof entrance never invents a floating door")
			cg.update(3.56)
			check(neck.is_equal_approx(body.rig.get_bone_global_pose(body.joints.Neck))
				and wrist.is_equal_approx(body.rig.get_bone_global_pose(body.joints.HandR)),
				"rewinding restores the measured wrist and the bow of the neck")
		"drown":
			var wet := shot.flood
			cg.update(.7)
			check(wet.rain.visible and wet.optics.visible and wet.waterline<-.4,
				"rain begins above the rising water with wet glass at the eye")
			var old := wet.waterline
			var climbing := true
			for frame in range(8,51):
				cg.update(.1*frame)
				climbing = climbing and wet.waterline>=old-.00001
				old = wet.waterline
			check(climbing and old>.53 and not wet.optics.visible and not wet.rain.visible,
				"the last strip of air and the lens drops disappear once underwater")
			cg.update(wet.loss*wet.duration)
			check(is_zero_approx(wet.waterline) and wet.air.visible
				and is_equal_approx(wet.surface.position.y,wet.waterline),
				"the crest reaches the eye on the submerged cue")
			var when := wet.coda*wet.duration
			cg.update(when-.084)
			if not shot._placement.is_empty():
				check(wet.last.visible and wet.last.position.y>.26 and wet.pool.visible,
					"the final falling drop enters the physical still above the pool")
				cg.update(when+.08)
				check(not wet.last.visible and wet.splash.multimesh.visible_instance_count>0
					and absf(wet.puddle.get_shader_parameter("age")-.08)<.001,
					"the recorded impact starts a crown of droplets and the expanding ring")
				cg.update(when+.475)
				check(wet.splash.multimesh.visible_instance_count==0,"the moving crown falls below the pool")
				cg.update(when-.084)
				check(wet.last.visible and wet.splash.multimesh.visible_instance_count==0,
					"scrubbing before impact restores the last drop without leaving a splash")
			cg.update(.7)
			check(wet.optics.visible and wet.rain.visible,"rewinding recovers the original downpour")
		"trash":
			var bin := shot.waste
			check(bin.lid.get_parent()==bin.mouth and bin.knock_times.size()==3,
				"one hinged lid and one moving liner listen to the three impacts")
			var joint := bin.lid.global_position
			var last := 2.
			var safe := true
			for frame in 96:
				var seconds := float(frame)*.05
				cg.update(seconds)
				safe = safe and bin.angle<=last+.00001 and bin.angle>=0.
				safe = safe and joint.is_equal_approx(bin.lid.global_position)
				safe = safe and is_equal_approx(bin.lid.transform.basis.z.y,sin(bin.angle))
				last = bin.angle
			check(safe,"the lid revolves about its pin without clipping below the seat")
			cg.update(4.78)
			check(bin.angle>.01,"the pin has enough travel left just before the latch")
			cg.update(4.8)
			check(is_zero_approx(bin.angle) and is_zero_approx(bin.exposure)
				and not bin.mouth.has_node("UtilityCeiling"),"closure uses the real service ceiling and cuts off its light")
			var taps: Array[Vector3] = []
			for i in 3:
				cg.update(bin.knock_times[i]+.029)
				var age: Vector3 = bin.lining.get_shader_parameter("age")
				taps.append(shot.sound_position())
				check(absf(age[i]-.029)<.001,"the film deforms when the matching knock sounds")
			check(taps[0].distance_to(taps[1])>.018 and taps[1].distance_to(taps[2])>.018,
				"the three knocks come from different sides of the liner")
			cg.update(.43)
			check(bin.angle>1.45 and bin.exposure>.98,"scrubbing reopens the mouth after the latch")
		"garage":
			var set_up := shot.garage
			cg.update(.71)
			var fixed := set_up.actor.global_transform
			var straight := set_up.head
			var start := cg.cam.global_position
			var walked := 0.
			for at: float in [1.47,2.12,2.76]:
				cg.update(at)
				var distance := start.distance_to(cg.cam.global_position)
				check(fixed.is_equal_approx(set_up.actor.global_transform)
					and (distance>walked or cg.shk==0.) and distance<=1.051,
					"every footfall brings the viewer closer to the stationary shadow")
				walked = distance
			cg.update(4.23)
			check(fixed.is_equal_approx(set_up.actor.global_transform)
				and straight.distance_to(set_up.head)>.27*shot.clearance/shot.REACH
				and cg.cam.global_position.distance_to(set_up.head)>.217*shot.clearance/shot.REACH,
				"the chest and head bend together without moving the feet or passing the lens")
			if shot._sedan!=null:
				cg.update(5.26)
				var sedan := shot._sedan
				var lamp := sedan.lamps[0]
				var power := float(sedan.lens.get_shader_parameter("power"))
				check(shot._coda.visible and power>.4 and lamp.emission_energy_multiplier>.7
					and is_equal_approx(power,sedan.spill.get_shader_parameter("power")),
					"the glass, bulbs and both pools of light brighten together")
				cg.update(5.78)
				check(lamp.emission_energy_multiplier<.17 and shot._coda.visible
					and float(sedan.lens.get_shader_parameter("power"))<.06
					and float(sedan.spill.get_shader_parameter("power"))<.06,
					"a single pair of headlights fades behind the empty lane")
			cg.update(.71)
			check(set_up.head.is_equal_approx(straight),"rewinding releases the bow")
		"car_entry","drive_caught":
			var cabin := shot.backseat
			var mirror := cabin.mirror
			check(mirror.feed.own_world_3d and mirror.rear.current
				and mirror.room.get_world_3d()!=cg.cam.get_world_3d(),
				"the interior reflection cannot draw over the driver camera")
			if id=="car_entry":
				cg.update(cg.dur*.538)
				var digits := HorrorKit.hand_joints(cabin.grip)
				check(cabin.cab._needles.size()==2 and is_equal_approx(cabin.cab._needles[0].rotation.z,2.17)
					and is_equal_approx(cabin.cab._needles[1].rotation.z,2.17),
					"the parked car has two stationary gauges")
				_check_shoulder(digits,cabin.cloth,false)
				cg.update(cg.dur*.73)
				_check_shoulder(digits,cabin.cloth,true)
				check(cabin.visitor.visible and cabin.grip.visible,"the reflection persists during contact")
				cg.update(cg.dur*.31)
				check(not cabin.grip.visible and not cabin.shoulder.visible,"seeking before the reach removes the insert")
			else:
				cg.update(cg.dur*.314)
				check(cabin.fingers.size()==2 and cabin.fingers[0].visible and cabin.fingers[1].visible
					and is_zero_approx(cabin.opening),"both hands arrive before the door swings")
				cg.update(cg.dur*.635)
				check(not cabin.fingers[1].visible and cabin.visitor.visible and cabin.door.rotation.y < -1.
					and float(cabin.marks[0].get_shader_parameter("print_amount"))>.59,
					"the prints outlast the hands as the passenger door opens")
				cg.update(0.)
				check(is_zero_approx(cabin.opening) and not cabin.fingers[0].visible and not cabin.fingers[1].visible
					and is_zero_approx(float(cabin.marks[0].get_shader_parameter("print_amount"))),
					"rewinding resets the door, hands and prints")
		"liftdoor":
			var lift := shot.lift_car
			cg.update(.25)
			var start := lift.car.opening
			cg.update(1.)
			check(lift.car.opening<.11 and start>.53 and not lift.hand.visible,
				"the motor closes first with no fingers on the steel")
			for seconds: float in [2.,2.74,3.21]:
				cg.update(seconds)
				check(lift.hand.visible and _holds_leaf(lift.hand,lift.car.opening),
					"all four fingertips hold the edge while it is moving")
				var wrist := lift.rig.get_bone_global_pose(lift.rig.find_bone("HandL")).origin
				var join := lift.car.sill.to_local(lift.rig.to_global(wrist))
				var end := lift.hand.transform*Vector3(0.,0.,lift.SLEEVE*.76)
				check(join.distance_to(end)<.002,"the moving hand joins the left sleeve")
			cg.update(4.39)
			var head := lift.body.transform*lift.head.position
			check(not lift.hand.visible and not lift.body.face.visible and head.z<0. and head.y<1.837
				and lift.car.opening>.94,"one mouthless head ducks under the open lintel")
			if not shot._placement.is_empty():
				cg.update(5.34)
				check(not shot.root.visible and lift.landing.opening<.01
					and lift.car.floor_number==lift.landing.floor_number,"the landing closes at the same floor")
				cg.update(5.931)
				check(lift.landing.opening>.87 and not lift.body.is_visible_in_tree(),
					"the doors reopen on the unoccupied car")
		"rules_knock":
			var dorm := shot.knock
			cg.update(3.27)
			var glyphs := dorm.lettering.mesh as TextMesh
			check(dorm.feet[0].visible and dorm.feet[1].visible and dorm.writing==0.
				and float(dorm.cast_light.get_shader_parameter("occlude"))==1.,
				"the feet interrupt the light before the pencil starts")
			check(glyphs.text==StudentCast.PEOPLE[cg.character].name and dorm.leaf.is_ancestor_of(dorm.lettering)
				and glyphs.get_aabb().size.x>.115,"the assigned name belongs to the closed leaf")
			cg.update(5.71)
			check(dorm.writing==1. and dorm.stroke.scale.x>11.9,"the name is fully retraced")
			cg.update(.709)
			check(dorm.writing==0. and not dorm.feet[0].visible and not dorm.feet[1].visible
				and float(dorm.cast_light.get_shader_parameter("occlude"))==0.,
				"seeking back before the footsteps restores the lamp and graphite")
		"snowman":
			var snow := shot.snowman
			cg.update(.742)
			var first := snow.target()
			check(snow.figure.get_child_count()==2 and snow.bank.visible and snow.snow.flurry.visible
				and snow.head.mesh is ArrayMesh,"two packed balls, one drift, no borrowed winter clothes")
			cg.update(4.438)
			check(not snow.bank.visible and not snow.snow.flurry.visible and snow.target().z<.43
				and float(snow.snow.film.get_shader_parameter("growth"))>.99,
				"the blizzard dies away before frost closes on the eye")
			cg.update(.742)
			check(snow.target().is_equal_approx(first) and snow.bank.visible
				and absf(float(snow.snow.drift.get_shader_parameter("seconds"))-.742)<.0001,
				"the flurry and snow silhouette rewind on the same clock")
		"trap_out":
			var exit := shot.school_exit
			cg.update(cg.dur*.015)
			check(exit.leaves[0].visible and exit.leaves[1].visible and
				exit.leaves[0].rotation.y<exit.leaves[1].rotation.y,
				"the first opening has two opposing hinges")
			cg.update(cg.dur*.217)
			check(not exit.leaves[0].visible and not exit.leaves[1].visible and exit.gates[0].visible
				and not exit.gates[1].visible,"there is one gate before passing the booth")
			cg.update(cg.dur*.529)
			var before := exit.guard.face.rotation.y
			var distance := exit.gates[0].position.z
			cg.update(cg.dur*.605)
			check(absf(exit.guard.face.rotation.y-before)>.4 and exit.guard.animation!=null,
				"the guard shakes their head behind the booth window")
			if cg.shk>0. and cg.distortion>=2:
				check(exit.gates[0].position.z>distance,"the gate retreats at the dolly zoom")
			else:
				check(exit.gates[0].position.z<=distance,"without distortion travel is directly forward")
			cg.update(cg.dur*.892)
			check(exit.gates.filter(func(item: Node3D) -> bool: return item.visible).size()==3
				and absf(exit.barrier.rotation.z)<.03,
				"exactly three portals remain when the arm closes")
			check(exit.gates[0].get_child(0).mesh==exit.gates[3].get_child(0).mesh,
				"repeated gate hardware uses one shared surface")
		"trap_wall":
			var climb := shot.climb
			cg.update(cg.dur*.048)
			var front := climb.ledges[0].position
			var first_gap := climb.ledges[1].position.z-front.z
			var hand := climb.hands[0]
			var fold: Node3D = HorrorKit.hand_joints(hand)[2][3]
			var initial := fold.position.z
			check(hand.visible and climb.shadows[0].visible and hand.position.z<front.z
				and is_equal_approx(hand.position.y-front.y,.019),
				"the weighted palm rests just over the lip, wrist and sleeve on the near side")
			check(not hand.get_meta("horror_hand").has("surface_rig"),
				"a fixed-length skinned hand cannot mask the extending fingers")
			var bridge := hand.get_node("WristSkin") as Skeleton3D
			var continuous := hand.get_node("WristSkin/Palm") as MeshInstance3D
			check(continuous.skin!=null and continuous.skin.get_bind_count()==2
				and not hand.has_node("Forearm") and continuous.mesh.get_aabb().size.z>.43
				and bridge.get_bone_pose_rotation(1).is_equal_approx((hand.get_node("Wrist") as Node3D).quaternion),
				"one continuous sleeve-to-palm surface follows the wrist without an exposed cap")
			for press in [.057,.234,.389,.518,.632]:
				cg.update(cg.dur*press)
				var top := climb.ledges[climb.pass_index].position
				for palm: Node3D in climb.hands:
					check(_palm_clear(palm,top),"fingertips clear one another and the capstone, thumbs brace the front at "+str(press))
			cg.update(cg.dur*.508)
			var gap := climb.ledges[4].position.z-climb.ledges[3].position.z
			check(gap>0. and gap<first_gap*.5 and fold.position.z<initial-.019,
				"the next parapet arrives closer and the extra joint extends")
			cg.update(cg.dur*.635)
			var last := fold.position.z
			cg.update(cg.dur*.048)
			check(is_equal_approx(fold.position.z,initial),"scrubbing back folds the extra joint away")
			cg.update(cg.dur*.635)
			check(is_equal_approx(fold.position.z,last),"re-seeking does not stretch the nail a second time")
			cg.update(cg.dur*.854)
			var slit := climb.sides[1].position.x-climb.sides[0].position.x
			check(not hand.visible and slit>.065 and slit<.125,"the closing brick returns retain a palm-width opening")
			if is_instance_valid(shot._coda):
				var prints := 0
				var longest := 0.
				for part: MeshInstance3D in shot._coda.find_children("*","MeshInstance3D",true,false):
					var ink := part.material_override as ShaderMaterial
					if ink==null or not ink.get_shader_parameter("charcoal"): continue
					prints += 1
					longest = maxf(longest,ink.get_shader_parameter("stretch"))
				check(prints==5 and longest>2.8,"the coda has alternating prints with progressively dragged fingertips")
		"laugh":
			var chorus := shot.laughter
			cg.update(cg.dur*.14)
			check(chorus.faces.all(func(face: MeshInstance3D) -> bool: return not face.visible),
				"the initial giggle leaves an unobstructed corridor")
			cg.update(cg.dur*.26)
			check(chorus.faces[0].visible and not chorus.faces[1].visible,
				"the masks emerge in sequence")
			cg.update(cg.dur*.345)
			check(shot.sound_position().is_equal_approx(chorus.faces[1].global_position),
				"the next voice comes from its own side of the corridor")
			cg.update(cg.dur*.581)
			var nearest := chorus.faces[chorus.nearest]
			check(nearest.mesh!=null and chorus.faces.all(func(face: MeshInstance3D) -> bool:
				return face.visible and face.mesh==nearest.mesh),
				"all performers share one campus smile mesh before the cut")
			check(_smile_intact(nearest.mesh),
				"the lid and grin triangles remain local after generating normals on the shell")
			var approach := nearest.position.length()
			cg.update(cg.dur*.765)
			var front := nearest.global_basis.z.normalized()
			var sight := nearest.global_position.direction_to(cg.cam.global_position)
			check(front.dot(sight)>.94 and nearest.position.length()<approach,
				"the nearest mask faces the camera throughout the final close-up")
			check(chorus.faces.filter(func(face: MeshInstance3D) -> bool: return face.visible).size()==1
				and shot.sound_position().is_equal_approx(nearest.global_position),
				"the extra voices and faces stop together")
			var contact := nearest.global_transform
			cg.update(cg.dur*.01)
			cg.update(cg.dur*.765)
			check(contact.is_equal_approx(nearest.global_transform),
				"direct seeking cannot turn the mask inside out")
		"trap_beg":
			var stranger := shot.stranger
			cg.update(cg.dur*.108)
			var shoulder := stranger.actor.transform
			var gaze := -stranger.head.global_basis.z.normalized()
			check(gaze.dot(cg.cam.global_position.direction_to(stranger.head.global_position))>.95,
				"the stranger faces away when asked for directions")
			cg.update(cg.dur*.49)
			check(shoulder.is_equal_approx(stranger.actor.transform)
				and gaze.dot(stranger.head.global_basis.z.normalized())>.86,
				"only the head turns while the jacket remains still")
			check(not stranger.actor.face.visible and stranger.hollow.mesh.get_aabb().size.z>.19,
				"the hollow has depth and the original face cannot show through")
			cg.update(cg.dur*.877)
			check(stranger.target().z<.26 and stranger.target().z>.14,
				"the smooth rim fills the image without reaching the lens")
		"neck":
			var rail := shot.p.rail as MeshInstance3D
			var skull := shot.p.head as Node3D
			cg.update(cg.dur*.14)
			check(skull.position.z>rail.position.z and is_zero_approx(rail.get_blend_shape_value(0)),
				"the walker starts beyond the intact ironwork")
			cg.update(cg.dur*.53)
			check(skull.position.z<rail.position.z and skull.basis.y.y<0 and rail.get_blend_shape_value(0)>.7,
				"the upside-down head passes through the spreading bars")
			var collar := skull.find_child("Face",true,false) as MeshInstance3D
			if collar!=null and collar.has_meta(&"reference_finish"):
				check(collar.mesh.get_aabb().position.y>-.13,"the coat flare cannot hang below the animated throat")
			cg.update(cg.dur*.81)
			check(skull.basis.y.y>.92 and skull.position.z<.46,"the face is upright for the hold")
			var skin := (shot.p.neck.mesh as ArrayMesh).surface_get_arrays(0)
			var vertices: PackedVector3Array = skin[Mesh.ARRAY_VERTEX]
			var across := skull.transform*Vector3(0,-.071,.027)
			check(vertices[-1].distance_to(across)<.06,"the moving neck ends inside the head at its actual scale")
			cg.update(cg.dur*.92)
			if shot.p.has("bent"):
				check(shot.p.bent.mesh==rail.mesh and shot.p.bent.get_blend_shape_value(0)>.65,
					"the same post spacing and residual bend survive into the still")
			cg.update(cg.dur*.12)
			check(is_zero_approx(rail.get_blend_shape_value(0)),"seeking backwards unbends the railing")
		"floor":
			var fall = shot.p.fall
			cg.update(cg.dur*.25)
			check(fall.body.visible and not fall.well.visible,"the painted cup enters before the interior")
			cg.update(cg.dur*.72)
			check(not fall.body.visible and not fall.base.visible and fall.well.visible,
				"the classroom is not occluded by the sealed ceramic base")
			var desks := fall.well.get_child(0) as MultiMeshInstance3D
			check(desks.multimesh.instance_count==15 and desks.layers==DeathInPlace.PROP_LAYER,
				"one batch supplies five receding rows of desks")
		"paper_sender":
			cg.update(cg.dur*.74)
			check(shot.p.letter.visible and shot.pieces.all(func(plane: Node3D) -> bool: return not plane.visible),
				"the message is uncovered once the last plane opens")
			for side: Node3D in shot.p.flaps:
				check(is_zero_approx(side.rotation.y),"the side folds open into the plane of the text")
		"swarm":
			var count := int(shot.p.count)
			check(shot.p.bodies.multimesh.instance_count==count and shot.p.wings.multimesh.instance_count==count*2,
				"the flock uses two batches regardless of its size")
			cg.update(cg.dur*.9)
			for wing: Node3D in shot.p.last_wings:
				check(wing.basis.determinant()>.99,"both wings keep a positive scale as they fold")
		"window_gaze":
			var window := shot._glass
			cg.update(cg.dur*.63)
			check(window.cast.get_viewport()==window.viewport and window.viewport.get_camera_3d()==window.lens,
				"the reflected student belongs to the bounded pane, not the physical room")
			check(window.cast.character==cg.character and window.picture.mesh is QuadMesh,
				"the damp pane reflects the selected uniform")
			var palm: Vector2 = window.film.get_shader_parameter("palm_uv")
			check(Rect2(.02,.06,.96,.88).has_point(palm) and window.film.get_shader_parameter("print_amount")>.32,
				"the pressure mark falls inside the pane on contact")
			cg.update(cg.dur*.77)
			check(palm.is_equal_approx(window.film.get_shader_parameter("palm_uv")),
				"the print stays at the point of contact after the wrist withdraws")
			cg.update(cg.dur*.03)
			check(is_zero_approx(window.film.get_shader_parameter("print_amount")),
				"seeking to the first breath clears the impression")
		"mirror":
			var body := shot.p.reflection as DeathDouble
			var head := body.skeleton.find_bone(&"Head")
			var mirror := shot._glass
			check(body.get_viewport()==mirror.viewport and mirror.viewport.own_world_3d and mirror.lens.current,
				"the mirror renders only the actor and the reflected room")
			cg.update(cg.dur*.46)
			var wrist := body.skeleton.get_bone_global_pose(body.skeleton.find_bone(&"HandR"))
			check(wrist.origin.distance_to(Vector3(-.153,1.403,-.31))<.009,
				"the reflected wrist reaches its target without a detached hand")
			check(is_zero_approx(mirror.film.get_shader_parameter("split")),"the mirror is intact before the touch")
			cg.update(cg.dur*.695)
			check(mirror.film.get_shader_parameter("split")>.99,"the fissures complete before crossing the mirror")
			cg.update(cg.dur*.82)
			check(mirror.pane.position.z<.55 and is_zero_approx(mirror.film.get_shader_parameter("split")),
				"the glass passes the eye and the room beyond is unobstructed")
			_check_mirror_crop(cg)
			body.sample("idle",.12)
			var neutral := body.skeleton.get_bone_pose_rotation(head)
			body.sample("idle",.12,0.,-.21)
			var tilt := body.skeleton.get_bone_pose_rotation(head)
			check(tilt.angle_to(neutral)>.20,"the reflection really tilts its head")
			body.sample("idle",.12,0.,-.21)
			check(tilt.is_equal_approx(body.skeleton.get_bone_pose_rotation(head)),
				"repeated archive sampling never accumulates the head turn")



## Map the top of the reflected head through the lens, flipped glass and
## player camera. A successful subviewport capture alone can miss a crop.
func _check_mirror_crop(cg: DeathCG) -> void:
	var shot := cg.shots as DeathInPlace
	var mirror := shot._glass
	cg.update(cg.dur*.817)
	var rig := mirror.cast.skeleton
	var label := mirror.cast.character
	var collar := rig.get_bone_global_pose(rig.find_bone(&"HandR")).origin
	check(collar.distance_to(Vector3(-.129,1.365,-.129))<.015,
		"the hand returns from the mirror to the collar on "+label)
	var head := rig.get_bone_global_pose(rig.find_bone(&"Head")).origin
	var crown := rig.to_global(head+Vector3.UP*.133)
	var uv := mirror.lens.unproject_position(crown)/Vector2(mirror.viewport.size)
	var size := (mirror.picture.mesh as QuadMesh).size
	var glass := mirror.picture.to_global(Vector3((.5-uv.x)*size.x,(.5-uv.y)*size.y,0))
	var frame := root.get_visible_rect()
	var point := cg.cam.unproject_position(glass)
	check(Rect2(0,0,1,1).has_point(uv) and frame.grow(-frame.size.y*.025).has_point(point),
		"the reflected head clears the top of the frame on "+label+" at "+str(frame.size))


func test_modes_and_geometry() -> void:
	var art := preload("res://tests/suites/archive_art.gd").new(_runner)
	var original_size := root.size
	var ui: GameUI = preload("res://game/presentation/ui/game_ui.tscn").instantiate()
	root.add_child(ui)
	ui.set_mode("play")
	var stage_root := Node3D.new()
	root.add_child(stage_root)
	var world := Node3D.new()
	stage_root.add_child(world)
	var floor := _box(world,Vector3(0,-.08,0),Vector3(10,.1,10),Color("647661"))
	_box(world,Vector3(0,1.5,-2.4),Vector3(8,3,.1),Color("7e8d9a"))
	_collider(world,Vector3(0,-.08,0),Vector3(10,.1,10))
	_collider(world,Vector3(0,1.5,-2.4),Vector3(8,3,.1))
	var witness := _box(world,Vector3(.8,.6,-1),Vector3(.4,1.2,.4),Color("b28858"))
	var player: PlayerController = preload("res://game/presentation/actors/player.tscn").instantiate()
	stage_root.add_child(player)
	player.enabled = false
	player.set_physics_process(false)
	await _frames(3)
	for seated: bool in [false,true]:
		root.size = Vector2i(1920,800) if not seated else Vector2i(844,390)
		world.position.y = 8 if seated else 0
		player.position = Vector3(0,world.position.y,0)
		player.set_pitch(-.9 if seated else .2)
		player.camera.position.y = 1.02 if seated else 1.65
		await _frames(3)
		var initial := player.camera.transform
		var optics := Vector2(player.camera.fov,player.camera.near)
		var pose := player.capture_pose()
		var original_count := world.get_child_count()
		for id: String in DeathCG.CAUSES:
			var cg := DeathCG.new()
			stage_root.add_child(cg)
			cg.character = "xu"
			var sounds: Array[String] = []
			cg.sound_output = func(sound: String,_options: Dictionary) -> void: sounds.append(sound)
			cg.begin_live(id,player,world,ui,DeathCG.duration(id,0),seated)
			art.inspect_death(cg)
			var onsite := id not in ["crowd","void","abyss","drive_return_school"]
			check(DeathSceneCatalog.uses_live_world(id)==onsite and cg.live_scene and ((cg.shots is DeathInPlace)==onsite), "live entry selects the explicit site/space policy: "+id)
			if onsite:
				var key := cg.shots._key as SpotLight3D
				check(key.light_cull_mask==DeathInPlace.PROP_LAYER and not key.shadow_enabled and key.get_parent()==cg.F,
					"the temporary key illuminates only cut props and remains available to the coda: "+id)
				check(cg.F.find_children("*","CollisionObject3D",true,false).is_empty(),
					"the shot adds no gameplay collision: "+id)
			if not seated and id == "patrol":
				var visitor := cg.shots.p.get("visitor") as OtherworldFigure
				check(visitor != null and visitor.animation != null, "an off-camera patroller uses the current rig in the death effect")
			if not seated and id == "garage":
				var shadow := cg.shots.p.get("shadow") as OtherworldFigure
				check(shadow != null and shadow.face.has_node("LuminousGrin"), "the off-camera garage attacker keeps its glowing grin in the death effect")
			if not seated and id in ["twin", "mirror"]:
				var likeness := cg.shots.p.get("two" if id == "twin" else "reflection") as StudentAvatar
				check(likeness != null and likeness.character == "xu" and likeness.skeleton != null,
					"the live double or reflection uses this run's selected rig: " + id)
			_check_inserts(cg,id)
			for fraction: float in [0.0,.22,.58,.8]:
				cg.update(cg.dur*fraction)
				if onsite:
					check(world.visible and cg._sky==null, "ordinary death preserves its real world throughout the contact beat: "+id)
					check(world.get_child_count()==original_count and witness.visible and floor.visible, "ordinary death does not replace world geometry: "+id)
			cg.update(cg.dur*.58)
			var first := _frame(cg)
			cg.update(cg.dur*.3)
			cg.update(cg.dur*.58)
			check(_same_frame(first,_frame(cg)) and same_json(pose,player.capture_pose()), "onsite seeking leaves deterministic visuals and unchanged player state: "+id)
			if onsite:
				check(cg.shots.clearance>0 and cg.shots.clearance<=2.4, "nearby geometry bounds the effect's physical size: "+id)
				check(cg._cued.size()==sounds.size(), "onsite sound cues fire once when scrubbing: "+id)
				var focus: Vector3 = cg.shots.focus.global_position
				check(not player.camera.is_position_behind(focus) and root.get_visible_rect().has_point(player.camera.unproject_position(focus)), "onsite cue stays visible for sitting, pitch and upper floors: "+id)
				if seated: check(is_equal_approx(player.camera.fov,optics.x) and player.camera.transform.basis.is_equal_approx(initial.basis), "reduced camera effects preserve the captured look: "+id)
			else:
				check(not world.visible and cg._sky!=null, "only an explicit impossible-space death replaces the world: "+id)
			cg.finish()
			check(world.visible and cg.F==null and player.camera.transform.is_equal_approx(initial) and is_equal_approx(player.camera.near,optics.y), "live death restores camera and temporary nodes: "+id)
			cg.queue_free()
			await _frames(1)
	for actor: String in StudentCast.IDS:
		if actor=="xu": continue # Both motion settings already sampled above.
		var mirror := DeathCG.new()
		stage_root.add_child(mirror)
		mirror.character = actor
		mirror.begin_live("mirror",player,world,ui,DeathCG.duration("mirror",0))
		_check_mirror_crop(mirror)
		mirror.finish()
		mirror.queue_free()
		await _frames(1)
	# Tight head space must shrink just the effects, not the scene or the player.
	world.position.y = 0
	player.position = Vector3.ZERO
	player.set_pitch(0)
	player.camera.position.y = 1.65
	var wall := _collider(world,Vector3(0,1.65,-.38),Vector3(3,3,.04))
	await _frames(3)
	var close := DeathCG.new()
	stage_root.add_child(close)
	close.begin_live("patrol",player,world,ui,4.8)
	check(close.shots.clearance<.3 and world.visible, "a nearby wall constrains props without hiding the wall")
	close.finish()
	close.queue_free()
	wall.queue_free()
	stage_root.queue_free()
	ui.queue_free()
	await _frames(3)
	root.size = original_size


func test_borrowed_visuals() -> void:
	var original_size := root.size
	root.size = Vector2i(960,540)
	var app := APP.instantiate() as GameApp
	app.saves = SaveStore.new(_test_path.get_base_dir()+"/onsite/slot.json")
	app.settings = GameSettings.new(app.saves.side_path("settings.json"))
	app.settings.set_value("quality",0)
	app.settings.save_file()
	root.add_child(app)
	await _frames(3)
	app.wuda_roll = func() -> float: return 1
	app.start_new_game("hard","none")
	if app._opening_cut!=null and app._opening_cut.on: app._opening_cut.end(true)
	else: app.ui._end_opening(true)
	app.set_process(false)
	app.set_physics_process(false)
	app.player.set_physics_process(false)
	await _frames(3)
	var world := app._campus_world()
	var player := app.player
	var pose := player.capture_pose()
	var transform := player.camera.transform
	var feet := player.position
	world.show_patrol(true,Vector2(feet.x-.7,feet.z),feet.y,player.global_position)
	world.show_garage_shadow(true,Vector2(feet.x+.7,feet.z),feet.y)
	for id: String in ["patrol","garage"]:
		var actor := world._patrol_figure if id=="patrol" else world._garage_shadow
		var initial := actor.transform
		var face: MeshInstance3D = actor.face
		var before := face.transform
		var shown := face.visible
		var finishes: Array[Material] = []
		for i in face.get_surface_override_material_count(): finishes.append(face.get_surface_override_material(i))
		var rig := actor.find_child("Skeleton3D",true,false) as Skeleton3D
		var bones: Array[Quaternion] = []
		if id=="garage":
			for i in rig.get_bone_count(): bones.append(rig.get_bone_pose_rotation(i))
		var layers := {}
		for mesh: GeometryInstance3D in actor.find_children("*","GeometryInstance3D",true,false):
			layers[mesh] = mesh.layers
		var cg := DeathCG.new()
		app.add_child(cg)
		cg.begin_live(id,player,world,app.ui,4.8)
		cg.update(3)
		check(world.visible and cg.shots._attacker==actor and not cg.shots.p.has("visitor") and not cg.shots.p.has("shadow"), "live attack reuses the actual scene actor without spawning a duplicate: "+id)
		var contact := actor.transform
		var contact_camera := player.camera.transform
		cg.update(1)
		cg.update(3)
		check(actor.transform.is_equal_approx(contact) and player.camera.transform.is_equal_approx(contact_camera), "borrowed actor and camera seeking are deterministic, including blocked approaches: "+id)
		cg.finish()
		for mesh: GeometryInstance3D in layers:
			check(mesh.layers==layers[mesh], "the borrowed actor's original light layers are restored: "+id)
		if id=="garage":
			var intact := face.transform.is_equal_approx(before) and face.visible==shown
			for i in finishes.size(): intact = intact and face.get_surface_override_material(i)==finishes[i]
			for i in bones.size(): intact = intact and rig.get_bone_pose_rotation(i).is_equal_approx(bones[i])
			check(intact,"skipping restores every borrowed joint, eye material and expression")
		check(actor.transform.is_equal_approx(initial) and actor.visible and same_json(pose,player.capture_pose()) and player.camera.transform.is_equal_approx(transform), "borrowed actor, camera and gameplay pose are restored: "+id)
		cg.begin_live(id,player,world,app.ui,4.8,true)
		cg.update(3)
		check(player.camera.transform.is_equal_approx(transform), "reduced effects keep the original camera even beside a real attacker: "+id)
		cg.finish()
		cg.queue_free()
		await _frames(2)
	world.show_patrol(false,Vector2.ZERO,0,Vector3.ZERO)
	world.show_garage_shadow(false,Vector2.ZERO,0)
	var mates := ClassmatesView.new()
	world.add_child(mates)
	var person := Node3D.new()
	person.position = player.position+Vector3(0,0,-1)
	mates.add_child(person)
	mates.figures = [{"node":person}]
	var cg := DeathCG.new()
	app.add_child(cg)
	cg.begin_live("san",player,world,app.ui,5)
	cg.update(4)
	check(not person.visible and world.visible, "SAN erasure affects actual classmates while leaving the classroom visible")
	cg.queue_free()
	await _frames(3)
	check(person.visible, "freeing a live death restores borrowed classmate visibility")
	var gaze := WindowGazeView.new()
	world.add_child(gaze)
	gaze.build(1)
	gaze.position = player.position+Vector3(0,0,-1)
	var gaze_transform := gaze.transform
	var mask := player.camera.cull_mask
	var layers := gaze.pupil.face.layers
	var overrides: Array[Material] = []
	for i in gaze.pupil.face.mesh.get_surface_count():
		overrides.append(gaze.pupil.face.get_surface_override_material(i))
	for action: String in ["natural","skip","delete"]:
		var view := DeathCG.new()
		app.add_child(view)
		view.begin_live("window_gaze",player,world,app.ui,6.2)
		view.update(3.2)
		var glass := (view.shots as DeathInPlace)._glass
		check(glass.visitor==gaze.pupil and glass.lens.cull_mask & gaze.pupil.face.layers!=0
			and player.camera.cull_mask & gaze.pupil.face.layers==0,
			"only the pane sees the original observer during the shot: "+action)
		var seen: WeakRef = weakref(glass.viewport)
		if action=="natural": view.tick(view.dur)
		elif action=="skip": view.finish()
		view.queue_free()
		await _frames(3)
		var intact := true
		for i in overrides.size():
			intact = intact and gaze.pupil.face.get_surface_override_material(i)==overrides[i]
		check(seen.get_ref()==null and intact and gaze.pupil.face.layers==layers and player.camera.cull_mask==mask
			and gaze.transform.is_equal_approx(gaze_transform),"release the pane, lights, cornea and camera layers on "+action)
	cg = DeathCG.new()
	app.add_child(cg)
	cg.begin_live("window_gaze",player,world,app.ui,5.2)
	cg.update(3)
	check(cg.shots._gaze==gaze and not cg.shots.p.has("head") and gaze.transform==gaze_transform, "the real window figure remains on its original side of the glass")
	cg.finish()
	cg.begin("patrol",player,world,app.ui,4.8)
	check(not cg.live_scene and not world.visible and not cg.shots is DeathInPlace, "reusing a live instance for a replay restores isolated presentation mode")
	check(cg.shots.p.get("man") is OtherworldFigure, "the archive uses the same patroller as the live campus")
	cg.finish()
	cg.character = "qiao"
	for id: String in ["twin", "mirror"]:
		cg.begin(id,player,world,app.ui,4.8)
		cg.update(3.5)
		var likeness := cg.shots.p.get("two" if id == "twin" else "refl") as StudentAvatar
		check(likeness != null and likeness.character == "qiao" and likeness.animation.current_animation == "walk",
			"the archive also animates the selected student's double: " + id)
		cg.finish()
	cg.queue_free()
	app.return_to_menu()
	app.queue_free()
	await _frames(3)
	root.size = original_size
	CampusData.clear_caches()
