shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, depth_test_disabled, blend_mix, fog_disabled;
uniform sampler2D scene : hint_screen_texture, repeat_disable, filter_linear;
uniform float seconds = 0.;
uniform float amount = 1.;
uniform float bend = 1.;

void vertex() {
	POSITION = vec4(VERTEX.xy,.5,1.);
}

vec2 hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
	q += dot(q,q.yzx+19.19);
	return fract((q.xx+q.yz)*q.zy);
}

vec4 drop(vec2 grid, float clock) {
	vec2 cell = floor(grid);
	vec2 h = hash(cell);
	float phase = clock + 3.2*h.x;
	float age = fract(phase);
	vec2 xy = fract(grid)-.5;
	vec2 delta = xy - (hash(cell + floor(phase))-.5)*vec2(.6,.3);
	delta.y += .151 - .414*age*age;
	float size = (.046+.124*pow(h.y,2.)) * smoothstep(.0,.07,age);
	delta.y *= .94-age*.27;
	float inside = 1.-smoothstep(size*.77,size+.011,length(delta));
	float life = smoothstep(0.,.06,age)*(1.-smoothstep(.84,1.,age));
	vec2 d = delta/max(.001,size);
	float shade = pow(max(0.,1.-length(d-vec2(-.31,.5))),5.);
	float rim = smoothstep(.65,.96,length(d))*.18;
	return vec4(d,shade+rim,1.)*(inside*life);
}

void fragment() {
	vec2 uv = SCREEN_UV;
	vec2 p = (uv-.5)*vec2(VIEWPORT_SIZE.x/VIEWPORT_SIZE.y,1.);
	vec4 bead = drop(p*7.1+12.,seconds*.64);
	bead += drop(p*14.7+19.,seconds*.93)*.45;
	float strength = smoothstep(.033,.6,length(p))*amount;
	vec2 etched = clamp(uv-.014*bead.xy*bend,vec2(.002),vec2(.998));
	vec3 tone = textureLod(scene,etched,0.).rgb;
	vec3 bright = vec3(.62,.77,.78);
	if (!OUTPUT_IS_SRGB) bright = pow(bright,vec3(2.15));
	ALBEDO = tone*.82 + bright*bead.z;
	ALPHA = min(1.,bead.w)*strength;
}
