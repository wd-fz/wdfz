shader_type spatial;
render_mode unshaded, cull_back;

uniform vec4 indicator : source_color = vec4(.88,.24,.16,1.);
uniform float progress = .0;
uniform float accepted = .0;

float line(vec2 q, vec2 a, vec2 b, float width) {
	vec2 axis = b-a;
	vec2 v = q-a-axis*clamp(dot(q-a,axis)/dot(axis,axis),0.,1.);
	float d = length(v);
	float aa = max(.001,fwidth(d)*.73);
	return 1.-smoothstep(width-aa,width+aa,d);
}

void fragment() {
	vec2 p = (UV-.5)*vec2(1.88,1.);
	vec2 q = p+vec2(.575,0.);
	float radius = length(q);
	float aa = max(fwidth(radius),.003);
	float halo = 1.-smoothstep(.19,.38,radius);
	float ring = 1.-smoothstep(.016-aa,.016+aa,abs(radius-.217));
	float bar = line(q,vec2(-.097,.0),vec2(.098,.0),.027);
	float tick = max(line(q,vec2(-.116,-.004),vec2(-.033,.078),.024),line(q,vec2(-.033,.078),vec2(.115,-.078),.024));
	float symbol = max(ring,mix(bar,tick,accepted));
	vec3 backing = vec3(.005,.014,.022)*(.88+.28*(1.-UV.y));
	backing += vec3(.028,.046,.051)*(1.-smoothstep(.0,.15,abs(p.y+p.x*.25+.19)));
	backing += vec3(.121,.181,.172)*line(p,vec2(-.196,-.269),vec2(-.196,.269),.004);
	vec2 track = vec2(-.075,.314);
	vec2 end = vec2(.74,.314);
	backing += .27*vec3(.161,.35,.39)*line(p,track,end,.014);
	float scan = line(p,track,mix(track,end,max(progress,.001)),.014);
	vec3 lamp = OUTPUT_IS_SRGB ? pow(indicator.rgb,vec3(2.2)) : indicator.rgb;
	vec3 result = backing+lamp*(.125*halo+2.8*symbol+1.37*scan);
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(result) : result;
}
