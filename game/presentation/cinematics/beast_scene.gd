class_name BeastScene
extends Node3D
## Live nine-second path from cutscene.js CUT_DEF.beast. The player state is never
## used as an animation target; all motion belongs to the ending camera and props.

const Detail := preload("res://game/presentation/cinematics/cut_detail.gd")
var pool: OmniLight3D
var spill: OmniLight3D
var footprint: MultiMesh
var room: Dictionary
var figure: OtherworldFigure
var light: MeshInstance3D


static func cell(r: Dictionary, c: float, row: float) -> Vector3:
	var p := CampusGeometry.to_scene(r,Vector2(float(r["ox"])+(c+.5)*float(r["tw"]),float(r["oy"])+(row+.5)*float(r["th"])))
	return Vector3(p.x,0,p.y)


static func frame(k: float, r: Dictionary, shake: bool) -> Dictionary:
	var a := cell(r,59.5,16.6)
	var s := cell(r,59,18.6)
	var door := cell(r,57,19.3)
	var end := cell(r,30,19.3)
	var cam0 := cell(r,60.75,19.12)
	var f: Vector3
	if k < .36:
		f = a.lerp(s,OpeningCut.phase(k,.16,.3))
	elif k < .5:
		f = s.lerp(door,OpeningCut.phase(k,.36,.5))
	else:
		f = door.lerp(end,OpeningCut.phase(k,.5,.88))
	f.y = absf(sin(k*40))*.05 if k>.36 and k<.88 else 0.0
	var from := cam0.lerp(door+Vector3(.6,0,0),OpeningCut.phase(k,.42,.58)) if k<.58 else Vector3(lerpf(door.x+.6,minf(door.x+.6,f.x+3.2),OpeningCut.phase(k,.58,1)),0,door.z)
	from.z -= .47*OpeningCut.phase(k,.19,.31)*(1.-OpeningCut.phase(k,.36,.5))
	from.y = 1.6+(sin(k*44)*.04 if shake and k>.42 and k<.9 else 0.0)
	return {"figure":f,"from":from,"to":Vector3(f.x,1.4,f.z),"walk_to":Vector3(end.x,0,door.z if k<.5 else end.z),
		"visible":k>.16,"light":.45*OpeningCut.phase(k,0,.18)*(1-OpeningCut.phase(k,.3,.42)),
		"normal":OpeningCut.phase(k,.5,.95),"fade":(k-.92)/.08 if k>.92 else 0.0}


func begin(r: Dictionary) -> void:
	room = r
	figure = OtherworldFigure.make("person")
	add_child(figure)
	light = MeshInstance3D.new()
	var plane := QuadMesh.new()
	plane.size = Vector2(.9,2.1)
	light.mesh = plane
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = Color("#f2ead2")
	RenderMaterials.set_override(light, material)
	light.position = cell(room,59.5,16.6)+Vector3(0,1.05,.42)
	add_child(light)
	var frame_kit := Detail.Parts.new()
	for side: float in [-1.,1.]:
		frame_kit.part(Vector3(side*.47,1.075,0),Vector3(.045,2.15,.075),Detail.STEEL)
		frame_kit.part(Vector3(0,2.152,.012*side),Vector3(.997,.051,.042),Detail.INK)
		for y in [.28,1.74]:
			frame_kit.part(Vector3(side*.45,y,.05),Vector3(.057,.15,.026),Detail.BRASS)
	frame_kit.part(Vector3(0,.015,.03),Vector3(1.02,.028,.131),Detail.STEEL)
	var opening := light.position-Vector3.UP*1.05
	Detail.mount(self,frame_kit,"Jamb",false,.18).position = opening
	pool = Detail.point(self,opening+Vector3(.0,1.42,.78),Color("ffe4af"),3.8,1.67)
	spill = Detail.point(self,opening,Color("abcde3"),3.25,.72)
	footprint = Detail.contacts(self,1)


func apply(k: float, camera: Camera3D, shake: bool) -> Dictionary:
	var state := frame(k,room,shake)
	figure.position = state["figure"]
	figure.position.y = 0.0
	figure.visible = state["visible"]
	pool.light_energy = state["light"]*4.
	spill.position = figure.position+Vector3(.58,1.63,.36)
	spill.light_energy = .36+.57*smoothstep(.35,.61,k)
	Detail.shadow(footprint,0,figure.position+Vector3.UP*.017,.65,1.16,.85 if figure.visible else 0.,1.)
	if figure.visible:
		var moving := (k > .16 and k < .3) or (k > .36 and k < .88)
		FigureGait.sample_clip(figure.animation, "walk" if moving else "idle", k * 9.0)
	var facing := to_global(state["from"] if k<.36 else state["walk_to"])
	facing.y = figure.global_position.y
	if facing.distance_to(figure.global_position)>.001:
		figure.look_at(facing,Vector3.UP)
	light.visible = k<.42
	var material := light.material_override as StandardMaterial3D
	material.albedo_color.a = state["light"]
	camera.global_position = to_global(state["from"])
	camera.look_at(to_global(state["to"]),Vector3.UP)
	camera.fov = 54.+7.*smoothstep(.21,.29,k)-13.*smoothstep(.51,.74,k)
	return state
