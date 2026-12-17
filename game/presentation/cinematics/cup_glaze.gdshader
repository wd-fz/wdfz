shader_type spatial;
render_mode unshaded, cull_disabled;

// Porcelain seen from inside. The original transfer shows through the glaze.
uniform sampler2D transfer : source_color, filter_linear_mipmap, repeat_enable;
uniform float show_transfer : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	float depth = UV.y;
	float angle = UV.x * 6.283185;
	float side = 0.54 + 0.46 * cos(angle - 0.93);
	vec3 cream = vec3(0.68, 0.66, 0.57);
	vec3 cobalt = vec3(0.056, 0.126, 0.165);
	vec3 tone = mix(cream, vec3(0.16, 0.23, 0.24), depth * depth);
	tone *= 0.41 + 0.59 * side;
	vec3 print_color = texture(transfer, vec2(1.0 - UV.x, depth)).rgb;
	tone *= mix(vec3(1.0), print_color, 0.32 * show_transfer);
	float line = 1.0 - smoothstep(0.003, 0.017, abs(depth - 0.034));
	line += 1.0 - smoothstep(0.001, 0.009, abs(depth - 0.065));
	line += 1.0 - smoothstep(0.006, 0.021, abs(depth - 0.923));
	tone = mix(tone, cobalt, line * 0.84);
	tone += 0.12 * pow(side, 21.0) * (1.0 - depth);
	ALBEDO = tone;
}
