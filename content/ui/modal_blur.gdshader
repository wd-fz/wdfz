shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform bool compact = false;

void fragment() {
	float radius = clamp(2.25 / (720.0 * SCREEN_PIXEL_SIZE.y), 1.5, 5.5);
	vec2 uv = SCREEN_UV;
	if (compact) {
		// Linear filtering at each 2x2 block center averages four texels.
		// Keep all five taps on that half-resolution grid without a mip chain.
		vec2 block_uv = 2.0 * SCREEN_PIXEL_SIZE;
		uv = (floor(uv / block_uv) + vec2(0.5)) * block_uv;
		radius = 2.0 * floor(0.5 * radius + 0.5);
	}
	vec2 step_px = SCREEN_PIXEL_SIZE * radius;
	vec2 horizontal = vec2(step_px.x, 0.0);
	vec2 vertical = vec2(0.0, step_px.y);
	vec3 behind = texture(screen, uv).rgb * 0.20;
	if (!compact) {
		behind += (texture(screen, uv + horizontal).rgb
			+ texture(screen, uv - horizontal).rgb
			+ texture(screen, uv + vertical).rgb
			+ texture(screen, uv - vertical).rgb) * 0.115;
	}
	behind += (texture(screen, uv + step_px).rgb
		+ texture(screen, uv - step_px).rgb
		+ texture(screen, uv + horizontal - vertical).rgb
		+ texture(screen, uv - horizontal + vertical).rgb) * (compact ? 0.20 : 0.085);
	COLOR = vec4(mix(behind, COLOR.rgb, COLOR.a), 1.0);
}
