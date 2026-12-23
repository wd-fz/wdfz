shader_type spatial;
render_mode diffuse_burley;

// Soot follows the snow as it twists. The coarse structure and the
// small grains are continuous at the camera's closest approach.
uniform bool face = false;
uniform bool drift = false;
uniform bool plain = false;
varying vec3 local_at;

float h(vec2 p) {
	vec3 a = fract(vec3(p.xyx)*vec3(.1093,.1039,.1117));
	a += dot(a,a.yzx+31.31);
	return fract((a.x+a.y)*a.z);
}

float n(vec2 p) {
	vec2 i = floor(p);
	vec2 r = smoothstep(vec2(0.),vec2(1.),fract(p));
	return mix(mix(h(i),h(i+vec2(1,0)),r.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),r.x),r.y);
}

void vertex() {
	local_at = VERTEX;
}

void fragment() {
	vec2 p = UV-vec2(.5);
	vec2 plane = p + local_at.z*vec2(.451,.194);
	float tuft = n(plane*32.)*.57+n(plane.yx*71.)*.43;
	float grains = n(plane*157.);
	float crystal = .5;
	if (!plain) {
		float near = 1.-smoothstep(.0013,.006,fwidth(plane.x));
		crystal = mix(.5,n(plane*311.)*.61+n(plane.yx*589.)*.39,near);
	}
	vec2 q = p + .014*vec2(n(p*44.)-.5,tuft-.5);
	float stain;
	float recess;
	float d;
	if (drift) {
		if (COLOR.a<1. && COLOR.a<.16*tuft+.38*grains+.46*h(floor(p*632.))) discard;
		d = length(p*vec2(.87,1.1));
		recess = .714*(1.-smoothstep(.251,.398,d));
		stain = 0.;
	} else if (face) {
		float left = length((q-vec2(-.19,.045))*vec2(1.,.83));
		float right = length((q-vec2(.19,.075))*vec2(1.,.85));
		float lip = length((q-vec2(.025,-.23))*vec2(.80,1.7));
		d = min(min(left,right),lip+.016);
		d += .024*(tuft-.5)+.013*(grains-.5)+.024*(crystal-.5);
		recess = 1.-smoothstep(.048,.187,d);
		stain = 1.-smoothstep(.091,.196,d);
	} else {
		float upper = length((q-vec2(.045,.17))*vec2(1.7,1.));
		float lower = length((q-vec2(.025,-.12))*vec2(2.,1.));
		d = min(upper,lower+.022)+.045*(tuft-.5)+.034*(grains-.5);
		stain = 1.-smoothstep(.078,.191,d);
		recess = .64*stain;
	}
	float front = drift ? 1. : 1.-smoothstep(-.308,-.129,local_at.z);
	stain *= front;
	recess *= front;
	float detail = .53*grains+.47*crystal-.5;
	float cool = .78+.32*tuft+.18*detail;
	vec3 ice = mix(vec3(.345,.44,.51),vec3(.746,.811,.82),smoothstep(-.46,.29,p.y));
	if (drift) {
		ice = mix(vec3(.34,.448,.513),vec3(.669,.746,.795),smoothstep(.01,.109,local_at.y));
	}
	ice *= cool;
	float dirty = (1.-smoothstep(.118,.253,d))*front;
	ice *= 1.-.34*dirty;
	vec3 coal = vec3(.014,.022,.027)*(.68+1.71*tuft+detail);
	float rim = 1.-smoothstep(.0,.041,abs(d-.136));
	float dust = rim*front*smoothstep(.164,.392,detail+.18*(tuft-.5));
	vec3 base = mix(ice,coal,stain)+dust*vec3(.23,.262,.26);
	base *= 1.-.797*recess;
	float glitter = smoothstep(.272,.417,detail)*(.7+.3*tuft)*(1.-stain);
	// Hairline ice runs down from the soot. The branch changes width as
	// the grain catches the lamp, and stays fixed to the head on rewind.
	if (face) {
		vec2 drop = q-vec2(.194,.075);
		if (q.x<.0) drop = q-vec2(-.191,.045);
		float along = -drop.y;
		float edge = abs(drop.x+.014*sin(37.*along)+.051*(tuft-.52));
		float run = smoothstep(.111,.184,along)*(1.-smoothstep(.226,.371,along));
		float trace = (1.-smoothstep(.003,.021,edge))*run*front;
		base = mix(base,vec3(.043,.086,.119),trace*.68);
		glitter += .34*trace+.24*dust;
	}
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(max(base,vec3(0.))) : base;
	EMISSION = ALBEDO*(OUTPUT_IS_SRGB ? .16 : .045)+glitter*vec3(.155,.183,.19);
	ROUGHNESS = .955-.265*glitter-.077*tuft;
	SPECULAR = .046+.34*glitter;
}
