shader_type spatial;
render_mode cull_disabled, unshaded, blend_mix, depth_draw_never, fog_disabled;

uniform sampler2D scene : hint_screen_texture, filter_linear, repeat_disable;
uniform float age = 0.;
uniform mat3 lens;
uniform sampler2D overhead : source_color, filter_linear, repeat_disable;
uniform bool captured = false;
uniform float bend = 1.;
uniform vec2 hit = vec2(.104,-.072);
varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}

float hash(vec2 x) {
	vec3 q = fract(vec3(x.xyx)*vec3(.1031,.103,.0973));
	q += dot(q,q.yzx+19.19);
	return fract((q.x+q.y)*q.z);
}

float noise(vec2 p) {
	vec2 g = floor(p);
	vec2 k = smoothstep(vec2(0.),vec2(1.),fract(p));
	return mix(mix(hash(g),hash(g+vec2(1,0)),k.x),
		mix(hash(g+vec2(0,1)),hash(g+vec2(1,1)),k.x),k.y);
}

vec3 pigment(vec3 srgb) {
	return OUTPUT_IS_SRGB ? srgb : pow(srgb,vec3(2.15));
}

void fragment() {
	vec2 p = (UV-.5)*vec2(1.84,1.26);
	vec2 edge = p;
	edge.y += .064*sin(p.x*8.) + .16*p.x;
	float ragged = .49*noise(p*3.17+5.)+.225*noise(p*11.94)+.066*noise(p*59.2);
	float d = length(edge*vec2(1.,1.56)) - .411 - .482*ragged;
	float edge_width = max(.021,fwidth(d)*1.47);
	float body = 1.-smoothstep(-.027,edge_width,d);
	float bank = smoothstep(-.139,.014,d);
	float wet = 1.-smoothstep(-.067,.165,d);
	float rim = 1.-smoothstep(.0,.013,abs(d+.016));
	float time = max(0.,age);
	vec2 v = p-hit;
	float r = length(v);
	float spread = .631*pow(time,.74);
	float radial = r-spread+.013*(noise(p*11.4)-.5);
	float tail = 1.-smoothstep(.008,.148,abs(radial+.019));
	float ripple = cos(radial*(75.+107.*abs(radial)))*tail*exp(-2.6*time)*smoothstep(.0,.038,time);
	vec2 slope = v/max(.001,r)*ripple;
	float direction = .37+.53*abs(dot(normalize(v+vec2(.0001)),normalize(vec2(.67,-1.))));
	vec2 uv = SCREEN_UV;
	vec2 shift = v/max(r,.001)*ripple*.046 + vec2(.038,.017)*(noise(p*9.)-.5);
	vec3 bed = textureLod(scene,clamp(uv+shift*bend,vec2(.002),vec2(.998)),0.).rgb;
	vec3 sky = mix(pigment(vec3(.065,.112,.129)),pigment(vec3(.27,.376,.403)),
		clamp(.65+.4*edge.y+.49*ripple+.21*noise(p*6.),0.,1.));
	if (captured) {
		vec2 tilt = slope*(.076+.104*bend) + .032*(vec2(noise(p*9.),noise(p.yx*13.))-.5);
		vec3 upright = normalize(mat3(MODEL_MATRIX)*vec3(tilt.x,1.,tilt.y));
		vec3 reflected = lens*reflect(normalize(at-CAMERA_POSITION_WORLD),upright);
		vec2 image = .5+reflected.xy*vec2(.585,-.585)/max(.001,-reflected.z);
		vec3 trees = texture(overhead,clamp(image,vec2(.002),vec2(.998))).rgb;
		sky = mix(sky,trees,.762);
	}
	float sediment = .32*noise(p*22.6)+.68*noise(p*48.3+13.1);
	float mirror = .86-.42*bank-.114*sediment;
	vec3 tone = mix(bed*(.49+.37*sediment),sky,mirror*body);
	tone += pigment(vec3(.37,.53,.554))*(pow(max(ripple,0.),2.)*.68*direction+.067*rim*sediment);
	ALBEDO = tone;
	ALPHA = .54*wet+.44*body;
}
