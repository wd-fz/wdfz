shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_never, shadows_disabled, fog_disabled;

// The front and back faces of one expanding ellipsoid bound a short
// optical path. Evaluate density along the interior, not on its skin.
uniform bool simple = false;
uniform vec3 vapour : source_color = vec3(.823, .896, .931);
varying vec3 local;
varying vec3 eye;
varying vec4 gust;

float seed(vec3 v) {
	v = fract(v * vec3(.1031, .1107, .0973));
	v += dot(v, v.yzx + 31.49);
	return fract((v.x + v.z) * v.y);
}

float noise3(vec3 x) {
	vec3 p = floor(x);
	vec3 t = smoothstep(vec3(0.), vec3(1.), fract(x));
	float a = mix(seed(p), seed(p + vec3(1,0,0)), t.x);
	float b = mix(seed(p + vec3(0,1,0)), seed(p + vec3(1,1,0)), t.x);
	float c = mix(seed(p + vec3(0,0,1)), seed(p + vec3(1,0,1)), t.x);
	float d = mix(seed(p + vec3(0,1,1)), seed(p + vec3(1)), t.x);
	return mix(mix(a, b, t.y), mix(c, d, t.y), t.z);
}

void vertex() {
	local = VERTEX;
	eye = inverse(MODELVIEW_MATRIX)[3].xyz;
	gust = INSTANCE_CUSTOM;
}

void fragment() {
	vec3 ray = normalize(local - eye);
	float depth = clamp(-dot(local, ray), 0., 1.);
	vec3 middle = local + depth * ray;
	vec3 p = middle * 2.5 + vec3(gust.z, -gust.x * 1.5, gust.w);
	float plume = noise3(p);
	if (!simple) {
		vec3 q = p.zyx * 2.23 + vec3(gust.x, plume * 2., -gust.x);
		plume = .61 * plume + .26 * noise3(q) + .13 * noise3(q.zxy * 2.24);
	}
	float transmission = max(0., 1. - dot(middle, middle));
	float density = smoothstep(.16, .72, plume) * transmission * depth;
	ALBEDO = vapour * (.84 + .25 * plume + .067 * middle.y);
	ALPHA = clamp(gust.y * density, 0., .65);
}
