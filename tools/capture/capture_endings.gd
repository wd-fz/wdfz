extends "res://tools/capture/ending_capture.gd"
## The live west gate and the return to class. Uses an isolated slot,
## takes the real outdoor route and checks restoration on return.
## godot --path . --script res://tools/capture/capture_endings.gd
## -- --character=xu --compact    Landscape, steady, with flash reduction.
const MARKS := [
	["face-1-red-lamp",.583],["face-1-last-red",1.247],
	["face-2-green-lamp",1.319],["face-2-wings",1.841],
	["face-2-step",2.658],["face-2-traffic",3.812],["face-2-cycle",4.052],
	["face-3-turning",4.801],["face-3-watching",5.683],
	["face-3-gathering",6.655],["face-3-glance",7.035],
	["face-3-windows",7.889],["face-4-crowd",9.395],
	["face-4-mist",10.052],["face-4-gone",10.513],
	["face-5-desk",11.563],["face-5-classroom",13.21],["face-5-still",13.525],
]


func _route() -> String:
	return "WEST"


func _take(app: GameApp) -> bool:
	var gate := EndingCut.gate_scene(CampusData.campus(),"w")
	var at := gate+Vector3(RollcallCard.EXIT_OFFSET+20.,.225,-RollcallCard.EXIT_NORTH)*CampusGeometry.U2M
	var issue := app.travel("out",{"position":[at.x,at.y,at.z],"yaw":PI*.5,"pitch":-.12},false)
	if issue!="":
		push_error(issue)
		return false
	for i in 12: await process_frame
	if app.session.world_id!="out": return false
	var world: CampusWorld = app.router.world_instance()
	var reader := world.get_node_or_null("FixedProps/WestGateReader") as Node3D
	if reader==null: return false
	if not await _shot("face-0-before"): return false
	var previous := reader.visible
	var pose := app.player.camera.global_transform
	app._reach_ending("face")
	var cut := app._ending_cut
	if cut==null or not cut.on or cut.kind!="face": return false
	cut.set_process(false)
	for spec: Array in MARKS:
		var label: String = spec[0]
		var t: float = spec[1]
		cut.k = t/cut._dur
		cut._apply(cut.k)
		var lamp := cut._west.reader.signal_lamp.emission
		if label.begins_with("face-1-") and lamp!=Color("d23a2e"): return false
		if label.begins_with("face-2-") and lamp!=Color("61d693"): return false
		if reader.visible!=(previous and t>=cut._dur-RealityWake.SECONDS): return false
		if label=="face-3-windows" and not cut._west.windows.is_visible_in_tree(): return false
		if not await _shot(label): return false
		print("WEST ",label," t ",t," camera ",cut.cam.global_position," FOV ",cut.cam.fov)
	cut.end(false)
	for i in 4: await process_frame
	var restored := not cut.on and not paused and app.player.camera.current and reader.visible==previous
	if not restored or not app.player.camera.global_transform.is_equal_approx(pose): return false
	if not app.ui.ending_panel.visible or app.ui._card_memory!="face": return false
	return await _shot("face-6-card")
