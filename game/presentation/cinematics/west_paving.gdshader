shader_type spatial;
render_mode diffuse_burley;

uniform sampler2D asphalt : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D paving : source_color, repeat_enable, filter_linear_mipmap;
uniform bool pavement;
uniform bool simple;
uniform vec2 cycle = vec2(400.);
uniform vec2 car;
uniform vec2 second_car;
varying vec2 p;

void vertex() {
	p = VERTEX.xz;
}

float stripe(float x, float w) {
	float a = max(.0008,fwidth(x)*.58);
	return 1.-smoothstep(w-a,w+a,abs(x));
}

float shadow(vec2 v) {
	vec2 d = max(abs(v)-vec2(.73,1.536),0.);
	float q = length(d);
	float contact = length(vec2(abs(v.x)-.757,abs(v.y)-1.22));
	return .6*(1.-smoothstep(.0,.69,q))+.35*(1.-smoothstep(.053,.47,contact));
}

float leaves(vec2 v) {
	float patch = 1.-smoothstep(1.45,4.,length(v*vec2(1.19,.98)));
	float grain = texture(paving,v*.213).r;
	return patch*(.21+.21*smoothstep(.08,.31,grain));
}

void fragment() {
	vec3 tex = texture(asphalt,p/7.85).rgb;
	vec3 tint;
	float dirt = tex.r;
	float shade = 1.;
	if (pavement) {
		vec2 tiles = vec2(p.x*3.1,p.y*1.733);
		vec3 stone = texture(paving,p*.416).rgb;
		vec2 gaps = abs(fract(tiles)-.5);
		float joint = max(stripe(gaps.x-.5,.014),stripe(gaps.y-.5,.011));
		tint = (.095+.367*stone+.33*tex)*vec3(1.21,1.14,1.);
		tint *= 1.-.277*joint;
		// A yellow tactile course set between the paving slabs.
		float strip = stripe(p.x+.3,.178);
		float ribs = stripe(fract((p.x+.3)*16.)-.5,.218);
		tint = mix(tint,vec3(.48,.288,.097)*(.651+stone.r+.32*ribs)*(1.-.32*joint),strip);
		shade *= 1.-.36*smoothstep(1.231,2.04,abs(p.x));
		vec2 delta = p-cycle;
		float base = 1.-smoothstep(.0,.57,length(delta*vec2(1.17,.61)));
		float hub = length(vec2(delta.x,abs(delta.y-.0725)-.5365));
		shade *= 1.-.35*base-.41*(1.-smoothstep(.028,.23,hub));
		if (!simple) shade *= 1.-leaves(vec2(p.x+.53,mod(p.y+4.49,8.)-4.));
	} else {
		tint = tex*vec3(.797,.86,.918)+vec3(.029,.037,.048);
		float lane = abs(abs(p.x)-1.708);
		tint *= 1.-.193*stripe(lane-.773,.216);
		float side = stripe(abs(p.x)-3.143,.051);
		float divide = stripe(abs(p.x)-.077,.038);
		float crossing = stripe(mod(p.x+.34,.78)-.39,.206)*stripe(p.y-7.327,1.706)*stripe(p.x,2.94);
		float stop = stripe(p.y-3.664,.169)*stripe(p.x+1.605,1.54);
		float wear = .63+.321*smoothstep(.025,.148,dirt);
		tint = mix(tint,vec3(.61,.414,.116)*wear,divide*(1.-stripe(p.y-7.327,1.833)));
		tint = mix(tint,vec3(.65,.641,.562)*wear,max(crossing,max(side,stop)));
		shade *= 1.-.57*smoothstep(3.117,3.51,abs(p.x));
		shade *= 1.-max(shadow(p-car),shadow(p-second_car));
		if (!simple) {
			float plane = 1.-leaves(vec2(abs(p.x)-3.034,mod(p.y+4.53,8.)-4.));
			shade *= plane;
		}
	}
	vec3 surface = tint*shade;
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(surface) : surface;
	EMISSION = ALBEDO*(OUTPUT_IS_SRGB ? .123 : .068);
	ROUGHNESS = .83;
	SPECULAR = .17;
}
