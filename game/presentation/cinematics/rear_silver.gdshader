shader_type spatial;
render_mode unshaded, fog_disabled;
uniform sampler2D view_behind : source_color, filter_linear, repeat_disable;
uniform float warmth = 0.0;

void fragment() {
	vec2 centred = UV - 0.5;
	vec2 metric = centred * vec2(2.65,1.0);
	vec2 corner = max(abs(metric) - vec2(1.226,0.405), vec2(0.0));
	float rim = smoothstep(0.073,0.095,length(corner));
	float r = dot(centred,centred);
	vec2 uv = centred * (0.975 + 0.036*r) + 0.5;
	vec3 back = texture(view_behind,vec2(1.0-uv.x,uv.y)).rgb;
	vec3 tint = mix(vec3(0.88,1.01,1.06),vec3(1.07,0.99,0.91),warmth);
	float sheen = 1.0 - smoothstep(0.0, 0.31, abs(uv.x + 0.11*uv.y - 0.18));
	// Retain detail in the low end of the reflection through the campus grade.
	// Keep headlamps and the defroster strips well below clipping.
	vec3 shadow = max(back,vec3(0.0));
	shadow += (sqrt(shadow)-shadow)*0.16*(1.0-smoothstep(0.12,0.54,shadow));
	vec3 result = shadow * tint * (1.18 - 0.55 * r);
	result += vec3(0.011,0.019,0.022)*(0.45+0.6*sheen);
	result += vec3(0.18,0.157,0.112) * pow(1.0-uv.y,15.0) * warmth;
	ALBEDO = mix(result,vec3(0.006,0.009,0.012),rim);
}
