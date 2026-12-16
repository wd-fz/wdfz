shader_type spatial;
render_mode cull_disabled;

uniform sampler2D ash : source_color, filter_linear_mipmap;
uniform sampler2D detail : hint_normal, filter_linear_mipmap;
uniform float white_phase : hint_range(0.0, 1.0) = 0.0;

// X02's pivot sits just below the skull. Keep the roll of the jaw
// visible against the neck as the face goes through its white phase.
varying float neck;

void vertex() {
	float jaw = -.014 + .055 * smoothstep(-.080, .024, VERTEX.z);
	neck = smoothstep(-.002, .041, jaw - VERTEX.y);
}

void fragment() {
	vec3 skin = texture(ash, UV).rgb;
	vec3 pigment = OUTPUT_IS_SRGB ? skin : sqrt(skin);
	float luma = dot(pigment, vec3(.2126, .7152, .0722));
	// Charcoal and chalk share the same cracked surface. The floor of each
	// fissure, the sockets and the unrolled mouth stay dark when it flares.
	float grain = .62 * smoothstep(.014, .189, luma) + .38 * luma * 3.;
	float lip = smoothstep(.746, .76, UV.y);
	float throat = lip * smoothstep(.815, .92, UV.y);
	float chalk = (.016 + .601 * grain) * (1.0 - .69 * throat);
	vec3 black = pigment * vec3(.556, .58, .614);
	vec3 white = vec3(chalk) + (pigment - luma) * (.41 + .47 * lip);
	float phase = white_phase * (1.0 - .96 * neck);
	vec3 tone = mix(black, white, phase);
	vec3 glow = mix(black * .17, white * .73, phase);
	ALBEDO = OUTPUT_IS_SRGB ? tone : tone * tone;
	EMISSION = OUTPUT_IS_SRGB ? glow : glow * glow;
	NORMAL_MAP = texture(detail, UV).rgb;
	ROUGHNESS = mix(.516, .415, lip);
	SPECULAR = mix(.31, .023, throat);
}
