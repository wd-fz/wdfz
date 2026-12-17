shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;

uniform float seconds;
uniform float strength = 1.;
uniform float breeze = 1.;
varying float weight;
varying float angle;
varying float soft;

void vertex() {
	float id = float(INSTANCE_ID)+.5;
	vec3 seed = fract(id*vec3(.7548777,.56984,.438447));
	float speed = .33+.42*fract(id*.241421);
	float phase = seed.x*6.28318+seconds*speed;
	float z = .219+1.935*seed.z;
	float span = z*3.73;
	float gust = (.188*seconds+.158*sin(phase*1.22))*breeze;
	vec3 at = vec3(mod(seed.x*span+gust,span)-span*.5,
		mod(seed.y*3.814-speed*seconds,3.814)-2.012,z);
	at.z += .052*sin(phase+.818*seconds);
	angle = phase+seed.z*4.;
	soft = (1.-smoothstep(.248,.913,at.z))*.58;
	weight = (.33+.52*seed.x)*(1.-smoothstep(1.41,1.831,abs(at.y)))*strength;
	vec2 size = vec2(.007,.011)*(.49+fract(id*.1196))*(1.+soft);
	VERTEX = at + vec3(VERTEX.xy*size,0.);
}

void fragment() {
	vec2 p = UV*2.-1.;
	float a = atan(p.y,p.x+.0001)+angle;
	float r = length(p)*(1.+.149*cos(a*6.));
	ALBEDO = OUTPUT_IS_SRGB ? vec3(.86,.89,.917) : vec3(.68,.747,.78);
	ALPHA = (1.-smoothstep(.1,.934,r))*weight*(1.-soft);
}
