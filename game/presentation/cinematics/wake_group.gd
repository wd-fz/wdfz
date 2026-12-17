extends RefCounted
## Small, asynchronous motions in the row ahead. Resample the base
## clips before touching the upper body so no changes accumulate.
const Speaker := preload("res://game/presentation/cinematics/wake_speaker.gd")
const Roster := preload("res://game/presentation/cinematics/wake_roster.gd")
const Drill := preload("res://game/presentation/cinematics/cut_drill.gd")
const Limb := preload("res://game/presentation/cinematics/cut_limb.gd")
var row: Array[Drill.Pupil] = []
var caller: Drill.Pupil
var speaker: Speaker
var roster: Roster


func add(pupil: StudentAvatar) -> void:
	row.append(Drill.Pupil.new(pupil,pupil.animation))


func lead(reader: Speaker, roll_call: bool) -> void:
	speaker = reader
	caller = Drill.Pupil.new(reader,reader.animation)
	if roll_call: roster = Roster.new(reader)


func sample(t: float) -> void:
	for i in row.size():
		var pupil := row[i]
		if pupil.rig==null: continue
		var phase := t+i*.817
		var inhale := sin(phase*1.79)
		var look := smoothstep(.93,2.12,t+i*.179)
		var glance := .23*look if i%3==0 else -.071*cos(phase)
		_reset(pupil,"sit",phase)
		pupil.twist("Spine",Vector3(-.116-.035*cos(i)+inhale*.021,0.,.017*inhale))
		pupil.twist("Chest",Vector3(-.065+.019*inhale,glance*.31,.018*sin(phase)))
		pupil.twist("Neck",Vector3(.033*inhale,glance*.46,0.))
		pupil.twist("Head",Vector3(-.088+.124*look,glance,-.047*cos(phase)))
		_rest(pupil,"R",-1.,phase,i%3!=1)
		_rest(pupil,"L",1.,phase,i%3!=0)
	if caller==null or caller.rig==null: return
	if roster!=null: _read(t)
	else: _beckon(t)
	speaker.pronounce(t)


func _reset(pupil: Drill.Pupil, action: String, t: float) -> void:
	for joint in pupil.joints.values(): pupil.rig.reset_bone_pose(joint)
	FigureGait.sample_clip(pupil.clip,action,t)


func _rest(pupil: Drill.Pupil, side: String, s: float, t: float, above: bool) -> void:
	var arm: int = pupil.joints.get("Arm"+side,-1)
	var hinge: int = pupil.joints.get("Elbow"+side,-1)
	var wrist: int = pupil.joints.get("Hand"+side,-1)
	if mini(arm,mini(hinge,wrist))<0: return
	var scale_y := pupil.rig.global_basis.y.length()
	var target := Vector3(.117*s,.803,-.378-.011*sin(t+1.73*s))
	var axes := Basis(Vector3.UP,s*.301)*Basis(Vector3.RIGHT,1.541)
	var pole := Vector3(s,-.074,.132)
	if not above:
		target = Vector3(.119*s,.581,-.163)
		axes = Basis(Vector3.UP,s*.54)*Basis(Vector3.RIGHT,1.378)
		pole = Vector3(s*.2,-.61,.51)
	Limb.reach(pupil.rig,arm,hinge,wrist,target/scale_y,pole,axes)


func _read(t: float) -> void:
	_reset(caller,"read",t)
	var name := smoothstep(.942,1.593,t)-smoothstep(2.361,2.998,t)
	caller.twist("Neck",Vector3(.102*name,.049*name,0.))
	caller.twist("Head",Vector3(.199*name-.029*sin(t*7.3),-.082*name,-.04*name))
	roster.sample(caller,t,name)
	speaker.set_blink(1.-smoothstep(0.,.104,absf(t-2.277)))


func _beckon(t: float) -> void:
	_reset(caller,"idle",t)
	var raise := smoothstep(1.026,1.718,t)-smoothstep(2.343,2.951,t)
	var nod := smoothstep(1.848,2.114,t)-smoothstep(2.114,2.483,t)
	caller.twist("Spine",Vector3(-.062*raise,.084*raise,0.))
	caller.twist("Head",Vector3(-.081-.137*nod,-.079*raise,.091*raise))
	speaker.set_blink(1.-smoothstep(.0,.113,absf(t-2.087)))
	var sweep := .041*sin(12.5*(t-1.66))
	var greeting := Vector3(-.245+sweep,1.391,-.304)
	var palm := Basis(Vector3.FORWARD,-.112+sweep*4.3)*Basis(Vector3.UP,1.473)*Basis(Vector3.RIGHT,PI)
	speaker.reach("R",greeting,palm,raise)
