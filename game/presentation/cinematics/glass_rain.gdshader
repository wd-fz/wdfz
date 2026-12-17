shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;

// All motion, including water returning after the sweep, uses the playhead.
uniform vec2 pivot;
uniform vec2 dimensions;
uniform vec2 impact;
uniform float phase = 0.0;
uniform float spread = 0.0;
uniform float amber = 0.0;
uniform float blade_angle;
uniform float swept_to;
uniform float rewet = 0.0;
uniform bool light_rain = false;
uniform bool simple = false;

vec2 hash22(vec2 p) {
	vec3 v = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.xx + v.yz) * v.zy);
}

float bead(vec2 p, float freq, float drift) {
	vec2 at = p * freq;
	float column = floor(at.x);
	float seed = hash22(vec2(column, 2.9)).x;
	at.y += drift * (0.11 + pow(seed, 3.0)) + seed * 6.1;
	vec2 key = hash22(floor(at));
	vec2 d = fract(at) - vec2(0.21, 0.31) - key * vec2(0.58, 0.35);
	float r = 0.024 + 0.16 * key.y * key.y;
	d.x += 0.074 * sin(12.0 * key.x + d.y * 5.0);
	d.y *= 0.91 - seed * 0.42;
	float dist = length(d);
	float rim = 1.0 - smoothstep(0.009, 0.061, abs(dist - r));
	float high = smoothstep(-0.048, 0.018, dot(d, vec2(-0.58, -0.82)));
	float tail = (1.0-smoothstep(0.003, 0.038, abs(d.x))) * smoothstep(r, r+0.069, d.y);
	return mix(0.36, 1.0, key.x) * (rim * (0.19 + high * 0.81) + tail * pow(seed, 4.0) * 0.22);
}

void fragment() {
	vec2 d = (UV - pivot) * dimensions;
	float angle = atan(d.y,-d.x);
	float r = length(d);
	float reach = smoothstep(0.173, 0.205, r) * (1.0-smoothstep(0.631, 0.66, r));
	float cleared = reach * smoothstep(0.077, 0.11, angle) * (1.0-smoothstep(swept_to-0.01, swept_to+0.01, angle));
	float film = 1.0 - cleared * (0.96 - 0.66 * rewet);
	float edge = reach * (1.0 - smoothstep(0.015, 0.049, abs(angle - blade_angle)));
	float smear = smoothstep(0.69, 0.96, sin(r*643.0 + 0.25*sin(r*544.0)));
	vec2 p = UV * dimensions;
	float water = bead(p, 25.0, phase*5.3);
	if (!simple) water += 0.64 * bead(p+0.23, 57.0, phase*0.73);
	water *= light_rain ? 0.6 : 1.0;
	float chip = 1.0 - smoothstep(0.0, 0.047, length((UV - impact) * dimensions));
	chip *= spread * (0.54 + 0.82 * hash22(floor(p*628.0)).x);
	float lamp = pow(1.0-smoothstep(0.0,0.28,UV.y),1.3);
	float rim = smoothstep(0.14, 0.48, abs(UV.x-0.47));
	float flash = amber * (0.28 + lamp + 1.15 * rim);
	ALBEDO = mix(vec3(0.19,0.31,0.36),vec3(0.76,0.31,0.064),clamp(flash,0.0,1.0));
	ALBEDO += chip * vec3(0.38,0.41,0.44);
	if (OUTPUT_IS_SRGB) { ALBEDO = sqrt(max(ALBEDO, vec3(0.0))); }
	ALPHA = clamp(film * (0.038 + rim*0.095 + water*0.47) + chip*0.76 + edge*0.14 + cleared*smear*0.036 + 0.1*flash,0.0,0.81);
}
