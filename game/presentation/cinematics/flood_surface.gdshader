shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, blend_mix;

// Two stitched surfaces. Positive UV.y runs away from the lens over
// the water, negative UV.y runs down through the submerged volume.
uniform sampler2D scene : hint_screen_texture, repeat_disable, filter_linear;
uniform float seconds = 0.;
uniform float level = -1.;
uniform float bend : hint_range(0., 1.) = 1.;
uniform float swell : hint_range(0., 1.) = 1.;
uniform float horizon = .5;
uniform float deep = 0.;
uniform float detail = 1.;
varying vec3 field;

float waves(vec2 p, float t) {
	return .014*sin(p.x*8.7+p.y*6.32-t*3.1)
		+ .008*sin(p.x*16.12-p.y*5.9+t*4.5)
		+ .004*sin(p.y*23.7+p.x*27.8-t*4.1);
}

void vertex() {
	VERTEX.y += waves(VERTEX.xz, seconds)*swell;
	field = VERTEX;
}

vec2 hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
	q += dot(q, q.yzx+19.19);
	return fract((q.xx+q.yz)*q.zy);
}

// Every ring expands in metres along the surface. Use derivatives for
// thin rings at grazing angles, also on the low-resolution viewport.
vec3 rings(vec2 p, float t) {
	vec2 h = hash(floor(p));
	float age = fract(t + h.x*7.4);
	vec2 d = fract(p)-.5-(h-.5)*.28;
	float r = length(d);
	float rim = r - .366 * sqrt(age);
	float width = clamp(fwidth(rim)*.65,.011,.062);
	float life = smoothstep(.02,.13,age)*(1.-smoothstep(.32,.96,age));
	float lead = 1.-smoothstep(.0,width,abs(rim));
	float back = 1.-smoothstep(.0,width,abs(rim+.074));
	return vec3(d/max(.001,r)*(lead-.67*back),lead+.47*back)*life;
}

vec3 pigment(vec3 srgb) {
	return OUTPUT_IS_SRGB ? srgb : pow(srgb, vec3(2.15));
}

vec3 through(vec2 uv) {
	return textureLod(scene,clamp(uv,vec2(.003),vec2(.997)),0.).rgb;
}

void fragment() {
	vec2 uv = SCREEN_UV;
	float t = seconds;
	vec2 drift = vec2(sin(uv.x*16.+uv.y*25.+t*2.47),cos(uv.x*29.-uv.y*7.-t*3.4));
	float facing = smoothstep(-.04,.04,level);
	if (UV.y>=0.) {
		vec2 p = field.xz;
		vec3 ring = rings(p*3.57,t*1.76);
		if (detail>.5) ring += .53*rings(p.yx*5.62+vec2(13.4,6.6),t*2.1).yxz;
		float slope = cos(p.x*8.7+p.y*6.32-t*3.1) + .43*cos(p.x*16.12-p.y*5.9+t*4.5);
		vec2 shift = (vec2(.007,-.026)*slope+drift*.008+ring.xy*.021)*swell*bend;
		vec3 behind = through(uv+shift);
		vec2 image = vec2(uv.x, 2.*horizon-uv.y);
		vec3 reflected = through(image+shift*1.14);
		float distance_fade = smoothstep(.38,2.23,p.y);
		vec3 light = pigment(vec3(.45,.62,.66));
		vec3 water = mix(behind,reflected,.54+.37*distance_fade);
		water = mix(water,pigment(vec3(.063,.205,.245)),.23);
		water = mix(water,behind*.74+light*(.065+.046*slope),facing);
		water += light * (ring.z*(.49-.41*facing)+.026*abs(slope));
		ALBEDO = water;
		ALPHA = mix(.91-.16*distance_fade,.991,facing);
	} else {
		float below = -UV.y;
		float lip = 1.-smoothstep(.0,.006,below);
		float band = 1.-smoothstep(.0,.025,below);
		vec2 movement = (drift*.006+vec2(.004,.018)*band)*swell*bend;
		vec3 air = through(uv + movement);
		float shaft = .5+.5*sin(uv.x*24.+uv.y*6.1+t*2.+sin(uv.x*35.-t*.62));
		vec3 murk = mix(pigment(vec3(.09,.24,.265)),pigment(vec3(.008,.042,.056)),
			clamp(.16+uv.y*.47+deep*.331+.167*sin(t*.73),0.,1.));
		murk += pigment(vec3(.163,.296,.328))*pow(shaft,3.)*pow(1.-uv.y,2.)*facing*.65;
		vec3 color = mix(air*vec3(.57,.81,.88),murk,.32+.44*deep);
		color += pigment(vec3(.47,.64,.65))*(lip*.76+band*.11);
		ALBEDO = color;
		ALPHA = .96;
	}
}
