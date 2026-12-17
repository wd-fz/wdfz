shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;
uniform float density = 1.;

void fragment() {
	vec2 p = UV-.5;
	float sole = length(vec2(abs(p.x)-.146,p.y)*vec2(1.4,.54));
	float under = 1.-smoothstep(.018,.152,sole);
	float around = 1.-smoothstep(.0,.497,length(p));
	ALBEDO = OUTPUT_IS_SRGB ? vec3(.031,.044,.049) : vec3(.003,.004,.006);
	ALPHA = (.474*under+.457*around)*density;
}
