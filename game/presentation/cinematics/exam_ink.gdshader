shader_type spatial;
render_mode cull_disabled, shadows_disabled;

// X is elapsed path length, including the pauses between strokes.
uniform float written = 0.0;
uniform vec3 ink : source_color = vec3(.082, .126, .213);

void fragment() {
	if (UV.x > written) { discard; }
	ALBEDO = ink;
	ROUGHNESS = .83;
}
