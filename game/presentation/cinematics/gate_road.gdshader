shader_type spatial;

// The same asphalt as the campus. Lane markings, rain and reflected
// tungsten light follow the road when the eye advances or seeks back.
uniform sampler2D road_stock : source_color, filter_linear_mipmap, repeat_enable;
uniform bool plain = false;
uniform float distance_to_arch;
varying vec2 metres;

void vertex() {
	metres = VERTEX.xz+vec2(0.,15.976);
}

float stripe(float span, float d) {
	float a = max(.001,fwidth(d)*.68);
	return 1.-smoothstep(span-a,span+a,abs(d));
}

void fragment() {
	vec2 p = metres-vec2(0.,distance_to_arch);
	vec3 stock = texture(road_stock,p/8.4).rgb;
	float grit = stock.r;
	if (!plain) grit = mix(grit,texture(road_stock,p.yx*vec2(.24,.76)).b,.32);
	float edge = stripe(.043,abs(p.x)-1.914);
	float divider = stripe(.048,p.x)*stripe(.64,mod(p.y+1.3,3.125)-1.563);
	float threshold = stripe(.128,mod(p.y+4.07,6.25)-3.125)*stripe(2.1,p.x);
	float grime = .57+.36*smoothstep(.026,.18,grit);
	vec3 tar = stock*vec3(1.32,1.49,1.57);
	tar = mix(tar,vec3(.48,.346,.108)*grime,divider);
	tar = mix(tar,vec3(.467,.476,.44)*grime,max(edge,threshold));
	float stain = 1.-smoothstep(.0,.76,abs(abs(p.x)-.951));
	tar *= 1.-.306*stain;
	float pools = 1.-smoothstep(.1,2.5,abs(mod(p.y+3.326,6.25)-3.125));
	float reflection = 1.-smoothstep(.06,1.23,abs(abs(p.x+grit*.2)-1.77));
	float wet = clamp(.14+grit*2.6,.12,1.);
	float floor_glow = 1.-smoothstep(.17,2.2,abs(mod(p.y+3.325,6.25)-3.125));
	tar += vec3(.026,.033,.038)*(1.+.72*grit);
	ALBEDO = tar;
	EMISSION = tar*.24+vec3(.10,.056,.029)*floor_glow*(.36+grit)+vec3(.26,.133,.043)*reflection*pools*wet;
	ROUGHNESS = mix(.74,.36,wet);
	SPECULAR = .39;
}
