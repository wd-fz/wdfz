class_name SnowmanFigure
extends Node3D
## Hand-built from the supplied photo; soot stains are embedded in the snow surface.
const SURFACE := """
shader_type spatial;
render_mode diffuse_burley;
uniform bool head = false;
varying vec3 snow_at;
float grain(vec3 p) { return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453); }
void vertex() {
	snow_at = VERTEX;
	float lump = sin(VERTEX.x*22.0+VERTEX.y*7.0)*sin(VERTEX.z*19.0-VERTEX.y*16.0);
	VERTEX *= 1.0 + .045*lump + .025*sin(VERTEX.y*45.0+VERTEX.z*8.0);
}
void fragment() {
	vec2 p = snow_at.xy;
	float n = grain(floor(snow_at*190.0));
	float stain;
	if (head) {
		float left = length((p-vec2(-.19,.045))*vec2(1.0,.83));
		float right = length((p-vec2(.19,.075))*vec2(1.0,.85));
		float mouth = length((p-vec2(.025,-.23))*vec2(.8,1.7));
		stain = max(max(1.0-smoothstep(.10,.235,left),1.0-smoothstep(.11,.23,right)),1.0-smoothstep(.11,.25,mouth));
	} else {
		float upper = length((p-vec2(.045,.17))*vec2(1.7,1.0));
		float lower = length((p-vec2(.025,-.12))*vec2(2.0,1.0));
		stain = max(1.0-smoothstep(.08,.21,upper),1.0-smoothstep(.07,.18,lower));
	}
	stain *= 1.0-smoothstep(-.36,-.22,snow_at.z);
	float soot = clamp(stain*(.65+n*.65),0.0,1.0);
	ALBEDO = mix(vec3(.80,.84,.85)*( .88+.12*n), vec3(.025,.03,.035),soot);
	ROUGHNESS = .98;
}
"""


func _init() -> void:
	var shader := Shader.new()
	shader.code = SURFACE
	_blob(Vector3(0,.38,0), Vector3(.72,.78,.64), shader, false)
	_blob(Vector3(-.035,.94,.015), Vector3(.56,.53,.52), shader, true)


func _blob(at: Vector3, size: Vector3, shader: Shader, head: bool) -> void:
	var mesh := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radial_segments = 32
	ball.rings = 16
	mesh.mesh = ball
	mesh.scale = size
	mesh.position = at
	var snow := ShaderMaterial.new()
	snow.shader = shader
	snow.set_shader_parameter("head", head)
	mesh.material_override = snow
	add_child(mesh)
