// Locations in metres, relative to the centre of the open book.
uniform vec4 pads[5];
uniform vec4 palm;
uniform float pressure = 0.;

float contact_shadow(vec2 pos, vec4 ends, float radius, float blur) {
	vec2 axis = ends.zw-ends.xy;
	float u = clamp(dot(pos-ends.xy,axis)/max(1.e-10,dot(axis,axis)),0.,1.);
	float d = length(pos-ends.xy-axis*u);
	return 1.-smoothstep(radius-blur,radius+blur,d);
}

float hand_shade(vec2 pos) {
	if (pressure<=0.) { return 0.; }
	float touch = contact_shadow(pos,palm,.039,.0235);
	for (int i=0;i<5;i++) {
		touch = max(touch,contact_shadow(pos,pads[i],.0108,.0087));
	}
	float diffuse = contact_shadow(pos+vec2(.014,-.007),palm,.051,.038);
	return .362*touch*pressure+.205*diffuse;
}
