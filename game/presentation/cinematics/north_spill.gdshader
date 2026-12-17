shader_type spatial;
render_mode unshaded, shadows_disabled, blend_add, cull_disabled, depth_draw_never;
uniform sampler2D concrete : source_color, repeat_enable, filter_linear_mipmap;
uniform float strength;
uniform float lamp_z;
uniform float reach;
uniform float centre;
uniform float figure;
uniform vec2 feet;
varying vec2 floor_point;

void vertex() {
	floor_point = VERTEX.xz;
}

// Spill from the two low beams, broken up by the aggregate and
// cut off at the edge of the parking aisle.
void fragment() {
	vec2 p = vec2(floor_point.x-centre,-floor_point.y);
	float t = max(0.,p.y-lamp_z);
	float along = smoothstep(lamp_z,lamp_z+1.884,p.y)*(1.-smoothstep(.436*reach,reach,p.y));
	float outer = .214+t*.287;
	float beam = .0;
	float occlusion = .0;
	for (int i=0;i<2;i++) {
		float s = (float(i)-.5)*1.319;
		float offset = p.x-s*(1.+t*.016);
		float spill = 1.-smoothstep(outer*.134,outer,abs(offset));
		beam += spill;
		vec2 ray = vec2(s,.0)-feet;
		float behind = p.x-feet.x-ray.x*(t-feet.y)/ray.y;
		occlusion += .462*smoothstep(feet.y,feet.y+.428,t)*(1.-smoothstep(.021,.297+.107*t,abs(behind)));
	}
	float texture_mix = texture(concrete,p*.363).r;
	float fleck = .65+1.38*texture_mix;
	float core = beam*along*(.61+.26*exp(-.25*t));
	ALBEDO = vec3(1.,.831,.547);
	ALPHA = (.363*core*fleck)*strength*(1.-occlusion*figure);
}
