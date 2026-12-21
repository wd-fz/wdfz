shader_type spatial;
render_mode unshaded, shadows_disabled;
uniform sampler2D hide_grain : source_color, repeat_enable, filter_linear_mipmap;
uniform vec4 graphite : source_color = vec4(.135,.145,.138,1.);
uniform vec4 sidelight : source_color = vec4(.55,.57,.53,1.);
void fragment() {
	vec3 n = normalize(NORMAL);
	float side = max(dot(n,normalize(vec3(-.63,.73,.28))),0.);
	float edge = pow(1.0-max(dot(normalize(VIEW),n),0.),2.8);
	float grain = texture(hide_grain,UV*2.).g;
	float sheen = pow(max(dot(reflect(-normalize(vec3(-.52,.71,.41)),n), normalize(VIEW)),0.),15.);
	float light = .105*pow(side,3.) + .44*edge*(.18+.82*side) + .34*sheen;
	ALBEDO = mix(graphite.rgb,sidelight.rgb,light)*(.76+.79*grain);
}
