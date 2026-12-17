shader_type spatial;
render_mode cull_disabled;

// The school's existing smile is a shallow relief. Its lids and teeth
// share the same pivot as the ceramic shell. Only the lower jaw yields.
uniform float opening : hint_range(0.,1.) = 0.;
uniform float presence : hint_range(0.,1.) = 0.;
uniform float wear = 0.;
uniform bool plain = false;
varying vec2 glaze;

float hash21(vec2 p) {
	vec3 n = fract(p.xyx * vec3(.1091,.1031,.1099));
	n += dot(n,n.yzx+33.33);
	return fract((n.x+n.z)*n.y);
}

float noise(vec2 p) {
	vec2 a = floor(p);
	vec2 f = smoothstep(vec2(0.),vec2(1.),fract(p));
	return mix(mix(hash21(a),hash21(a+vec2(1,0)),f.x),
		mix(hash21(a+vec2(0,1)),hash21(a+vec2(1)),f.x),f.y);
}

// The glaze crazes along the edges of irregular cells. Retain fine
// detail in the close-up and filter it away on the distant wall.
float crazing(vec2 p) {
	vec2 at = floor(p);
	vec2 f = fract(p);
	vec2 best = vec2(9.);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 offset = vec2(float(x),float(y));
			vec2 seed = at+offset;
			vec2 delta = offset+.117+.766*vec2(hash21(seed),hash21(seed+2.97))-f;
			float d = dot(delta,delta);
			best = vec2(min(best.x,d),min(best.y,max(best.x,d)));
		}
	}
	float aa = max(.012,fwidth(p.x));
	return (1.-smoothstep(.001,.005+aa*.68,best.y-best.x))*(1.-smoothstep(.048,.154,aa));
}

void vertex() {
	vec3 p = VERTEX;
	glaze = p.xy;
	float arc = -.207+1.18*p.x*p.x;
	float hinge = (1.-smoothstep(-.169,-.057,p.y-arc))*(1.-smoothstep(.18,.49,abs(p.x)));
	float ease = smoothstep(-.79,-.45,p.y);
	VERTEX.y -= opening*hinge*(.068+ease*.145);
	VERTEX.z -= .204*p.x*p.x+.125*p.y*p.y+.041*opening*hinge;
	NORMAL = normalize(NORMAL+NORMAL.z*vec3(.408*p.x,.25*p.y,0.));
}

void fragment() {
	vec2 p = glaze + vec2(wear,wear*.31);
	float enamel = smoothstep(.04,.62,COLOR.r);
	float patina = noise(p*9.)*.61+noise(p*27.)*.39;
	if (presence < 1. && patina > presence) { discard; }
	float chips = 0.;
	if (!plain) {
		float grain = noise(p*106.);
		vec2 distorted = p*vec2(7.7,6.3)+.33*patina+.041*grain;
		chips = crazing(distorted)*smoothstep(.22,.61,patina);
		patina += .29*(grain-.5);
	}
	vec3 body = mix(vec3(.003,.004,.005),COLOR.rgb*vec3(.53,.518,.497),enamel);
	float smoke = 1.-.25*smoothstep(.64,.93,patina);
	body *= (.59+.57*patina)*(1.-.85*chips)*smoke;
	float edge = smoothstep(.43,.77,length(glaze*vec2(1.17,1.)));
	body *= (1.-.33*edge)*(.32+.68*presence);
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(max(body,vec3(0.))) : body;
	EMISSION = ALBEDO * (OUTPUT_IS_SRGB ? .22 : .076);
	ROUGHNESS = .46+.31*(1.-patina)+.12*chips;
	SPECULAR = .075+.19*enamel;
}
