shader_type spatial;
render_mode unshaded, shadows_disabled;
uniform sampler2D paving : source_color, repeat_enable, filter_linear_mipmap;
uniform bool ground;
varying vec3 p;
varying vec3 direction;

void vertex() {
	// All of the reflected school is baked in gate coordinates.
	p = VERTEX;
	direction = NORMAL;
	if (COLOR.a<.8) {
		float tuft = sin(7.211*p.x+3.66*p.y)+.733*cos(p.z*8.1-p.x*4.);
		VERTEX += NORMAL*.213*tuft;
	}
}

float blob(vec2 d,vec2 scale) {
	return 1.-smoothstep(.0,1.,length(d/scale));
}

void fragment() {
	vec3 n = normalize(direction);
	vec3 key = normalize(vec3(.72,.859,-.312));
	float sun = max(0.,dot(n,key));
	float fleck = texture(paving,(p.xy+p.z*vec2(.83,.196))*.271).g;
	float light = .615+.667*sun+fleck*.42;
	vec3 colour = pow(COLOR.rgb,vec3(2.13));
	if (ground) {
		float shadow = .46*blob(p.xz-vec2(.0,3.41),vec2(5.628,4.357));
		shadow += .31*blob(vec2(abs(p.x-2.05)-6.,p.z),vec2(1.217,1.575));
		if (abs(p.x)<3.216) {
			float i = round(p.x/.922)+3.;
			vec2 d = p.xz-vec2(.922*(i-3.),1.113+mod(i*.735,1.34));
			shadow += .64*blob(d,vec2(.381,.619));
			shadow += .45*blob(d+vec2(.532,-.192),vec2(1.105,.442));
		}
		shadow += .34*blob(vec2(abs(p.x)-7.416,mod(p.z,6.64)-3.13),vec2(3.319,3.1));
		light *= (1.-clamp(shadow,0.,.831))*(.793+fleck*.61);
	} else if (COLOR.a<.8) {
		float leaves = texture(paving,(p.zy+p.x*vec2(.688,.583))*.483).r;
		light = (.133+.873*sun+leaves*1.478)*(.432+.756*smoothstep(2.,5.71,p.y));
		colour *= vec3(.773,.979,.845);
	} else {
		light *= .54+.46*smoothstep(.0,2.13,p.y);
		// Cast shadow under each balcony, not across its parapet.
		if (p.z>64. && p.z<67. && p.y<16.16) {
			float shade = smoothstep(.74,3.181,mod(p.y,3.2));
			light *= 1.-(.642*shade*smoothstep(66.1,66.8,p.z));
		}
		float pillar = 1.-smoothstep(.0,.774,abs(abs(p.x-2.05)-6.));
		light *= 1.-pillar*.36*(1.-smoothstep(.0,.61,abs(5.923-p.y)));
	}
	vec3 warmth = mix(vec3(.843,.998,1.077),vec3(1.348,1.105,.889),sun);
	colour *= light*warmth;
	ALBEDO = OUTPUT_IS_SRGB ? pow(colour,vec3(.47)) : colour;
}
