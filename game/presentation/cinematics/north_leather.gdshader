shader_type spatial;
render_mode unshaded, shadows_disabled, depth_prepass_alpha;
uniform sampler2D hide_grain : source_color, repeat_enable, filter_linear_mipmap;
uniform vec4 graphite : source_color;
uniform vec4 sidelight : source_color;
uniform float vanish = 0.;
uniform float daylight = 0.;
varying vec3 rim;

// Only the two trim surfaces of this cinematic wheel use alpha.
// The driver's hands and the instrument binnacle stay opaque.
void vertex() {
	rim = VERTEX;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float side = max(dot(n,normalize(vec3(-.63,.73,.28))),0.);
	float edge = pow(max(0.,1.0-max(dot(v,n),0.)),2.8);
	float grain = texture(hide_grain,UV*2.).g;
	float sheen = pow(max(dot(reflect(-normalize(vec3(-.52,.71,.41)),n),v),0.),15.);
	float light = .19*pow(side,2.4) + .55*edge*(.18+.82*side) + .17*sheen;
	vec3 leather = mix(graphite.rgb,sidelight.rgb,light)*(.941+.41*grain);
	float height = smoothstep(-.19,.19,rim.y);
	float damp = smoothstep(.0,.12,vanish)*(1.-smoothstep(.82,1.,vanish));
	float loss = smoothstep(.04,1.,vanish*1.33-.31*height+.037*(grain-.5)*damp);
	float line = exp(-24.*abs(loss-.62))*damp*edge;
	ALBEDO = leather*(1.152+.637*daylight) + vec3(.068,.062,.047)*line;
	ALPHA = 1.-loss;
}
