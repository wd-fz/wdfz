shader_type spatial;
render_mode cull_disabled, unshaded;

// The three hits have separate centres on the wall. Wrinkles carry the
// displacement around the opening and die out before the next hit.
uniform vec3 age = vec3(-1.);
uniform float crinkle = 0.;
uniform float motion = 1.;
uniform float opening = 1.;
varying vec3 local;

float wave(vec2 point, vec2 hit, float seconds) {
	float distance_to_hit = length(point - hit);
	float t = max(0., seconds - distance_to_hit * .135);
	return sin(t * 67.) * exp(-13.7 * t - 2.85 * distance_to_hit);
}

void vertex() {
	vec2 p = VERTEX.xz;
	float knocking = wave(p, vec2(.34, .13), age.x)
		+ wave(p, vec2(-.26, -.32), age.y) + wave(p, vec2(.19, .33), age.z);
	float loose = 1. - smoothstep(-.108, .0, VERTEX.y);
	float fold = sin(UV.x * 131.95 + UV.y * 13.) * sin(UV.x * 69.11 - UV.y * 9.);
	VERTEX.xz -= p * (.098 * knocking + fold * crinkle * .052) * loose * motion;
	local = VERTEX;
}

void fragment() {
	// Stretched plastic catches a narrow grey-blue highlight along each
	// ridge. Keep the interior cool as light leaves through the opening.
	float seam = 1. - smoothstep(.0, .0038, abs(local.y + .116));
	float edge = pow(1. - abs(dot(NORMAL, VIEW)), 3.);
	float roll = smoothstep(-.1, .018, local.y);
	float gloss = .5 + .5 * sin(UV.x * 245.044 + UV.y * 4.5);
	vec3 n = normalize(NORMAL);
	vec3 r = reflect(-VIEW,n);
	vec3 source = normalize(vec3(-.29,.34,-.91));
	float ridges = .5+.5*sin(175.93*UV.x+6.*UV.y+sin(62.83*UV.x)*3.);
	float streak = pow(abs(dot(r,source)),12.);
	float scatter = pow(abs(dot(n,source)),2.);
	float strip = 1.-smoothstep(.0,.32,abs(r.y+.04));
	float light = .21+.13*scatter+.26*streak+.29*strip+.43*roll+.08*edge;
	float sheen = light*(.32+.68*pow(ridges,2.5))*(.72+.28*gloss)+.12*seam;
	vec3 film = vec3(.067,.077,.084) + vec3(.338,.39,.412)*sheen;
	film *= .29 + .71 * opening;
	ALBEDO = OUTPUT_IS_SRGB ? film : pow(film, vec3(2.15));
}
