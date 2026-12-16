extends RefCounted
## A stub of poured wax, an exposed wick and a flame with a pale core.
## The flame leans toward the person, independently of the camera cut.
const Parts := preload("res://game/presentation/cinematics/cut_furniture.gd")
var holder := Node3D.new()
var flame := Node3D.new()
var glow := MeshInstance3D.new()
var index: int


static func _column(tool: SurfaceTool, profile: Array, color: Color, phase: float, sides: int) -> void:
	for row in range(1,profile.size()):
		for k in sides:
			for corner: int in [0,1,3,0,3,2]:
				var p: Vector2 = profile[row-1+(corner>>1)]
				var angle := (k+(corner%2))*TAU/float(sides)
				var normal := Vector3(cos(angle),0.,sin(angle))
				var rad := p.x
				var height := p.y
				if phase!=0.:
					rad *= 1.+.042*sin(phase+3.*angle)
					height += maxf(0.,p.y-.135)*(.031*sin(2.*angle)+.018*sin(angle*5.+phase))
				var a: Vector2 = profile[row]-profile[row-1]
				tool.set_normal((normal*a.y-Vector3.UP*a.x).normalized())
				tool.set_color(color)
				tool.add_vertex(normal*rad+Vector3.UP*height)


static func models() -> Dictionary:
	var wax := SurfaceTool.new()
	wax.begin(Mesh.PRIMITIVE_TRIANGLES)
	_column(wax,[Vector2(.048,0.),Vector2(.043,.006),Vector2(.037,.01),Vector2(.037,.187),
		Vector2(.036,.204),Vector2(.033,.211),Vector2(.021,.202),Vector2(.018,.195),
		Vector2(.0,.193)],Color("e7d7bb"),1.,18)
	_column(wax,[Vector2(.0025,.192),Vector2(.002,.232),Vector2(.0,.232)],Color("33201a"),0.,7)
	wax.index()
	var drips := Parts.new()
	drips.part(Vector3(0,.005,0),Vector3(.146,.01,.115),Color("d6c4a8"),Vector3.ZERO,true)
	for i in 5:
		var h := .027+.014*i
		var p := Vector3(cos(i*2.41)*.036,.203-h*.5,sin(i*2.41)*.036)
		drips.part(p,Vector3(.012,h,.013),Color("e6dabd"),Vector3.ZERO,true)
		drips.part(p+Vector3.DOWN*h*.45,Vector3(.013,.018,.014),Color("d7c9aa"),Vector3.ZERO,true)
	var fire := SurfaceTool.new()
	fire.begin(Mesh.PRIMITIVE_TRIANGLES)
	_column(fire,[Vector2(.002,0.),Vector2(.011,.008),Vector2(.013,.018),Vector2(.01,.03),
		Vector2(.006,.047),Vector2(.0,.086)],Color("ffe0a1"),0.,10)
	_column(fire,[Vector2(.0,.002),Vector2(.014,.013),Vector2(.009,.033),Vector2(.0,.052)],Color("fffcef"),0.,10)
	fire.index()
	var light := Parts.material()
	light.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	light.emission_enabled = true
	light.emission = Color("ffab48")
	light.emission_energy_multiplier = .74
	var shader := Shader.new()
	shader.code = """shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled;
void fragment() {
	float d = length(UV-.5);
	ALBEDO = OUTPUT_IS_SRGB ? vec3(.982,.508,.206) : vec3(1.,.408,.096);
	ALPHA = pow(max(0.,1.-d*2.),3.)*.361;
}"""
	var halo := ShaderMaterial.new()
	halo.shader = shader
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE*.461
	return {"wax":wax.commit(),"drips":drips.finish(),"fire":fire.commit(),
		"finish":Parts.material(),"light":light,"halo":halo,"quad":quad}


func _init(parent: Node3D, at: Vector3, i: int, kit: Dictionary) -> void:
	index = i
	parent.add_child(holder)
	holder.name = "Candle%d"%i
	holder.position = at
	holder.add_child(flame)
	flame.position.y = .216
	for item in ["wax","drips","fire"]:
		var part := MeshInstance3D.new()
		part.mesh = kit[item]
		part.material_override = kit.light if item=="fire" else kit.finish
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		(flame if item=="fire" else holder).add_child(part)
		if item!="fire": part.rotation.y = i*1.51
	glow.mesh = kit.quad
	glow.material_override = kit.halo
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(glow)


func sample(seconds: float, toward: Vector3, pull: float, quiet: bool, view: Basis) -> void:
	var wave := sin(seconds*7.+index*1.82)
	var scale := 1.+wave*(.05 if quiet else .172)
	var lean := .116*wave+.071*sin(seconds*11.48+.716*index)
	var target := Vector3.UP.cross(toward-holder.position)
	var axis := Vector3.BACK if target.is_zero_approx() else target.normalized()
	flame.basis = Basis(axis,lean*(1.-pull)+.947*pull)*Basis.from_scale(Vector3(1.,scale+.246*pull,1.))
	glow.position = flame.position+flame.basis.y*.027
	glow.basis = view.scaled(Vector3.ONE*(.94+.062*scale))
