shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_test_disabled, depth_draw_never, fog_disabled, shadows_disabled;

uniform float growth : hint_range(0.,1.) = 0.;
uniform float breath : hint_range(0.,1.) = 0.;
uniform float melt : hint_range(0.,1.) = 0.;
uniform bool plain = false;
varying vec2 plane;

float h(vec2 p) {
	vec3 q = fract(p.xyx*vec3(.1071,.1099,.1037));
	q += dot(q,q.zxy+33.13);
	return fract((q.x+q.z)*q.y);
}

float n(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = smoothstep(vec2(0.),vec2(1.),fract(p));
	return mix(mix(h(cell),h(cell+vec2(1,0)),f.x),
		mix(h(cell+vec2(0,1)),h(cell+vec2(1)),f.x),f.y);
}

// Grow side branches rather than sliding a noise texture over the lens.
// The primary stem and its barbs terminate at the frost line.
float fronds(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = fract(p)-.5;
	float rot = 5.1*h(cell);
	f = mat2(vec2(cos(rot),sin(rot)),vec2(-sin(rot),cos(rot)))*f;
	float span = smoothstep(-.51,-.26,f.y)*(1.-smoothstep(.28,.49,f.y));
	float reach = mix(.295,.033,f.y+.5)*span;
	float y = (f.y-abs(f.x)*1.21)*12.6;
	float side = abs(fract(y)-.5);
	float ribs = (1.-smoothstep(.034,.156,side))*(1.-smoothstep(reach*.3,reach+.008,abs(f.x)));
	return span*max(ribs*.74,1.-smoothstep(.001,.018,abs(f.x)));
}

void vertex() {
	plane = VERTEX.xy;
	POSITION = vec4(plane,.5,1.);
}

void fragment() {
	vec2 p = plane*vec2(VIEWPORT_SIZE.x/VIEWPORT_SIZE.y,1.);
	float edge = max(abs(plane.x),abs(plane.y));
	float billow = n(p*4.9)*.46+n(p*13.7)*.32+n(p*36.1)*.22;
	float fine = n(p*107.);
	float reach = 1.29-.659*growth-.379*breath;
	float front = edge+.351*(billow-.5)+.118*(fine-.5)-reach;
	float a = smoothstep(-.104,.225,front);
	float ice = 0.;
	if (!plain && front>-.265) {
		vec2 u = p+.021*billow+.003*fine;
		ice = fronds(u*4.9)*.81+fronds(u*8.7-.39)*.67;
	}
	float spike = smoothstep(-.239,.105,front)*ice;
	float pearl = .21+.63*billow+.34*fine;
	vec3 tint = mix(vec3(.19,.279,.328),vec3(.639,.761,.822),pearl);
	ALBEDO = (OUTPUT_IS_SRGB ? sqrt(tint) : tint)*(1.-.42*melt);
	ALPHA = clamp((.10+.25*pearl)*a+.392*spike+.14*breath*billow,0.,.80)*(1.-melt);
}
