shader_type canvas_item;
render_mode unshaded, blend_mix;

uniform float snow = 0.0;
uniform float frost = 0.0;
uniform float mist = 0.0;

float flake(vec2 uv, float scale, float speed) {
	vec2 drift = vec2(0.05 * sin(TIME * speed), -TIME * speed);
	vec2 grid = (uv + drift) * scale;
	vec2 cell = floor(grid);
	float seed = fract(sin(dot(cell, vec2(31.2, 75.9))) * 984.31);
	vec2 center = fract(grid) - vec2(seed, fract(seed * 67.12));
	return (1.0 - smoothstep(0.025, 0.08, length(center))) * smoothstep(0.35, 0.7, seed);
}

void fragment() {
	float edge = smoothstep(0.36, 1.25, length(UV * 2.0 - 1.0));
	float flakes = snow * (0.60 * flake(UV, 21.0, 0.16) + 0.26 * flake(UV, 34.0, 0.10));
	float opacity = clamp(flakes + edge * frost * 0.26 + mist * 0.12, 0.0, 0.8);
	COLOR = vec4(vec3(0.76, 0.83, 0.88), opacity);
}
