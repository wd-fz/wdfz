extends "res://tools/capture/ending_capture.gd"
## Godot --windowed --path . --script res://tools/capture/capture_portal_device.gd
## -- --compact uses the quiet, wide-screen preset.
const FRAMES := [
	["portal-1-charge",1.72], ["portal-2-open",3.31], ["portal-3-enter",9.36],
	["portal-4-through",9.98], ["portal-5-exit",10.68], ["portal-6-wake",13.44]
]


func _route() -> String:
	return "PORTAL"


func _take(app: GameApp) -> bool:
	_folder = "res://build/previews/portal/"
	if _compact or _student!=StudentCast.DEFAULT:
		_folder = _folder.path_join(_student+("-compact" if _compact else ""))
	if DirAccess.make_dir_recursive_absolute(_folder)!=OK: return false
	var spot := PortalDevice.bench_spot(CampusData.layout("lab1"))
	var error := app.travel("lab1", {"position": [spot.x, 0.05, spot.y + 3.0], "yaw": 0.0, "pitch": 0.0}, false)
	if not error.is_empty(): return false
	for i in 8: await process_frame
	var fac := app.facilities()
	var lab := app._campus_world()
	if fac==null or lab==null or lab.scene_id!="lab1": return false
	app.patrol().pat["safety"] = 999.
	for spec: Array in [["live-1-base", false, false], ["live-2-ready", true, false], ["live-3-open", true, true]]:
		fac.portal["sketch"] = bool(spec[1])
		fac.portal["open"] = bool(spec[2])
		app._facility_step()
		var expected := "open" if spec[2] else ("ready" if spec[1] else "base")
		if not is_instance_valid(lab._portal_dev) or lab._portal_dev.state!=expected: return false
		if not await _shot(String(spec[0])): return false
	app._reach_ending("portal")
	var cut: EndingCut = app._ending_cut
	if not is_instance_valid(cut) or cut._root.get_parent()!=lab: return false
	cut.set_process(false)
	for spec: Array in FRAMES:
		cut.k = float(spec[1])/cut._dur
		cut._apply(cut.k)
		if not await _shot(String(spec[0])): return false
	cut.cancel()
	return lab.portal_shown() and app.player.camera.current
