shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;

// The lab window and the far wall of the passage use one coordinate
// system. Intersect the eye ray with an expanding cylinder in ring space.
// This keeps the perspective of the throat continuous across the lip.
uniform float seconds;
uniform float aperture = 1.0;
uniform float drift = 1.0;
uniform bool simple = false;
varying vec3 eye;
varying vec3 ray;

void vertex() {
	eye = inverse(MODELVIEW_MATRIX)[3].xyz;
	ray = VERTEX - eye;
}

float band(float phase, float width) {
	float px = min(0.28, 0.48 * fwidth(phase));
	return (1.0 - smoothstep(max(0., width-px), width+px+0.004, abs(fract(phase+.5)-.5))) * width / max(width,px);
}

float hash21(vec2 p) {
	vec3 q = fract(p.xyx * vec3(.1031,.11369,.13787));
	q += dot(q,q.yzx+19.19);
	return fract((q.x+q.y)*q.z);
}

float noise(vec2 p) {
	vec2 a = floor(p);
	vec2 b = fract(p);
	b = b*b*(3.-2.*b);
	return mix(mix(hash21(a),hash21(a+vec2(1,0)),b.x),mix(hash21(a+vec2(0,1)),hash21(a+1.),b.x),b.y);
}

void fragment() {
	vec2 slope = ray.xy / max(.00001,abs(ray.z));
	vec2 p = eye.xy + slope*max(0.,eye.z);
	float start = max(0.,-eye.z);
	float radius = .519 + .048*start;
	float b = dot(p,slope)-radius*.048;
	float d = radius*radius-dot(p,p);
	float a = dot(slope,slope)-.048*.048;
	float t = clamp(d/max(.00001,sqrt(max(.0,b*b+d*a))+b),0.,11.);
	float z = start+t;
	vec2 hit = p+t*slope;
	float angle = atan(hit.y,hit.x+.00001);
	float clock = seconds*drift;
	float spin = .615*z+.31*clock+.22*sin(2.17*z-clock*.61);
	float u = angle+spin;
	vec2 orbit = vec2(cos(u),sin(u));
	vec2 uv = vec2(orbit.x*3.4+.47*z-clock*.37,orbit.y*3.4+1.08*z-clock*.46);
	float f = noise(uv)*.65 + noise(uv*2.4+.15*clock)*.24;
	if (!simple) f += .11*noise(uv*5.74);
	float braid = u+.43*f+.16*sin(3.*angle-.42*z+clock);
	float veil = pow(.5+.5*cos(5.*braid-.59*z),3.);
	float wave = .5+.5*cos(braid*7.+z*1.63+.87*sin(2.*u));
	float depth = 1.-exp(-t*.54);
	vec3 deep = vec3(.017,.043,.108);
	vec3 blue = mix(vec3(.18,.25,.73),vec3(.038,.72,.84),.5+.5*sin(u*2.+z*.51));
	vec3 col = mix(deep,blue,.13+f*(.29+.64*veil+.17*wave));
	float tail = .74+.24*sin(6.*u-clock);
	float channel = braid*1.2732395+.09*f;
	float lines = band(channel,.014)*tail + band(channel*4.0+.5,.021)*.28;
	float ribbons = pow(wave,7.)*mix(.078,.41,f);
	col += vec3(.35,.872,1.) * (ribbons+lines) * (.36+f);
	float copper = band(3.*angle/TAU+.122*z+.13*clock+.093*f,.011);
	col += vec3(1.,.595,.21)*copper*(.48+veil*.57);
	float shade = .18+.82*smoothstep(.08,.81,f);
	float field = z*1.28-.48*clock+.04*sin(angle*4.+z*.7);
	col += vec3(.29,.82,.94)*shade*(.27*band(field,.018)+.085*band(field+.067,.032));
	// No repeated radial spokes at the vanishing point.
	col = mix(col,vec3(.161,.485,.634)+.34*vec3(.9,.84,.62)*depth,smoothstep(3.3,7.7,t));
	float far_dist = max(.0,7.42-start);
	float centre = length(p+far_dist*slope);
	col += vec3(.76,.67,.404)*exp(-centre*1.17)*(.82+.18*cos(.84*clock));
	col = mix(col,vec3(1.,.944,.774),1.-smoothstep(.10,.92,centre));
	float lip = exp(-16.*z);
	col += vec3(.41,.92,1.0)*lip*(.98+.35*wave);
	col *= .67+.33*aperture;
	if (!OUTPUT_IS_SRGB) col = pow(max(col,vec3(.0)),vec3(2.2));
	ALBEDO = col;
}
