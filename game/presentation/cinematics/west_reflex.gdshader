shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap;
varying vec3 at;
varying vec3 eye;
varying vec3 mark;

void vertex() {
	at = VERTEX;
	mark = (MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	eye = CAMERA_POSITION_WORLD-mark;
}

void fragment() {
	vec2 p = at.xy-vec2(0.,1.75);
	vec3 ray = reflect(-normalize(eye),vec3(0.,0.,1.));
	vec2 reflection = mark.xy+ray.xy*9./max(.32,ray.z);
	float ghost = .5+.5*sin(reflection.x*2.286+.21*reflection.y);
	float light = .047+.138*smoothstep(.28,.876,ghost)*smoothstep(2.,7.,reflection.y);
	vec2 sample_uv = mark.xy*vec2(1.17,.47);
	float marks = texture(grain,sample_uv).r;
	float bead = smoothstep(.23,.376,texture(grain,sample_uv*2.66).r);
	float side = smoothstep(.697,.897,abs(p.x));
	vec3 tint = vec3(.489,.561,.583)+.21*bead;
	ALBEDO = OUTPUT_IS_SRGB ? tint : pow(tint,vec3(2.1));
	ALPHA = light+.142*marks+.039*bead+.147*side;
}
