extends Node3D
## A bank that wells up through the gate, first between the ranks,
## then in front of the faces and finally on the viewer's side of the wall.
const FILM := preload("res://game/presentation/cinematics/cold_mist.gdshader")
const SLICES := [2.718,1.771,.843,-.334,-.935,-1.969,-2.486,-3.211]
const HEIGHT := 1.56
var _mist: Array[ShaderMaterial] = []
var _planes: Array[MeshInstance3D] = []
var _low := false


func _init(low: bool) -> void:
	_low = low
	var plane := QuadMesh.new()
	plane.size = Vector2(12.,6.2)
	for i in SLICES.size():
		var layer := MeshInstance3D.new()
		layer.position = Vector3(SLICES[i],HEIGHT,.134)
		layer.rotation.y = -PI*.5
		layer.mesh = plane
		layer.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		layer.layers = CampusLighting.CUT_LAYER
		var mist := ShaderMaterial.new()
		mist.shader = FILM
		mist.set_shader_parameter("low",low)
		mist.set_shader_parameter("eye_height",HEIGHT)
		mist.set_shader_parameter("seed",i*7.173+8.294)
		mist.set_shader_parameter("haze",Color("79909a"))
		RenderMaterials.set_override(layer,mist)
		add_child(layer)
		_planes.append(layer)
		_mist.append(mist)


func sample(t: float, gentle: bool) -> void:
	visible = t>=5.011
	if not visible: return
	var early := smoothstep(5.011,5.619,t)*(1.-smoothstep(6.98,8.034,t))
	for i in _mist.size():
		if _low and i in [1,3,6]:
			_planes[i].hide()
			continue
		var arrival := 9.5+i*.092
		var flood := smoothstep(arrival,arrival+.518,t)
		var haze := .129*early if i<3 else .0
		var strength := .838 if i<6 else .563
		var density := lerpf(haze,strength,flood)
		_planes[i].visible = density>.001
		if not _planes[i].visible: continue
		var border := .864 if SLICES[i]<-2.2 else 1.707
		var width := lerpf(5.4,border+flood*1.58,smoothstep(8.4,9.49,t))
		var rise := 3.476 if t<9.5 else .44+3.21*flood
		_mist[i].set_shader_parameter("mouth",Vector2(width,rise))
		_mist[i].set_shader_parameter("seconds",t*(1.128 if gentle else 2.071))
		_mist[i].set_shader_parameter("density",density)
