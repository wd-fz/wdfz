shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, depth_draw_never, fog_disabled;
uniform bool ground = false;
uniform float angle = 0.;

float frost(vec2 p) {
	vec3 v = fract(p.xyx*vec3(.10413,.09911,.12127));
	v += dot(v,v.yzx+24.671);
	return fract((v.x+v.y)*v.z);
}

void fragment() {
	vec2 uv = UV-.5;
	vec3 amber = vec3(.661,.431,.174);
	vec3 beam;
	float alpha;
	if (ground) {
		float d = 1.-UV.y;
		float edge = .5-.49*cos(angle);
		float x = uv.x*2.36+.5;
		float left = 1.-smoothstep(.0,.071,-x-d*.146);
		float right = 1.-smoothstep(.0,.078,x-edge*2.-d*.344);
		float under = smoothstep(.894,.998,UV.y)*(1.-smoothstep(.949,1.032,x));
		alpha = left*mix(under,right,smoothstep(.03,.23,angle))*.36*
			(1.-smoothstep(.0,.91,d))*(.77+.23*frost(floor(uv*357.)));
		beam = amber;
	} else {
		vec2 p = uv*vec2(.456,.616)*24.;
		vec2 s = abs(fract(vec2(p.x+p.y,p.x-p.y)+.5)-.5);
		float grid = 1.-smoothstep(.018,.041+min(.176,fwidth(s.x)*.68),min(s.x,s.y));
		float dust = frost(floor(p*29.));
		float streak = frost(floor(p*vec2(25.,.47)));
		float flare = smoothstep(.12,.42,UV.y)*(1.-smoothstep(.43,.88,UV.y));
		float light = clamp(.79+.06*streak+.052*dust+.25*flare-.76*length(uv),.0,1.);
		beam = mix(vec3(.014,.023,.021),amber*light,.786-.57*grid-.247*angle);
		alpha = .579+.286*grid-.197*angle;
	}
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(max(vec3(0.),beam)) : beam;
	ALPHA = alpha;
}
