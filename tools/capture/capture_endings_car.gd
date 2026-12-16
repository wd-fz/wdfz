extends "res://tools/capture/ending_capture.gd"
## The real starter, gate, playable road, successful ending and card.
## godot --path . --script res://tools/capture/capture_endings_car.gd
## -- --compact --character=xu     Low detail, reduced flash, no shake.
const Route := preload("res://tests/suites/integration.gd")
const INTRO := [
	["car-0-dark",.211],["car-1-lights",.678],["car-1-dip",.968],
	["car-1-figure",1.228],["car-1-gone",1.357],["car-2-lights-steady",2.8],
	["car-3-gate",4.5],["car-3-threshold",4.692],["car-3b-gate",6.5],
	["car-4-chase",8.5],["car-4-junction",8.941],
]
const AFTER := [
	["car-6-crossing",.124],["car-6-colour",1.276],["car-7-out",2.327],
	["car-7-mirror",2.772],["car-7-return",3.219],["car-7-still",3.647],
	["car-8-wheel",4.24],["car-8-fade",4.982],["car-8-hands",5.673],
	["car-9-desk",6.571],["car-9-class",7.345],["car-9-palm",8.479],
]


func _route() -> String:
	return "NORTH"


func _take(app: GameApp) -> bool:
	var route := Route.new(self)
	app.patrol().pat["safety"] = 999.
	app.items().add("key")
	var cars := app.garage()
	await route._stand_at_parked_car(app,cars.car_right_cell())
	# Prepare the correct bay and a reproducible route. Use the actual
	# key interaction and let the normal choice and ignition job finish.
	cars.debug_seed = 483913
	cars.roam["stage"] = "wait"
	cars.roam["waitT"] = 999.
	cars.roam["x"] = -1e6
	cars.roam["on"] = true
	app._campus_interact()
	for i in 2: await process_frame
	if not app.ui.choice_open(): return false
	app._choice_made(0)
	var world := app._campus_world()
	for i in 240:
		if is_instance_valid(app._ending_cut) and app._ending_cut.on: break
		app._garage_step(1./60.,world.layout,app.player.capture_pose())
	var intro := app._ending_cut
	if intro==null or not intro.on or intro.kind!="car" or not paused: return false
	var start: float = cars.chase.distance
	if not await _sample(intro,INTRO): return false
	if app.player.enabled or not paused or cars.chase.distance!=start: return false
	var outside := app._campus_world()
	if outside.scene_id!="out" or intro._ignition.driver.cab.hands._character!=_student: return false
	var slide := intro._rush.slider
	var panels := 0
	for node in slide._parts: panels += node.multimesh.instance_count
	if panels!=6: return false
	var batches := slide._parts.duplicate()
	var rest := slide._closed.duplicate()
	# Input still goes through GameApp. Step it at 60 Hz between
	# renders, as in the integration test, until the road settles.
	app.set_physics_process(false)
	intro.end(false)
	for i in batches.size():
		if batches[i].transform!=rest[i]: return false
	if not app.driving() or paused or not app._drive_view.camera.current or outside.visible: return false
	route._drive_app_until(app,400,-1,true)
	if not app.driving() or cars.chase.distance<=start: return false
	print("NORTH driving ",cars.chase.distance," metres")
	for i in 4: await process_frame
	if not await _shot("car-5-highway"): return false
	route._drive_app_until(app,6000)
	var tail := app._ending_cut
	if tail==null or not tail.on or tail.kind!="car_tail" or app._drive_view!=null or app.driving(): return false
	if tail._tail.cabin.cab.hands._character!=_student or not await _sample(tail,AFTER): return false
	tail.end(false)
	for i in 4: await process_frame
	var restored := not tail.on and not paused and app.player.camera.current and outside.visible
	if not restored or not app.ui.ending_panel.visible or app.ui._card_memory!="car" or app.story().ended!="car":
		return false
	# Include the whole line even at fixed frame rates.
	var characters := app.ui._ending_text.text.length()+app.ui._ending_evidence.text.length()
	app.ui._type_ending(characters*.035+.51)
	for i in 2: await process_frame
	if app.ui._ending_text.visible_characters<app.ui._ending_text.text.length(): return false
	return await _shot("car-10-card")


func _sample(cut: EndingCut, marks: Array) -> bool:
	cut.set_process(false)
	for mark: Array in marks:
		var t: float = mark[1]
		cut.k = t/cut._dur
		cut._apply(cut.k)
		# Give the small reflection viewports a complete render.
		await process_frame
		if not await _shot(mark[0]): return false
		if not cut.cam.current or not cut.on: return false
		print("NORTH ",mark[0]," t ",t," camera ",cut.cam.global_position," FOV ",cut.cam.fov)
	return true
