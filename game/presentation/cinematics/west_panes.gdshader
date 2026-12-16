shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap;
varying vec3 sample_point;
varying float seed;

void vertex() {
	sample_point = VERTEX;
	seed = INSTANCE_CUSTOM.w*7.018;
}

float line(float d, float width) {
	float aa = max(.0008,fwidth(d)*.56);
	return 1.-smoothstep(width-aa,width+aa,abs(d));
}

void fragment() {
	vec2 p = sample_point.xy-vec2(.0,1.75);
	vec2 screen = p+vec2(seed,.762*seed);
	float fleck = texture(grain,screen*vec2(1.437,.478)).g;
	float fold = sin(59.*p.x+seed+.163*p.y);
	float edge = smoothstep(.569,.867,abs(p.x)+.014*fold);
	float blind = smoothstep(.53,.78,abs(p.x+.081*sin(seed))+.043*p.y);
	float rail = line(p.y-.318,.027);
	float row = line(p.y+.293,.041)+.47*line(p.y+.368,.017);
	float book = smoothstep(-.311,-.291,p.y)*(1.-smoothstep(-.226,-.115,p.y+.049*fold));
	float desk = (row+.54*book)*smoothstep(.173,.38,abs(p.x-.176*sin(seed)));
	float top = smoothstep(.066,.176,p.y);
	float bright = .653+.062*sin(seed*3.71)+.196*fleck-.157*edge-.112*rail;
	bright += .068*top-.116*desk+.076*line(p.y-.427,.046)*(1.-smoothstep(.48,.713,abs(p.x)));
	bright -= blind*(.294+.093*fold);
	float glare = .036*line(abs(p.y-.26)-.357,.012);
	vec3 sky = vec3(.921,.957,.966)*(bright+glare);
	ALBEDO = OUTPUT_IS_SRGB ? sky : pow(sky,vec3(2.15));
}
