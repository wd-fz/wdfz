extends RefCounted
## The gust turns a loose canopy inside out. Scrubbing uses the cut clock
## for the rotation, cloth deformation and every snowflake.
const Flurry := preload("res://game/presentation/cinematics/cut_flurry.gd")
const SILK := preload("res://game/presentation/cinematics/canopy.gdshader")
var storm: Flurry
var canopy: MeshInstance3D
var silk := ShaderMaterial.new()
var fold := 0.0
var pitch := 0.0
var _motion := 1.0


func _init(parent: Node3D, stage: DeathStage) -> void:
	_motion = stage.shk
	storm = Flurry.new(parent, stage)
	silk.shader = SILK
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segments := 48 if stage.low_detail else 96
	var rings := 8 if stage.low_detail else 16
	for i in rings + 1:
		var radius := float(i) / rings
		for j in segments + 1:
			var turn := float(j) / segments
			var p := Vector2.from_angle(TAU * turn) * radius
			surface.set_uv(Vector2(8.0 * turn, radius))
			surface.add_vertex(Vector3(p.x, p.y, 0))
			if i == 0 or j == 0: continue
			var a := i * (segments + 1) + j
			for index: int in [a, a-1, a-segments-1, a-1, a-segments-2, a-segments-1]:
				surface.add_index(index)
	canopy = stage.mesh(surface.commit(), silk, 0, 0, 1, parent)
	canopy.name = "InvertedCanopy"
	canopy.custom_aabb = AABB(Vector3(-1,-1,-.6), Vector3(2,2,1.2))
	var socket := CylinderMesh.new()
	socket.top_radius = .019
	socket.bottom_radius = .013
	socket.height = .094
	socket.radial_segments = 10
	var stud := stage.mesh(socket, stage._mat_lit(Color("5d6268"), -1, false, .32), 0, 0, -.043, canopy)
	stud.rotation.x = PI * .5
	stage.torus(.03, .005, stage._mat_lit(Color("b39a72")), 0, 0, -.012, canopy).rotation.x = PI * .5
	sample(0.0)


func sample(t: float) -> void:
	var seconds := t * 5.6
	var rise := smoothstep(.02, .44, t)
	var rush := smoothstep(.42, .85, t)
	fold = smoothstep(.36, .58, t)
	var sway := _motion * (1.0 - rush)
	canopy.position = Vector3(lerpf(-.94, .025, rise) + .12 * sin(6.4 * seconds) * sway,
		lerpf(.96, .095, rise) - .104 * rush, lerpf(2.16, .21, rush) - .26 * sin(PI * rise))
	canopy.rotation = Vector3((1.0-rise) * .81, -.51 * (1.0-rush), .32 + 2.2 * rise + .53 * rush)
	silk.set_shader_parameter("fold", fold)
	silk.set_shader_parameter("seconds", seconds)
	silk.set_shader_parameter("darkness", smoothstep(.75, .98, t))
	pitch = .145 * sin(PI * rise) * _motion
	storm.sample(seconds, (1.0 - smoothstep(.57,.84,t)) * (.4 + .59 * rise), .7 + .3 * rise,
		smoothstep(.17, .94, t), .3 * (1.0 - rush))
