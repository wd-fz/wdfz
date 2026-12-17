shader_type spatial;
render_mode diffuse_burley;

uniform sampler2D asphalt : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D paving : source_color, repeat_enable, filter_linear_mipmap;
uniform vec2 junction;
uniform float verge;
uniform bool simple;
uniform vec2 vehicle = vec2(160.);
varying vec2 v;

void vertex() {
	v = VERTEX.xz-junction;
}

float line(float x,float r) {
	float d = clamp(fwidth(x)*.59,.0007,.63);
	return 1.-smoothstep(r-d,r+d,abs(x));
}

// Fade periodic markings to their mean coverage at grazing angles.
float periodic(float x,float period,float half_width) {
	float d = max(.001,fwidth(x)*.624);
	float a = abs(mod(x+.5*period,period)-.5*period);
	float b = 1.-smoothstep(half_width-d,half_width+d,a);
	return mix(b,2.*half_width/period,smoothstep(.26,.73,d/period));
}

float zebra(vec2 p) {
	return periodic(p.x+.294,.678,.19)*line(abs(p.y)-6.18,1.37)*line(p.x,3.913);
}

float arrow(vec2 p) {
	float shaft = line(p.x,.108)*line(p.y-.47,1.23);
	float head = line(p.y+1.08,.762)*line(p.x,max(.017,.385*(p.y+1.86)));
	float tail = line(p.x,.42)*line(p.y-1.549,.097);
	return max(head,max(shaft,tail));
}

float shadow(vec2 delta) {
	vec2 d = max(abs(delta)-vec2(.746,1.571),0.);
	return .728*(1.-smoothstep(.0,.72,length(d)));
}

void fragment() {
	vec2 p = v+junction;
	vec3 grain = texture(asphalt,p*.157).rgb;
	float joints = texture(paving,p*.319).r;
	vec3 material = grain*vec3(.685,.801,.921)+vec3(.027,.033,.042);
	float near_corner = line(v.y,verge+.088);
	float near_street = line(v.x,verge+.088);
	float kerb = min(abs(v.x),abs(v.y));
	float shade = 1.-.594*smoothstep(verge-.39,verge+.12,kerb);
	float tracks = line(abs(abs(v.x)-1.879)-.79,.232)*(1.-near_corner);
	material *= .996-.124*tracks+.134*joints;
	float crossing = max(zebra(v),zebra(v.yx));
	float centre = line(abs(v.x)-.098,.052)*(1.-line(v.y,7.98));
	centre = max(centre,line(abs(v.y)-.098,.052)*(1.-line(v.x,7.98)));
	float edge = max(line(abs(v.x)-3.961,.063)*(1.-near_corner),
		line(abs(v.y)-3.961,.063)*(1.-near_street));
	float stop = max(line(v.x-1.943,1.936)*line(v.y-7.996,.207),
		line(v.x+1.943,1.936)*line(v.y+7.996,.207));
	float direction = max(arrow(vec2(p.x,p.y+33.71)),arrow(vec2(p.x+3.761,-p.y-31.595)));
	float paint = max(max(stop,direction),max(edge,crossing));
	float wear = .732+.218*smoothstep(.018,.147,grain.g)+.068*joints;
	material = mix(material,vec3(.644,.419,.087)*wear,centre);
	material = mix(material,vec3(.719,.711,.656)*wear,paint);
	if (p.y< -25.) {
		// Uneven shade cast by the plane trees on the sunny pavement.
		float pool = 1.-smoothstep(2.07,5.77,length(vec2(v.x-3.748,mod(p.y+3.83,8.)-4.)));
		float leaf = .41;
		if (!simple) {
			float branch = texture(paving,(p+vec2(.37*p.y,.0))*.218).g;
			leaf += .49*smoothstep(.071,.41,branch);
		}
		shade *= 1.-pool*leaf*.788;
	}
	float barrier = 1.-smoothstep(.0,.132,abs(v.y+7.373-.239*v.x));
	shade *= 1.-.421*barrier*line(v.x-1.07,3.399);
	shade *= 1.-shadow(p-vehicle);
	// Let the lines resolve into haze near the vanishing point.
	float distance_fade = smoothstep(98.,224.,-p.y);
	material = mix(material*shade,vec3(.497,.487,.429),distance_fade);
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(material) : material;
	EMISSION = ALBEDO*(OUTPUT_IS_SRGB ? .132 : .084);
	ROUGHNESS = .751+.29*grain.r;
	SPECULAR = .174;
}
