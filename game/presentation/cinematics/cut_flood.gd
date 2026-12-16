extends RefCounted
## The physical surface and the volume in front of the eye meet at one
## row of vertices. Positive Z runs away from the viewer on this stage.
const Sight := preload("res://game/presentation/cinematics/cut_sight.gd")
const WATER := preload("res://game/presentation/cinematics/flood_surface.gdshader")
const SPRAY := preload("res://game/presentation/cinematics/flood_spray.gdshader")
const LENS := preload("res://game/presentation/cinematics/rain_lens.gdshader")
const POOL := preload("res://game/presentation/cinematics/rain_pool.gdshader")
const FRONT := .398
const IMPACT := Vector2(.104,-.072)
var focus := Node3D.new()
var surface := MeshInstance3D.new()
var optics := MeshInstance3D.new()
var water := ShaderMaterial.new()
var lens := ShaderMaterial.new()
var puddle := ShaderMaterial.new()
var air: MultiMeshInstance3D
var rain: MultiMeshInstance3D
var splash: MultiMeshInstance3D
var last: MeshInstance3D
var pool: MeshInstance3D
var view: SubViewport
var waterline := 0.
var loss := .5
var coda := .86
var duration := 6.
var _slope := .76
var _half_width := 1.47
var _bend := 1.
var _low := false
var _light := false
var _speed := 1.
var _air := ShaderMaterial.new()
var _streak := ShaderMaterial.new()
var _pearl := ShaderMaterial.new()
var _bead := SphereMesh.new()
var _bubbles: Array[Vector4] = []
var _shower: Array[Vector4] = []


func _init(parent: Node3D, stage: DeathStage) -> void:
	_low = stage.low_detail
	_light = stage.reduced_flash
	_speed = .54 if _light else 1.
	_bend = float(stage.distortion)*.5*_speed
	duration = float(DeathSceneCatalog.SCENES.drown[2])
	for row: Array in DeathCueSheet.script_for("drown"):
		if row[1]=="death.drown": loss = row[0]
		if row[1]=="world.drip": coda = row[0]
	var screen := stage.cam.get_viewport().get_visible_rect().size
	var aspect := screen.x / maxf(screen.y,1.)
	_slope = tan(deg_to_rad(stage.cam.fov*.5))
	if stage.cam.keep_aspect==Camera3D.KEEP_WIDTH: _slope /= aspect
	_half_width = maxf(_slope*aspect*1.22,1.57)
	surface.name = "RisingWater"
	surface.mesh = _grid(43 if _low else 78,14 if _low else 32)
	water.shader = WATER
	water.render_priority = 1
	water.set_shader_parameter("bend",_bend)
	water.set_shader_parameter("swell",.52 if _light else 1.)
	water.set_shader_parameter("detail",float(not _low))
	surface.material_override = water
	surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	surface.custom_aabb = AABB(Vector3(-6.,-2.,0.),Vector3(12.,4.,3.))
	parent.add_child(surface)
	parent.add_child(focus)
	focus.position = Vector3(0,0,FRONT)
	_beads(parent,stage)
	_eyedrops(parent)
	sample(0.,0.)


func _grid(columns: int, rows: int) -> ArrayMesh:
	var grid := SurfaceTool.new()
	grid.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(-1,rows+1):
		var along := float(maxi(0,j))/rows
		var z := FRONT + along*along*1.77
		var v := along if j>=0 else -1.72
		for i in columns+1:
			var u := float(i)/columns
			var x := (u*2.-1.)*z*_half_width
			grid.set_uv(Vector2(u,v))
			grid.set_normal(Vector3.UP if j>=0 else Vector3.FORWARD)
			grid.add_vertex(Vector3(x,minf(0.,v),z))
			if j>=0 and i>0:
				var k := (j+1)*(columns+1)+i
				var back := k-columns-1
				for index in [k-1,back-1,k,k,back-1,back]: grid.add_index(index)
	return grid.commit()


func _eyedrops(parent: Node3D) -> void:
	var sheet := QuadMesh.new()
	sheet.size = Vector2.ONE*2.
	lens.shader = LENS
	lens.render_priority = 11
	lens.set_shader_parameter("bend",_bend)
	optics.mesh = sheet
	optics.material_override = lens
	optics.name = "RainOnLens"
	optics.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	optics.custom_aabb = AABB(Vector3(-3.,-3.,-3.),Vector3(6.,6.,6.))
	parent.add_child(optics)


func _beads(parent: Node3D, stage: DeathStage) -> void:
	_bead.radius = .5
	_bead.height = 1.
	_bead.radial_segments = 8 if _low else 14
	_bead.rings = 4 if _low else 7
	_air.shader = SPRAY
	_air.render_priority = 6
	air = stage.inst(_bead,_air,36 if _low else 76)
	air.name = "ExhaledAir"
	air.reparent(parent,false)
	var streak := QuadMesh.new()
	streak.flip_faces = true
	streak.size = Vector2.ONE
	_streak.shader = SPRAY
	_streak.render_priority = 4
	_streak.set_shader_parameter("rain",true)
	rain = stage.inst(streak,_streak,58 if _low else 156)
	rain.name = "RainStreaks"
	rain.reparent(parent,false)
	var rng := RandomNumberGenerator.new()
	rng.seed = 181107
	for i in air.multimesh.instance_count:
		var size := .004+.024*pow(rng.randf(),3.)
		var spread := .48 if i>=12 else .135
		_bubbles.append(Vector4(rng.randf_range(-spread,spread),rng.randf(),
			rng.randf_range(.23,.71),size))
	for i in rain.multimesh.instance_count:
		var z := rng.randf_range(.55,1.64)
		_shower.append(Vector4(rng.randf_range(-1.,1.)*z*_half_width,rng.randf(),z,
			rng.randf_range(.64,1.29)))


func sample(t: float, pitch: float) -> void:
	var clock := t*duration
	var submerge := smoothstep(loss-.09,loss+.13,t)
	# Centre the crossing on the muffled sound. The view continues to
	# sink after the last strip of air leaves the top of the frame.
	waterline = -.89*(1.-smoothstep(.013,loss+.224,t))
	var crossing := -.89*(1.-smoothstep(.013,loss+.224,loss))
	waterline -= crossing*smoothstep(.02,loss,t)
	waterline += .675*smoothstep(loss,.82,t)
	surface.position.y = waterline
	water.set_shader_parameter("horizon",.5+.5*tan(pitch)/_slope)
	water.set_shader_parameter("level",waterline)
	water.set_shader_parameter("seconds",clock*_speed)
	water.set_shader_parameter("deep",smoothstep(loss,.84,t))
	var amount := 1.-smoothstep(loss-.21,loss+.018,t)
	lens.set_shader_parameter("seconds",clock*_speed)
	lens.set_shader_parameter("amount",amount)
	optics.visible = amount>.001
	_streak.set_shader_parameter("strength",(.76 if _light else 1.)*(1.-submerge))
	_air.set_shader_parameter("strength",smoothstep(.29,loss,t))
	_fall(clock)
	_rise(clock)


func _fall(clock: float) -> void:
	var count := 0
	# Clip the trailing segment as well as the tip at the local wave.
	for item: Vector4 in _shower:
		var y := 1.26-fposmod(item.y*2.171+clock*item.w*4.08,2.171)
		var x := item.x+.15*y
		var length := .084*item.w
		var start := y+length
		var floor_y := _height(x,item.z,clock)
		var tip := maxf(y,floor_y)
		if tip>=start: continue
		var at := Vector3(x+.15*((start+tip)*.5-y),(start+tip)*.5,item.z)
		var shape := Basis(Vector3.BACK,-.1489)*Basis.from_scale(Vector3(.00196*item.w,start-tip,1.))
		rain.multimesh.set_instance_transform(count,Transform3D(shape,at))
		count += 1
	rain.multimesh.visible_instance_count = count
	rain.visible = count>0 and waterline<.41


func _height(x: float, z: float, seconds: float) -> float:
	var time := seconds*_speed
	var offset := .014*sin(x*8.7+z*6.32-time*3.1)
	offset += .008*sin(x*16.12-z*5.9+time*4.5)
	offset += .004*sin(z*23.7+x*27.8-time*4.1)
	return waterline+offset*(.52 if _light else 1.)


func _rise(clock: float) -> void:
	var count := 0
	for i in _bubbles.size():
		var bead := _bubbles[i]
		var size := bead.w
		var y := -.69 + fposmod(bead.y*1.74+clock*(.34+size*21.),1.74)
		if i<12:
			# A last breath breaks into a dozen uneven cells near the eye.
			var life := clock-(duration*loss+.205+i*.049)
			if life<0. or life>1.07: continue
			size = .013+bead.w*.94
			y = -.241 + .57*life + .48*life*life
		var x := bead.x+.033*sin(4.1*clock+i*2.397)+.012*sin(clock*8.6+i*.381)
		var height := _height(x,maxf(bead.z,FRONT),clock)
		var ratio := (height-y)/size
		if ratio<.02: continue
		var squash := .837+.087*sin(clock*7.+i)
		var scale := minf(1.,ratio*1.78)*size
		air.multimesh.set_instance_transform(count,Transform3D(
			Basis.from_scale(Vector3(1.,squash,1.)*scale),Vector3(x,y,bead.z)))
		count += 1
	air.multimesh.visible_instance_count = count
	air.visible = count>0 and clock>.29*duration


func outside(parent: Node3D, stage: DeathStage) -> void:
	pool = MeshInstance3D.new()
	pool.name = "RainPool"
	var water_sheet := PlaneMesh.new()
	water_sheet.size = Vector2(1.84,1.26)
	pool.mesh = water_sheet
	pool.position.y = .018
	puddle.shader = POOL
	puddle.set_shader_parameter("hit",IMPACT)
	puddle.set_shader_parameter("bend",_bend)
	pool.material_override = puddle
	pool.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(pool)
	_pearl.shader = SPRAY
	_pearl.render_priority = 5
	splash = stage.inst(_bead,_pearl,8 if _low else 15)
	splash.name = "Splash"
	splash.reparent(parent,false)
	last = MeshInstance3D.new()
	last.name = "LastDrop"
	last.mesh = _bead
	last.material_override = _pearl
	last.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(last)
	drip(0.)


func reflect_site(eye: Camera3D) -> void:
	if is_instance_valid(view): return
	var origin := pool.global_position+Vector3.UP*.075
	var direction := (pool.global_position-eye.global_position).bounce(Vector3.UP).normalized()
	var up := Vector3.UP if absf(direction.y)<.99 else Vector3.BACK
	var pose := Transform3D(Basis(),origin).looking_at(origin+direction,up)
	pool.layers = CampusLighting.CUT_LAYER
	splash.layers = CampusLighting.CUT_LAYER
	last.layers = CampusLighting.CUT_LAYER
	view = Sight.capture(pool.get_parent(),eye,pose,176 if _low else 352,81.,86.)
	view.name = "PoolReflection"
	puddle.set_shader_parameter("overhead",view.get_texture())
	puddle.set_shader_parameter("lens",pose.basis.inverse())
	puddle.set_shader_parameter("captured",true)


func restore() -> void:
	if is_instance_valid(view): view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	puddle.set_shader_parameter("overhead",null)


func drip(seconds: float) -> void:
	# Enter the still just before impact. The drop lands, then the crown
	# travels ballistically and collapses back into the first ring.
	var age := seconds
	puddle.set_shader_parameter("age",age)
	last.visible = age<0.
	last.scale = Vector3(.02,.043,.02)
	var drop := minf(0.,age)
	last.position = Vector3(IMPACT.x,.023-3.94*drop-4.905*drop*drop,IMPACT.y)
	var count := 0
	for i in splash.multimesh.instance_count:
		var rise := age*(.51+.86*_seed(i+2.))-4.905*age*age
		if age<=0. or rise<=0.: continue
		var phi := i*2.4
		var move := Vector2.from_angle(phi)*(.024+age*(.23+.61*_seed(i+.12)))
		var size := .0065+.013*_seed(19.+i)
		var point := Vector3(IMPACT.x+move.x,.018+rise,IMPACT.y+move.y)
		splash.multimesh.set_instance_transform(count,Transform3D(
			Basis.from_scale(Vector3(size,size*1.38,size)),point))
		count += 1
	splash.multimesh.visible_instance_count = count


static func _seed(x: float) -> float:
	return .5+.5*sin(x*431.422+4.21)
