extends RefCounted
## All coordinates relative to the gate's white line. Eye height includes
## the small stone step at the boundary and three distinct foot plants.
const READER_VIEW := Vector3(.939,1.479,-.791)
const AIM := Vector3(.135,1.123,-1.121)
const TURN := 4.5
const STILL := 5.7
const STOPS := 9.5
const FEET := [2.542,3.326,4.11]


# Integral of a smoothstep. Accelerating and stopping never reverse the
# direction of travel at either end of the pedestrian passage.
static func _ramp(t: float, start: float, end: float) -> float:
	var u := clampf((t-start)/(end-start),0.,1.)
	return (end-start)*u*u*u*(1.-.5*u)+maxf(t-end,0.)


static func eye(t: float, movement: float) -> Vector3:
	var out := smoothstep(1.397,2.214,t)
	var from := READER_VIEW.lerp(Vector3(.887,1.553,-.018),out)
	var distance := _ramp(t,1.827,2.315)-_ramp(t,3.966,4.491)
	from.x -= 1.92*distance
	var retreat := smoothstep(5.831,STOPS,t)
	from.x -= retreat*.862
	from.z += .143*smoothstep(4.227,5.66,t)+retreat*.276
	var up := smoothstep(3.218,3.597,t)-smoothstep(4.006,4.408,t)
	from.y += up*.109-.039*retreat
	if movement>0.:
		var sway := .0
		var height := .0
		for i in FEET.size():
			var elapsed: float = t-FEET[i]
			sway += (-.038 if i%2==0 else .038)*(1.-smoothstep(.0,.62,absf(elapsed)))
			height += .016*(1.-smoothstep(.0,.34,absf(elapsed+.257)))-.024*(1.-smoothstep(.0,.24,absf(elapsed)))
		var inhale := smoothstep(.06,.94,t)*(1.-smoothstep(1.26,1.838,t))
		from += Vector3(-.061*inhale,height-.009*inhale,sway+.027*inhale)*movement
	return from


static func direction(t: float) -> Vector3:
	var raise := smoothstep(1.426,2.235,t)
	var angle := PI*(1.-smoothstep(TURN,STILL,t))
	var glance := smoothstep(1.88,2.865,t)-smoothstep(3.491,4.431,t)
	var turn := smoothstep(4.48,5.79,t)
	var pitch := lerpf(-.131,-.028,smoothstep(2.026,3.179,t))-.038*glance
	var look_up := smoothstep(6.634,7.409,t)*(1.-smoothstep(8.349,9.367,t))
	pitch += .235*look_up-.094*turn
	var side := .127*glance+turn*lerpf(.078,.141,smoothstep(5.945,STOPS,t))+.231*look_up
	var target := Vector3(cos(angle-side),pitch,-sin(angle-side)).normalized()
	return (AIM-READER_VIEW).normalized().slerp(target,raise)
