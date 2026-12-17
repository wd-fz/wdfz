extends Node3D
## The left page is a printed poem. On the right the same pupil who
## signed the test paper has written a name above the exercise rules.
const Ink := preload("res://game/presentation/cinematics/exam_ink.gd")
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
const PAGE := preload("res://game/presentation/cinematics/wake_page.gdshader")
const THEME := preload("res://content/ui/theme.tres")
const PRINT := Color("333a32")
const GREEN := Color("285b52")
const WIDTH := .139
const EDGE := .101
const TOP := .0123
const DESK := CampusGeometry.CLASSROOM_DESK_TOP-.0034
const LABEL := Vector3(.077,TOP,-.049)
var sign: Ink
var paper := ShaderMaterial.new()
var leaves := MeshInstance3D.new()
var cover := MeshInstance3D.new()


func _init(student: String, underlined: bool) -> void:
	name = "OpenChineseTextbook"
	_binding()
	_paper()
	paper.set_shader_parameter("underline",underlined)
	_print("语　文",-.071,-.084,.008,GREEN)
	_print("阅读笔记",.071,-.084,.0073,GREEN)
	_print("春　晓",-.071,-.053,.0159)
	_print("唐　孟浩然",-.071,-.035,.0075)
	for i in 4:
		_print(["春眠不觉晓，","处处闻啼鸟。","夜来风雨声，","花落知多少。"][i],-.064,-.014+i*.018,.0112)
	_print("姓名",.028,-.046,.0081)
	for side in [-1,1]:
		_print("36" if side<0 else "37",.111*side,.08,.0079,GREEN)
	sign = Ink.new(self,student,Vector3(.049,TOP+.00043,-.064))
	sign.mark.scale = Vector3.ONE*1.32
	sign.write(1.)


func _print(words: String, x: float, z: float, height: float, color := PRINT) -> void:
	var label := Label3D.new()
	label.text = words
	label.font = THEME.default_font
	label.font_size = 64
	label.pixel_size = height/64.
	label.outline_size = 0
	label.modulate = color
	label.rotation.x = -PI*.5
	label.position = Vector3(x,TOP+.00037,z)
	label.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(label)


func _binding() -> void:
	var stack := Parts.new()
	stack.part(Vector3(0,.00081,0),Vector3(.284,.00162,.207),Color("2a504c"))
	stack.part(Vector3(0,.00335,0),Vector3(.005,.0067,.206),Color("92764f"))
	for side in [-1.,1.]:
		for i in 7:
			var tint := Color("bbaf97") if i%2==0 else Color("dccfb5")
			var size := Vector3(WIDTH-.013+.00056*sin(7.12*i),.00147,.201+.00049*sin(2.139*i))
			stack.part(Vector3(.076*side,.00234+i*.001465,0),size,tint)
	# Cloth bookmark, caught in the spine, then falling onto the desk.
	stack.part(Vector3(.001,.007,.089),Vector3(.008,.00054,.027),Color("8d3033"))
	stack.part(Vector3(.001,.00375,.112),Vector3(.008,.00054,.0217),Color("9b3534"),Vector3(.312,0,0))
	stack.part(Vector3(.001,.00039,.126),Vector3(.008,.00054,.009),Color("a34336"))
	cover.name = "ClothBinding"
	cover.mesh = stack.finish()
	cover.material_override = Parts.material()
	add_child(cover)


func _paper() -> void:
	var sheet := SurfaceTool.new()
	sheet.begin(Mesh.PRIMITIVE_TRIANGLES)
	paper.shader = PAGE
	sheet.set_material(paper)
	var count := 0
	var columns := 36
	for side in [-1.,1.]:
		for i in 25:
			var z := EDGE*(float(i)/12.-1.)
			for j in columns+1:
				var x := WIDTH*j/columns
				var curve := maxf(0.,1.-x/.016)
				var point := Vector3(x*side,TOP-.0062*curve*curve,z)
				sheet.set_normal(Vector3(-side*curve*.775,1.,0.).normalized())
				sheet.add_vertex(point)
				if i>0 and j>0:
					var width := columns+1
					var diagonal := count-width-1
					var a := count-width if side<0. else count-1
					var b := count-1 if side<0. else count-width
					for k in [diagonal,a,count,diagonal,count,b]:
						sheet.add_index(k)
				count += 1
	leaves.name = "OpenPages"
	leaves.mesh = sheet.commit()
	add_child(leaves)


func sample(t: float) -> void:
	var lift := smoothstep(.26,.647,t)-smoothstep(.663,1.455,t)
	paper.set_shader_parameter("breeze",lift*(.936+.064*sin(23.*t)))
