shader_type spatial;
render_mode unshaded, cull_back;

// The lip opening is actual geometry. A shallow recess follows the
// skull, catching a sliver of light on the upper teeth as it opens.
uniform vec3 occlusion : source_color = vec3(.108,.047,.058);
uniform vec3 lining : source_color = vec3(.394,.166,.173);
uniform vec3 enamel : source_color = vec3(.65,.53,.46);
varying vec3 shell;

void vertex() {
	shell = VERTEX * 1000.;
}

void fragment() {
	vec2 p = shell.xy;
	float width = abs(p.x);
	float tongue = 1.-smoothstep(.01,.47,length((p-vec2(0.,-.32))*vec2(.86,1.74)));
	float seam = abs(fract(p.x*2.63+.5)-.5);
	float gum = smoothstep(.004,.034,seam);
	float edge = .048+.086*width*width+.024*(1.-gum);
	float teeth = smoothstep(edge-.018,edge+.014,p.y)*(1.-smoothstep(.43,.744,width));
	float shade = (1.-smoothstep(.13,.39,p.y))*(1.-smoothstep(.02,.76,width)*.61);
	vec3 inside = mix(occlusion,lining,.16+.54*tongue);
	vec3 tint = mix(inside,enamel,teeth*shade*(.57+.268*gum));
	ALBEDO = mix(occlusion,tint,smoothstep(.04,.79,-shell.z));
}
