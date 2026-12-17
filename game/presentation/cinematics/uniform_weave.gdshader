shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec3 piping : source_color = vec3(0.53,0.62,0.69);
uniform float tension = 0.0;
varying vec3 local_normal;

void vertex() {
	local_normal = NORMAL;
}

void fragment() {
	vec3 v = normalize(local_normal);
	// Two crossing directions of twill. Fade the yarn at grazing angles.
	vec2 weave = vec2(UV.x*460.0 + UV.y*92.0, UV.y*258.0 - UV.x*39.0);
	float grain = cos(weave.x*6.2832)*sin(weave.y*6.2832);
	float detail = 1.0-smoothstep(0.21,0.71,length(fwidth(weave)));
	float border = abs(v.z+0.635);
	float stripe = 1.0-smoothstep(.011,.021,abs(border-.061));
	float seam = 1.0-smoothstep(.027,.042,border);
	float stitch = step(.37,fract(UV.x*143.0))*(1.0-smoothstep(.005,.014,abs(border-.096)));
	float curl = 0.5+0.5*cos(v.x*28.0+sin(5.4*v.z));
	float fold = smoothstep(.0,.8,v.y)*smoothstep(.48,1.0,-v.z);
	float grip = smoothstep(.51,.98,v.y)*(1.0-smoothstep(.16,.62,abs(v.x)));
	vec3 cloth = mix(vec3(.036,.064,.11),piping*.43,stripe);
	cloth = mix(cloth,vec3(.013,.022,.028),seam);
	cloth *= 1.0+detail*grain*.22+stitch*.34-tension*(grip*.63+fold*curl*.17);
	ALBEDO = cloth;
	ROUGHNESS = .84;
	SPECULAR = .16;
}
