shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, fog_disabled;

uniform bool vacant = false;
uniform bool reaching = false;
uniform float strength = 1.;
uniform vec2 step_height;
uniform vec2 stride;
uniform float seed = 0.;

float grit(vec2 p) {
	vec3 t = fract(p.xyx*vec3(.2371,.1531,.1013));
	t += dot(t,t.zyx+29.73);
	return fract((t.x+t.z)*t.y);
}

float sole(vec2 p) {
	float toe = length((p-vec2(0.,-.074))*vec2(6.4,3.52));
	float heel = length((p-vec2(.021,.134))*vec2(7.7,6.37));
	return 1.-smoothstep(.18,1.08,min(toe,heel));
}

float limb(vec2 p, vec2 a, vec2 b, float r0, float r1) {
	vec2 axis = b-a;
	float t = clamp(dot(p-a,axis)/dot(axis,axis),0.,1.);
	float width = mix(r0,r1,t);
	return 1.-smoothstep(width-.008,width+.008,length(p-mix(a,b,t)));
}

float fingers(vec2 point, vec2 direction) {
	vec2 axis = normalize(direction);
	vec2 q = vec2(dot(point,vec2(-axis.y,axis.x)),dot(point,axis));
	float hand = limb(q,vec2(0.),vec2(0.,.094),.031,.049);
	hand = max(hand,limb(q,vec2(.02,.048),vec2(.084,.107),.024,.011));
	for (int i=0;i<4;i++) {
		float j = float(i)-1.5;
		float tip = .211-.023*abs(j-.26)-.006*j*j;
		hand = max(hand,limb(q,vec2(j*.023,.092),vec2(j*.042,tip),.017,.008));
	}
	return hand;
}

void fragment() {
	vec2 p = UV-.5;
	if (reaching) {
		vec2 q = p*vec2(3.986,3.26);
		float side = sign(q.x);
		q.x = abs(q.x);
		q.y -= -.25+stride.x*.465;
		vec2 profile = q-vec2(0.,.251);
		float head = 1.-smoothstep(.129,.151,length(profile*vec2(1.11,.861)));
		head = max(head,limb(q,vec2(.0,.047),vec2(.0,.185),.075,.066));
		head = max(head,limb(q,vec2(.108,.245),vec2(.118,.214),.028,.021));
		float coat = limb(q,vec2(0.,-1.21),vec2(0.,-.107),.174,.193);
		coat = max(coat,limb(q,vec2(.057,-.04),vec2(.211,-.084),.129,.103));
		vec2 elbow = mix(vec2(.363,.028),vec2(.707,-.028),stride.y);
		vec2 wrist = mix(vec2(.435,.349),vec2(1.328,.163),stride.y);
		wrist.y += side*.043;
		float reach = limb(q,vec2(.192,-.063),elbow,.098,.075);
		reach = max(reach,limb(q,elbow,wrist,.077,.044));
		float palm = fingers(q-wrist,mix(vec2(-.16,.93),vec2(.97,.067),stride.y));
		float shade = max(max(head,coat),max(reach,palm));
		float pool = 1.-smoothstep(.186,.496,length(p*vec2(.99,.895)));
		vec3 spill = OUTPUT_IS_SRGB ? vec3(.432,.475,.49) : vec3(.168,.196,.213);
		ALBEDO = mix(spill,vec3(.0004,.0008,.0015),shade);
		ALPHA = mix(.254,.893,shade)*strength*pool;
	} else if (vacant) {
		// A chalk X and two short stops, worn through by shoes.
		vec2 q = vec2(p.x-p.y,p.x+p.y)*.707;
		float dust = grit(floor(UV*vec2(153.,189.)));
		float width = max(.007,fwidth(q.x)*.63);
		float line = min(abs(q.x),abs(q.y));
		float cross_mark = (1.-smoothstep(.01-width,.017+width,line))
			*(1.-smoothstep(.268,.291,max(abs(q.x),abs(q.y))));
		float stop = (1.-smoothstep(.007,.018+width,abs(abs(p.y)-.316)))
			*(1.-smoothstep(.079,.094,abs(p.x)));
		float rub = grit(floor(p*27.+seed));
		ALBEDO = OUTPUT_IS_SRGB ? vec3(.81,.79,.707) : vec3(.63,.59,.464);
		ALPHA = max(cross_mark,stop)*(.36+.57*dust)*(.6+.4*rub)*strength;
	} else {
		float haze = 1.-smoothstep(.07,.5,length(p*vec2(.98,1.15)));
		float left = sole(p+vec2(-.17,stride.x/.649))*(1.-.76*step_height.x);
		float right = sole(vec2(-.17-p.x,p.y+stride.y/.649))*(1.-.76*step_height.y);
		ALBEDO = vec3(.0007,.0012,.002);
		ALPHA = clamp(haze*.29+max(left,right)*.52,.0,.82)*strength;
	}
}
