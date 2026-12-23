shader_type spatial;
render_mode cull_disabled, unshaded;
// Eight bowed gores, joined at the struts. The hub stays fixed.
uniform float seconds;
uniform float fold;
uniform float darkness;

void vertex() {
	float r = UV.y;
	float panel = sin(fract(UV.x) * PI);
	float flutter = sin(seconds * 9.0 + UV.x * PI * .5) * (1.0 - fold);
	VERTEX.xy *= .72 - .062 * panel * r * r + .023 * flutter * r;
	VERTEX.z = r * r * (.31 - .61 * fold + .048 * flutter) + r * .041 * panel;
}

void fragment() {
	float r = UV.y;
	float u = fract(UV.x);
	float seam = min(u, 1.0 - u);
	float rib = 1.0 - smoothstep(.004, .012, seam * r);
	float stitch = step(.57, fract(65.0*r)) * (1.0 - smoothstep(.001, .004, abs(seam * r - .013)));
	float yarn = fract(sin(dot(floor(UV * vec2(95.,450.)), vec2(17.71,35.14))) * 8792.7);
	vec3 fabric = mix(vec3(.014,.023,.031), vec3(.096,.018,.023), step(6.0,UV.x));
	fabric *= .54 + .48 * sin(u * PI) + .3 * yarn;
	float rim = smoothstep(.97, .985, r);
	float frost = smoothstep(.68, 1., r + .086*yarn) * (.32 + .62*yarn);
	fabric = mix(fabric, vec3(.45,.55,.61), .53*rib + .22*stitch + .13*rim);
	float rim_stitch = (1. - smoothstep(.003,.009,abs(r-.938))) * step(.37,fract(u*19.));
	float hem = smoothstep(.979,1.,r);
	fabric = mix(fabric,vec3(.39,.22,.12),rim_stitch*.87+hem*.55);
	float rivet = 1. - smoothstep(.006,.016,length(vec2(seam*.58,r-.888)));
	fabric += vec3(.63,.56,.38)*rivet;
	ALBEDO = mix(fabric, vec3(.82,.87,.89), frost) * (1.0 - .98*darkness);
}
