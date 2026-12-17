shader_type spatial;
render_mode diffuse_burley;

// Brush marks run across the reader, including around its two returns.
uniform sampler2D steel : source_color, filter_linear_mipmap, repeat_enable;
uniform bool plain = false;
varying vec3 local;

void vertex() {
	local = VERTEX;
}

void fragment() {
	vec2 p = vec2(local.z+local.x*.92,local.y);
	vec3 stock = texture(steel,p*vec2(1.4,3.)).rgb;
	float grain = dot(stock,vec3(.22,.7,.08));
	float value = dot(COLOR.rgb,vec3(.2,.67,.13));
	float brushed = smoothstep(.22,.65,value);
	vec3 base = pow(COLOR.rgb,vec3(2.18));
	vec3 panel = base*mix(1.,.64+.63*grain,brushed);
	vec3 ray = (INV_VIEW_MATRIX*vec4(reflect(-VIEW,NORMAL),0.)).xyz;
	float sky = smoothstep(-.43,.87,ray.y);
	float arch = abs(ray.z*.71+ray.x*.37+.18);
	float glint = 1.-smoothstep(.015,.56,arch);
	float shade = smoothstep(.035,.97,local.y);
	float band = .064+.27*sky+.18*glint+.036*grain;
	if (!plain) {
		// Thin reflections of the railings, softened on worn metal.
		float bars = sin((ray.z+ray.x*.12)*46.);
		band *= 1.-.11*smoothstep(.33,.92,bars);
	}
	vec3 glow = (panel*band+vec3(.026,.036,.043)*brushed*(glint+.27))*(.396+.604*shade);
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(panel) : panel;
	EMISSION = OUTPUT_IS_SRGB ? sqrt(glow)*.78 : glow;
	METALLIC = .19+.46*brushed;
	ROUGHNESS = .49-.187*brushed+.12*grain;
	SPECULAR = .29;
}
