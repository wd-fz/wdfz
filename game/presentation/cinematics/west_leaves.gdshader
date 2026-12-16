shader_type spatial;
render_mode cull_disabled, diffuse_burley;
uniform float seconds;

void vertex() {
	vec3 centre = MODEL_MATRIX[3].xyz;
	float wind = smoothstep(1.9,5.2,VERTEX.y);
	float phase = VERTEX.x*1.49+VERTEX.z*.61+centre.z*.457+seconds*1.936;
	VERTEX.z += wind*(.043*sin(phase)+.078*sin(seconds*1.4+centre.x+VERTEX.y*.612));
	VERTEX.x += .031*cos(phase*.969+VERTEX.y)*wind;
}

void fragment() {
	if (!FRONT_FACING) NORMAL = -NORMAL;
	vec3 base = OUTPUT_IS_SRGB ? COLOR.rgb : pow(COLOR.rgb,vec3(2.17));
	ALBEDO = base;
	EMISSION = base*(OUTPUT_IS_SRGB ? .294 : .184);
	ROUGHNESS = .76;
	SPECULAR = .18;
}
