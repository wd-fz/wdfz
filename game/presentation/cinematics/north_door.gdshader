shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
uniform sampler2D lane : source_color, filter_linear, repeat_disable;

void fragment() {
	vec2 p = UV-.5;
	float d = dot(p,p);
	vec2 uv = vec2(-p.x,p.y)*(.961+.183*d)+.5;
	vec3 reflected = texture(lane,uv).rgb;
	// The inner edge catches the door skin and its chrome belt line.
	float edge = smoothstep(.782,.802,UV.x+.065*p.y);
	float strip = 1.-smoothstep(.0,.031,abs(UV.y-.472+UV.x*.144));
	vec3 door = vec3(.046,.069,.079)+vec3(.299,.324,.371)*strip;
	reflected = mix(reflected,door,edge);
	reflected *= vec3(.702,.877,.896)*(1.-.627*d);
	float border = smoothstep(.383,.474,length(max(abs(p)-vec2(.118,.049),vec2(0.))));
	ALBEDO = mix(reflected,vec3(.013,.021,.025),border);
}
