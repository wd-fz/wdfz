class_name GradeScreen
extends Control
## The nine-grade result picture (modules/run-record/grade-screen.js): drawn on the spot — F chalk letters
## wiped on a blackboard, E a soaked report card stamped in blue "补考", D a file folder tagged "察看",
## C/B/A a report card with red pen, S/SS red school seals, SSS the school gate at dawn stamped "准予离校".
## The reveal runs 1.1 s (writing, circling, stamping); with reduced motion it draws the last frame at once;
## nothing flashes. About a third in, the grade's sound group plays (ui.grade.low / mid / high / top).

signal sound(band: String)

const STAMP := Color("383838")
const DURATION := 1.1

var grade := "C"
var k := 1.0
var _t := 0.0
var _playing := false
var _fired := true
var silent := true
var reduced := false


func _init() -> void:
	custom_minimum_size = Vector2(560, 150)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	material = UISkin.monochrome()


func show_grade(letter: String, play_reveal: bool = true, mute: bool = false, reduce: bool = false) -> void:
	grade = letter
	silent = mute
	reduced = reduce
	_t = 0.0
	_fired = mute
	_playing = play_reveal and not reduce
	k = 0.0 if _playing else 1.0
	set_process(_playing)
	queue_redraw()


func _process(delta: float) -> void:
	if not _playing: return
	_t += delta
	k = minf(1.0, _t / DURATION)
	if not _fired and k >= 0.35:
		_fired = true
		sound.emit(ScoreRules.band(grade))
	if k >= 1.0:
		_playing = false
		set_process(false)
	queue_redraw()


func cancel() -> void:
	_playing = false
	_fired = true
	set_process(false)


static func _ease(x: float) -> float:
	return 1.0 - pow(1.0 - clampf(x, 0.0, 1.0), 3.0)


static func _rng(seed: int) -> Callable:
	var st := [maxi(1, seed % 2147483647)]
	return func() -> float:
		st[0] = (int(st[0]) * 16807) % 2147483647
		return float(int(st[0]) - 1) / 2147483646.0


func _grain(col: Color, n: int, seed: int) -> void:
	var r := _rng(seed)
	for i in n:
		draw_rect(Rect2(float(r.call()) * size.x, float(r.call()) * size.y, 1.0 + float(r.call()) * 1.5, 1.0 + float(r.call()) * 1.5), col)


func _paper(tint: Color = Color("d4d4d4")) -> void:
	draw_rect(Rect2(Vector2.ZERO, size), tint)
	_grain(Color(0.35, 0.27, 0.16, 0.06), int(size.x * size.y / 900.0), 11)
	var c := size / 2.0
	for i in 6:
		var rr := maxf(size.x, size.y) * (0.45 + 0.05 * i)
		draw_arc(c, rr, 0.0, TAU, 64, Color(0.16, 0.11, 0.06, 0.06), maxf(size.x, size.y) * 0.1)


func _lines(u: float) -> void:
	var y := 40.0 * u
	while y < size.y:
		draw_line(Vector2(30.0 * u, y), Vector2(size.x - 30.0 * u, y), Color(0.31, 0.43, 0.59, 0.22), 1.0 * u)
		y += 26.0 * u


func _letter(txt: String, x: float, y: float, px: float, col: Color, u: float, alpha: float = 1.0) -> void:
	var font := get_theme_default_font()
	var fs := roundi(px * u)
	var w := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	draw_string(font, Vector2(x - w / 2.0, y + fs * 0.35), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(col.r, col.g, col.b, col.a * alpha))


func _stamp(x: float, y: float, r: float, kk: float, col: Color, text: String, u: float, rot: float) -> void:
	var s := 1.0 + 0.28 * (1.0 - _ease(kk))
	var a := minf(1.0, kk * 1.6)
	draw_set_transform(Vector2(x, y), rot, Vector2(s, s))
	var c := Color(col.r, col.g, col.b, 0.9 * a)
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 48, c, 4.0 * u, true)
	draw_arc(Vector2.ZERO, r * 0.8, 0.0, TAU, 48, c, 1.5 * u, true)
	var font := get_theme_default_font()
	var fs := roundi(r * 0.42)
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	draw_string(font, Vector2(-w / 2.0, fs * 0.35), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, c)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _rect_stamp(x: float, y: float, w: float, h: float, kk: float, col: Color, text: String, u: float, rot: float) -> void:
	var s := 1.0 + 0.4 * (1.0 - _ease(kk))
	var a := minf(1.0, kk * 1.6)
	draw_set_transform(Vector2(x, y), rot, Vector2(s, s))
	var c := Color(col.r, col.g, col.b, 0.85 * a)
	draw_rect(Rect2(-w / 2.0, -h / 2.0, w, h), c, false, 3.0 * u)
	var font := get_theme_default_font()
	var fs := roundi(h * 0.55)
	var tw := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	draw_string(font, Vector2(-tw / 2.0, fs * 0.35 + 1.0 * u), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, c)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw() -> void:
	# Nested responsive containers briefly allocate zero width during reflow.
	# Wait for layout before scaling text, stamps or the ruled-paper loop.
	if size.x < 16 or size.y < 16: return
	var W := size.x
	var H := size.y
	var u := minf(W / 640.0, H / 220.0)
	match grade:
		"F":
			draw_rect(Rect2(Vector2.ZERO, size), Color("#1c2420"))
			_grain(Color(0.86, 0.9, 0.86, 0.05), int(W * H / 500.0), 3)
			_chalkboard(W,H,u)
			_chalk_mark(W,H,u)
		"E":
			_paper(Color("#d3cfc0"))
			for i in 5:
				var y := H * (0.15 + i * 0.18)
				draw_polyline(PackedVector2Array([Vector2(0, y), Vector2(W * 0.3, y - H * 0.03), Vector2(W * 0.6, y + H * 0.04), Vector2(W, y - H * 0.02)]), Color(0.24, 0.24, 0.2, 0.12), 2.0 * u)
			_watermarks(W,H,u)
			_letter("E", W * 0.36, H / 2.0, 130, Color(0.59, 0.16, 0.14, 0.8), u)
			_rect_stamp(W * 0.66, H * 0.52, 150.0 * u, 58.0 * u, k, Color("#2f4f8f"), "补 考", u, -0.16)
		"D":
			draw_rect(Rect2(Vector2.ZERO, size), Color("#7a5a38"))
			_grain(Color(0.12, 0.08, 0.04, 0.12), int(W * H / 600.0), 5)
			draw_polyline(PackedVector2Array([Vector2(0, 0), Vector2(W / 2.0, H * 0.55), Vector2(W, 0)]), Color(0.12, 0.08, 0.04, 0.45), 2.0 * u)
			_envelope(W,H,u)
			_letter("D", W * 0.3, H * 0.62, 110, Color(0.11, 0.08, 0.05, 0.75), u)
			var x := W * 0.655 - 60.0 * u + (1.0 - _ease(k)) * W * 0.4
			var y2 := H * 0.5
			var a := minf(1.0, k * 1.5)
			draw_rect(Rect2(x, y2 - 22.0 * u, 170.0 * u, 44.0 * u), Color(0.91, 0.89, 0.82, a))
			draw_rect(Rect2(x + 4.0 * u, y2 - 18.0 * u, 162.0 * u, 36.0 * u), Color(STAMP, a), false, 2.0 * u)
			var font := get_theme_default_font()
			draw_string(font, Vector2(x + 28.0 * u, y2 + 9.0 * u), "察 看", HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(24.0 * u), Color(STAMP, a))
		"C":
			_paper()
			_lines(u)
			_margin(W,H,u)
			_letter("C", W / 2.0, H / 2.0, 130, STAMP, u, clampf(k * 1.3, 0.0, 1.0))
			if k > 0.7:
				var e2 := clampf((k - 0.7) / 0.3, 0.0, 1.0)
				var p0 := Vector2(W / 2.0 + 78.0 * u, H / 2.0 + 10.0 * u)
				var p1 := Vector2(W / 2.0 + 92.0 * u, H / 2.0 + 26.0 * u)
				var p2 := Vector2(W / 2.0 + 118.0 * u, H / 2.0 - 14.0 * u)
				draw_polyline(PackedVector2Array([p0, p0.lerp(p1, minf(1.0, e2 * 2.0)), p1.lerp(p2, clampf(e2 * 2.0 - 1.0, 0.0, 1.0)) if e2 > 0.5 else p0.lerp(p1, minf(1.0, e2 * 2.0))]), STAMP, 4.0 * u)
		"B":
			_paper()
			_lines(u)
			_margin(W,H,u)
			_letter("B", W / 2.0, H / 2.0 - 6.0 * u, 130, STAMP, u, clampf(k * 1.4, 0.0, 1.0))
			if k > 0.6:
				var e3 := clampf((k - 0.6) / 0.4, 0.0, 1.0)
				for o in [0.0, 10.0]:
					draw_line(Vector2(W / 2.0 - 62.0 * u, H / 2.0 + 58.0 * u + o * u), Vector2(W / 2.0 - 62.0 * u + 124.0 * u * e3, H / 2.0 + 56.0 * u + o * u), STAMP, 3.0 * u)
		"A":
			_paper()
			_lines(u)
			_margin(W,H,u)
			_letter("A", W / 2.0, H / 2.0, 120, STAMP, u, minf(1.0, k * 2.0))
			draw_set_transform(Vector2(W / 2.0, H / 2.0), -0.2, Vector2(92.0 * u, 80.0 * u))
			draw_arc(Vector2.ZERO, 1.0, -1.2, -1.2 + TAU * _ease(k), 48, STAMP, 3.5 * u / (86.0 * u), true)
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			if k > 0.75:
				var a2 := (k - 0.75) / 0.25
				var pen := Color(0.16, 0.16, 0.24, 0.8 * a2)
				draw_polyline(PackedVector2Array([Vector2(W / 2.0 + 120.0 * u, H / 2.0 + 60.0 * u), Vector2(W / 2.0 + 140.0 * u, H / 2.0 + 30.0 * u), Vector2(W / 2.0 + 150.0 * u, H / 2.0 + 80.0 * u), Vector2(W / 2.0 + 175.0 * u, H / 2.0 + 50.0 * u),
					Vector2(W / 2.0 + 200.0 * u, H / 2.0 + 70.0 * u), Vector2(W / 2.0 + 225.0 * u, H / 2.0 + 55.0 * u)]), pen, 2.0 * u,true)
		"S":
			_paper(Color("#e2d8c0"))
			_honours(W,H,u)
			_letter("S", W * 0.4, H / 2.0, 130, Color(0.43, 0.12, 0.1, 0.85), u)
			_stamp(W * 0.62, H * 0.52, 64.0 * u, k, STAMP, "表 彰", u, -0.18)
		"SS":
			_paper(Color("#e8dcbc"))
			for i in 8:
				draw_circle(Vector2(W / 2.0, H / 2.0), W * 0.5 * (1.0 - i / 8.0), Color(1.0, 0.86, 0.59, 0.28 / 8.0))
			_honours(W,H,u)
			_letter("SS", W * 0.36, H / 2.0, 120, Color(0.43, 0.12, 0.1, 0.88), u)
			_stamp(W * 0.6, H * 0.55, 58.0 * u, minf(1.0, k * 1.5), STAMP, "保 送", u, -0.2)
			_stamp(W * 0.74, H * 0.45, 52.0 * u, maxf(0.0, (k - 0.35) / 0.65), STAMP, "保 送", u, 0.12)
		"SSS":
			var top := Color("#2b3550")
			var mid := Color("#c98a5a")
			var low := Color("#f1d3a0")
			for i in 24:
				var f := float(i) / 23.0
				var col := top.lerp(mid, f / 0.55) if f < 0.55 else mid.lerp(low, (f - 0.55) / 0.45)
				draw_rect(Rect2(0, H * float(i) / 24.0, W, H / 24.0 + 1.0), col)
			for i in 8:
				draw_circle(Vector2(W * 0.5, H * 0.86), W * 0.35 * (1.0 - i / 8.0), Color(1.0, 0.93, 0.75, 0.55 * _ease(k) / 8.0))
			_horizon(W,H,u)
			var dark := Color("#1a1512")
			draw_rect(Rect2(0, H * 0.86, W, H * 0.14), dark)
			draw_rect(Rect2(W * 0.3, H * 0.32, 22.0 * u, H * 0.56), dark)
			draw_rect(Rect2(W * 0.7 - 22.0 * u, H * 0.32, 22.0 * u, H * 0.56), dark)
			draw_rect(Rect2(W * 0.28, H * 0.27, W * 0.44, 16.0 * u), dark)
			var gx := W * 0.3 + 40.0 * u
			while gx < W * 0.7 - 30.0 * u:
				var open := _ease(k) * W * 0.074 * (-1.0 if gx < W / 2.0 else 1.0)
				draw_line(Vector2(gx + open, H * 0.425), Vector2(gx + open, H * 0.86), dark, 3.0 * u)
				for beam in [.46,.74,.84]:
					draw_line(Vector2(gx+open-11*u,H*beam),Vector2(gx+open+11*u,H*beam),dark,3*u,true)
				gx += 22.0 * u
			_letter("SSS", W * 0.5, H * 0.135, 46, Color(1.0, 0.96, 0.89, 0.92), u)
			var seal := Vector2(.844*W, .53*H)
			var mark := clampf((k-.34)/.66,0.,1.)
			draw_circle(seal,64.*u,Color(.98,.952,.88,.9*_ease(mark)),true,-1,true)
			_stamp(seal.x, seal.y, 56.0 * u, mark, Color("#42211e"), "准予离校", u, -0.16)
		_:
			_paper()
			_letter(grade, W / 2.0, H / 2.0, 130, STAMP, u)


# Keep all the fine work in the same design space as the type and seals.
# The marks are sampled from k so the still seen with reduced effects is exact.
func _chalkboard(w: float, h: float, u: float) -> void:
	var rnd := _rng(274)
	for i in 25:
		var start := Vector2(float(rnd.call())*w*.8,h*(.1+float(rnd.call())*.73))
		var wipe := Vector2(minf(.18*w,w-start.x),float(rnd.call())*9*u)
		draw_line(start,start+wipe,Color(1,1,1,.021),u*(4+i%9),true)
	var pale := Color("c7c7bd")
	draw_rect(Rect2(0,h-15*u,w,15*u),Color("101315"))
	draw_line(Vector2(0,h-15*u),Vector2(w,h-15*u),Color("777c76"),2*u)
	for i in 3:
		var foot := Vector2(w*(.1+i*.11),h-20*u)
		draw_line(foot,foot+Vector2((29+i*8)*u,-1.7*u),pale,7*u,true)
		draw_circle(foot,3.5*u,Color("90958f"))
	for i in 58:
		var x := float(rnd.call())
		var drift := _ease((k-.48-x*.3)/.24)
		var pt := Vector2(w*.5+(-94.+x*185.+drift*(i%8))*u,h*.5+(17+drift*float(rnd.call())*73)*u)
		draw_circle(pt,(.65+i%3*.45)*u,Color(pale,drift*.65))


func _watermarks(w: float, h: float, u: float) -> void:
	for i in 6:
		var at := Vector2(w*[.12,.88,.22,.76,.55,.06][i],h*[.38,.67,.09,.15,.86,.61][i])
		var swell := _ease(k*1.8-i*.16)
		var radius := u*(8+(i*37)%35)*(.45+.55*swell)
		var border := PackedVector2Array()
		for j in 51:
			var a := TAU*j/50.
			var distance := radius*(1.+.071*cos(6*a+i)+.042*sin(13*a))
			border.append(at+Vector2(cos(a),sin(a)*.81)*distance)
		draw_colored_polygon(border,Color(.2,.23,.23,.075))
		draw_polyline(border,Color(.2,.23,.23,.2*swell),1.9*u,true)
		draw_arc(at+Vector2(1,1)*u,radius*.65,-2.9,-1.4,14,Color(1,1,1,.6*swell),2*u,true)


func _envelope(w: float, h: float, u: float) -> void:
	var tip := Vector2(w*.5,h*.55)
	draw_colored_polygon(PackedVector2Array([Vector2.ZERO,Vector2(w,0),tip+Vector2(0,7*u)]),Color(0,0,0,.29))
	draw_colored_polygon(PackedVector2Array([Vector2.ZERO,Vector2(w,0),tip]),Color("a88b69"))
	for side in [0.,w]:
		var edge := Vector2(side,7*u)
		draw_dashed_line(edge,tip+Vector2(0,9*u),Color(1,1,1,.36),u,5*u)
	for i in 2:
		var stud := Vector2(w*.5,h*(.33+i*.38))
		draw_circle(stud,15*u,Color(0,0,0,.38),true,-1,true)
		draw_circle(stud,12*u,Color("ab8e72"),true,-1,true)
		draw_circle(stud,4*u,Color("37362f"),true,-1,true)
		var travel := _ease(k*1.6-i*.36)
		draw_arc(stud,13.5*u,PI*i,PI*i+TAU*travel,32,Color("ead7b1"),2*u,true)
		var eye := stud+Vector2.RIGHT*u*(13.5 if i==0 else -13.5)
		draw_line(eye,eye+Vector2(-27*u if i==0 else 27*u,h*(.38 if i==0 else -.38))*travel,Color("ead7b1"),2*u,true)


func _margin(w: float, h: float, u: float) -> void:
	var ink := Color(.14,.16,.18,.45)
	var corner := Vector2(w-46.*u,h-45.*u)
	draw_colored_polygon(PackedVector2Array([corner-Vector2(19*u,-45*u),corner+Vector2(46*u,-12*u),Vector2(w,h)]),Color(0,0,0,.15))
	draw_colored_polygon(PackedVector2Array([corner,corner+Vector2(46*u,0),corner+Vector2(0,45*u)]),Color("ecebe2"))
	var x := w*.115
	draw_line(Vector2(x,0),Vector2(x,h),ink,u,true)
	for line in 5:
		var y := (40+line*26)*u
		var start := Vector2(x+13*u,y-8*u)
		var n := _ease(k*2.-line*.16)
		draw_circle(Vector2(x*.56,y-8*u),5*u,Color(0,0,0,.26),true,-1,true)
		if grade=="C":
			draw_rect(Rect2(start-Vector2(0,8*u),Vector2(14,14)*u),ink,false,1.3*u)
			if line<3:
				draw_line(start+Vector2(2,0)*u,start+Vector2(7,4)*u,Color(ink,n),2*u,true)
				draw_line(start+Vector2(7,4)*u,start+Vector2(17,-11)*u,Color(ink,n),2*u,true)
			draw_line(start+Vector2(22*u,0),start+Vector2((82+line%3*16)*u,0),Color(0,0,0,.25),2*u)
		elif grade=="B":
			draw_rect(Rect2(start-Vector2(0,8*u),Vector2(n*(56+line*14)*u,11*u)),Color(.14,.17,.2,.17+line*.064))
			draw_line(Vector2(w-x,y-17*u),Vector2(w-x,y),ink,1.5*u)
		else:
			var star := PackedVector2Array()
			for j in 10:
				star.append(start+Vector2.RIGHT*17*u+Vector2.UP.rotated(j*PI/5.)*u*(10. if j%2==0 else 4.6))
			draw_colored_polygon(star,Color(ink,n*.7))


func _honours(w: float, h: float, u: float) -> void:
	for inset in [8.,13.,21.]:
		var m: float = inset*u
		draw_rect(Rect2(m,m,w-2*m,h-2*m),Color(.22,.19,.17,.5),false,(2.5 if inset==13. else .95)*u)
	for side in [-1.,1.]:
		var x: float = w*.5+side*(w*.5-47.*u)
		var base := Vector2(x,h-35*u)
		for j in 9:
			var n := _ease(k*1.72-j*.104)
			var a := float(j)/9.
			var pt := base+Vector2(side*sin(a*PI)*11.,-a*144.)*u
			var next := base+Vector2(side*sin((a+1./9.)*PI)*11.,-(a+1./9.)*144.)*u
			draw_line(pt,pt.lerp(next,n),Color("655948"),1.6*u,true)
			for s in [-1.,1.]:
				var leaf := PackedVector2Array()
				var reach := Vector2(s*15,-19)*u*n
				if n<.01: continue
				for q in 12:
					var t := q*PI/6.
					leaf.append(pt+reach*(.5+.5*cos(t))+reach.orthogonal()*sin(t)*.16)
				draw_colored_polygon(leaf,Color("78674d"))
	if grade=="SS":
		var center := Vector2(w*.36,h*.5)
		for j in 64:
			var direction := Vector2.RIGHT.rotated(j*TAU/64)
			draw_line(center+direction*73*u,center+direction*(80.+8*(j%2))*u,Color(.3,.26,.19,.45*k),1.2*u,true)


func _horizon(w: float, h: float, u: float) -> void:
	var sun := Vector2(w*.5,h*(.79-.17*_ease(k)))
	draw_circle(sun,24*u,Color("fff6db"),true,-1,true)
	for i in 3:
		var y := h*(.56+i*.135)
		var x := w*(.14+i*.243)
		draw_line(Vector2(x,y),Vector2(x+w*.13,y),Color(1,1,1,.32),1.3*u)
	for side in [-1.,1.]:
		var x: float = w*.5+side*w*.41
		draw_rect(Rect2(x-.097*w,.49*h,.194*w,h*.38),Color("574c47"))
		draw_rect(Rect2(x-.10*w,.48*h,.2*w,5*u),Color("2c2926"))
		for row in 3:
			for col in 7:
				var pt := Vector2(x+(.025*col-.083)*w,h*(.53+.102*row))
				draw_rect(Rect2(pt,Vector2(.015*w,h*.061)),Color("bfb59c") if (col*7+row)%4!=0 else Color("282732"))
		for j in 3:
			var tree := Vector2(x+side*(j-1)*w*.039,h*.82)
			var up := Vector2.UP*(j*19+69)*u
			draw_line(tree,tree+up,Color("37342d"),6*u)
			for leaf in 9:
				var tw := tree+up+Vector2(sin(leaf*2.+j)*22,cos(leaf*3.+j)*28)*u
				draw_line(tree+up*.6,tw,Color("37342d"),2*u,true)
				for sprig in 5:
					draw_circle(tw+Vector2(sin(sprig+leaf)*8,cos(sprig+leaf)*10)*u,(5+leaf%6)*u,Color("37342d"))
	for j in 4:
		var bird := Vector2(w*(.10+.066*j+.055*k),h*(.22+.047*(j%3)-.066*k))
		for side in [-1.,1.]:
			var wing := bird+Vector2(9*side,-5+3*cos(k*11+j))*u
			draw_line(bird,wing,Color("302e2b"),1.9*u,true)


func _chalk_mark(w: float,h: float,u: float) -> void:
	var fade := smoothstep(.45,.95,k)
	var rng := _rng(105)
	for j in 3:
		var start := Vector2(w*.5-33*u,h*.5-57*u)
		if j==2: start.y += 50*u
		var d := Vector2(1,117) if j==0 else Vector2(74 if j==1 else 53,-2)
		var n := smoothstep(.13*j,.26+.13*j,k)
		for s in 13:
			var a := (start+Vector2(0,s-6).rotated(d.angle())*u)
			var b := a + (d*n+Vector2(float(rng.call())*5,float(rng.call())*3))*u
			draw_line(a,b,Color(.98,.98,.93,(.22+float(rng.call())*.6)*n),2.*u,true)
	for i in 42:
		var v := Vector2(w*.5-(90+float(rng.call())*14)*u,h*.5+(float(i)-24)*u)
		var dist := fade*(180+float(rng.call())*44)*u
		draw_line(v,v+Vector2(dist,dist*.03),Color(.08,.1,.09,.22+float(rng.call())*.36),u*1.5,true)
