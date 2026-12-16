extends RefCounted
## Two-foot, distance-based running cycle on the actual student rig.
## The feet land on fixed points in the gate's reference frame. Solve
## the legs from those contacts, including the short raised threshold.
const Limb := preload("res://game/presentation/cinematics/cut_limb.gd")
const Street := preload("res://game/presentation/cinematics/north_avenue.gd")
const ROWS := [1.927,3.621,5.643,7.614,9.785,11.912]
const PERIOD := 1.641
const STANCE := .326
const HEIGHT := .1
const HALF_SILL := .8
const ACCEL := .023
var rig: Skeleton3D
var body: OtherworldFigure
var scale := 1.
var stamp := 0.
var index := 0
var bones: Dictionary[String,int] = {}
var hips := -1
var ankles: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var pitch := Vector2.ZERO
var feet: Array[PackedInt32Array] = []
var lift := .0
var length := .0
var _ankle_y := .0
var _offset := .0


func _init(actor: OtherworldFigure, number: int) -> void:
	body = actor
	index = number
	scale = 1.053+.051*sin(index*2.748)
	body.scale = Vector3.ONE*scale
	rig = actor.find_child("Skeleton3D",true,false) as Skeleton3D
	_offset = .156+.186*index
	if rig==null: return
	for i in rig.get_bone_count(): bones[rig.get_bone_name(i)] = i
	hips = rig.find_bone("Hips")
	feet = [Limb.leg(rig,"L"),Limb.leg(rig,"R")]
	var leg := feet[0]
	length = rig.get_bone_rest(leg[1]).origin.length()+rig.get_bone_rest(leg[2]).origin.length()
	_ankle_y = rig.get_bone_global_rest(leg[2]).origin.y


static func _speed(i: int) -> float:
	return 3.034+.082*sin(i*1.147)


static func travel(u: float, i: int) -> float:
	return u*(_speed(i)+ACCEL*u)


static func mark(u: float, i: int) -> Vector3:
	var row := i>>1
	var side := -1. if i%2==0 else 1.
	var x := side*(.591+.762*(row%3)+.272*float(row>2))
	var z := float(ROWS[row])+(i%2)*.478-travel(u,i)
	x += .137*sin(i*1.391+u*.96)
	x *= 1.-.18*smoothstep(.0,2.64,-z)
	return Vector3(x,Street.GROUND+.002,z)


static func floor_y(z: float) -> float:
	if absf(z)<HALF_SILL: return HEIGHT
	return .007 if z>0. else Street.GROUND


func cycle(u: float) -> float:
	return travel(u,index)/(PERIOD*scale)+_offset


func _contact(turn: float, side: int) -> Vector3:
	# Invert s = v*t + a*t*t, even for a stride already in progress
	# when the camera comes out of black.
	var s := (turn-.5*side-_offset)*PERIOD*scale
	var speed := _speed(index)
	var u := 2.*s/(speed+sqrt(speed*speed+4.*ACCEL*s))
	var p := mark(u,index)
	p.x += (.094 if side==0 else -.094)*scale
	p.z -= .207*scale
	# A foot can straddle the seam. Both ends of the outsole must
	# clear the higher surface until the next toe-off.
	p.y = maxf(floor_y(p.z-.203*scale),floor_y(p.z+.062*scale))+.003
	return p


func _foot(side: int, turn: float) -> void:
	var phase := fposmod(turn,1.)
	var anchor := _contact(floorf(turn),side)
	var goal := anchor
	var tip := smoothstep(.191,.474,phase)*.758
	if phase>STANCE:
		var next := _contact(floorf(turn)+1.,side)
		var flight := (phase-STANCE)/(1.-STANCE)
		var pass_by := smoothstep(.033,.942,flight)
		goal = anchor.lerp(next,pass_by)
		var arch: float = pow(maxf(0.,sin(PI*flight)),1.265)
		goal.y += (.192+.078*float(next.y!=anchor.y))*arch*(1.28-.67*flight)*scale
		tip *= 1.-smoothstep(.342,.834,flight)
	# Roll off the toe after support. The toe stays on its mark while
	# the heel starts to lift, instead of swinging through the ground.
	var toe := Vector3(0.,-_ankle_y,-.18)
	goal += scale*(toe-Basis(Vector3.RIGHT,-tip)*toe+Vector3.UP*_ankle_y)
	ankles[side] = (goal-body.position)/scale
	pitch[side] = -tip


func sample(u: float, eye: Vector3) -> void:
	body.position = mark(u,index)
	stamp = cycle(u)
	FigureGait.sample_clip(body.animation,"walk",stamp*.98)
	if rig==null or hips<0: return
	var phase := TAU*stamp
	var swing := cos(phase)
	var twist := cos(phase-.32)
	var last := floori(2.*stamp)
	var lower := _contact(ceilf(.5*last),last%2).y
	var next := _contact(ceilf(.5*(last+1)),(last+1)%2).y
	# Keep the hips over the supporting foot. Delay the rise until
	# push-off and bend early when stepping down to the road.
	var progress := fposmod(2.*stamp,1.)
	var shift := smoothstep(.521,1.,progress) if next>lower else smoothstep(.0,.586,progress)
	var tread := lerpf(lower,next,shift)
	lift = (tread-body.position.y)/scale
	rig.reset_bone_pose(hips)
	_angle("Hips",Vector3(2.21,5.843*twist,-1.932*sin(phase)))
	var pelvis := Vector3(.014*cos(phase-.734),.832+lift+.022*cos(phase*2.-4.101),0.)
	for side in 2:
		_foot(side,stamp+side*.5)
		var upper := rig.get_bone_rest(feet[side][0]).origin
		var start := rig.get_bone_pose_rotation(hips)*upper
		var delta := ankles[side]-pelvis-start
		var limit := sqrt(maxf(.0,length*length-delta.x*delta.x-delta.z*delta.z))
		var high := ankles[side].y-start.y+limit-.004
		var ease := maxf(.0,.058-absf(pelvis.y-high))
		pelvis.y = minf(pelvis.y,high)-ease*ease/(4.*.058)
	rig.set_bone_pose_position(hips,pelvis)
	for side in 2:
		var sign_x := 1. if side==0 else -1.
		var chain := feet[side]
		Limb.reset(rig,chain)
		Limb.reach(rig,chain[0],chain[1],chain[2],ankles[side],
			Vector3(sign_x*.071,0.,-1.),Basis(Vector3.RIGHT,pitch[side]))
		var limb := "L" if side==0 else "R"
		var pump := sign_x*cos(phase+.131)
		_angle("Arm"+limb,Vector3(-4.12-39.22*pump,-4.321*pump,sign_x*(6.138+1.465*pump)))
		_angle("Elbow"+limb,Vector3(72.308-9.62*pump,sign_x*9.343,-sign_x*8.05))
		_angle("Fingers"+limb,Vector3(32.16,0.,0.))
	_angle("Spine",Vector3(-11.357+1.441*cos(phase*2.),-8.148*twist,2.48*sin(phase)))
	_angle("Chest",Vector3(-5.082,-5.47*twist,1.785*sin(phase)))
	var gaze := body.position-eye
	_angle("Head",Vector3(13.685+1.632*sin(index),rad_to_deg(atan2(gaze.x,gaze.z))+5.41*swing,
		3.437*cos(index)))


func _angle(bone: String, degrees: Vector3) -> void:
	rig.set_bone_pose_rotation(bones[bone],Quaternion.from_euler(degrees*PI/180.))
