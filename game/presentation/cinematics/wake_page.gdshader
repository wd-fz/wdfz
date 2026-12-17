shader_type spatial;
render_mode cull_disabled;

uniform float breeze;
uniform bool underline;
#include "res://game/presentation/cinematics/wake_touch.gdshaderinc"
uniform vec3 paper : source_color = vec3(.951,.926,.842);
uniform vec3 tint : source_color = vec3(.18,.361,.319);
uniform vec3 rule : source_color = vec3(.116,.177,.227);
varying vec2 p;

// The fore edge is free. Only the top corner lifts in the passing air.
void vertex() {
	p = VERTEX.xz;
	float free_edge = max(-p.x-.68*p.y-.131,0.);
	VERTEX.y += breeze*free_edge*free_edge*2.35;
	NORMAL = normalize(NORMAL + vec3(1.,0.,.68)*breeze*free_edge*4.7);
}

float line(vec2 at, vec2 from, vec2 to, float radius, float pixel) {
	vec2 axis = to-from;
	float u = clamp(dot(at-from,axis)/max(1.e-10,dot(axis,axis)),0.,1.);
	float d = length(at-mix(from,to,u));
	return min(1.,radius*2./pixel) * (1.-smoothstep(radius-.5*pixel,radius+.5*pixel,d));
}

void fragment() {
	float x = abs(p.x);
	float pixel = max(.00001,fwidth(p.y));
	float spine = 1. - smoothstep(.0,.014,x);
	float border = smoothstep(.014,.016,x)*(1.-smoothstep(.125,.126,x));
	float heading = line(vec2(x,p.y),vec2(.016,-.077),vec2(.126,-.077),.00046,pixel);
	heading += line(vec2(x,p.y),vec2(.016,-.074),vec2(.126,-.074),.00014,pixel);
	heading += line(vec2(x,p.y),vec2(.016,.080),vec2(.088,.080),.00026,pixel);
	vec3 color = mix(paper,tint,clamp(heading,0.,1.));
	if (p.x>0.) {
		float row = clamp(round((p.y+.006)/.0185),0.,4.);
		float baseline = line(p,vec2(.017,row*.0185-.006),vec2(.125,row*.0185-.006),.00019,pixel);
		float fine = 1.-smoothstep(.00003,.00012+pixel*.71,abs(p.y-row*.0185+.016));
		fine *= step(.53,fract(p.x*271.))*border;
		color = mix(color,tint,clamp(baseline*.58+fine*.19,0.,1.));
		float stroke = line(p,vec2(.041,-.0332),vec2(.121,-.0341),.00024,pixel);
		if (underline) {
			float y = p.y + .0295 + .00063*sin(81.*x)+.00012*sin(529.*x);
			stroke += line(vec2(x,y),vec2(.045,0.),vec2(.113,0.),.00051,pixel);
		}
		color = mix(color,rule,clamp(stroke,0.,1.));
	}
	vec2 cell = floor(p*vec2(3780.,5940.));
	float flecks = fract(52.982*fract(dot(cell,vec2(.06711,.00584))))-.5;
	ALBEDO = color*(1.+.038*flecks-.39*spine-hand_shade(p));
	ROUGHNESS = .931;
}
