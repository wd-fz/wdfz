shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;

// Centred between the first and last marks. Shoe positions are local
// to the same patch of pavement, so the damp tread stays on the ground.
uniform vec4 soles;
uniform vec2 stride;
uniform vec2 step_height;
uniform float extent;
uniform float costume_scale;
uniform float walked;
uniform float contacts;
uniform bool low;
varying vec2 field;

void vertex() {
	field = VERTEX.xz;
}

float grip(vec2 q, float side) {
	float wide = .046 - .009*smoothstep(.016,.066,q.y);
	q.x += side*.093*q.y;
	float heel = length((q-vec2(0.,.061))*vec2(1.38,.921))-.047;
	q.y += .048;
	float toe = length(vec2(q.x*1.56, q.y))-.077;
	float bridge = length(vec2((q.x-.012*side)*1.47,q.y-.058))-.037;
	float d = min(min(heel,toe),bridge);
	float edge = 1.0-smoothstep(-.003,.003,d);
	float groove = abs(fract(32.*(q.y-.46*abs(q.x)))-.5);
	float bands = mix(.33,1.,smoothstep(.045,.235,groove));
	return edge*bands*(1.-smoothstep(wide-.003,wide+.018,abs(q.x)));
}

float shade(vec2 q, float lift) {
	q.y = max(abs(q.y)-.036,0.);
	float dist = length(q*vec2(1.56,1.));
	float soft = 1.-smoothstep(.018,.185+lift*.057,dist);
	float tight = 1.-smoothstep(.043,.103,dist);
	return (.36*soft+.56*tight)*(1.-.878*lift);
}

void fragment() {
	vec2 p = field-soles.xy;
	vec2 q = field-soles.zw;
	float spot = extent*.5-walked;
	vec2 a = p-vec2(0.,spot-stride.x*costume_scale);
	vec2 b = q-vec2(0.,spot-stride.y*costume_scale);
	float dark = max(shade(a,step_height.x),shade(b,step_height.y));
	float body = 1.-smoothstep(.038,.349,length(vec2(field.x,field.y-spot+.049)));
	// The first damp pair is already on the stopping mark.
	p.y += .5*extent;
	q.y += .5*extent;
	float wet = max(grip(p,1.),grip(q,-1.));
	if (!low) {
		float spacing = .25*extent;
		wet = max(wet,grip(p-vec2(0.,spacing*3.),1.)*smoothstep(.96,1.06,contacts));
		wet = max(wet,grip(q-vec2(0.,spacing*2.),-1.)*smoothstep(1.96,2.06,contacts));
		wet = max(wet,grip(p-vec2(0.,spacing),1.)*smoothstep(2.96,3.06,contacts));
	}
	float ink = max(wet*.46,dark);
	ALBEDO = vec3(.0011,.0026,.0031);
	ALPHA = min(.896,ink+body*.166);
}
