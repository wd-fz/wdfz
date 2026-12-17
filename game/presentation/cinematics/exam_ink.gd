extends RefCounted
## Nib paths in a 24-unit writing square. A break between two paths
## lifts the pen. The same arclength drives the hand and the ink.
const INK := preload("res://game/presentation/cinematics/exam_ink.gdshader")
const UNIT := .00088
const GLYPHS := {
	"林":[[1,9,6,8,10,7],[6,1,6,8,5,22],[6,9,4,13,1,17],[6,11,9,13],
		[10,9,17,8,23,7],[17,1,16,13,16,23],[16,9,13,15,9,19],[17,10,19,15,23,19]],
	"澈":[[2,2,5,4],[1,8,4,10],[1,18,3,19,6,12],
		[10,1,11,3],[6,5,15,4],[11,5,7,9,14,8],[12,6,15,9],
		[8,11,7,22],[8,11,13,10,13,21,11,20],[8,14,13,13],[8,17,13,16],
		[19,1,17,6,15,10],[17,7,23,6],[21,7,20,12,18,17,14,22],[16,10,18,15,23,21]],
	"乔":[[18,1,12,3,5,4],[2,9,13,8,22,7],[12,4,10,9,6,14,1,16],
		[14,8,17,12,23,15],[8,14,7,19,4,22],[15,13,15,22]],
	"禾":[[18,1,12,3,5,4],[1,10,12,9,22,8],[12,4,11,22],
		[11,10,7,15,1,19],[13,10,17,15,23,18]],
	"沈":[[3,2,6,4],[1,8,4,10],[1,18,3,19,6,12],[8,6,7,11],
		[8,7,21,6,20,10],[15,1,14,10,12,16,7,22],[15,11,15,19,17,21,22,20,23,16]],
	"墨":[[5,2,5,9],[5,2,19,1,18,8],[7,4,9,6],[16,4,14,6],[12,2,12,8],
		[5,8,18,7],[5,11,19,10],[12,8,12,13],[2,14,21,13],
		[5,15,3,17],[8,15,9,17],[14,15,15,16],[18,14,21,16],
		[6,19,18,18],[12,17,12,22],[2,23,12,22,22,22]],
	"许":[[4,2,7,5],[1,10,6,9,6,19,10,15],[14,1,12,5,9,9],
		[12,6,21,5],[9,13,23,12],[16,6,16,22]],
	"棠":[[12,1,12,6],[5,3,8,6],[19,2,16,5],[3,6,2,10],
		[3,7,22,6,21,9],[7,9,8,13],[7,9,17,8,16,12],[8,13,16,12],
		[2,16,12,15,22,14],[12,12,12,23],[11,16,7,20,1,22],[13,16,17,19,23,21]],
}

var mark := MeshInstance3D.new()
var material := ShaderMaterial.new()
var path := PackedVector3Array()
var times := PackedFloat32Array()
var strokes := PackedVector2Array()
var distance := 0.
var count := 0


func _init(page: Node3D, student: String, start: Vector3) -> void:
	page.add_child(mark)
	mark.position = start
	mark.name = "StudentSignature"
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	material.shader = INK
	var pen := SurfaceTool.new()
	pen.begin(Mesh.PRIMITIVE_TRIANGLES)
	pen.set_material(material)
	for i in student.length():
		for stroke: Array in GLYPHS.get(student[i],[]):
			_stroke(pen,stroke,i)
	if not path.is_empty(): mark.mesh = pen.commit()


func _append(point: Vector3, pace := 1.) -> void:
	if not path.is_empty(): distance += path[-1].distance_to(point)*pace
	path.append(point)
	times.append(distance)


func _stroke(pen: SurfaceTool, points: Array, column: int) -> void:
	var knots := PackedVector3Array()
	for i in range(0,points.size(),2):
		var row := float(points[i+1])
		var x := float(points[i])+column*25.-.057*row
		knots.append(Vector3(x,0.,row-.023*x)*UNIT)
	if not path.is_empty():
		var last := path[-1]
		var next := knots[0]
		var height := minf(.003,(next-last).length()*.204+.00064)
		for j in range(1,6):
			var t := j/6.
			_append(last.lerp(next,t)+Vector3.UP*height*sin(PI*t),.5)
	var start := count
	var contact := 0.
	var samples := (knots.size()-1)*6
	for j in samples+1:
		var segment := mini(j/6,knots.size()-2)
		var a := knots[maxi(0,segment-1)]
		var p := knots[segment]
		var q := knots[segment+1]
		var b := knots[mini(segment+2,knots.size()-1)]
		var t := j/6.-segment
		var at := p.cubic_interpolate(q,a,b,t)
		var tangent := p.cubic_interpolate(q,a,b,t+.001)-p.cubic_interpolate(q,a,b,t-.001)
		var half := (.00026+.000248*sin(PI*j/samples))*(1.-.15*t)
		var edge := tangent.normalized().cross(Vector3.UP)*half
		_append(at,.5 if j==0 else 1.)
		if j==0: contact = distance
		for side in [-1.,1.]:
			pen.set_normal(Vector3.UP)
			pen.set_uv(Vector2(distance,0.))
			pen.add_vertex(at+edge*float(side))
		if count>start:
			for offset in [-2,-1,0,0,-1,1]: pen.add_index(count+int(offset))
		count += 2
	strokes.append(Vector2(contact,distance))


func write(progress: float) -> Vector3:
	if path.is_empty(): return mark.position
	var cursor := clampf(progress,0.,1.)*distance
	material.set_shader_parameter("written",cursor)
	var i := clampi(times.bsearch(cursor),1,path.size()-1)
	var d := maxf(times[i]-times[i-1],.0000001)
	return mark.position+path[i-1].lerp(path[i],clampf((cursor-times[i-1])/d,0.,1.))


## A ballpoint rubs against the paper only while a stroke is touching.
## Bake a single short mono stream before the cut. Individual strokes
## can be shorter than a frame, especially on the denser characters.
func friction(seconds: float) -> AudioStreamWAV:
	const RATE := 16000
	var audio := AudioStreamWAV.new()
	audio.mix_rate = RATE
	audio.format = AudioStreamWAV.FORMAT_16_BITS
	var samples := roundi(seconds*RATE)
	var pcm := PackedByteArray()
	pcm.resize(samples*2)
	var rng := RandomNumberGenerator.new()
	rng.seed = 47+count
	for stroke in strokes:
		var start := roundi(samples*stroke.x/distance)
		var stop := mini(roundi(samples*stroke.y/distance),samples)
		var low := 0.
		var high := 0.
		var fibre := 0.
		var grain := 0.
		var weight := rng.randf_range(.61,1.)
		var sharp := rng.randf_range(.57,.86)
		for i in range(start,stop):
			var noise := rng.randf_range(-1.,1.)
			high += sharp*(noise-high)
			low += .268*(high-low)
			fibre += .068*(low-fibre)
			grain += .046*(noise-grain)
			var paper := (high-low)*.45+(low-fibre)*.413
			var attack := smoothstep(0.,38.,i-start)
			var release := smoothstep(0.,84.,stop-i)
			var rub := weight*paper*(.89+.613*grain)
			# A little pressure at first contact, then the hand lightens.
			var hit := .523*(1.-smoothstep(0.,218.,i-start))*low
			var sample := clampf((rub+hit)*attack*release,-1.,1.)
			pcm.encode_s16(2*i,roundi(32766.*sample))
	audio.data = pcm
	return audio
