shader_type spatial;
render_mode unshaded, shadows_disabled;

// Both sides of the advancing line are made of the same letterforms.
// Old graphite is still visible before it is retraced.
uniform float amount : hint_range(0.0,1.0) = 0.;
uniform vec4 extent = vec4(0.,0.,1.,1.);
varying vec2 paper;

float dust(vec2 p) {
	vec3 r = fract(vec3(p.xyx)*vec3(.1099,.1037,.1931));
	r += dot(r,r.yxz+31.73);
	return fract((r.x+r.z)*r.y);
}

void vertex() {
	paper = (VERTEX.xy-extent.xy)/extent.zw;
}

void fragment() {
	float grit = dust(floor(paper*vec2(301.,124.)));
	float line = .026*sin(paper.y*14.)+.017*sin(paper.y*27.)+.011*(grit-.5);
	float edge = smoothstep(-.013,.016,(amount*1.114-.057)-paper.x-line);
	vec3 old = vec3(.136,.107,.083)*(.859+.312*grit);
	vec3 fresh = vec3(.004,.005,.006)*(.511+.974*grit);
	vec3 trace = mix(old,fresh,edge);
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(trace) : trace;
}
