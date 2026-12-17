shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, depth_draw_never;

// A real, separately lit actor is clipped to this pane. All changes are
// sampled by the director. There is no shader clock to keep running on pause.
uniform sampler2D reflection : filter_linear, repeat_disable;
uniform bool mirror = false;
uniform bool trace_only = false;
uniform bool charcoal = false;
uniform bool flip_hand = false;
uniform bool reduced = false;
uniform float breath : hint_range(0.0, 1.0) = 0.0;
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float split : hint_range(0.0, 1.0) = 0.0;
uniform float damp : hint_range(0.0, 1.0) = 0.0;
uniform float print_amount : hint_range(0.0, 1.0) = 0.0;
uniform vec2 palm_uv = vec2(0.31, 0.45);
uniform float palm_size = 0.32;
uniform float stretch = 1.0;
uniform float exposure = 1.0;

float hash21(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973));
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float grain(vec2 uv) {
	vec2 a = floor(uv);
	vec2 f = smoothstep(vec2(0.), vec2(1.), fract(uv));
	return mix(mix(hash21(a),hash21(a+vec2(1,0)),f.x),
		mix(hash21(a+vec2(0,1)),hash21(a+vec2(1,1)),f.x),f.y);
}

float pad(vec2 p, vec2 a, vec2 b, float radius) {
	vec2 v = b-a;
	float t = clamp(dot(p-a,v)/dot(v,v),0.,1.);
	float width = radius*(.87+.13*cos(11.*t));
	return length(p-a-t*v)-width;
}

// Three contact patches leave a shallow hollow at the centre of the palm.
// The thumb opposes the other fingers. UV increases down the glass.
float palm(vec2 p) {
	float d = length((p-vec2(.035,.092))*vec2(.77,1.48))-.134;
	d = min(d, length((p-vec2(-.078,.20))*vec2(1.26,.91))-.127);
	d = min(d, length((p-vec2(.100,.185))*vec2(1.33,.86))-.101);
	d = min(d, length((p-vec2(.008,.215))*vec2(.92,1.32))-.148);
	d = min(d, pad(p,vec2(-.13,.158),vec2(-.287,-.046),.044));
	p.y = p.y < 0. ? p.y/stretch : p.y;
	d = min(d, pad(p,vec2(-.101,-.002),vec2(-.158,-.318),.036));
	d = min(d, pad(p,vec2(-.018,-.02),vec2(-.036,-.38),.039));
	d = min(d, pad(p,vec2(.068,-.001),vec2(.091,-.334),.036));
	d = min(d, pad(p,vec2(.145,.025),vec2(.207,-.224),.030));
	return d;
}

float fissures(vec2 p, float age) {
	float radius = length(p);
	float angle = atan(p.y,p.x+.00001);
	float sector = floor(angle*1.75+.5);
	float dir = sector/1.75 + .28*(hash21(vec2(sector,5.))-.5);
	float jitter = grain(vec2(radius*41.,sector))*2.-1.;
	float line = radius*(angle-dir)+.009*jitter+.032*sin(radius*14.+sector)*radius;
	float branch = abs(line-smoothstep(.12,.33,radius)*.052)+.003*step(.48,hash21(vec2(sector,3.)));
	float dist = min(abs(line),branch+.0015);
	float arc = min(abs(radius-.053-.01*sin(7.*angle)),abs(radius-.116+.012*jitter));
	if (hash21(vec2(sector,2.))>.36) { dist = min(dist,arc+.0004); }
	float reach = age*(.27+.53*hash21(vec2(sector,1.)));
	float aa = max(.00135,fwidth(p.x)*.71);
	return (1.-smoothstep(.00045,.0009+aa,dist))*(1.-smoothstep(reach-.04,reach,radius));
}

void fragment() {
	vec2 p = UV-vec2(.5);
	float rim = smoothstep(.38,.52,max(abs(p.x),abs(p.y)));
	float grit = hash21(floor(UV*435.));
	float vapor = grain(UV*vec2(13.,17.))*.60+grain(UV*vec2(53.,94.))*.26+.14*grit;
	vec3 stock = vec3(.058,.088,.094);
	float opacity = 1.;
	if (!trace_only) {
		vec2 sample_uv = vec2(1.-UV.x,UV.y);
		if (!reduced) {
			sample_uv.y += .00075*sin(76.*UV.x+.63)*(1.+breath);
			sample_uv.x += .0011*(vapor-.5)+.003*split*sign(p.x-.015);
		}
		vec4 cast = texture(reflection,sample_uv);
		// SubViewport colour is display-referred. Preserve its shadow
		// detail when the parent camera applies the campus grade.
		vec3 cast_color = pow(max(cast.rgb,vec3(0.)),vec3(1.42));
		stock = mix(stock*.32,cast_color,cast.a);
	}
	if (mirror) {
		stock = stock*vec3(.87,.956,.994)*exposure;
		stock += vec3(.025,.036,.038)*(.125+rim*vapor);
		stock += .015*smoothstep(.94,1.,cos(8.*(p.x+p.y*.35))) * exposure;
		float crack = fissures(UV-vec2(.34,.454),split);
		stock = mix(stock,vec3(.61,.712,.75),crack*.33*exposure);
	} else {
		vec2 tile = UV*vec2(53.,61.);
		vec2 seed = floor(tile);
		vec2 centre = vec2(hash21(seed),hash21(seed+1.7))*.58+.21;
		vec2 drop = (fract(tile)-centre)*vec2(1.1,.76);
		float beads = step(.59,hash21(seed+6.23))*(1.-smoothstep(.09,.20,length(drop)));
		vec2 spot = (UV-palm_uv)/palm_size;
		if (flip_hand) spot.x = -spot.x;
		spot = mat2(vec2(.988,.152),vec2(-.152,.988))*spot;
		float waves = grain(spot*vec2(107.,7.));
		float imprint = palm(spot)+(.5-grit)*.016+.011*(.48-waves);
		float edge = 1.-smoothstep(.004,.027,abs(imprint));
		float mark = (1.-smoothstep(-.012,.014,imprint))*print_amount;
		float hollow = 1.-smoothstep(.04,.105,length((spot-vec2(.032,.156))*vec2(.95,1.3)));
		float crease = abs(spot.y-.096+.047*sin(spot.x*12.-.25));
		crease = min(crease,abs(spot.y-.19+.099*sin(spot.x*8.+1.)));
		float lines = 1.-smoothstep(.002,.010,crease);
		float band = smoothstep(.82,1.,cos(spot.y*60.+1.6*sin(spot.x*19.)))*step(spot.y,-.01);
		mark *= clamp(.62+.43*waves-.54*hollow-.39*lines-.35*band,.09,1.);
		float fog = (.17+.68*vapor+.15*grit)*(.185+rim*.35+breath*.52);
		fog *= 1.-.42*beads;
		vec3 haze = vec3(.205,.292,.322);
		stock = mix(stock,haze,fog*.38);
		stock = mix(stock,vec3(.286,.391,.42),mark*(.44+.28*grit));
		stock += vec3(.073,.095,.109)*edge*print_amount;
		stock += .09*smoothstep(.04,.13,length(drop))*beads*damp;
		opacity = trace_only ? min(.88, .15*rim+.37*fog+.74*mark+.22*edge*print_amount) : .91;
		if (charcoal) {
			float dry = smoothstep(.1,.48,vapor*.67+.33*grit);
			stock = vec3(.008,.006,.005)*(.67+.53*grit);
			opacity = min(.96,mark*(.64+.53*dry)+.16*edge*grit*print_amount);
		}
	}
	// Compatibility outputs display colour directly. The RD renderers
	// apply the transfer curve when they resolve the parent viewport.
	stock *= 1.-.36*rim;
	ALBEDO = OUTPUT_IS_SRGB ? pow(max(stock,vec3(0.)),vec3(.455)) : stock;
	ALPHA = opacity*progress;
}
