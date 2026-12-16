shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// The indexed school car has a single surface per finish. N02 also
// contains the wheel arches, mirrors and door inlays, K06 the lamp cups.
// Turn only the triangles at the axles, leaving the shared mesh intact.
uniform int finish;
uniform float angle;
uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap;
varying float moving;
varying vec2 offset;

void vertex() {
	vec2 axle = vec2(VERTEX.x > 0. ? 1.24 : -1.2, .32);
	offset = VERTEX.xy-axle;
	bool active_part = finish==0 || (length(offset)<.196 && (finish==1 || abs(abs(VERTEX.z)-.867)<.016));
	moving = active_part ? 1. : 0.;
	if (active_part) {
		vec2 axis = vec2(cos(angle),sin(angle));
		mat2 spin = mat2(axis,vec2(-axis.y,axis.x));
		VERTEX.xy = axle+spin*offset;
		NORMAL.xy = spin*NORMAL.xy;
	}
}

void fragment() {
	float r = length(offset);
	float g = texture(grain,UV).g;
	vec3 tint = COLOR.rgb*(.19+.72*g);
	float metal = .27;
	if (moving > .5) {
		if (finish==0) {
			metal = .013;
			float ring = 1.-smoothstep(.002,.012,abs(r-.228));
			tint = vec3(.022,.025,.026)*(.67+1.06*g+.56*ring);
		} else if (finish==1) {
			float lip = smoothstep(.148,.178,r);
			tint = vec3(.213,.231,.241)*(.74+.56*g+.76*lip);
		} else {
			tint = vec3(.059,.071,.073)*(.81+.39*g);
		}
	}
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(max(tint,vec3(.0))) : tint;
	EMISSION = ALBEDO*(OUTPUT_IS_SRGB ? .27 : .15);
	ROUGHNESS = finish==0 ? .81 : .37;
	METALLIC = metal;
	SPECULAR = finish==0 ? .09 : .27;
}
