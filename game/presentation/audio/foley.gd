class_name Foley
extends RefCounted
## Hands, clothes, furniture and machines. A gesture names its own sound. Everything else is heard by
## watching what changed since the last look (a torch, a locker, a lift), so one player alone and
## players on a network hear the same things. Answers are [id, options]; no rule is touched.

## What a thing in the hand is made of; anything unlisted is a hard case.
const STUFF := {
	"paper": ["notebook", "atlas", "map", "memo", "leave", "paper", "hw", "seal", "receipt", "seat_card",
		"notice1", "notice2", "notice3", "notice4", "notice_fake"],
	"metal": ["key", "roomkey", "archivekey", "broadcastkey", "coin", "coil", "small_knife", "top", "watch"],
	"glass": ["lens", "vial", "broadcastfuse", "goggles"],
	"cloth": ["brolly", "coat", InventoryModule.STANDARD_PACK, InventoryModule.LARGE_PACK],
	"wrap": ["pill", "elixir", "snack", "medkit"]}
const GESTURES := {"keyboard": "foley.keyboard", "usb": "foley.usb", "key": "foley.key", "pill": "foley.pill", "snack": "foley.snack",
	"medkit": "foley.medkit", "watch": "foley.watch", "map": "foley.paper", "radio": "foley.radio", "phone_tap": "foley.phoneTap",
	"cover": "take.cloth"}
## [when it becomes true, when it stops being true]
const TURNS := {
	"torch": ["foley.torchOn", "foley.torchOff"],
	"brolly": ["foley.brollyOpen", "foley.brollyClose"],
	"coat": ["take.cloth", "drop.cloth"],
	"hidden": ["foley.lockerIn", "foley.lockerOut"],
	"seated": ["foley.sit", "foley.stand"],
	"bag": ["foley.bag", "take.cloth"],
	"phone": ["take.hard", ""],
	"search": ["", "foley.drawerShut"],
	"trying": ["car.doorOpen", "car.doorShut"]}
## A handle that goes down and a bolt that stays: right in front of whoever tried it.
const LOCKED := ["foley.locked", {"bearing": 0.0, "metres": 1.2}]
const RUMMAGE_SEC := 1.5
## A search is 0.8 s: the drawer runs out, then the hand goes in.
const REACH_SEC := 0.35

var _was: Dictionary = {}
var _lift: Dictionary = {}
var _rummage := 0.0


static func stuff(item: String) -> String:
	for kind: String in STUFF:
		if item in STUFF[kind]: return kind
	return "hard"


## A gesture of the hands. `contact` is what it touches (the rules' own report), `at` where, if known.
static func hand(action: String, item: String, contact: Dictionary, at: Vector3 = Vector3.INF) -> Array:
	var where := {"pos": at, "world_pos": true, "unit": 3.0} if at.is_finite() else {}
	match action:
		"pickup": return [["take." + stuff(item), where.merged({"at": 0.33})]]
		"drop": return [["drop." + stuff(item), where.merged({"at": 0.46})]]
		"door", "drawer":
			var shut := bool(contact.get("shut", false)) or (contact.has("door") and not bool(contact["door"]["open"]))
			if action == "drawer": return [["foley.drawerShut" if shut else "foley.drawer", where]]
			return [["foley.doorClose" if shut else "foley.doorOpen", where]]
		"key":
			if contact.has("door"): return [["foley.key", {"k": 0.6}], ["foley.lockTurn", where.merged({"at": 0.35})], ["foley.doorOpen", where.merged({"at": 0.95})]]
		"card":
			if stuff(item) == "paper": return [["foley.paper", {}]]
			return [["foley.card", where] if not contact.is_empty() else ["take.hard", {}]]
	return [[GESTURES[action], where]] if GESTURES.has(action) else []


## `now` is what can be seen of the player; "run" names the game, so a loaded one starts silent.
func turns(now: Dictionary, delta: float) -> Array:
	var out: Array = []
	if now.get("run") == _was.get("run", null) and not _was.is_empty():
		for what: String in TURNS:
			if bool(now.get(what, false)) == bool(_was.get(what, false)): continue
			var id: String = TURNS[what][0 if bool(now.get(what, false)) else 1]
			# A light that dies has no switch to click.
			if id == "foley.torchOff" and float(now.get("cell", 1.0)) <= 0.0: continue
			if not id.is_empty(): out.append([id, {}])
		# −1 is no torch at all: finding one is not changing its cells.
		if float(_was.get("cell", -1.0)) >= 0.0 and float(now.get("cell", -1.0)) > float(_was["cell"]) + 1.0: out.append(["foley.battery", {}])
		if bool(now.get("search", false)):
			_rummage = _rummage + delta if bool(_was.get("search", false)) else RUMMAGE_SEC - REACH_SEC
			if _rummage >= RUMMAGE_SEC:
				_rummage = 0.0
				out.append(["foley.search", {}])
		else:
			_rummage = 0.0
	_was = now
	return out


## The lift this floor or this car belongs to: buttons, the bell, the leaves and the ride.
func lift(module: ElevatorModule, room_id: String) -> Array:
	var host := ""
	for h: String in ElevatorModule.HOSTS:
		if room_id == "lift_" + h or (room_id.begins_with(h) and room_id.trim_prefix(h).is_valid_int()): host = h
	if module == null or host.is_empty() or not module.lifts.has(host):
		_lift = {}
		return []
	var state: Dictionary = module.lifts[host]
	var ride: Dictionary = module.ride if module.ride.get("host") == host else {}
	var floor_no := room_id.trim_prefix(host).to_int() if not room_id.begins_with("lift_") else int(state["floor"])
	var now := {"host": host, "phase": state["phase"], "dir": int(state["dir"]), "here": int(state["floor"]) == floor_no,
		"called": state["phase"] == "waiting" and int(state["target"]) == floor_no, "riding": ride.get("phase") == "moving", "chosen": ride.get("pending") != null}
	var was := _lift
	_lift = now
	if was.is_empty() or was["host"] != host: return []
	var out: Array = []
	var where := {}
	var doors := module.door_rects(room_id)
	if not doors.is_empty():
		var at := doors[0].get_center()
		where = {"pos": Vector3(at.x, 1.2, at.y), "unit": 3.0}
	if (now["called"] and not was["called"]) or (now["chosen"] and not was["chosen"]) or (now["riding"] and not was["riding"] and not was["chosen"]):
		out.append(["lift.button", where if now["called"] else {}])
	if (was["called"] and now["phase"] == "idle" and now["here"]) or (was["riding"] and not now["riding"]):
		out.append(["lift.ding", where])
	if now["here"] and now["dir"] != was["dir"] and now["dir"] != 0:
		out.append(["lift.doors" if now["dir"] > 0 else "lift.doorsClose", where.merged({"owner": "lift.doors"})])
	return out


func riding() -> bool:
	return bool(_lift.get("riding", false))


## The next look only remembers. After a death, a load or a cutscene.
func forget() -> void:
	_was = {}
	_lift = {}
	_rummage = 0.0
