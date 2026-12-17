shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, fog_disabled;

uniform bool rain = false;
uniform float strength = 1.;

void fragment() {
	vec3 sky = vec3(.72,.82,.83);
	if (!OUTPUT_IS_SRGB) sky = pow(sky, vec3(2.15));
	if (rain) {
		float tail = smoothstep(.0,.68,UV.y)*(1.-smoothstep(.83,1.,UV.y));
		ALBEDO = sky;
		ALPHA = .38*tail*strength;
	} else {
		float edge = 1.-clamp(abs(dot(normalize(NORMAL),VIEW)),0.,1.);
		vec3 r = reflect(-VIEW,normalize(NORMAL));
		float gleam = pow(max(0.,dot(r,normalize(vec3(-.36,.71,.61)))),18.);
		float key = pow(edge,.74)*.86 + .72*gleam + .32*smoothstep(.56,.97,r.y);
		ALBEDO = sky*(.45+key*.62);
		ALPHA = min(.84,.034+key*.92)*strength;
	}
}
