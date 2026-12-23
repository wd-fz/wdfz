shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;

// The glimpse through the far aperture must not inherit the lab's clock or
// its ceiling lamps. Project the window bars onto the *actual* desks.
varying vec3 place;
varying vec3 face;
varying vec3 view_ray;

void vertex() {
	place = VERTEX;
	face = NORMAL;
	view_ray = VERTEX - inverse(MODELVIEW_MATRIX)[3].xyz;
}

float mullion(float x) {
	return smoothstep(.012,.048,abs(fract(x+.5)-.5));
}

void fragment() {
	vec3 p = place;
	vec3 n = normalize(face);
	float range = max(.0,p.z+12.1);
	vec2 sun = vec2(.37,.448);
	vec2 glass = p.xy + range*sun;
	float open = mullion(glass.x/.82+.5)*mullion((glass.y+.21)/.83);
	open *= smoothstep(-.25,-.16,glass.y)*(1.-smoothstep(1.29,1.48,glass.y));
	float facing = max(.0,dot(n,normalize(vec3(sun,-1.))));
	vec3 base = COLOR.rgb;
	float grain = .5+.5*sin(102.*p.y+57.*p.z+1.32*sin(11.*p.x+18.*p.z));
	vec3 col = base*(vec3(.48,.41,.49)+.21*n.y+.065*grain);
	col += base*vec3(1.64,1.25,.78)*facing*(.35+1.12*open);
	if (p.y < -1.005) {
		float tile = mullion(p.x*1.8)*mullion(p.z*1.8);
		float aisle = 1.-smoothstep(.21,.74,abs(p.x));
		col *= (.84+.16*tile)*(.29+.71*aisle);
		col += vec3(.31,.24,.16)*aisle*open;
	}
	if (p.z < -12.2 && p.y > -.2) {
		float horizon = smoothstep(-.2,1.5,p.y);
		col = mix(vec3(1.,.69,.39),vec3(.55,.75,.86),horizon);
		col += vec3(.55,.52,.36)*exp(-2.*abs(p.y-.42));
	}
	vec3 ray = normalize(view_ray);
	float glare = distance(ray.xy,vec2(.206,.096));
	col += vec3(1.,.65,.29)*(.45*exp(-glare*5.)+1.21*exp(-glare*28.));
	float mist = .12+.41*smoothstep(2.,8.,length(view_ray));
	col = mix(col,vec3(1.,.863,.635),mist);
	if (!OUTPUT_IS_SRGB) col = pow(max(col,vec3(.0)),vec3(2.2));
	ALBEDO = col;
}
