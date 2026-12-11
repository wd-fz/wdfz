shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;

void fragment() {
	vec2 step_px = SCREEN_PIXEL_SIZE * 2.25;
	vec2 horizontal = vec2(step_px.x, 0.0);
	vec2 vertical = vec2(0.0, step_px.y);
	vec3 behind = texture(screen, SCREEN_UV).rgb * 0.20;
	behind += (texture(screen, SCREEN_UV + horizontal).rgb
		+ texture(screen, SCREEN_UV - horizontal).rgb
		+ texture(screen, SCREEN_UV + vertical).rgb
		+ texture(screen, SCREEN_UV - vertical).rgb) * 0.115;
	behind += (texture(screen, SCREEN_UV + step_px).rgb
		+ texture(screen, SCREEN_UV - step_px).rgb
		+ texture(screen, SCREEN_UV + horizontal - vertical).rgb
		+ texture(screen, SCREEN_UV - horizontal + vertical).rgb) * 0.085;
	COLOR = vec4(mix(behind, COLOR.rgb, COLOR.a), 1.0);
}
