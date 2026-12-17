shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never;
varying float weight;

void vertex() {
	weight = INSTANCE_CUSTOM.r;
}

void fragment() {
	vec2 p = UV-.5;
	float d = length(p);
	float base = 1.-smoothstep(.0,.494,d);
	float direct = 1.-smoothstep(.031,.251,d);
	ALBEDO = OUTPUT_IS_SRGB ? vec3(.016,.027,.03) : vec3(.002,.003,.004);
	ALPHA = clamp(weight*(.56*base+.37*direct),.0,.87);
}
