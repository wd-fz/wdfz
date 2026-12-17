shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, fog_disabled, blend_mix;

// A plane in the same two metre radius as the original drawing. The signs
// are in local floor metres so they can follow a sloped or translated view.
uniform float stroke = 0.;
uniform float light = 0.;
uniform float outline = 0.;
uniform float azimuth = 0.;
uniform float stature = 1.;
uniform vec2 lamps[4];
uniform float bearing = 0.;
uniform vec2 toe = vec2(.108,-.387);

float speck(vec2 p) {
	vec3 v = fract(p.xyx * vec3(.1231,.1194,.0973));
	v += dot(v,v.yzx+27.12);
	return fract((v.x+v.y)*v.z);
}

float segment(vec2 p, vec2 a, vec2 b, float r0, float r1) {
	vec2 ab = b-a;
	float t = clamp(dot(p-a,ab)/dot(ab,ab),0.,1.);
	return length(p-a-ab*t)-mix(r0,r1,t);
}

// Body-length chalk outline. The two marks at the heels are the roots
// of the long lines. Small breaks separate the collar and the hands.
float profile(vec2 p) {
	p = vec2(abs(p.x),p.y-toe.y)/stature;
	float head = length((p-vec2(0.,1.505))*vec2(1.137,.862))-.139;
	float neck = segment(p,vec2(.0,1.221),vec2(.0,1.405),.085,.072);
	float trunk = segment(p,vec2(.0,.751),vec2(.0,1.156),.182,.211);
	float arms = segment(p,vec2(.15,1.26),vec2(.288,.969),.094,.074);
	arms = min(arms,segment(p,vec2(.288,.969),vec2(.347,.75),.074,.042));
	arms = min(arms,segment(p,vec2(.344,.75),vec2(.354,.622),.052,.036));
	float legs = segment(p,vec2(.084,.793),vec2(.108,.373),.109,.087);
	legs = min(legs,segment(p,vec2(.108,.373),vec2(.108,.017),.087,.072));
	float shoes = length((p-vec2(toe.x,.054))*vec2(1.59,.778))-.162;
	return min(min(head,min(neck,trunk)),min(arms,min(legs,shoes)));
}

void fragment() {
	vec2 p = (UV-.5)*4.68;
	float radius = length(p);
	float angle = atan(p.x,-p.y);
	float theta = mod(angle-azimuth+PI,TAU)-PI;
	float grit = speck(floor(p*vec2(328.,357.)));
	float smudge = speck(floor(p*37.));
	float hand = .006*sin(angle*13.)+.004*sin(angle*29.+1.66)+.002*sin(angle*46.);
	float aa = clamp(length(fwidth(p))*.432,.001,.03);
	float circle = abs(radius-2.1-hand);
	float wax = 1.-smoothstep(.013-aa,.023+aa,circle);
	float head = mix(-.489,.489,stroke);
	float gap = (1.-smoothstep(head-.008,head+.003,theta))+smoothstep(.485,.489,theta);
	float end_stroke = smoothstep(.0,.049,fract(angle*44./TAU));
	wax *= clamp(gap,0.,1.)*(.73+.27*end_stroke);
	// Five long pale chords, worn where shoes have crossed them.
	float chord = 10.;
	for (int i=0;i<5;i++) {
		float a = TAU*float(i)/5.+bearing;
		float b = a+TAU*2./5.;
		vec2 from = vec2(sin(a),cos(a))*2.;
		vec2 to = vec2(sin(b),cos(b))*2.;
		chord = min(chord,segment(p,from,to,.009,.013));
	}
	float star = (1.-smoothstep(-aa,.006+aa,chord))*(.34+.39*smudge);
	float figure = profile(p+vec2(.0028*sin(p.y*36.),.002*sin(p.x*53.)));
	float traced = 1.-smoothstep(outline*2.166-.319,outline*2.166-.16,p.y-toe.y);
	star *= mix(1.,smoothstep(-.03,.043,figure),traced);
	float border = abs(figure+.0025*(smudge-.5));
	float line = (1.-smoothstep(.008-aa,.013+aa,border))*traced;
	float soot = (1.-smoothstep(-.068,.041,figure))*(.43+.49*traced);
	float halo = (.018/(circle+.021)*gap+.013/(border+.02)*traced)*light;
	float dry = max(max(wax,star),line)*(.48+.49*grit)*(.66+.34*smudge);
	float dust = max(.0,1.-min(border+.18*(1.-traced),circle+.18*(1.-gap))*11.)*grit;
	float wick = 10.;
	for (int i=0;i<4;i++) wick = min(wick,length(p-lamps[i]));
	float candlelight = (1.-smoothstep(.0,.655,wick))*(.217-.021*light);
	vec3 chalk = OUTPUT_IS_SRGB ? vec3(.828,.789,.701) : vec3(.686,.606,.479);
	vec3 cold = OUTPUT_IS_SRGB ? vec3(.72,.862,.8) : vec3(.483,.721,.616);
	vec3 coal = OUTPUT_IS_SRGB ? vec3(.042,.022,.013) : vec3(.003,.001,.0007);
	vec3 light_pool = OUTPUT_IS_SRGB ? vec3(.964,.54,.216) : vec3(.934,.309,.096);
	float powder = clamp(dry+dust*.241+halo*.61,0.,1.);
	vec3 flour = mix(chalk,cold,light);
	ALBEDO = mix(mix(coal,light_pool,smoothstep(.0,.147,candlelight)),flour,smoothstep(.0,.256,powder));
	ALPHA = clamp(max(max(powder,candlelight),soot*.77),.0,.982);
}
