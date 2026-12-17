shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;
// Garage floor in car coordinates. Keep the painted bay visible and the
// tyres planted when the short-lived headlight cones have died away.
uniform float power : hint_range(0.0,1.0) = 0.0;
varying vec2 ground;

void vertex() {
	ground = VERTEX.xz+vec2(1.18,0.0);
}

void fragment() {
	float along = ground.x-1.83;
	float width = 0.22+0.21*max(along,0.0);
	float across = (abs(ground.y)-0.56-0.04*along)/width;
	float wash = exp(-across*across*1.43)*smoothstep(0.02,0.46,along);
	wash *= power*(1.0-smoothstep(0.69,3.152,along));
	vec2 box = abs(ground)-vec2(1.828,0.817);
	float d = length(max(box,vec2(0.0)))+min(max(box.x,box.y),0.0);
	float shadow = 1.0-smoothstep(-0.26,0.31,d);
	float pool = (1.0-smoothstep(0.23,1.07,d))*(1.0-shadow);
	float glow = pool*0.21+wash*0.31;
	float opacity = shadow*0.73+glow;
	ALBEDO = (vec3(0.013,0.019,0.022)*pool+vec3(0.193,0.158,0.103)*wash)/max(opacity,0.001);
	if (OUTPUT_IS_SRGB) ALBEDO = pow(ALBEDO,vec3(0.55));
	ALPHA = opacity;
}
