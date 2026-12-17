shader_type spatial;
render_mode diffuse_burley;

// The stock brushed-steel colour map stays on the panel. The broad
// bands of light move across it as the panel slides past the lamp.
uniform sampler2D steel : source_color, filter_linear_mipmap, repeat_enable;
uniform float offset = 0.;
uniform float brightness = 1.;
uniform float grip = 0.;
uniform float grip_height = .0;
uniform float inner_edge = -.277;
varying vec3 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec2 p = at.xy;
	vec3 stock = texture(steel,p/vec2(.38,.38)).rgb;
	float x = p.x + offset;
	float bar = smoothstep(.14,.315,abs(x))*(1.-smoothstep(.315,.55,abs(x)));
	float y = smoothstep(-.66,1.07,p.y);
	float gradient = .59*bar+.54*y+.139;
	float grain = dot(stock,vec3(.25,.60,.15));
	vec3 surface = stock*vec3(.66,.74,.78)*(.653+.32*gradient);
	vec3 reflection = vec3(.075,.094,.109)*gradient*(.613+.56*grain);
	// Screen the lamp at the real edge currently held by the fingers.
	float seam = abs(p.x-inner_edge);
	float pressure = 0.;
	if (grip>.001) {
		vec2 from = vec2(seam,p.y-grip_height);
		pressure = (1.-smoothstep(.016,.148,length(from*vec2(.68,1.1))))*.62;
		float rows = 1.-smoothstep(.005,.017,abs(mod(from.y+.002,.030)-.015));
		pressure += rows*(1.-smoothstep(.047,.074,abs(from.y)))*(1.-smoothstep(.076,.134,seam))*.414;
	}
	float light = 1.-grip*min(pressure,.91);
	light *= (.598+.402*smoothstep(0.,.012,seam))*brightness;
	ALBEDO = (OUTPUT_IS_SRGB ? sqrt(surface) : surface)*light;
	EMISSION = (OUTPUT_IS_SRGB ? sqrt(reflection)*.51 : reflection)*light;
	METALLIC = .49;
	ROUGHNESS = clamp(.29+.4*grain,.3,.59);
	SPECULAR = .24;
}
