shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

// Several depth-tested cross sections of the same moving fog bank.
// The feet and the face can be on opposite sides of the denser layer.
uniform float seconds;
uniform float density;
uniform vec2 mouth = vec2(0.);
uniform float eye_height = 1.65;
uniform float seed;
uniform bool low;
uniform vec3 haze : source_color = vec3(.496, .581, .616);
varying vec2 plane;

float hash(vec2 p) {
	vec3 x = fract(p.xyx * vec3(.1031, .1077, .1135));
	x += dot(x, x.zxy + 33.33);
	return fract((x.x + x.y) * x.z);
}

float billow(vec2 p) {
	vec2 c = floor(p);
	vec2 f = smoothstep(vec2(0.), vec2(1.), fract(p));
	return mix(mix(hash(c),hash(c+vec2(1,0)),f.x), mix(hash(c+vec2(0,1)),hash(c+vec2(1)),f.x),f.y);
}

void vertex() {
	plane = VERTEX.xy;
}

void fragment() {
	vec2 p = plane * vec2(.816, 2.18) + vec2(.187 * seconds + seed, seed * .371 - .071 * seconds);
	float first = billow(p);
	p = p.yx * 1.97 + vec2(first, .26 * seconds - first);
	float f = .62 * first + .38 * billow(p);
	if (!low) {
		p = p.yx * 2.147 + vec2(.133 * seconds, 3.4 * f);
		f = .724 * f + .19 * billow(p) + .086 * billow(p * 3.14);
	}
	float floor_mist = 1. - smoothstep(-1.46, -.61, plane.y + .487 * (first - .5));
	float lit = .733 + .303 * f + .116 * smoothstep(-.67, .37, plane.y);
	ALBEDO = haze * lit;
	// Fade out before a depth slice reaches the paving. Vary the
	// transition height with the same eddies that shape the bank.
	float fringe = smoothstep(.008, .61 + .416 * first, plane.y + eye_height);
	if (mouth.x > .0) {
		float height = plane.y+eye_height+.635*(f-.47);
		float side = abs(plane.x)+.812*(first-.56);
		fringe *= 1.-smoothstep(mouth.x-.531,mouth.x+.716,side);
		fringe *= 1.-smoothstep(mouth.y-.74,mouth.y+.231,height);
	}
	ALPHA = min(.969, density * (.36 + .61 * smoothstep(.143, .796, f) + .246 * floor_mist)) * fringe;
}
