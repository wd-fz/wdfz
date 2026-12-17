shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled, depth_draw_never, blend_add, cull_disabled;
uniform float strength;
uniform float seconds;
varying float life;

void vertex() {
	float phase = COLOR.r*6.283185+seconds*(.64+.589*COLOR.b);
	float drift = .093*sin(phase);
	vec3 at = VERTEX+vec3(drift,.065*cos(phase*.781),.071*sin(phase*.724));
	life = smoothstep(.0,1.,.5+.5*sin(phase*2.1))*(.49+.398*COLOR.g);
	vec3 sight = (MODELVIEW_MATRIX*vec4(at,1.)).xyz;
	sight.xy += (UV-.5)*(.006+.011*COLOR.a);
	POSITION = PROJECTION_MATRIX*vec4(sight,1.);
}

void fragment() {
	float dust = 1.-smoothstep(.044,.497,length(UV-.5));
	ALBEDO = vec3(.937,.814,.628);
	ALPHA = dust*strength*life;
}
