shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;

uniform float occlude = 0.;
varying vec2 local;

void vertex() {
	local = VERTEX.xy;
}

void fragment() {
	float depth = clamp(.5+local.y,0.,1.);
	float width = abs(local.x);
	float edge = smoothstep(.513,1.,depth);
	float slit = 1.-smoothstep(.411+.14*depth,.47+.206*depth,width);
	float foot = abs(width-(.118+.025*depth));
	float dark = 1.-smoothstep(.019+.025*depth,.115-.049*depth,foot);
	float cast = edge*slit*(1.-dark*occlude*.944);
	vec3 tint = vec3(.58,.407,.216);
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(tint) : tint;
	ALPHA = cast*.412;
}
