shader_type spatial;
render_mode diffuse_burley;
uniform bool rear = false;
uniform float power : hint_range(0.0,1.0) = 0.0;
varying vec2 profile;

void vertex() {
	profile = VERTEX.zy;
}

float rib(float coord) {
	return 0.5+0.5*cos(coord*6.2831853)*(1.0-smoothstep(0.18,0.51,fwidth(coord)));
}

float reflector(vec2 p) {
	float d = length(p);
	float ring = exp(-abs(1.0-d)*14.0);
	return 1.78*exp(-d*d*3.0)+0.36*ring+0.17*(1.0-smoothstep(0.02,1.34,d));
}

void fragment() {
	float w = abs(profile.x);
	float y = profile.y;
	ROUGHNESS = 0.32;
	SPECULAR = 0.24;
	if (rear) {
		float centre = 0.603+min(0.103,(w-0.29)*0.238);
		float h = (y-centre)*24.0;
		float bars = 0.42+0.58*smoothstep(0.03,0.45,rib((w-0.29)*30.0));
		float diode = exp(-h*h*1.97)*bars;
		float contour = 1.0-smoothstep(0.63,1.12,abs(h));
		ALBEDO = vec3(0.14,0.011,0.009);
		EMISSION = vec3(1.0,0.052,0.025)*(0.05+power*(0.23*contour+1.28*diode));
	} else {
		vec2 lens = vec2(w,y);
		float bowl = reflector((lens-vec2(0.463,0.637))/vec2(0.092,0.062));
		bowl += 0.78*reflector((lens-vec2(0.669,0.652))/vec2(0.086,0.059));
		float ribs = 0.53+0.35*rib(w*71.0)+0.12*rib(y*80.0);
		ALBEDO = vec3(0.10,0.115,0.114)*(0.49+0.39*bowl);
		EMISSION = vec3(1.0,0.83,0.55)*(0.019+power*(0.112+bowl*ribs));
	}
}
