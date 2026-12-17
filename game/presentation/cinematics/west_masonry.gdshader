shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap;
varying vec3 p;
varying vec3 toward;

void vertex() {
	p = VERTEX;
	toward = CAMERA_POSITION_WORLD-(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}

void fragment() {
	vec3 tint = pow(COLOR.rgb,vec3(2.13));
	float fleck = texture(grain,(p.xy+p.z*vec2(.82,.093))*.22).g;
	float apron = smoothstep(.0,1.38,p.y);
	float canopy = 1.-smoothstep(.0,1.271,abs(p.y-2.819));
	float slab = 1.-smoothstep(.09,1.68,abs(mod(p.y-.344,3.24)-2.9));
	float cavity = p.x< -7.3 ? .32*canopy+.253*slab*apron : .0;
	float shade = (.739+.261*apron)*(.806+.541*fleck)*(1.-cavity);
	tint *= shade;
	if (COLOR.a < .74) {
		// Cool sky above the gate and the reflected uprights of the fence.
		vec3 reflected = reflect(-normalize(toward),vec3(1.,0.,0.));
		vec3 line = p+reflected*(13.92/max(.17,reflected.x));
		float gap = abs(fract(line.z*1.53)-.5);
		float post = 1.-smoothstep(.026,.08,gap);
		float sky = smoothstep(1.,3.14,line.y);
		float film = .36*sky+.12+.09*post*(1.-sky);
		tint += vec3(.22,.294,.328)*film;
	}
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(max(tint,vec3(.0))) : tint;
	EMISSION = ALBEDO*(OUTPUT_IS_SRGB ? .22 : .108);
	ROUGHNESS = .816;
	SPECULAR = .13;
}
