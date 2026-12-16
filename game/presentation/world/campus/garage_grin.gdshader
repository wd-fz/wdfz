shader_type spatial;

uniform sampler2D enamel : source_color, hint_default_white, filter_linear_mipmap;

void fragment() {
	// A soft amber leak at either end of the bite. The baked colour keeps
	// each crown distinct all the way back to the recessed gums.
	vec3 tooth = texture(enamel, UV).rgb;
	vec3 amber = tooth * vec3(.20, .16, .085);
	ALBEDO = tooth * vec3(.75, .79, .83);
	EMISSION = amber * (OUTPUT_IS_SRGB ? vec3(1.) : vec3(.2, .16, .085));
	ROUGHNESS = .48;
	SPECULAR = .17;
}
