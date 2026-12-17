shader_type spatial;
render_mode unshaded, cull_back, blend_mix, depth_draw_never;

#include "res://game/presentation/cinematics/wake_touch.gdshaderinc"

varying vec2 p;

void vertex() {
	p = VERTEX.xz;
}

float footprint(vec2 at, vec2 half_size, float edge) {
	vec2 q = abs(at)-half_size;
	float d = length(max(q,0.))+min(max(q.x,q.y),0.);
	return 1.-smoothstep(-edge,edge,d);
}

void fragment() {
	// The existing pen, tent card and upright books all sit on this
	// same table. Start each shade at its own point of contact.
	float shade = .54*footprint(p-vec2(-.079,.032),vec2(.144,.105),.0076);
	shade += .44*contact_shadow(p,vec4(.077,.061,.218,.09),.006,.008);
	shade += .36*footprint(p-vec2(.161,-.144),vec2(.067,.026),.018);
	shade += .46*footprint(p-vec2(-.232,-.171),vec2(.163,.073),.022);
	shade += hand_shade(p+vec2(.077,-.031));
	ALBEDO = vec3(.063,.032,.019);
	ALPHA = min(.66,shade);
}
