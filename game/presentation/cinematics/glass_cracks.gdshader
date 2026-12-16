shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;

uniform float spread = 0.0;
uniform float amber = 0.0;

void fragment() {
	// Each ribbon carries a different fracture front along its second UV.
	float age = spread - UV.y;
	float edge = smoothstep(-0.018, 0.035, age);
	float core = 1.0 - smoothstep(0.02, 0.31, abs(UV.x - 0.38));
	float shade = 1.0 - smoothstep(0.11, 0.25, abs(UV.x - 0.72));
	float feather = smoothstep(0.0, 0.21, min(UV.x, 1.0 - UV.x));
	float fresh = 1.0 - smoothstep(0.0, 0.15, age);
	vec3 cold = vec3(0.36, 0.54, 0.61);
	vec3 warm = vec3(0.85, 0.48, 0.15);
	vec3 tint = mix(cold, warm, amber * 0.61);
	ALBEDO = mix(vec3(0.023,0.033,0.041), tint, (0.37 + core * 0.72) * (1.0 - 0.82 * shade));
	ALBEDO += vec3(0.24, 0.27, 0.28) * fresh;
	if (OUTPUT_IS_SRGB) { ALBEDO = sqrt(max(ALBEDO, vec3(0.0))); }
	ALPHA = feather * edge * (0.36 + 0.51 * COLOR.r + 0.12 * COLOR.g);
}
